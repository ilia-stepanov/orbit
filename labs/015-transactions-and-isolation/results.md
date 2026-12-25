# Results of the lab "Transactions and isolation"

Measured on 2026-12-25 on our server, PostgreSQL 19.0 in the container `orbit-postgres`, with other programs using the same database server at the same time.

## The seven scenes

```bash
uv run python labs/015-transactions-and-isolation/two_connections.py
```

About 9 seconds for all seven. What each scene found (the same in every run):

| Scene | Level | What happened |
|---|---|---|
| 1. Dirty read | READ UNCOMMITTED | B read 10, not A's uncommitted 0: no dirty read in PostgreSQL |
| 2. Non-repeatable read | READ COMMITTED | B read 10, then 9 |
| 2. Non-repeatable read | REPEATABLE READ | B read 10, then 10 (the old row version, ctid (0,1), while the new one was at (0,3)) |
| 3. Phantom read | READ COMMITTED | B counted 2 vouchers, then 3 |
| 3. Phantom read | REPEATABLE READ | B counted 2, then 2 |
| 4. Lost update | READ COMMITTED, read then write | 2 units sold, stock 10 → 9 |
| 4. Lost update | READ COMMITTED, `SET units = units - 1` | 2 units sold, stock 10 → 8 |
| 5. Cure | READ COMMITTED, `SELECT ... FOR UPDATE` | stock 10 → 8; B's read waited for A |
| 5. Cure | REPEATABLE READ, then a retry | B got 40001 "could not serialize access due to concurrent update"; after the retry, 10 → 8 |
| 6. Write skew | REPEATABLE READ | both gave a voucher: 110.00 of a budget of 100 |
| 6. Write skew | SERIALIZABLE | B's COMMIT got 40001 "could not serialize access due to read/write dependencies among transactions"; retried, it gave none: 95.00 |
| 7. Deadlock | READ COMMITTED | A was stopped with 40P01 "deadlock detected" after waiting 1.00 s (deadlock_timeout); the circle had existed 0.80 s. In the same order (P1, then P2): no deadlock, 8 and 8 |

In 4 runs of scene 7, A was always the one stopped: A began waiting 0.2 s before B, so its one-second timer ran out first. The PostgreSQL documentation warns not to rely on which one is stopped.

The waits of B in scenes 4 and 5 (about 1 s) are set by the script (`HOLD = 1.0`): B waits exactly as long as A keeps its transaction open.

## The race

```bash
uv run python labs/015-transactions-and-isolation/two_connections.py --race
```

4 connections sell 100 units each (400 sales) of one product. 5 runs per method; the median, and the lowest and highest run. The command was run three times (about 12 s each):

| Method | Sales lost | Retries | Seconds |
|---|---|---|---|
| read-write (READ COMMITTED) | 294 (292-297) · 292 (285-297) · 282 (278-296) | 0 | 0.31 · 0.32 · 0.31 |
| atomic `UPDATE ... units - 1` | 0 | 0 | 0.17 · 0.20 · 0.18 |
| `SELECT ... FOR UPDATE` | 0 | 0 | 0.47 · 0.60 · 0.49 |
| REPEATABLE READ + retry | 0 | 836 (776-947) · 874 (811-972) · 884 (827-946) | 0.88 · 0.96 · 0.94 |
