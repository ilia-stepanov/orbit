"""orbit.pipelines: Orbit's first batch pipelines in plain Python ('The first pipeline').

A pipeline is a program that fetches data, checks it and stores it, and that runs on its own
every night. The runnable nightly job and its schedule live in the top folder pipelines/; the
code it is made of lives here. The list of modules grows as the iterations of the phase are
written.

orders_pipeline
         read the daily drop of orders, check every row, write the good rows and the
         rejected rows (with reasons) to data/lake/, log the run
         ('A small pipeline: read, check, write')
partner_api
         a stand-in for a partner company's API: one day of the shop's orders as nested JSON,
         in pages (cursor or page number), with an API key, a rate limit (429 + Retry-After)
         and seeded random 503s ('Get data from an API')
orders_api
         fetch every page of a day from that API with timeouts and retries, flatten the nested
         orders into the drop file data/drops/orders_api/orders_YYYY-MM-DD.csv (plus the raw
         .jsonl) that orders_pipeline.run() takes ('Get data from an API')
rides_stream
         read a month of taxi rides bigger than memory piece by piece (generators), check every
         ride, compute totals, the top ten pickup zones and a 24-hour moving average while
         streaming, sort the rides by pickup time with an external sort, write them to
         data/lake/rides/ ('Files bigger than memory')
idempotent
         write so that a second run changes nothing: day partitions (day=YYYY-MM-DD),
         atomic writes (temporary file + rename), checksums of the lake, a crash on
         purpose, repeatable loads into PostgreSQL (upsert, replace the day)
         ('Idempotency: safe to run twice')
reports
         the heavy reports (revenue per month, rides per day, busiest zones) answered by DuckDB
         on the lake's Parquet files; orders_pipeline (run --parquet, backfill) and rides_stream
         (run --parquet, to-parquet) write those files ('Row store or column store?')
landing
         pick up the partner's files from the landing folder data/landing/orders/ (complete
         files only, each delivered once, originals to processed/ or failed/, a manifest) and
         say when a day's file has not come; the nightly job pipelines/nightly.sh and its
         crontab line pipelines/crontab.txt run it ('Run it every night: cron')
warehouse
         check the dbt project in warehouse/ against orbit.star.build: same columns, row counts
         and rows (EXCEPT ALL both ways) for the six tables of the star, and time both builds
         ('dbt: SQL as code'); time what dbt's tests cost (cost) and replay the address
         snapshot night by night against orbit.star.scd (replay) ('Tests, contracts and
         snapshots in dbt')
nightly_steps
         the six steps of pipelines/nightly.sh as Python functions (same modules, same
         arguments, same exit codes) that the Airflow DAG pipelines/dags/nightly.py calls; the
         day of a run; NEEDS, the DAG's arrows ('Airflow: the first DAG')
airflow_setup
         Airflow's metadata database `airflow` in the PostgreSQL container (address from .env,
         create-db), and the last runs of a DAG from dag_run/task_instance with medians
         ('Airflow: the first DAG')
backfill
         runs that belong to a day of data: the window of `airflow backfill create` on the
         shop's clock, the plan of a backfill's runs (dates, summer time, gaps in data
         intervals), catchup off and on, and a backfill's report from the metadata database
         ('Run for a date: backfill and catchup')
failures
         what a failed step of the nightly job means: retry or give up by exit code, page or
         ticket, faults for practice (faults.toml), alerts to data/logs/alerts.jsonl and
         ORBIT_ALERT_URL, a stand-in alert receiver, every try of a run and recovery times
         from Airflow's metadata database, a health check of Airflow from outside ('Retries,
         alerts and limits')
nightly_policy
         the nightly DAG's failure rules in Airflow's terms: retries with backoff and a cap, the
         time limit of a try, NightlyRetryPolicy, the OnCallNotifier callbacks, the run's
         Deadline Alert, the pool orbit_lake ('Retries, alerts and limits')
release
         check a change before it is released and release it: which slow checks changed
         paths need (gates), throwaway CI schemas ci_<commit>_<n> (ci-schema, drop-ci), the DAG
         import check, the record of a passed check, deploy (git archive of a commit that
         passed CI into data/warehouse/releases/, link current), the production dbt build and
         its manifest kept for slim CI (build, publish-state), full against slim CI timing
         (measure); scripts/ci.sh and the DAG pipelines/dags/warehouse.py use it ('CI/CD for
         data')
assets
         the data the DAGs hand each other, as Airflow assets (LAKE_ORDERS), the facts of its
         events and the days of a list of events ('Passing data and waiting for events')
semantic
         the semantic layer: Orbit's key numbers defined once in
         warehouse/models/marts/_semantic_layer.yml, compiled into SQL (list, sql, value, check,
         definitions, numbers), the SQL assistant's definitions of numbers and the console's tab
         Numbers ('Define a number once: the semantic layer')
"""
