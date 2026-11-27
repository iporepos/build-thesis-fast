"""
Save a version of your work: a light, timestamped zip in snapshots/.

Usage:
    python snapshot.py                         snapshots/thesis_YYYY-MM-DD-HH-mm.zip
    python snapshot.py "before polishing ch3"  ..._before-polishing-ch3.zip

Saves what [snapshot].include in thesis.toml lists (by default thesis.toml,
thesis/, scripts/, agents/ and the reference notes -- no data, no PDFs). To go back to a version, unzip it into
the project folder (paths inside the zip match the project layout).
"""

import argparse
import sys
import tomllib

from thesiskit import FILE_CONFIG, ROOT, collect_files, slug, timestamp, unique_path, write_zip

FOLDER_SNAPSHOTS = ROOT / "snapshots"

# Used when thesis.toml has no [snapshot] section or cannot be read
DEFAULT_INCLUDE = ["thesis.toml", "thesis", "scripts", "agents", "references/library"]
DEFAULT_EXCLUDE = ["__pycache__", ".ipynb_checkpoints", "references/library/*.pdf"]


def load_scope():
    try:
        with open(FILE_CONFIG, "rb") as f:
            config = tomllib.load(f).get("snapshot", {})
    except (OSError, tomllib.TOMLDecodeError) as exc:
        # A broken thesis.toml is exactly when a snapshot matters -- don't fail
        print(f"Warning: could not read {FILE_CONFIG.name} ({exc}); using the default scope.")
        config = {}
    return config.get("include", DEFAULT_INCLUDE), config.get("exclude", DEFAULT_EXCLUDE)


def main():
    parser = argparse.ArgumentParser(description="Save a light, timestamped version of your work.")
    parser.add_argument("label", nargs="?", default="", help="optional note, e.g. \"before polishing ch3\"")
    args = parser.parse_args()

    include, exclude = load_scope()
    files = collect_files(include, exclude, skip=[FOLDER_SNAPSHOTS])
    if not files:
        sys.exit(f"Nothing to save: none of {include} found.")

    stem = f"thesis_{timestamp()}" + (f"_{slug(args.label)}" if slug(args.label) else "")
    FOLDER_SNAPSHOTS.mkdir(exist_ok=True)
    file_zip = unique_path(FOLDER_SNAPSHOTS, stem)
    size_mb = write_zip(files, file_zip)

    print(f"Snapshot saved: {file_zip}  ({len(files)} files, {size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
