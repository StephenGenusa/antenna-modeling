"""SWEEP_LIMIT=N: a REHEARSAL of the run kit runs only N jobs of each job list, spread evenly through the list, so every
stage can be proven end to end in minutes. Unset or 0 (the default, and the only setting for a real run): every job.
The run kit sets it only under `run_kit.py --rehearse N` and marks such a work directory as a rehearsal."""
import os


def limit():
    try:
        return max(0, int(os.environ.get("SWEEP_LIMIT", "0") or 0))
    except ValueError:
        return 0


def limited(jobs):
    """The jobs to run: all of them, or N evenly spaced ones under SWEEP_LIMIT=N (the same N for the same list)."""
    n = limit()
    jobs = list(jobs)
    if not n or len(jobs) <= n:
        return jobs
    return [jobs[int(i * len(jobs) / n)] for i in range(n)]
