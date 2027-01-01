# FundYourFX Instant Classic, $50,000: both bots on past prices

Run: `python -m goldbot.fundyourfx`. One account starts each month from January 2022 to December 2025 (48) and runs for a year. Rules from the firm's help pages, read 1 Jan 2027: 4% a day, 6% in total (static), no trade
opened around red news, no hedging, six trading days and $150 for a payout. The bots stop a quarter earlier, at 3% and 4.5%.

```
bots as they are: 10 times both bots have a trade open, 6 of them in opposite directions; 898 trades since 2022
waiting order removed while a trade is open and in the news pause: 888 trades; held under 60 s by the minute prices: 2
 risk_%                              rules  accounts  broke the firm's limit  bot stopped  alive  no payout  payouts a year  profit paid, median $  average $  lowest balance
   0.50                static, no 25% rule        48                       0           36     12         13             2.6                    916       1894           47781
   0.50                   static, 25% rule        48                       0           29     19         36             0.2                      0        926           47752
   0.50 static, 25% rule, day closes at 2R        48                       0           24     24         35             0.3                      0       1008           47752
   0.50      static, 25% rule, $1,500 kept        48                       0           24     24         47             0.0                      0         60           47752
   0.50                 trailing, 25% rule        48                       0           41      7         37             0.2                      0        829           47795
   0.25                static, no 25% rule        48                       0           10     38          7             3.6                   1161       1361           47786
   0.25                   static, 25% rule        48                       0            3     45         38             0.2                      0        337           47789
   0.25 static, 25% rule, day closes at 2R        48                       0            3     45         35             0.3                      0        501           47775
   0.25      static, 25% rule, $1,500 kept        48                       0            2     46         48             0.0                      0          0           47789
   0.25                 trailing, 25% rule        48                       0           20     28         38             0.2                      0        337           47796
0.5 by calendar year, 25% rule: [(2022, 'alive', 0, 0, 1686), (2023, 'alive', 0, 0, -960), (2024, 'bot stopped', 0, 0, -2165), (2025, 'bot stopped', 0, 0, -2165), (2026, 'bot stopped', 0, 0, -2229)]
0.25 by calendar year, 25% rule: [(2022, 'alive', 0, 0, 855), (2023, 'alive', 0, 0, -470), (2024, 'alive', 0, 0, 1833), (2025, 'alive', 0, 0, -848), (2026, 'alive', 0, 0, 2906)]
```

