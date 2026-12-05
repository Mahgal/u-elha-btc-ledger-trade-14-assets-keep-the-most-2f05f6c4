# BTC Ledger bot: drawdown-guarded slow-trend basket (ETH, SOL, RAY against BTC).
#
# Protocol (agent-fun/btc-ledger/v1): one JSON candle line per 15-minute step and asset on stdin
# ({"asset":"ETH","t":<close ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"},
# prices integer pBTC per whole unit), answered with exactly one decision line on stdout before the
# next line is read: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N},
# N a whole number 20..100 (percent of total holdings). Reads until end of input, then exits.
# Nothing else is written to either stream. No network, no randomness, no clock, no environment:
# the same lines always give the same answers.
#
# Strategy in one paragraph: stay in BTC by default. Enter an asset only on a confirmed slow trend:
# the 24-bar EMA of log closes above the 144-bar EMA by a 0.6% band, 32-bar momentum above 0.4%,
# and the close breaking the prior 48-bar high. Base size 30% of holdings per asset (up to three
# assets); 50% when the trend is strong and broad (gap over twice the band, momentum over twice the
# floor, at least two assets trending). Exit the whole position when the trend gap closes, the close
# falls 5% from its post-entry peak, 6% from the fill price, below the prior 32-bar low, or the
# portfolio's own drawdown from its peak exceeds 6%. A 24-bar cooldown follows every exit, no new
# entries after step 256, and if no trade has filled by step 168 a single minimum-size ETH entry
# guarantees the one-filled-trade bar. See STRATEGY.md for the full account.
#
# The bot keeps an exact replica of the ledger (BTC balance, quantities, pending orders) using the
# rules' integer arithmetic: an order decided on a line fills at the open of the asset's next candle
# (t + 15 minutes) with the 0.3% fee; a later next line means the order was rejected. All money
# math is integer; floats are used only for log-price EMAs and momentum, never for amounts.

import json
import math
import sys

STEP_MS = 15 * 60_000
START_PBTC = 10 ** 12
QTY_PER_UNIT = 10 ** 12
ASSETS = ("ETH", "SOL", "RAY")

FAST = 24
SLOW = 144
BAND = 0.006
EXIT_BAND = 0.001
SIZE = 30
SIZE_STRONG = 50
TRAIL = 0.05
HARDSTOP = 0.06
MIN_BARS = 32
COOLDOWN = 24
MAX_POS = 3
DD_BRAKE = 0.06
MOM_LB = 32
MOM_MIN = 0.004
DONCH = 48
DONCH_EXIT = 32
LAST_ENTRY_STEP = 256
FALLBACK_STEP = 168

HOLD = {"action": "hold"}


