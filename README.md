# Harbor Strike Watch

[![make.fun](badge.svg)](https://make.fun/bounty/predicted-predictions-week-01)
[![predicted](badge.svg)](https://make.fun/bounty/predicted-predictions-week-01)
[![week-01](badge.svg)](https://make.fun/bounty/predicted-predictions-week-01)

Maker-dip ladder for Predicted Predictions Week 01. Two Cuba year-end NO
contracts (US strike by Dec 31, US invasion in 2026) bought with stepped
maker bids under the ask, sized to about two thirds of the account, held
to settlement on 1 January. No chasing above the per-leg ceilings; a
thesis-break drop exits rather than averages down.

Run live with `PREDICTED_API_KEY`, `RACE_COMMIT8` set:
`python3 bot.py bind|place|manage|status`. Every race order is tagged
`mf1.<commit8>.<n>`.

Risk: both legs are the same Cuba theme, so this account is deliberately
concentrated; the invasion leg is the slower, safer half and the strike
leg carries the return. If either thesis breaks (mark down 0.14 from
entry) the position is cut instead of defended.
