"""Only prepare the pinned runtime in a fresh CI workspace."""
import json
import os
from pathlib import Path
import sys
import hashlib
import shutil
import subprocess
import zipfile

APP = "DepthTricia"
TAG = "v1.0"
if sys.argv[1:] != [APP] or os.environ["GITHUB_REPOSITORY"].lower() != "muelli1975/depthtricia":
    raise ValueError("Unexpected application")

archive = Path("DepthTricia_1.0.zip")
expected = "5197c9c53e18ca9c969236a99a45cd2b7267d2dd0bfb1b81bfcad6aa8b931ad4"
subprocess.run(["gh", "release", "download", TAG, "--repo", os.environ["GITHUB_REPOSITORY"],
                "--pattern", archive.name], check=True)
with archive.open("rb") as stream:
    if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
        raise ValueError("Unverified runtime")
stage = Path("portable")
stage.mkdir()
with zipfile.ZipFile(archive) as package:
    for info in package.infolist():
        parts = Path(info.filename.replace(chr(92), "/")).parts
        if not parts or parts[0] != APP or ".." in parts or ":" in info.filename:
            raise ValueError(info.filename)
        if info.is_dir() or parts[1:2] == ("source",):
            continue
        target = stage.joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with package.open(info) as source, target.open("xb") as dest:
            shutil.copyfileobj(source, dest, 4 * 1024 * 1024)

# Use the same current ICO for Tk and the newly frozen executable.
shutil.copy2("assets/depthtricia.ico", stage / APP / "assets/depthtricia.ico")
