"""scratch.systems: small versions of the tools under a data platform, built by hand.

scheduler   a scheduler from scratch ('A scheduler from scratch'): tasks and their
            dependencies as a DAG (directed acyclic graph), a valid order by Kahn's algorithm,
            the layers of tasks that can run at the same time, cycle detection by a depth-first
            walk, and run(), which runs the tasks in that order on one or more workers and
            skips everything downstream of a task that failed
"""
