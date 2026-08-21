#!/home/nexus/miniforge3/envs/storyteller/bin/python
"""TaskIQ worker entry point.

Run from backend/:

    python workers/worker.py
    taskiq worker workers.worker:broker
"""

from workers.broker import broker
from workers.tasks import media, story, voice  # noqa: F401

__all__ = ["broker"]

if __name__ == "__main__":
    import subprocess
    import sys
    from pathlib import Path

    taskiq = Path(sys.executable).resolve().parent / "taskiq"
    raise SystemExit(
        subprocess.call([str(taskiq), "worker", "workers.worker:broker", *sys.argv[1:]])
    )
