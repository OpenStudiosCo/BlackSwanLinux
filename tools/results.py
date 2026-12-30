"""Guard the directories that experiment runners copy their results into.

Historical baselines are read-only, and an existing result file is never
replaced. Screenshots of a run live in screenshots/<run name>/, so that both
destinations can be checked before the run starts.
"""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINES = (ROOT / "experiments/m3-results", ROOT / "experiments/m3.1-results", ROOT / "experiments/m3.3-results")


class ResultConflict(Exception):
    pass


def check_directory(directory):
    target = Path(directory).resolve()
    for baseline in BASELINES:
        baseline = baseline.resolve()
        if target == baseline or baseline in target.parents:
            raise ResultConflict(f"{directory} is inside the read-only baseline "
                                 f"{baseline.relative_to(ROOT)}; choose another directory")
    return target


def reserve(directory, filename):
    """Return the destination file after confirming that nothing would be replaced."""
    target = check_directory(directory)
    path = target / filename
    for existing in (path, shots_for(path)):
        if existing.exists():
            raise ResultConflict(f"{existing.relative_to(target)} already exists in {directory}; "
                                 "choose another directory or name")
    return path


def shots_for(path):
    return Path(path).parent / "screenshots" / Path(path).stem


def reserve_or_exit(directory, filename):
    try:
        return reserve(directory, filename)
    except ResultConflict as error:
        sys.exit(str(error))


def copy_new(source, destination):
    """Copy a file, failing if the destination exists."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with open(source, "rb") as src, open(destination, "xb") as dst:
        shutil.copyfileobj(src, dst)


def write_new(destination, text):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with open(destination, "x") as f:
        f.write(text)
