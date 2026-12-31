from pathlib import Path
import json
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from depthtricia import gui
from depthtricia.gui_check import check

unexpected = {"depthtricia.image_input", "depthtricia.cache", "numpy", "pillow_heif"} & sys.modules.keys()
assert not unexpected, f"Image processing imported during GUI startup: {unexpected}"
print("GUI import without depth cache, NumPy or HEIF")
print(json.dumps(check(ROOT, screenshot_dir=ROOT / 'build/gui-check'), indent=2))
