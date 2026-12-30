# Results: A scheduler from scratch

The full output of the lab, run on our server (DGX-1, no graphics card used, no database used) on 2026-12-29 with:

```bash
uv run python labs/166-a-scheduler-from-scratch/scheduler_lab.py
```

It took about three minutes, most of it the million-task graphs of part 3. We ran it three times: every result was the same except the timings. The third run, for comparison: order of 10,000 / 100,000 / 1,000,000 tasks, ours 21.6 / 489.0 / 9,573.8 ms, `graphlib` 29.5 / 478.6 / 10,701.3 ms (so at 100,000 tasks `graphlib` was the faster one in that run: the two are equal within the noise of a shared server); Airflow, building 1,000 / 5,000 tasks 266.7 / 6,142.9 ms, its sort 2.9 / 16.8 ms, ours 1.9 / 11.4 ms; two workers 1.102 s against one worker 1.703 s again. Versions: Python 3.12.16, apache-airflow 3.4.1.

The practice folder and Airflow's home folder of our run were folders of our own (the owner's command uses `/tmp/orbit-166` and `data/airflow`); they are written as `/tmp/orbit-166` and `data/airflow` below.

```
Python 3.12.16; AIRFLOW_HOME=/home/ztadmin/orbit/data/airflow
apache-airflow 3.4.1

1. The nightly job as a DAG (pipelines/nightly.sh)
   pickup  needs nothing
   expect  needs pickup
   orders  needs expect
   rides   needs nothing
   check   needs orders
   report  needs check
   ours,     topological_order: ['pickup', 'rides', 'expect', 'orders', 'check', 'report']
   graphlib, static_order:      ['pickup', 'rides', 'expect', 'orders', 'check', 'report']
   ours,     layers:            [['pickup', 'rides'], ['expect'], ['orders'], ['check'], ['report']]
   Airflow,  topological_sort:  ['pickup', 'expect', 'orders', 'rides', 'check', 'report'] valid by our rules: True
   Airflow,  roots: ['pickup', 'rides']  leaves: ['report', 'rides']
   valid orders among all 720: 6
      pickup -> expect -> orders -> rides -> check -> report
      pickup -> expect -> orders -> check -> rides -> report
      pickup -> expect -> orders -> check -> report -> rides
      pickup -> expect -> rides -> orders -> check -> report
      pickup -> rides -> expect -> orders -> check -> report
      rides -> pickup -> expect -> orders -> check -> report

2. A cycle: someone adds 'orders needs report'
   ours:     CycleError, ['orders', 'check', 'report', 'orders']
   graphlib: CycleError, ['orders', 'check', 'report', 'orders']
   Airflow:  the arrow report >> orders was accepted
             topological_sort() still returns: ['pickup', 'expect', 'orders', 'check', 'report', 'rides']
             check_cycle(): Cycle detected in Dag: nightly_cycle. Faulty task: report

3. Speed: one valid order of a random DAG (median of 5 runs, milliseconds)
   tasks       arrows      ours: order   ours: find_cycle   graphlib: static_order   same order
      10,000      29,970          28.9               30.8                     29.4   True
     100,000     299,972         487.6              511.8                    565.8   True
   1,000,000   2,999,957        9779.6             9689.3                  10535.0   True
   Airflow (EmptyOperator tasks; median of 3 runs, milliseconds)
   tasks   arrows   build the DAG   topological_sort   check_cycle   ours: order
   1,000    2,976           271.1                2.8           1.6           1.9   valid: True
   5,000   14,978          5860.9               16.3           8.6          11.5   valid: True

4. Workers: the six steps as pauses of known length (seconds)
    {'pickup': 0.2, 'expect': 0.1, 'orders': 0.5, 'rides': 0.6, 'check': 0.1, 'report': 0.2}
   one after another (the sum): 1.7 s; longest chain pickup-expect-orders-check-report: 1.1 s
   max_workers=1: median 1.703 s over 3 runs, started in the order ['pickup', 'rides', 'expect', 'orders', 'check', 'report']
   max_workers=2: median 1.102 s over 3 runs, started in the order ['pickup', 'rides', 'expect', 'orders', 'check', 'report']

5. Real nights: the steps of pipelines/nightly.sh run by our scheduler, in /tmp/orbit-166
   a good night (2018-08-03):
     pickup  success          0.08 s
     expect  success          0.07 s
     orders  success          0.45 s
     rides   success          0.00 s
     check   success          0.07 s
     report  success          0.22 s
     started in the order: pickup -> rides -> expect -> orders -> check -> report
     report: 2018-08-03     314    347  49,517.58
   the file of the day never came (2018-08-04):
     pickup  success          0.06 s
     expect  failed           0.06 s  exit code 3
     orders  upstream_failed  not started
     rides   success          0.00 s
     check   upstream_failed  not started
     report  upstream_failed  not started
     started in the order: pickup -> rides -> expect
     report: none
   a broken file of rides (2018-08-05):
     pickup  success          0.06 s
     expect  success          0.06 s
     orders  success          0.44 s
     rides   failed           0.06 s  exit code 1
     check   success          0.07 s
     report  success          0.21 s
     started in the order: pickup -> rides -> expect -> orders -> check -> report
     report: 2018-08-05     276    312  42,272.07
   pipelines/nightly.sh on the same broken file (2018-08-06):
     exit code 1; stderr: nightly FAILED: day=2018-08-06 step=rides-2019-01 exit=1 log=/tmp/orbit-166/logs/nightly/20261229T113508Z_2018-08-06.log
     history: day=2018-08-06 status=failed exit=1 step=rides-2019-01
     report: none (check and report never ran)
```
