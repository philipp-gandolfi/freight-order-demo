"""Fetch Control Before Scale at one pinned commit, verify it and put two modules on the path.

The demo copies no module code. It downloads the published kit at a fixed commit, checks
every file of the two modules it runs against the kit's own SHA256SUMS.txt and imports the
modules from there. A local checkout can be used instead with --kit or CBS_PATH.
"""

from __future__ import annotations

import hashlib
import io
import os
import shutil
import sys
import tarfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

REPOSITORY = "philipp-gandolfi/control-before-scale"
COMMIT = "5518a32062654de63510dc00ce22b0c8cca06503"
EDITION = "Edition 1.0"
M03 = "03_Modules/M03_Every_Order_Has_a_Home/06_Technical_Package_Ed1.2/07_Reference_Implementation"
M04 = (
    "03_Modules/M04_Every_Handoff_Has_a_Home/06_Technical_Package_Ed1.0/07_Reference_Implementation"
)
MODULES = (M03, M04)


class KitError(RuntimeError):
    """The kit could not be fetched or does not match its published checksums."""


@dataclass(frozen=True)
class Kit:
    root: Path
    commit: str
    verified_files: int
    source: str


def cache_dir() -> Path:
    if os.environ.get("FREIGHT_ORDER_DEMO_CACHE"):
        return Path(os.environ["FREIGHT_ORDER_DEMO_CACHE"])
    base = os.environ.get("XDG_CACHE_HOME")
    return (Path(base) if base else Path.home() / ".cache") / "freight-order-demo"


def _wanted(name: str) -> bool:
    return name == "SHA256SUMS.txt" or any(name.startswith(module + "/") for module in MODULES)


def _download(target: Path) -> None:
    url = f"https://codeload.github.com/{REPOSITORY}/tar.gz/{COMMIT}"
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read()
    partial = target.with_name(target.name + ".partial")
    shutil.rmtree(partial, ignore_errors=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive.getmembers():
            parts = PurePosixPath(member.name).parts
            if len(parts) < 2 or not member.isfile():
                continue
            name = "/".join(parts[1:])
            if ".." in parts or not _wanted(name):
                continue
            source = archive.extractfile(member)
            if source is None:
                continue
            destination = partial / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read())
    shutil.rmtree(target, ignore_errors=True)
    partial.rename(target)


def verify(root: Path) -> int:
    """Check every module file listed in SHA256SUMS.txt; return the number of files checked."""
    sums = root / "SHA256SUMS.txt"
    if not sums.is_file():
        raise KitError(f"SHA256SUMS.txt not found in {root}")
    expected: dict[str, str] = {}
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split(maxsplit=1)
        name = name.strip().lstrip("*")
        if any(name.startswith(module + "/") for module in MODULES):
            expected[name] = digest
    if not expected:
        raise KitError("SHA256SUMS.txt lists no file of the two modules")
    for name, digest in sorted(expected.items()):
        path = root / name
        if not path.is_file():
            raise KitError(f"missing in the kit: {name}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise KitError(f"checksum differs from SHA256SUMS.txt: {name}")
    for module in MODULES:
        for source in sorted((root / module / "src").rglob("*.py")):
            relative = source.relative_to(root).as_posix()
            if relative not in expected:
                raise KitError(f"not covered by SHA256SUMS.txt: {relative}")
    return len(expected)


def load(local: str | Path | None = None) -> Kit:
    """Return the verified kit and put the two modules on sys.path."""
    chosen = local or os.environ.get("CBS_PATH")
    if chosen:
        root, source = Path(chosen).resolve(), "local checkout"
    else:
        root, source = cache_dir() / COMMIT, "cache"
        if not (root / "SHA256SUMS.txt").is_file():
            root.parent.mkdir(parents=True, exist_ok=True)
            _download(root)
            source = "download"
    count = verify(root)
    for module in MODULES:
        path = str(root / module / "src")
        if path not in sys.path:
            sys.path.insert(0, path)
    return Kit(root, COMMIT, count, source)
