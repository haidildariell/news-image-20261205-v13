# Saturday 5 December 2026 — The World in One Image

[![make.fun](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![make.fun rank](https://make.fun/badge/news-image-20261205/haidildariell/news-image-20261205-v13/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![make.fun reward](https://make.fun/badge/news-image-20261205/haidildariell/news-image-20261205-v13/reward.svg)](https://make.fun/bounty/news-image-20261205)

https://make.fun/bounty/news-image-20261205

A single broadsheet image summing up 5 December 2026's world news: 30 dated
stories — 13 illustrated scene-cards (Ukraine strikes, Reko Diq siege, Fort
Hood execution, Tianwen-2 asteroid samples, Gambia marble voting, Sudan
strikes, Gaza storms, the Riyadh missile intercept, the Iran tanker claim,
the Machado convoy, the Uganda crash, Chelsea 3-0 Liverpool, Hadjar's first
F1 pole) plus 17 more in the "Also on Saturday" strip.

Every story happened or was first reported on Saturday 5 December 2026
(times UTC). The sheet carries a day-in-numbers strip led by casualty
counts, a six-moment UTC timeline, a world map with numbered pins 1-13, a
date-check strip naming what was left out, and a chip legend
(CONFIRMED / OFFICIAL / REPORTED / CLAIM). A record, not a forecast.

## Build

Standard library only — no third-party packages, no external fonts, no
files read at run time. `main.py` draws the whole broadsheet with its own
5x7 bitmap font and PNG encoder and writes the finished image to
`/output/entry.png`:

```sh
python3 main.py
```

Deterministic: repeated runs produce byte-identical output.
