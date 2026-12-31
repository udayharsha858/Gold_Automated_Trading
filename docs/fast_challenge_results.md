# Can a prop challenge (+8%) be finished in one month?

Asked by Uday, 31 Dec 2026. Run: `python -m goldbot.fast_challenge` (`goldbot/fast_challenge.py`). Nothing was tuned and the bots are unchanged.
Both demo bots with the one-trade rule and the 8% cost limit, BrightFunded costs. A new account starts every fifth trading day from January 2022 to autumn 2026: 248 accounts for one month (21 trading days), 239 for three months (63).
The accounts overlap, so they are far fewer than 248 independent tries. Open losses count towards the limits, only closed profit counts towards +8%.

## With the bots' own stops (3% a day, 6% in total, 3% daily profit cap)

"Stopped" means the next loss could cross the 6% stop, so the bot never trades again. The account itself is not broken.

| Risk a trade | +8% in 1 month | Stopped in 1 month | +8% in 3 months | Stopped in 3 months |
|---|---|---|---|---|
| 0.5% | 2% | 1% | 16% | 18% |
| 1% | 16% | 20% | 32% | 42% |
| 1.5% | 19% | 35% | 28% | 56% |
| 2% | 21% | 42% | 28% | 61% |

Started in 2026 only (41 accounts for one month, 32 for three): 0.5%: 7% / 0% / 28% / 12%. 1%: 32% / 37% / 44% / 56%. 1.5%: 24% / 59% / 25% / 75%. 2%: 34% / 61% / 28% / 72%.

## With only the firm's limits (4% a day, 8% in total)

Here the last column of each pair means the account is lost.

| Risk a trade | +8% in 1 month | Lost in 1 month | +8% in 3 months | Lost in 3 months |
|---|---|---|---|---|
| 0.5% | 2% | 0% | 18% | 5% |
| 1% | 19% | 14% | 30% | 33% |
| 1.5% | 20% | 38% | 26% | 56% |
| 2% | 21% | 49% | 23% | 69% |

Started in 2026 only: 0.5%: 7% / 0% / 31% / 0%. 1%: 46% / 24% / 62% / 38%. 1.5%: 41% / 51% / 38% / 62%. 2%: 37% / 63% / 34% / 66%.

- Above 1% the chance of +8% hardly rises, while the chance of hitting a limit does.
- The bots refuse a risk above 1%, so 1.5% and 2% are only calculated here.
- 5-minute bars are used for open losses, lots are not rounded, and closing at a stop is assumed to fill exactly there. Real results would be a little worse.
- 2026 is the best period, and the rules were chosen with it in view.
