# Results: Rebuild everything or only what is new?

The full output of the lab, run on our server (DGX-1, no graphics card used) against a copy of the shop's database, with PostgreSQL 19.0, dbt-core 1.12.8, dbt-postgres 1.11.0 and Python 3.12.16. Every number of the page comes from the runs below. All timings are dbt's own time for each model (from `run_result.json`, without dbt's start-up) unless the line says "dbt commands", which is start to finish. The counts (arrivals, missing rows, copies, wrong rows, `EXCEPT ALL`) are the same in every run: the arrival rule has no randomness. We ran the whole lab twice at the normal size: the counts were identical, and the medians of the nights moved by less than 0.15 s (the first run gave 3.34 s for `events_full` and 1.52 s for `events_merge_lookback`, the run below 3.44 s and 1.66 s).

## 1. The normal size: 2.26 million arrivals, 19 nights (2026-12-30)

```bash
uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py all
```

It took 1,111 s (about 18.5 minutes). Every number is also saved in `data/labs/172-rebuild-everything-or-only-what-is-new/results.json` (keys `setup_x1`, `nights_x1`, `refresh_x1`, `materializations`, `shop`).

```
setup: 2,260,940 arrivals in lab172.events_all (19.6 s)
  0 night(s) late         2,118,928
  1 night(s) late            90,167
  2 night(s) late            33,813
  5 night(s) late            11,270
  sent a second time          6,762
  landed up to the night of 2018-07-18: 1,909,583

first build (dbt commands 90.3 s), seconds per model:
  events_full                        3.59 s
  events_append_by_event_time        3.39 s
  events_append_by_arrival           2.98 s
  events_merge_lookback              4.43 s
  events_merge_lookback_noindex      3.65 s
  events_delete_insert_lookback      3.82 s
  events_merge_by_arrival            4.60 s
  events_merge_by_arrival_fast       4.86 s
  events_microbatch                 26.28 s
  daily_full                         6.93 s
  daily_delete_insert_lookback       6.65 s
  daily_by_arrival                   6.16 s
  daily_by_arrival_fast              6.41 s
night 2018-07-19: landed 25,874 (late 1,555, sent again   78); dbt 31.0 s; missing: append_by_event_time 1555, append_by_arrival 0, merge_lookback 113, merge_lookback_noindex 113, delete_insert_lookback 113, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 113
night 2018-07-20: landed 25,204 (late 1,521, sent again   78); dbt 25.5 s; missing: append_by_event_time 3076, append_by_arrival 0, merge_lookback 213, merge_lookback_noindex 213, delete_insert_lookback 213, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 213
night 2018-07-21: landed 23,672 (late 1,499, sent again   75); dbt 25.4 s; missing: append_by_event_time 4575, append_by_arrival 0, merge_lookback 322, merge_lookback_noindex 322, delete_insert_lookback 322, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 322
night 2018-07-22: landed 20,869 (late 1,453, sent again   71); dbt 25.6 s; missing: append_by_event_time 6028, append_by_arrival 0, merge_lookback 454, merge_lookback_noindex 454, delete_insert_lookback 454, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 454
night 2018-07-23: landed 23,525 (late 1,304, sent again   61); dbt 25.2 s; missing: append_by_event_time 7332, append_by_arrival 0, merge_lookback 585, merge_lookback_noindex 585, delete_insert_lookback 585, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 585
night 2018-07-24: landed 27,559 (late 1,379, sent again   71); dbt 25.4 s; missing: append_by_event_time 8711, append_by_arrival 0, merge_lookback 713, merge_lookback_noindex 713, delete_insert_lookback 713, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 713
night 2018-07-25: landed 27,165 (late 1,591, sent again   83); dbt 25.5 s; missing: append_by_event_time 10302, append_by_arrival 0, merge_lookback 838, merge_lookback_noindex 838, delete_insert_lookback 838, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 838
night 2018-07-26: landed 25,518 (late 1,620, sent again   82); dbt 24.7 s; missing: append_by_event_time 11922, append_by_arrival 0, merge_lookback 957, merge_lookback_noindex 957, delete_insert_lookback 957, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 957
night 2018-07-27: landed 25,000 (late 1,523, sent again   76); dbt 25.2 s; missing: append_by_event_time 13445, append_by_arrival 0, merge_lookback 1060, merge_lookback_noindex 1060, delete_insert_lookback 1060, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 1060
night 2018-07-28: landed 23,980 (late 1,493, sent again   75); dbt 24.8 s; missing: append_by_event_time 14938, append_by_arrival 0, merge_lookback 1177, merge_lookback_noindex 1177, delete_insert_lookback 1177, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 1177
night 2018-07-29: landed 21,415 (late 1,466, sent again   71); dbt 25.7 s; missing: append_by_event_time 16404, append_by_arrival 0, merge_lookback 1317, merge_lookback_noindex 1317, delete_insert_lookback 1317, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 1317
night 2018-07-30: landed 23,862 (late 1,341, sent again   64); dbt 24.7 s; missing: append_by_event_time 17745, append_by_arrival 0, merge_lookback 1452, merge_lookback_noindex 1452, delete_insert_lookback 1452, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 1452
night 2018-07-31: landed 28,082 (late 1,396, sent again   71); dbt 25.6 s; missing: append_by_event_time 19141, append_by_arrival 0, merge_lookback 1578, merge_lookback_noindex 1578, delete_insert_lookback 1578, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 1578
night 2018-08-01: landed 27,025 (late 1,618, sent again   85); dbt 26.1 s; missing: append_by_event_time 20759, append_by_arrival 0, merge_lookback 1703, merge_lookback_noindex 1703, delete_insert_lookback 1703, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 1703
night 2018-08-02: landed  1,702 (late 1,621, sent again   81); dbt 25.2 s; missing: append_by_event_time 22380, append_by_arrival 0, merge_lookback 1822, merge_lookback_noindex 1822, delete_insert_lookback 1822, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 1822
night 2018-08-03: landed    510 (late   510, sent again    0); dbt 24.6 s; missing: append_by_event_time 22890, append_by_arrival 0, merge_lookback 1928, merge_lookback_noindex 1928, delete_insert_lookback 1928, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 1928
night 2018-08-04: landed    119 (late   119, sent again    0); dbt 23.6 s; missing: append_by_event_time 23009, append_by_arrival 0, merge_lookback 1928, merge_lookback_noindex 1928, delete_insert_lookback 1928, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 2047
night 2018-08-05: landed    141 (late   141, sent again    0); dbt 23.7 s; missing: append_by_event_time 23150, append_by_arrival 0, merge_lookback 1928, merge_lookback_noindex 1928, delete_insert_lookback 1928, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 2188
night 2018-08-06: landed    135 (late   135, sent again    0); dbt 23.2 s; missing: append_by_event_time 23285, append_by_arrival 0, merge_lookback 1928, merge_lookback_noindex 1928, delete_insert_lookback 1928, merge_by_arrival 0, merge_by_arrival_fast 0, microbatch 2323

over 19 nights: median seconds per model, and the last night's check
  events_full                        3.44 s  ( 3.13 to  3.82)   (the truth)
  events_append_by_event_time        0.26 s  ( 0.20 to  1.85)   {'rows': 2230914, 'missing': 23285, 'twice': 21}
  events_append_by_arrival           0.27 s  ( 0.21 to  0.33)   {'rows': 2255300, 'missing': 0, 'twice': 1122}
  events_merge_lookback              1.66 s  ( 1.44 to  2.21)   {'rows': 2252250, 'missing': 1928, 'twice': 0}
  events_merge_lookback_noindex      1.39 s  ( 1.17 to  1.61)   {'rows': 2252250, 'missing': 1928, 'twice': 0}
  events_delete_insert_lookback      0.98 s  ( 0.87 to  1.96)   {'rows': 2252250, 'missing': 1928, 'twice': 0}
  events_merge_by_arrival            0.40 s  ( 0.30 to  2.06)   {'rows': 2254178, 'missing': 0, 'twice': 0}
  events_merge_by_arrival_fast       0.26 s  ( 0.08 to  0.34)   {'rows': 2254178, 'missing': 0, 'twice': 0}
  events_microbatch                  1.15 s  ( 0.39 to  1.40)   {'rows': 2251855, 'missing': 2323, 'twice': 0}
  daily_full                         7.27 s  ( 6.80 to  7.70)   (the truth)
  daily_delete_insert_lookback       0.52 s  ( 0.41 to  0.60)   {'wrong_rows': 54}
  daily_by_arrival                   1.22 s  ( 0.86 to  1.34)   {'wrong_rows': 0}
  daily_by_arrival_fast              0.60 s  ( 0.18 to  0.76)   {'wrong_rows': 0}
  dbt commands, start to finish: median 25.2 s per night
size after the nights (table and indexes) and dead row versions not yet cleaned:
  events_full                        339.9 MB   dead rows         0
  events_append_by_event_time        336.2 MB   dead rows         0
  events_append_by_arrival           339.8 MB   dead rows         0
  events_merge_lookback              478.8 MB   dead rows   390,204
  events_merge_lookback_noindex      397.5 MB   dead rows   391,419
  events_delete_insert_lookback      481.4 MB   dead rows   532,992
  events_merge_by_arrival            390.0 MB   dead rows     1,095
  events_merge_by_arrival_fast       405.5 MB   dead rows     1,152
  events_microbatch                  445.3 MB   dead rows   291,868
  daily_full                           0.1 MB   dead rows         0
  daily_delete_insert_lookback         0.1 MB   dead rows       160
  daily_by_arrival                     0.1 MB   dead rows        24
  daily_by_arrival_fast                0.1 MB   dead rows        24
refresh: EXCEPT ALL against the full rebuild (only truth / only model), before and
after --full-refresh (dbt commands 88.5 s):
  events_append_by_event_time      before  24,407 /   1,143   refresh   4.17 s   after 0 / 0
  events_append_by_arrival         before       0 /   1,122   refresh   3.49 s   after 0 / 0
  events_merge_lookback            before   1,928 /       0   refresh   4.40 s   after 0 / 0
  events_merge_lookback_noindex    before   1,928 /       0   refresh   3.98 s   after 0 / 0
  events_delete_insert_lookback    before   1,928 /       0   refresh   4.56 s   after 0 / 0
  events_merge_by_arrival          before       0 /       0   refresh   4.64 s   after 0 / 0
  events_merge_by_arrival_fast     before       0 /       0   refresh   5.16 s   after 0 / 0
  events_microbatch                before   2,323 /       0   refresh  29.79 s   after 0 / 0
  daily_delete_insert_lookback     before      54 /      54   refresh   7.42 s   after 0 / 0
  daily_by_arrival                 before       0 /       0   refresh   7.56 s   after 0 / 0
  daily_by_arrival_fast            before       0 /       0   refresh   7.32 s   after 0 / 0
materializations: dbt's seconds per model, median of 5 builds
  daily_from_ephemeral         7.64 s  (7.27 to 9.70)
  daily_from_table             3.13 s  (2.84 to 3.54)
  daily_from_view              7.53 s  (6.95 to 8.76)
  events_clean_table           4.19 s  (3.93 to 4.63)
  events_clean_view            0.08 s  (0.06 to 0.11)
  events_clean_ephemeral     (nothing is built: it is pasted into daily_from_ephemeral)
  events_clean_ephemeral: no such object in the database (to_regclass gives NULL)
reading, median of 7 runs:
  events_clean_view / one day          1494.7 ms
  events_clean_view / July             2987.0 ms
  events_clean_table / one day          101.1 ms
  events_clean_table / July            1570.2 ms
size in the database (table with its indexes; a view stores no rows):
  events_clean_view          0.0 MB
  events_clean_table         339.9 MB
  events_clean_ephemeral     no object
daily_from_ephemeral's compiled SQL holds __dbt__cte__events_clean_ephemeral: True
shop: days from purchase to delivery (the last change of an order's row)
  delivered orders 96,476; median 10.2 days, 99% within 46.0, longest 209.6
  delivered more than 3 days after purchase: 91,723; more than 30 days: 4,553

done in 1111 s
```

## 2. Ten times the history: 22.6 million arrivals, 5 nights (2026-12-29 and 2026-12-30)

```bash
uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py setup --scale 10
uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py nights --nights 5 --scale 10
uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py refresh --scale 10
```

The three commands took 655 s, 1,077 s and 756 s (most of the last one is `EXCEPT ALL` on 22 million rows, twice per model). At the end the two schemas held about 24 GB (`lab172` 7.2 GB, `analytics_lab172` 17 GB). Saved in `results.json` under `setup_x10`, `nights_x10`, `refresh_x10`.

```
setup: 22,609,400 arrivals in lab172.events_all (189.3 s)
  0 night(s) late        21,189,280
  1 night(s) late           901,670
  2 night(s) late           338,130
  5 night(s) late           112,700
  sent a second time         67,620
  landed up to the night of 2018-07-18: 22,258,043

first build (dbt commands 465.3 s), seconds per model:
  events_full                       42.60 s
  events_append_by_arrival          36.66 s
  events_merge_lookback             50.30 s
  events_merge_by_arrival           50.46 s
  events_merge_by_arrival_fast      58.88 s
  daily_full                        74.62 s
  daily_by_arrival                  73.35 s
  daily_by_arrival_fast             75.30 s

done in 655 s
night 2018-07-19: landed 25,874 (late 1,555, sent again   78); dbt 185.2 s; missing: append_by_arrival 0, merge_lookback 113, merge_by_arrival 0, merge_by_arrival_fast 0
night 2018-07-20: landed 25,204 (late 1,521, sent again   78); dbt 146.0 s; missing: append_by_arrival 0, merge_lookback 213, merge_by_arrival 0, merge_by_arrival_fast 0
night 2018-07-21: landed 23,672 (late 1,499, sent again   75); dbt 156.5 s; missing: append_by_arrival 0, merge_lookback 322, merge_by_arrival 0, merge_by_arrival_fast 0
night 2018-07-22: landed 20,869 (late 1,453, sent again   71); dbt 149.3 s; missing: append_by_arrival 0, merge_lookback 454, merge_by_arrival 0, merge_by_arrival_fast 0
night 2018-07-23: landed 23,525 (late 1,304, sent again   61); dbt 145.7 s; missing: append_by_arrival 0, merge_lookback 585, merge_by_arrival 0, merge_by_arrival_fast 0

over 5 nights: median seconds per model, and the last night's check
  events_full                       39.16 s  (37.45 to 47.06)   (the truth)
  events_append_by_arrival           2.00 s  ( 1.88 to  2.18)   {'rows': 22310689, 'missing': 0, 'twice': 363}
  events_merge_lookback              2.55 s  ( 2.48 to 20.79)   {'rows': 22309741, 'missing': 585, 'twice': 0}
  events_merge_by_arrival            2.18 s  ( 2.12 to  9.08)   {'rows': 22310326, 'missing': 0, 'twice': 0}
  events_merge_by_arrival_fast       0.30 s  ( 0.25 to  0.33)   {'rows': 22310326, 'missing': 0, 'twice': 0}
  daily_full                        73.54 s  (72.23 to 83.50)   (the truth)
  daily_by_arrival                  24.65 s  (23.65 to 26.85)   {'wrong_rows': 0}
  daily_by_arrival_fast              0.64 s  ( 0.61 to  0.69)   {'wrong_rows': 0}
  dbt commands, start to finish: median 149.3 s per night
size after the nights (table and indexes) and dead row versions not yet cleaned:
  events_full                       3362.2 MB   dead rows         0
  events_append_by_arrival          3361.7 MB   dead rows         0
  events_merge_lookback             3921.2 MB   dead rows   366,679
  events_merge_by_arrival           3864.6 MB   dead rows       279
  events_merge_by_arrival_fast      4019.7 MB   dead rows       367
  daily_full                           0.4 MB   dead rows         0
  daily_by_arrival                     0.4 MB   dead rows       100
  daily_by_arrival_fast                0.4 MB   dead rows       100

done in 1077 s

refresh: EXCEPT ALL against the full rebuild (only truth / only model), before and
after --full-refresh (dbt commands 349.3 s):
  events_append_by_arrival         before       0 /     363   refresh  38.87 s   after 0 / 0
  events_merge_lookback            before     585 /       0   refresh  49.41 s   after 0 / 0
  events_merge_by_arrival          before       0 /       0   refresh  50.62 s   after 0 / 0
  events_merge_by_arrival_fast     before       0 /       0   refresh  68.43 s   after 0 / 0
  daily_by_arrival                 before       0 /       0   refresh  69.34 s   after 0 / 0
  daily_by_arrival_fast            before       0 /       0   refresh  69.83 s   after 0 / 0

done in 756 s
```

## 3. Why the plain incremental models slowed down on the large copy: the plans

`EXPLAIN` shows the plan PostgreSQL chose for a query; `EXPLAIN (ANALYZE)` also runs it and shows the real time and rows.

**The watermark as a subquery** (`events_merge_by_arrival`), on the large copy after its 5 nights (22.4 million landed rows), plan only:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "explain select * from lab172.events_landed where loaded_at > (select max(loaded_at) from analytics_lab172.events_merge_by_arrival)"
```

```
 Seq Scan on events_landed  (cost=527503.84..1213703.59 rows=7462020 width=132)
   Filter: (loaded_at > (InitPlan expr_1).col1)
   InitPlan expr_1
     ->  Finalize Aggregate  (cost=527503.83..527503.84 rows=1 width=8)
           ->  Gather  (cost=527503.61..527503.82 rows=2 width=8)
                 Workers Planned: 2
                 ->  Partial Aggregate  (cost=526503.61..526503.62 rows=1 width=8)
                       ->  Parallel Seq Scan on events_merge_by_arrival  (cost=0.00..503263.69 rows=9295969 width=8)
```

The same filter with the value written in, as the tuned model sends it:

```
 Index Scan using events_landed_loaded_at_idx on events_landed  (cost=0.44..8.43 rows=1 width=132)
   Index Cond: (loaded_at > '2018-07-23 06:00:00+00'::timestamp with time zone)
```

On the normal size PostgreSQL chose the index on `events_landed` even with the subquery; the `max(loaded_at)` of the table still read all its rows (2,254,178 rows in 118 ms, with `EXPLAIN (ANALYZE)` after the 19 nights).

**The first day to recompute** (`daily_by_arrival` against `daily_by_arrival_fast`), on the large copy's events landed up to the night of 20 July (22,309,121 rows), watermark the night of 19 July, `EXPLAIN (ANALYZE, COSTS OFF)`, the third of three runs each:

```
===== plain: select date_trunc('day', min(event_time) at time zone 'America/Sao_Paulo')
             from lab172.events_landed where loaded_at > '2018-07-19 06:00:00+00'
Result (actual time=21412.149..21412.151 rows=1.00 loops=1)
  Replaces: MinMaxAggregate
  Buffers: shared hit=109215 read=4026412 written=1748
  InitPlan minmax_1
    ->  Limit (actual time=21412.132..21412.133 rows=1.00 loops=1)
          ->  Index Scan using events_landed_event_time_idx on events_landed (actual time=21412.131..21412.131 rows=1.00 loops=1)
                Index Cond: (event_time IS NOT NULL)
                Filter: (loaded_at > '2018-07-19 06:00:00+00'::timestamp with time zone)
                Rows Removed by Filter: 22166179
Execution Time: 21412.173 ms
===== materialized: with new as materialized (select event_time from lab172.events_landed
                    where loaded_at > '2018-07-19 06:00:00+00') select date_trunc(...) from new
Aggregate (actual time=6.937..6.938 rows=1.00 loops=1)
  CTE new
    ->  Bitmap Heap Scan on events_landed (actual time=0.587..2.757 rows=25204.00 loops=1)
          Recheck Cond: (loaded_at > '2018-07-19 06:00:00+00'::timestamp with time zone)
          ->  Bitmap Index Scan on events_landed_loaded_at_idx (actual time=0.541..0.541 rows=25204.00 loops=1)
  ->  CTE Scan on new (actual time=0.588..5.929 rows=25204.00 loops=1)
Execution Time: 6.968 ms
```

(This second measurement rebuilt the large copy's events with the setup SQL of `incremental_lab.py`, landed the nights of 19 and 20 July, ran `ANALYZE`, and timed both queries three times; the script is not part of the lab, the queries are the ones above.)
