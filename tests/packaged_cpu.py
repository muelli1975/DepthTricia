"""Stage only the published, manifest-pinned dependencies in the CI workspace."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import prepare_title_bar_release as source

root = Path("ui-unpacked/DepthTricia").resolve()
exe = root/"DepthTricia.exe"
expected = json.loads(Path("ui-package/build.json").read_text())
assert source.digest(exe) == "sha256:"+expected["exe_sha256"]
plan = json.loads(source.PLAN.read_text())
assert plan["tag"] == "v1.0"
data = json.loads((root/"runtime_manifest.json").read_text())
# Stream one ZIP at a time to keep within the standard Windows runner's disk.
for asset in data["archives"]:
    name = asset["filename"]
    assert Path(name).name == name and name.startswith("DepthTricia_")
    assert plan["assets"][name] == "sha256:"+asset["sha256"]
    archive = source.download(plan, name)
    assert archive.stat().st_size == asset["size"]
    source.extract(archive,root,asset["paths"])
    print("VERIFIED",name,asset["sha256"],flush=True)
    archive.unlink()
for item in data["files"]:
    path = root.joinpath(*source.path_parts(item["path"]))
    assert path.stat().st_size == item["size"] and source.digest(path) == "sha256:"+item["sha256"]
report = Path("ui-results/packaged-cpu.json").resolve()
assert not report.exists()
process = subprocess.run([exe, "--smoke-test", report], cwd=root,timeout=600,
                         env={k:v for k,v in os.environ.items() if k not in ("GH_TOKEN","GITHUB_TOKEN")})
result = json.loads(report.read_text(encoding="utf-8"))
print(json.dumps(result,indent=2))
assert process.returncode == 0 and result["ok"] and result["da2_inference"] and result["cache_pixels_equal"]
batch = result["batch"]
assert batch["da3_inference"] and batch["da2_preserved"]
assert (batch["cancelled_after"], batch["resumed"], batch["unreadable"]) == (1, 2, 1)
assert source.digest(exe) == "sha256:"+expected["exe_sha256"]