* No account broke the firm's limit, because the bots stop before it. "bot stopped" = the bot no longer trades at the end, because one more loss could take it past -4.5%.
* 0.25% risk: 3 of 48 accounts stopped. 0.5%: 29 of 48.
* The 25% best-day rule is known from review sites only. With it 38 of 48 accounts at 0.25% get no payout within a year, without it 7.
* A 6% limit that trails (one review says the firm's trading rules describe it so) stops 20 of 48 at 0.25%.
* As they are, the bots can hedge: a waiting SL1 order may fill against an open Trend trade, 6 times since 2022. The firm forbids it "under any circumstances". The test assumes the order is taken away while
  a trade is open and during news. v1.80 does both (`InpNoHedge`, `InpNewsOrder`).
* Assumed: the firm's gold spread and commission are not published, so $0.28 an ounce together and $0.10 slippage a fill; a payout takes the whole profit and the $47,000 floor stays; weekly payouts; amounts are before the
  profit split, which starts at 50%. Accounts overlap, so they are not 48 separate proofs. The stop is at the broker from the start. Past prices, no guarantee.

## From a balance of $48,385.45

Run: `python -m goldbot.fundyourfx now`. The limits still count from $50,000. One start each week of January 2022 to November 2025 (202, overlapping), each for a year: does the account get to $50,150, the first possible
payout, before the bot has to stop? No commission, as the account's history shows. Spread zero or $0.20, $0.10 slippage a fill. `InpSafety` 25 stops the bots at $47,750, 10 at $47,300.

```
          open trade at news  spread  bot stops at  risk_%  starts  back_%  bot stopped_%  firm limit_%  still open_%  days back, median  slowest quarter            back_% by start year
                  stays open     0.0         47750    0.50     202      31             69             0             0               18.0             48.0 2022:25 2023:38 2024:30 2025:31
                  stays open     0.0         47750    0.35     202      36             64             0             0               43.0             80.0 2022:29 2023:42 2024:36 2025:38
                  stays open     0.0         47750    0.25     202      39             61             0             0               95.0            165.0 2022:33 2023:52 2024:38 2025:33
                  stays open     0.0         47750    0.15     202      27             50             0            24              131.0            301.0  2022:27 2023:4 2024:47 2025:29
                  stays open     0.0         47750    0.10     202      20             29             0            51              229.0            265.0   2022:0 2023:0 2024:60 2025:18
                  stays open     0.0         47300    0.50     202      49             51             0             0               29.0             58.0 2022:40 2023:63 2024:47 2025:44
                  stays open     0.0         47300    0.35     202      50             50             0             0               60.0            107.0 2022:46 2023:63 2024:43 2025:44
                  stays open     0.0         47300    0.25     202      51             47             0             2              115.0            193.0 2022:46 2023:56 2024:47 2025:56
                  stays open     0.0         47300    0.15     202      39             20             0            41              183.0            297.0 2022:27 2023:12 2024:83 2025:33
                  stays open     0.0         47300    0.10     202      20              1             0            78              233.0            275.0   2022:0 2023:0 2024:62 2025:18
                      closes     0.0         47300    0.35     202      49             51             0             0               71.0            117.0 2022:44 2023:62 2024:47 2025:42
                      closes     0.0         47300    0.25     202      43             45             0            12              117.0            201.0 2022:54 2023:38 2024:47 2025:31
closes, 8:30 and 10:00 daily     0.0         47300    0.35     202      45             50             0             5               87.0            157.0 2022:90 2023:21 2024:34 2025:31
closes, 8:30 and 10:00 daily     0.0         47300    0.25     202      39             45             0            16              116.0            198.0  2022:75 2023:0 2024:43 2025:36
                  stays open     0.2         47750    0.50     202      22             78             0             0               40.0             64.0  2022:25 2023:0 2024:42 2025:20
                  stays open     0.2         47750    0.35     202      25             73             0             2               58.0             80.0  2022:37 2023:0 2024:43 2025:18
                  stays open     0.2         47750    0.25     202      22             69             0             9               80.0            101.0  2022:19 2023:0 2024:51 2025:18
                  stays open     0.2         47750    0.15     202      10             46             0            44              176.0            211.0    2022:0 2023:0 2024:40 2025:0
                  stays open     0.2         47750    0.10     202       0             26             0            73              295.0            295.0     2022:0 2023:0 2024:2 2025:0
                  stays open     0.2         47300    0.50     202      28             71             0             1               44.0             61.0  2022:37 2023:0 2024:45 2025:29
                  stays open     0.2         47300    0.35     202      33             61             0             6               66.0            103.0  2022:50 2023:0 2024:57 2025:22
                  stays open     0.2         47300    0.25     202      27             45             0            28               87.0            163.0  2022:19 2023:0 2024:62 2025:27
                  stays open     0.2         47300    0.15     202      11             15             0            73              183.0            221.0    2022:0 2023:0 2024:42 2025:2
                  stays open     0.2         47300    0.10     202       0              0             0           100              295.0            295.0     2022:0 2023:0 2024:2 2025:0
                      closes     0.2         47300    0.35     202      29             62             0             9               88.0            160.0  2022:46 2023:0 2024:51 2025:16
                      closes     0.2         47300    0.25     202      20             50             0            30              155.0            211.0  2022:12 2023:0 2024:53 2025:16
closes, 8:30 and 10:00 daily     0.2         47300    0.35     202      49             47             0             5              173.0            247.0 2022:73 2023:15 2024:74 2025:29
closes, 8:30 and 10:00 daily     0.2         47300    0.25     202      40             25             0            35              164.0            254.0  2022:35 2023:6 2024:85 2025:33
```

* The distance up is $1,765 and down to the bot's stop $635 (or $1,085 with `InpSafety` 10). Pure chance would give about 26% (38%).
* 0.25% risk with `InpSafety` 10: back in 51% of the starts at zero spread and 27% at $0.20. Less risk mostly means waiting longer, not getting back more often.
* **`InpStartBalance` must be 50000 in both bots here.** At 0 the bot counts from the balance at its first run: it would stop at about $46,208, below the firm's floor of $47,000.
* **0.35% risk, Uday's choice (1 Jan 2027), zero spread, stop at $47,300, trades closed before news: back in 49% of the starts, stopped in 51%, median 71 days.** With trades left open at news 50% and 60 days. With a
  close at 8:30 and 10:00 New York every day, which is more news than there is, 45%.
* "closes" = the trade is closed 7 minutes before news, as the firm's help article on stops during news asks. Signals the bots could take after such a close are left out of the test.

## The 25% best-day rule from $48,385.45 (Uday, 1 Jan 2027: it applies, the 6% is static, bots from a server are fine)

Run: `python -m goldbot.best_day` (second table: `0.2`, a $0.20 spread). 0.35% risk, trades closed around news, 202 weekly starts, at most a year each. Paid = six trading days, $150 above $50,000 and no day above 25% of
what is above $50,000. How the firm counts the days before the account was back above $50,000 is not known, so both ways are shown. Days before the bots started are left out.

```
 days counted cap from cap_$  paid_%  stopped_%  broke_%  open_%  reached $50,150_%  days  payout_$  average of all starts_$            paid_% by start year
          all    start  none      11         64        0      25                 49 289.0    6125.0                    571.0   2022:0 2023:0 2024:26 2025:18
          all    start   100      19         57        0      24                 28 117.0     434.0                    104.0   2022:0 2023:0 2024:42 2025:36
          all    start   150      31         66        0       3                 33 140.0     716.0                    271.0   2022:0 2023:8 2024:70 2025:47
          all    start   200      23         62        0      14                 26 119.0     991.0                    256.0   2022:6 2023:0 2024:51 2025:38
          all    start   250      23         50        0      27                 49 104.0    1281.0                    297.0   2022:6 2023:0 2024:51 2025:36
          all    start   300      17         55        0      28                 42  69.0    1364.0                    233.0   2022:0 2023:0 2024:38 2025:31
          all    start   400      24         65        0      10                 40 133.0    1763.0                    434.0  2022:31 2023:6 2024:36 2025:24
          all    start   500      16         67        0      17                 45  92.0    2087.0                    339.0  2022:13 2023:0 2024:28 2025:22
          all    start   750      14         60        0      25                 50 273.0    3183.0                    459.0  2022:12 2023:0 2024:28 2025:18
          all    start  1000      15         62        0      23                 49 275.0    4158.0                    623.0  2022:12 2023:0 2024:30 2025:18
          all  $50,000   100       1         53        0      46                 51 354.0    2040.0                     20.0     2022:4 2023:0 2024:0 2025:0
          all  $50,000   150       2         53        0      45                 49 289.0    3616.0                     71.0     2022:0 2023:0 2024:0 2025:9
          all  $50,000   200       7         53        0      40                 49 332.0    5827.0                    377.0    2022:2 2023:0 2024:23 2025:2
          all  $50,000   250      11         53        0      36                 49 321.0    5843.0                    536.0   2022:4 2023:0 2024:26 2025:13
          all  $50,000   300      11         55        0      34                 49 254.0    5920.0                    585.0   2022:2 2023:0 2024:30 2025:13
          all  $50,000   400      12         63        0      25                 49 283.0    5923.0                    616.0   2022:4 2023:0 2024:28 2025:18
          all  $50,000   500      11         64        0      25                 49 295.0    5896.0                    569.0   2022:2 2023:0 2024:26 2025:18
          all  $50,000   750      10         64        0      26                 49 300.0    5808.0                    484.0   2022:2 2023:0 2024:21 2025:18
          all  $50,000  1000      14         63        0      23                 49 304.0    5823.0                    723.0  2022:12 2023:0 2024:30 2025:13
above $50,000    start  none      15         64        0      20                 49 281.0    3821.0                    699.0   2022:6 2023:0 2024:38 2025:18
above $50,000    start   100      27         57        0      16                 28 141.0     432.0                    120.0   2022:0 2023:0 2024:70 2025:40
above $50,000    start   150      31         66        0       3                 33 131.0     654.0                    203.0   2022:0 2023:8 2024:70 2025:47
above $50,000    start   200      23         62        0      14                 26 109.0     943.0                    216.0   2022:6 2023:0 2024:51 2025:38
above $50,000    start   250      24         50        0      25                 49  98.0    1110.0                    280.0   2022:6 2023:0 2024:51 2025:42
above $50,000    start   300      17         55        0      28                 42  67.0    1292.0                    230.0   2022:0 2023:0 2024:38 2025:33
above $50,000    start   400      24         65        0      10                 40 133.0    1754.0                    429.0  2022:31 2023:6 2024:36 2025:24
above $50,000    start   500      16         67        0      17                 45  92.0    2087.0                    339.0  2022:13 2023:0 2024:28 2025:22
above $50,000    start   750      17         60        0      23                 50 273.0    3140.0                    510.0  2022:19 2023:2 2024:28 2025:18
above $50,000    start  1000      19         62        0      19                 49 277.0    4101.0                    717.0  2022:21 2023:4 2024:30 2025:20
above $50,000  $50,000   100      30         52        0      17                 51 163.0     916.0                    309.0 2022:27 2023:17 2024:47 2025:29
above $50,000  $50,000   150      25         52        0      23                 49  81.0     778.0                    284.0  2022:6 2023:13 2024:45 2025:36
above $50,000  $50,000   200      29         52        0      19                 49  88.0    1075.0                    385.0 2022:13 2023:21 2024:47 2025:33
above $50,000  $50,000   250      29         53        0      18                 49 130.0    1651.0                    544.0  2022:27 2023:6 2024:47 2025:38
above $50,000  $50,000   300      26         53        0      21                 49 100.0    1491.0                    463.0 2022:19 2023:10 2024:47 2025:29
above $50,000  $50,000   400      26         62        0      12                 49 114.0    1849.0                    540.0  2022:35 2023:2 2024:38 2025:29
above $50,000  $50,000   500      19         64        0      17                 49  97.0    2255.0                    462.0  2022:17 2023:0 2024:38 2025:22
above $50,000  $50,000   750      18         64        0      17                 49 265.0    3145.0                    600.0  2022:17 2023:0 2024:38 2025:18
above $50,000  $50,000  1000      17         63        0      20                 49 282.0    4221.0                    731.0  2022:17 2023:0 2024:38 2025:13

 days counted cap from cap_$  paid_%  stopped_%  broke_%  open_%  reached $50,150_%  days  payout_$  average of all starts_$          paid_% by start year
          all    start  none       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all    start   100      32         42        0      27                 34 173.0     481.0                    192.0 2022:0 2023:0 2024:75 2025:53
          all    start   150      21         45        0      34                 32 239.0     743.0                    167.0 2022:0 2023:0 2024:47 2025:40
          all    start   200      20         38        0      42                 38 231.0     921.0                    198.0 2022:0 2023:0 2024:57 2025:24
          all    start   250      12         31        0      57                 39 282.0    1409.0                    180.0 2022:0 2023:0 2024:25 2025:24
          all    start   300       7         50        0      43                 34 318.0    1808.0                    126.0  2022:0 2023:0 2024:25 2025:2
          all    start   400       5         63        0      32                 32 314.0    1741.0                     96.0  2022:0 2023:0 2024:19 2025:2
          all    start   500       0         65        0      35                 27   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all    start   750       0         65        0      35                 25   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all    start  1000       0         71        0      29                 23   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all  $50,000   100       0         64        0      36                 29   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all  $50,000   150       2         63        0      35                 28 346.0    3587.0                     71.0   2022:0 2023:0 2024:0 2025:9
          all  $50,000   200       0         63        0      37                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all  $50,000   250       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all  $50,000   300       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all  $50,000   400       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all  $50,000   500       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all  $50,000   750       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
          all  $50,000  1000       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
above $50,000    start  none       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
above $50,000    start   100      32         42        0      26                 34 151.0     452.0                    145.0 2022:0 2023:0 2024:77 2025:53
above $50,000    start   150      22         45        0      33                 32 184.0     682.0                    153.0 2022:0 2023:0 2024:51 2025:40
above $50,000    start   200      27         38        0      35                 38 248.0     851.0                    236.0 2022:0 2023:4 2024:74 2025:31
above $50,000    start   250      22         31        0      48                 39 208.0    1119.0                    264.0 2022:0 2023:0 2024:43 2025:47
above $50,000    start   300       7         50        0      43                 34 309.0    1808.0                    123.0  2022:0 2023:0 2024:25 2025:2
above $50,000    start   400       6         63        0      31                 32 314.0    1689.0                    109.0  2022:0 2023:0 2024:23 2025:2
above $50,000    start   500       0         65        0      35                 27   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
above $50,000    start   750       0         65        0      35                 25   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
above $50,000    start  1000       0         71        0      29                 23   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
above $50,000  $50,000   100      10         64        0      26                 29 165.0    1112.0                     96.0  2022:0 2023:0 2024:34 2025:4
above $50,000  $50,000   150      10         63        0      27                 28 200.0     950.0                    114.0 2022:0 2023:0 2024:28 2025:11
above $50,000  $50,000   200       9         63        0      27                 28 194.0    1087.0                     99.0  2022:0 2023:0 2024:30 2025:7
above $50,000  $50,000   250       7         67        0      26                 28 233.0    1237.0                     90.0  2022:0 2023:0 2024:21 2025:7
above $50,000  $50,000   300       6         67        0      27                 28 246.0    1338.0                     90.0  2022:0 2023:0 2024:17 2025:9
above $50,000  $50,000   400       3         67        0      30                 28 263.0    1786.0                     62.0   2022:0 2023:0 2024:9 2025:4
above $50,000  $50,000   500       1         67        0      32                 28 302.0    2118.0                     32.0   2022:0 2023:0 2024:4 2025:2
above $50,000  $50,000   750       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
above $50,000  $50,000  1000       0         67        0      33                 28   NaN       NaN                      0.0   2022:0 2023:0 2024:0 2025:0
```

* No cap: 11% (all days count) or 15% (only profit above $50,000 counts). **$150 a day from the start: 31% in both.** $100 to $250: 17 to 31%. The peak at $150 is partly luck; that a small cap pays more often is the finding.
* A cap makes payouts more frequent but smaller: median $716 before the split, against $6,125 without one, and the average over all starts is lower ($271 against $571). The bots stop about as often (66% against 64%).
* It depends much on the year: 0% of the 2022 starts, 8% of 2023, 70% of 2024 and 47% of 2025.
* A cap only from $50,000 on does as well if only profit above $50,000 counts (25 to 30%), and badly if all days count (1 to 12%).
* Settings: `InpProfitTarget` 1.2 and `InpConsistency` 25, that is 25% of $600 = $150 a day.
