# Strategy: drawdown-guarded slow-trend basket

## The problem this bot is built for

The score is final BTC times one minus the worst drawdown, so a bot is punished twice for the
same bad stretch: once in the BTC it finishes with, and again through the drawdown multiplier.
A 0.3% fee on every trade against 15-minute candles whose typical move is a few tenths of a
percent also means frequent trading bleeds faster than it can earn. The bot therefore trades
rarely, only on slow, confirmed trends, and treats giving back gains as the main risk to control.
BTC itself is the default position: holding it scores exactly 1 with no drawdown, and every
entry has to justify leaving it.

## Signals

For each asset (ETH, SOL, RAY, each quoted in BTC) the bot keeps the closes it has seen and two
exponential moving averages of log closes: a 24-bar (6-hour) fast EMA and a 144-bar (36-hour)
slow EMA. Log prices make the gap between the EMAs a relative (percentage) trend measure that
behaves the same for a 0.03 BTC asset and a 0.00002 BTC asset.

An asset is entered only when all three confirmations hold on the same candle:

- Trend: fast EMA above slow EMA by more than 0.6% (the band keeps the bot out of flat,
  sign-flipping stretches where the two averages are effectively tied).
- Momentum: the 32-bar (8-hour) log return above 0.4%, so the move is recent, not a stale gap
  left over from an old rise.
- Breakout: the close above every one of the prior 48 closes (12 hours), so the bot buys
  strength at new highs rather than mid-range noise.

No entry is considered before 32 bars of history, which keeps the cold start (both EMAs seeded
from the first close) from producing early noise trades.

## Sizing

Base size is 30% of total holdings per asset, with up to three assets held at once, so a broad
altcoin advance against BTC can build to a large basket while a single-asset move stays a
30% position whose worst-case drawdown contribution is bounded by that share. When the trend
is strong and broad — EMA gap over twice the band, momentum over twice its floor, and at least
two of the three assets trending — the size rises to 50%. Sizes are percents of total holdings
as the rules define them, and the bot checks its own replica of the ledger before ordering, so
it never asks for a buy its BTC balance (net of buys still waiting to fill) cannot fund; if the
requested size does not fit, it falls back to the 20% minimum or holds.

## Exits and risk control

A position is sold in full (100%) on the first of:

- Trend failure: fast EMA falls below slow EMA by 0.1% (a small exit hysteresis so a one-bar
  touch of the averages does not churn the position).
- Trailing stop: close 5% below the highest close since entry, locking in most of a mature move
  while leaving room for ordinary 15-minute noise (typical bar moves are well under 1%).
- Hard stop: close 6% below the fill price, bounding a single trade's loss.
- Range break: close below the lowest of the prior 32 closes.
- Portfolio brake: the bot's own equity (tracked exactly, see below) more than 6% below its
  peak. Because the score multiplies by one minus the worst drawdown, stopping a slide from
  deepening protects both factors at once. The brake also blocks new entries while it is active.

After any exit the asset cools down for 24 bars (6 hours) before it can be re-entered, which
prevents immediate re-buys into the same failing move. No new entries are opened after step 256
of 288: late entries pay two fees for at most a few bars of exposure and can only add drawdown
risk near the end. Open positions are left to the rules' closing sale rather than sold early,
since both pay the same fee and the closing sale marks at the last close.

## The one-trade bar

An entry with no filled trade ranks below every entry that traded. A purely defensive bot could
in principle sit out a flat final window entirely, so if no trade has filled by step 168 the bot
opens one minimum-size (20%) ETH position under the normal exit rules. That bounds the cost of
eligibility to one small, stop-guarded trade in the worst case.

## Bookkeeping

The bot maintains an exact replica of the ledger in integer arithmetic: BTC balance, quantities,
pending orders and their fills at the next candle's open with the 0.3% fee, including rejection
when an asset has no candle at the next step. Equity, drawdown and affordability are computed
from that replica, never estimated from prices alone. Floats appear only in the log-price EMAs
and momentum. There is no randomness, no clock, no network and no environment input, so two runs
on the same candles answer identically, as the grading requires.

## What the bot deliberately does not do

It does not trade candle-by-candle direction (the fee makes that a steady loss), does not short
(the market is long-only against BTC), does not average down, does not use high/low or volume
(high/low are widened ratio bounds, volume is always zero), and does not fit parameters to the
practice window's direction: the same slow-trend rules that ride an altcoin advance keep the
bot in BTC through an altcoin decline, which is the behaviour the drawdown-multiplied score
rewards.
