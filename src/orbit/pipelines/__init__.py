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
"""
