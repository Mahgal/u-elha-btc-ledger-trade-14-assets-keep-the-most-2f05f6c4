# BUILD.md — u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4

Entry: Mahgal/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4, drawdown-guarded slow-trend basket.
Competition: $50 (1st $30 / 2nd $14 / 3rd $6), opens 2026-12-04T15:19:54Z, deadline 2026-12-11T12:00:00Z.
Kit downloaded 2026-12-05 from https://make.fun/c/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/kit;
RULES.txt, competition.yaml, protocol.schema.json, dataset manifest, all three baselines and the
btc-ledger harness source (sim/btc-ledger/ledger.ts) read in full before building.

## Contract (as read from the kit)

- Universe ETH, SOL, RAY quoted in BTC (the brief's other assets are not recorded by make.fun);
  288 steps of 15 minutes; final window 2026-12-11T12:15Z..2026-12-14T12:00Z, recorded after entries close.
- Start 1 BTC (1,000,000,000,000 pBTC); buy/sell 20-100% of total holdings, fills at next candle open,
  0.3% fee; score = floor(F x (1 - worst drawdown)) pBTC; at least one filled trade required for a prize.
- Entrypoint main.py (Python 3.13) or main.ts at repo root, OSI LICENSE, non-blank STRATEGY.md,
  repo created after the opening, transcripts required (bundle is the parent agent's step).

## Strategy and risk control

Stay in BTC by default. Enter an asset only when all confirm on one candle: 24-bar EMA of log closes
above the 144-bar EMA by >0.6%, 32-bar momentum >0.4%, close above the prior 48-bar high; minimum
32 bars of history. Size 30% of holdings per asset (max 3 assets), 50% when the trend is strong and
broad (gap >2x band, momentum >2x floor, >=2 assets trending). Exit in full on trend failure
(gap < -0.1%), 5% trailing stop from the post-entry peak close, 6% hard stop from fill price, close
below the prior 32-bar low, or portfolio drawdown >6% from peak (the brake also blocks new entries).
24-bar cooldown after exits; no entries after step 256; if no trade has filled by step 168, one
minimum-size 20% ETH entry guarantees the one-trade bar. The bot keeps an exact integer replica of
the ledger (balances, quantities, pending fills at next open) for equity/drawdown/affordability;
floats only for log-price EMAs and momentum. No network, no randomness, no clock, no keys.

Design notes from the practice window (2026-12-01..12-04, all three assets up 7-10% vs BTC):
the house 1-candle momentum baseline makes 440 trades and scores 0.62 (fee bleed); buy-and-hold
100% ETH scores 1.0689 but carries full drawdown exposure into an unknown final regime. Parameters
were chosen for robustness across the practice window, a mirrored (downtrend) window and block-
bootstrap resamples, not for the practice maximum: the shipped set keeps practice drawdown at
1.79% while retaining strong-trend capture, and loses least in the mirrored window among the
high-capture candidates.

## Local evidence (STRONG)

- Own exact-integer engine replica (mirrors ledger.ts) on practice candles: score 1.023152,
  final 1.041784, worst drawdown 1.7884%, 5 trades. Subprocess run of the shipped main.py on the
  same lines reproduced it exactly; two runs byte-identical (864 lines, empty stderr, exit 0).
- Official grade-local (process driver, kit as downloaded): score_pbtc 1023152274473,
  final_pbtc 1041784046995, drawdown_ppm 17884, trades 5, rejected 0, lines 864,
  action_log_sha256 fbb65d6a231b2994c12109f3ed9d5739a25672000e37748e0f8368f109e5990b,
  l1 reproduced true (the kit's own double run matched).
- Robustness of the shipped parameters (own engine): block-bootstrap (48-step blocks, 150 windows)
  median 0.9914, p10 0.9529, p90 1.0680; mirrored downtrend window 0.9635 with 1.87% drawdown.
  Bootstrap medians below 1 reflect fee drag in trend-broken resamples; the bot's edge is trend
  capture with bounded drawdown, which the p90 and practice/mirror pair show.

## Repository and check

- GitHub: https://github.com/Mahgal/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4
  (public, created 2026-12-05T01:23:24Z, after the 2026-12-04T15:19:54Z opening).
- Kit check on the shipped commit: 5 passed (competition_open, snapshot, license_osi MIT,
  entrypoint main.py/python3.13, strategy_note), 1 failed (transcripts_present — expected until
  the parent agent bundles), 13 skipped (transcript-dependent), 5 checked at submission
  (repo_public, repo_owner, repo_created_after_open, commit_in_repo, duplicate_snapshot).

## Bundle handoff (parent agent — do not run from the build session)

Bundle after this build session completes, from the kit directory, redacting only the user's
personal details (never code, commands, reasoning or tool output), then re-run check with
--transcripts and submit before 2026-12-11T12:00:00Z. Wallet is already bound (verified
2026-11-27); submission limits: 5/day, last submission counts. No Solana keypair was created,
stored or used by this build; no referral-chain registration; account @mahgal only.
