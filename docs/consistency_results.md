# Consistency rule: test on past prices

Uday's ask (1 Jan 2027): enter a profit target and a consistency percentage, and close the day at target x percentage. Both bots together, 2022 to 13 Nov 2026, 0.5% risk (half against the trend), news pause on, 8% target.
Run: `python -m goldbot.consistency`. "best day within the rule" = challenges that reached +8% with a best day of at most that share of the total. One challenge starts each month (58); the rest were still open at the end.

```
rule  day closes at_%  trades  total_%  deepest fall_%  losses in a row  days closed early  reached +8%  broke -8%  best day within the rule
none              3.0     898     21.3            10.1               15                  4           54          3                        54
 50%              3.0     898     21.3            10.1               15                  4           54          3                        54
 40%              3.0     898     21.3            10.1               15                  4           54          3                        54
 30%              3.0     898     21.3            10.1               15                  4           54          3                        10
 30%              2.4     896     17.5            10.7               15                  9           54          3                        54
 25%              3.0     898     21.3            10.1               15                  4           54          3                         3
 25%              2.0     895     13.9            11.9               15                 11           53          4                        53
 20%              3.0     898     21.3            10.1               15                  4           54          3                         1
 20%              1.6     886      9.4            12.8               15                 18           38          6                        38
 15%              3.0     898     21.3            10.1               15                  4           54          3                         1
 15%              1.2     849      3.1            16.9               15                 83           21         27                        21
```

* 50% and 40%: nothing changes, because the day already ends at +3%.
* 30%: without the limit only 10 of 54 finished challenges kept the rule, with it all 54. The profit falls from +21.3% to +17.5%.
* 25%: without the limit only 3 of 54 kept the rule, with it all 53 that passed. The profit falls to +13.9% and the deepest fall rises to 11.9%.
* 20% and 15%: the limit cuts the big wins. Fewer challenges pass and more break at -8% (27 instead of 3 at 15%). With such a firm a smaller risk for each trade fits better; not tested.
* The challenges overlap and start in the same few years, so they are not 58 separate proofs. Past prices, no guarantee.
