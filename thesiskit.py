"""
Helpers for your scripts: data paths and a fast cache.

Usage in any script (installed in .venv, so a plain import works anywhere):

    from thesiskit import data, cached

    df = cached("survey_clean", lambda: clean(pd.read_excel(data("survey"))),
                sources=[data("survey")])

data(key)
    Path of a file or folder listed under [data] in thesis.toml.
    Relative paths start from the project folder.
cached(name, compute, sources=())
    Load cache/<name> if it is up to date, otherwise run compute(), store
    the result and return it. "Up to date" means no file in sources changed
    after the cache was written.
save(obj, name) / load(name)
    Store and read cache/<name> directly. The format is picked for speed
    (Parquet for tables, .npy for arrays, pickle otherwise); you never need
    to know which.
"""

import pickle
import re
import tomllib
import zipfile
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILE_CONFIG = ROOT / "thesis.toml"
FOLDER_CACHE = ROOT / "cache"

# Cache formats, in lookup order
FORMATS = (".geo.parquet", ".parquet", ".npy", ".pkl")


# FUNCTIONS -- Config
# =======================================================================


def load_config(file_config=FILE_CONFIG):
    with open(file_config, "rb") as f:
        try:
            return tomllib.load(f)
        except tomllib.TOMLDecodeError as exc:
            raise SystemExit(
                f"{Path(file_config).name}: {exc}\n"
                "Hint: values with backslashes need single quotes, e.g. title = '$\\alpha$'"
            ) from None


# FUNCTIONS -- Data
# =======================================================================


def data(key):
    """Path of the [data] entry ``key`` in thesis.toml; fails clearly if missing."""
    entries = load_config().get("data", {})
    if key not in entries:
        known = ", ".join(entries) or "none yet"
        raise KeyError(f"'{key}' is not under [data] in thesis.toml (known: {known})")
    path = _resolve(entries[key])
    if not path.exists():
        raise FileNotFoundError(f"[data] {key} = '{entries[key]}' does not exist ({path})")
    return path


def missing_data(config=None):
    """[data] entries whose file or folder does not exist, as {key: path}."""
    if config is None:
        config = load_config()
    return {
        key: _resolve(value)
        for key, value in config.get("data", {}).items()
        if not _resolve(value).exists()
    }


def _resolve(value):
    path = Path(value).expanduser()
    return path if path.is_absolute() else ROOT / path


# FUNCTIONS -- Cache
# =======================================================================


def save(obj, name):
    """Store ``obj`` as cache/<name> in the fastest format that fits it."""
    base = FOLDER_CACHE / name
    base.parent.mkdir(parents=True, exist_ok=True)
    for old in _cache_files(name):
        old.unlink()  # one format per name, never a stale twin

    kind = type(obj).__name__
    if kind == "GeoDataFrame":
        obj.to_parquet(_with_suffix(base, ".geo.parquet"))
    elif kind == "DataFrame":
        try:
            obj.to_parquet(_with_suffix(base, ".parquet"))
        except (ValueError, TypeError):  # e.g. non-string column names
            _pickle(obj, base)
    elif kind == "ndarray" and obj.dtype != object:
        import numpy as np

        np.save(_with_suffix(base, ".npy"), obj, allow_pickle=False)
    else:
        _pickle(obj, base)


def load(name):
    """Read cache/<name>; raises FileNotFoundError when it was never saved."""
    files = _cache_files(name)
    if not files:
        raise FileNotFoundError(f"Nothing cached as '{name}' in {FOLDER_CACHE}")
    file = files[0]
    if file.name.endswith(".geo.parquet"):
        import geopandas as gpd

        return gpd.read_parquet(file)
    if file.suffix == ".parquet":
        import pandas as pd

        return pd.read_parquet(file)
    if file.suffix == ".npy":
        import numpy as np

        return np.load(file, allow_pickle=False)
    with open(file, "rb") as f:
        return pickle.load(f)


def cached(name, compute, sources=()):
    """Return cache/<name> if newer than every source, else compute, save and return."""
    files = _cache_files(name)
    if files and _newest_mtime(sources) <= files[0].stat().st_mtime:
        return load(name)
    result = compute()
    save(result, name)
    return result


def _cache_files(name):
    base = FOLDER_CACHE / name
    return [f for f in (_with_suffix(base, ext) for ext in FORMATS) if f.exists()]


def _with_suffix(base, ext):
    return base.with_name(base.name + ext)


def _pickle(obj, base):
    with open(_with_suffix(base, ".pkl"), "wb") as f:
        pickle.dump(obj, f, protocol=pickle.HIGHEST_PROTOCOL)


def _newest_mtime(sources):
    newest = 0.0
    for source in sources:
        path = Path(source)
        files = path.rglob("*") if path.is_dir() else [path]
        newest = max([newest] + [f.stat().st_mtime for f in files if f.is_file()])
    return newest


# FUNCTIONS -- Archives (snapshot.py, backup.py)
# =======================================================================


def timestamp():
    return datetime.now().strftime("%Y-%m-%d-%H-%M")


def slug(text):
    """'Before polishing ch. 3!' -> 'before-polishing-ch-3'."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def is_excluded(rel_path, exclude):
    """
    True if ``rel_path`` matches an ``exclude`` pattern. Patterns with a "/"
    match the project-relative path ("references/library/*.pdf"); others match
    any single file or folder name ("__pycache__", "*.tmp").
    """
    posix = rel_path.as_posix()
    for pattern in exclude:
        if "/" in pattern:
            if fnmatch(posix, pattern):
                return True
        elif any(fnmatch(part, pattern) for part in rel_path.parts):
            return True
    return False


def collect_files(include, exclude, skip=()):
    """Files under ``include`` (relative to ROOT), minus ``exclude`` patterns and ``skip`` folders."""
    files = []
    for entry in include:
        path = (ROOT / entry).resolve()
        if not path.is_relative_to(ROOT) or any(path.is_relative_to(s) for s in skip):
            print(f"Warning: skipping '{entry}' (outside the project or inside an archive folder).")
            continue
        if path.is_file():
            candidates = [path]
        elif path.is_dir():
            candidates = sorted(f for f in path.rglob("*") if f.is_file())
        else:
            print(f"Warning: '{entry}' not found, skipped.")
            continue
        files.extend(f for f in candidates if not is_excluded(f.relative_to(ROOT), exclude))
    return list(dict.fromkeys(files))  # drop duplicates from overlapping entries


def write_zip(files, file_zip):
    """Zip ``files`` with project-relative paths; returns the zip size in MB."""
    with zipfile.ZipFile(file_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            zf.write(f, arcname=f.relative_to(ROOT).as_posix())
    return file_zip.stat().st_size / 1e6


def unique_path(folder, stem):
    """folder/<stem>.zip, or folder/<stem>_1.zip, _2... if taken."""
    file_zip = folder / f"{stem}.zip"
    n = 1
    while file_zip.exists():
        file_zip = folder / f"{stem}_{n}.zip"
        n += 1
    return file_zip
