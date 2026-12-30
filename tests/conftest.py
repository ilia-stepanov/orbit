"""Settings shared by every test in tests/ (pytest reads this file before the tests).

Importing Airflow creates a logs/ folder (and reads airflow.cfg) in AIRFLOW_HOME, which is
~/airflow when nothing is set. Every test that imports Airflow gets the project's git-ignored
data/airflow instead, the owner's Airflow folder of pipelines/airflow.sh, unless AIRFLOW_HOME
is already set ('Airflow: the first DAG'). This is the one place for it; the line in
tests/test_scratch_systems_scheduler.py ('A scheduler from scratch') does the same, earlier.
"""

import os
from pathlib import Path

os.environ.setdefault("AIRFLOW_HOME", str(Path(__file__).resolve().parents[1] / "data" / "airflow"))
