# Scores

Practice = the kit's dev window (1–4 Dec 2026). History = 237 windows of 288 steps from public 15m candles
(Mar–Dec 2026), replayed in an exact replica of the house ledger.

| version | commit | practice | history mean | history median | P(score>1) | best | notes |
|---|---|---|---|---|---|---|---|
| v1 | aadc7b5 | 1.000022 | 0.9918 | 0.9940 | 6% | — | 20% trend, forced trade at step 240 (79 windows) |
| qualify only | — | 0.9977 | 0.9977 | 0.9977 | 1% | 1.000 | one 20% SOL round trip, nothing else |
| v2 | (this) | 1.006111 | 0.9807 | 0.9973 | 4% | 1.319 | 100% trend bets, 4%/16 breakout, 2% trail, 1.5% stop |