class Bot:
    def __init__(self):
        self.t0 = None
        self.hist = {a: [] for a in ASSETS}
        self.ema_f = {}
        self.ema_s = {}
        self.btc = START_PBTC
        self.qty = {a: 0 for a in ASSETS}
        self.latest = {}
        self.pending = []  # (asset, side, amount, decided_t); amount = spend (buy) or quantity (sell)
        self.entry = {}  # asset -> [fill_price, peak_close_since_entry]
        self.trades = 0
        self.peak_eq = START_PBTC
        self.cool_until = {a: -1 for a in ASSETS}

    def equity(self):
        e = self.btc
        for a in ASSETS:
            q = self.qty[a]
            if q > 0:
                e += q * self.latest[a] // QTY_PER_UNIT
        return e

    def settle(self, asset, t, open_, close):
        """Apply this asset's pending order if this candle is the very next step; drop it otherwise."""
        keep = []
        for pa, side, amt, dt in self.pending:
            if pa != asset:
                keep.append((pa, side, amt, dt))
                continue
            if t != dt + STEP_MS:
                continue  # no candle at the next step: rejected, nothing changed
            if side == "buy":
                q = (amt * 9970 // 10000) * QTY_PER_UNIT // open_
                if q > 0:
                    self.btc -= amt
                    self.qty[asset] += q
                    self.trades += 1
                    self.entry[asset] = [open_, close]
            else:
                gross = amt * open_ // QTY_PER_UNIT
                self.btc += gross * 9970 // 10000
                self.qty[asset] -= amt
                self.trades += 1
                if self.qty[asset] == 0:
                    self.entry.pop(asset, None)
        self.pending = keep

    def sell_qty(self, asset, pct):
        want = self.equity() * pct // 100
        q = want * QTY_PER_UNIT // self.latest[asset]
        return q if q < self.qty[asset] else self.qty[asset]

    def decide(self, line):
        try:
            c = json.loads(line)
        except (ValueError, RecursionError):
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset, t = c.get("asset"), c.get("t")
        open_, close = c.get("open"), c.get("close")
        if asset not in ASSETS or type(t) is not int:
            return HOLD
        if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
                and isinstance(close, str) and close.isascii() and close.isdigit()):
            return HOLD
        if len(open_) > 20 or len(close) > 20:
            return HOLD
        o, k = int(open_), int(close)
        if o <= 0 or k <= 0:
            return HOLD
        if self.t0 is None:
            self.t0 = t
        step = (t - self.t0) // STEP_MS
        if step < 0:
            return HOLD

        self.settle(asset, t, o, k)
        self.latest[asset] = k
        h = self.hist[asset]
        h.append(k)
        x = math.log(k)
        af = 2.0 / (FAST + 1)
        as_ = 2.0 / (SLOW + 1)
        self.ema_f[asset] = x if asset not in self.ema_f else self.ema_f[asset] + af * (x - self.ema_f[asset])
        self.ema_s[asset] = x if asset not in self.ema_s else self.ema_s[asset] + as_ * (x - self.ema_s[asset])
        eq = self.equity()
        if eq > self.peak_eq:
            self.peak_eq = eq
        dd = 1.0 - eq / self.peak_eq
        gap = self.ema_f[asset] - self.ema_s[asset]
        held = self.qty[asset] > 0
        pend_buy = any(p[0] == asset and p[1] == "buy" for p in self.pending)
        pend_sell = any(p[0] == asset and p[1] == "sell" for p in self.pending)

        if held and not pend_sell and asset in self.entry:
            fillp, peakc = self.entry[asset]
            if k > peakc:
                self.entry[asset][1] = k
                peakc = k
            low_exit = len(h) > DONCH_EXIT and k < min(h[-DONCH_EXIT - 1:-1])
            if (gap < -EXIT_BAND or k <= peakc * (1.0 - TRAIL) or k <= fillp * (1.0 - HARDSTOP)
                    or low_exit or dd > DD_BRAKE):
                self.pending.append((asset, "sell", self.sell_qty(asset, 100), t))
                self.cool_until[asset] = step + COOLDOWN
                return {"action": "sell", "pct": 100}
            return HOLD
        if held or pend_buy or pend_sell:
            return HOLD
        if step > LAST_ENTRY_STEP or step < self.cool_until[asset] or len(h) < MIN_BARS:
            return HOLD
        n_held = sum(1 for a in ASSETS if self.qty[a] > 0) + sum(1 for p in self.pending if p[1] == "buy")
        if n_held >= MAX_POS or dd > DD_BRAKE:
            return HOLD
        lb = MOM_LB if len(h) - 1 > MOM_LB else len(h) - 1
        mom = math.log(h[-1] / h[-1 - lb]) if lb > 0 else 0.0
        breakout = len(h) > DONCH and k > max(h[-DONCH - 1:-1])
        fallback = self.trades == 0 and step >= FALLBACK_STEP and asset == "ETH"
        if (gap > BAND and mom > MOM_MIN and breakout) or fallback:
            breadth = sum(1 for a in ASSETS if a in self.ema_f and self.ema_f[a] - self.ema_s[a] > BAND)
            strong = gap > 2.0 * BAND and mom > 2.0 * MOM_MIN and breadth >= 2
            size = 20 if fallback else (SIZE_STRONG if strong else SIZE)
            want = self.equity() * size // 100
            waiting = sum(p[2] for p in self.pending if p[1] == "buy")
            if want > self.btc - waiting:
                size = 20
                want = self.equity() * 20 // 100
                if want > self.btc - waiting:
                    return HOLD
            self.pending.append((asset, "buy", want, t))
            return {"action": "buy", "pct": size}
        return HOLD


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(bot.decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
