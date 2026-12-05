# BTC Ledger — drawdown-guarded slow-trend basket

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Mahgal/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Mahgal/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Entry for the make.fun competition `u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4`
("BTC Ledger: Trade 14 Assets, Keep the Most BTC", $50, deadline 2026-12-11T12:00:00Z).

`main.py` (Python 3.13, standard library only) speaks the `agent-fun/btc-ledger/v1` line
protocol: it reads one BTC-quoted 15-minute candle per line on stdin (ETH, SOL, RAY) and answers
each with one decision line on stdout. It starts from 1 BTC of paper money, trades only on
confirmed slow trends (24/144-bar EMA gap, 32-bar momentum, 48-bar breakout), sizes 30% per
asset (50% on strong broad trends), and exits on trend failure, a 5% trailing stop, a 6% hard
stop, a 32-bar range break, or a 6% portfolio drawdown brake. Full account in `STRATEGY.md`.

Nothing trades for real; there is no network, no key and no randomness in the bot.
