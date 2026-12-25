# Results: Why did the number drop?

Runs of this lab on this server (PostgreSQL 19 in the container `orbit-postgres`, the Olist shop loaded by `python -m orbit.data.shop_db`), on 2026-12-25, in a copy of the shop's database with identical data. Every command below reproduces its numbers; the counts and sums are the same on every run, only the timings move a little, because other programs share the server.

## 1. How normal is a 10% drop (real data)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < labs/047-why-did-the-number-drop/1_how_normal_is_a_drop.sql
```

From 1 March 2017 to 31 July 2018, each day against the median of the same weekday in the four weeks before:

| Days | ≥ 10% below | ≥ 20% below | ≥ 30% below | ≥ 40% below | ≥ 10% above | Worst tenth starts at |
|---|---|---|---|---|---|---|
| 518 | 143 (27.6%) | 99 | 57 | 27 | 231 | −31.4% |

The longest bad stretch: every day from Monday 21 May to Thursday 31 May 2018 was 31.2% to 59.0% below its usual day; Friday 1 June was −7.0%. That is the time of the truck drivers' strike in Brazil (21 May to about 1 June 2018, [Wikipedia](https://en.wikipedia.org/wiki/2018_Brazil_truck_drivers%27_strike)).

## 2. The made-up case

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 < labs/047-why-did-the-number-drop/make_case.sql
uv run python labs/047-why-did-the-number-drop/drill.py --source case --as-of "2018-04-04 06:00"
uv run python labs/047-why-did-the-number-drop/drill.py --source case
uv run python labs/047-why-did-the-number-drop/drill.py --source shop --day 2018-04-03
```

Tuesday 3 April 2018 against the average of the four Tuesdays before (36,432.57):

| What | Revenue | Change | Rows |
|---|---|---|---|
| The real day (control, `--source shop`) | 36,246.51 | −0.5% | 279 |
| The case, as the 06:00 report saw it | 32,792.31 | −10.0% (median: −8.7%) | 265 |
| The case, after the late batch arrived | 35,604.51 | −2.3% | 275 |

The −3,640.26 of the 06:00 report split into its causes:

| Cause | Kind | Reais | Points |
|---|---|---|---|
| The batch of RS arrived at 09:12, after the report | data problem (planted) | −2,812.20 | −7.72 |
| Seller `4869f7a5...` paused all listings | real change (planted) | −642.00 | −1.76 |
| The rest of the real day | noise (real) | −186.06 | −0.51 |

## 3. The real drop of 23 May 2018

```bash
uv run python labs/047-why-did-the-number-drop/drill.py --source shop --day 2018-05-23
```

17,501.05 reais against a usual Wednesday of 44,856.40: −61.0% (−58.6% against the median). 132 orders against 284 to 357; 101 sellers sold against 184 to 236. Every block of four hours, 24 of the 25 states (all but Mato Grosso, MT, with 679.70 against a usual 431.79), and 17 of the 19 categories with a usual Wednesday above 500 reais were down. The five sellers that lost most explain 10.91 of the 60.98 points.

## 4. Correlated subquery against window function

```bash
uv run python labs/047-why-did-the-number-drop/time_baseline.py --runs 7
```

Medians of 7 runs inside each script run, three script runs:

| The usual day, computed for | Way | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|---|
| 616 days | correlated subquery (average) | 128.7 ms | 133.4 ms | 145.5 ms | **133.4 ms** |
| 616 days | window function, RANGE frame | 2.1 ms | 2.0 ms | 2.1 ms | **2.1 ms** |
| 616 days | correlated subquery (median) | 131.6 ms | 131.7 ms | 140.7 ms | **131.7 ms** |
| 616 days | median as a window function | refused | refused | refused | refused |
| 69,413 seller-days | window function, RANGE frame | 211.7 ms | 223.8 ms | 205.0 ms | **211.7 ms** |
| 69,413 seller-days | correlated subquery, no index | > 30 s | > 30 s | > 30 s | stopped after 30 s |
| 69,413 seller-days | correlated subquery, index on (seller_id, day) | 780.8 ms | 700.2 ms | 690.1 ms | **700.2 ms** |

Both ways gave the same answer every time. A window framed in ROWS instead of days gave a different usual day on 31 of the 616 days. The refusal: `OVER is not supported for ordered-set aggregate percentile_cont`.
