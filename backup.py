"""
Back up the current state of your work to a safe place outside the project.

Usage:
    python backup.py

Zips what [backup].include in thesis.toml lists (by default thesis.toml,
thesis/, scripts/ and data/) into [backup].destination -- ideally a
synced folder (OneDrive, Google Drive, Dropbox) or an external drive --
and keeps only the newest [backup].keep backups there.

Heavy data referenced under [data] outside the project is not copied.
"""

import re
import sys
from pathlib import Path

from thesiskit import ROOT, collect_files, load_config, timestamp, unique_path, write_zip

DEFAULT_INCLUDE = ["thesis.toml", "thesis", "scripts", "agents", "references", "data", "inbox"]
DEFAULT_EXCLUDE = ["__pycache__", ".ipynb_checkpoints"]
DEFAULT_KEEP = 10


def prune(destination, prefix, keep):
    """Delete all but the newest ``keep`` backups of THIS project (matched by exact name pattern)."""
    pattern = re.compile(rf"^{re.escape(prefix)}_\d{{4}}-\d{{2}}-\d{{2}}-\d{{2}}-\d{{2}}(_\d+)?\.zip$")
    ours = sorted(
        (f for f in destination.iterdir() if f.is_file() and pattern.match(f.name)),
        key=lambda f: (f.stat().st_mtime, f.name),
    )
    for old in ours[:-keep] if keep > 0 else []:
        old.unlink()
        print(f"Removed old backup: {old.name}")


def main():
    config = load_config().get("backup", {})

    destination = config.get("destination", "")
    if not destination:
        sys.exit(
            "No backup destination set. In thesis.toml, under [backup], set for example\n"
            '    destination = "C:/Users/you/OneDrive/thesis-backups"'
        )
    destination = Path(destination).expanduser()
    if not destination.is_absolute():
        sys.exit(f"[backup].destination must be a full path, got '{destination}'.")
    if destination.resolve().is_relative_to(ROOT):
        sys.exit("[backup].destination must be outside the project folder.")
    if not destination.parent.exists():
        sys.exit(f"Cannot reach '{destination.parent}' -- is the drive connected?")

    include = config.get("include", DEFAULT_INCLUDE)
    files = collect_files(include, config.get("exclude", DEFAULT_EXCLUDE))
    if not files:
        sys.exit(f"Nothing to back up: none of {include} found.")

    # Project folder name as prefix: several projects can share one destination
    # --------------------------------------------------
    prefix = ROOT.name
    destination.mkdir(exist_ok=True)
    file_zip = unique_path(destination, f"{prefix}_{timestamp()}")
    size_mb = write_zip(files, file_zip)
    print(f"Backup saved: {file_zip}  ({len(files)} files, {size_mb:.1f} MB)")

    prune(destination, prefix, config.get("keep", DEFAULT_KEEP))


if __name__ == "__main__":
    main()
