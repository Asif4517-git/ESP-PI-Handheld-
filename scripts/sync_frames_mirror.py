#!/usr/bin/env python3
"""Mirror protocol/frames.{c,h} into firmware/esp32/lib/asif_frames/ (PlatformIO lib dir).
Check mode: --check fails if the mirror is stale."""
import shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
pairs = [(ROOT/"protocol"/f, ROOT/"firmware"/"esp32"/"lib"/"asif_frames"/f) for f in ("frames.c","frames.h")]
if "--check" in sys.argv:
    bad = [str(s) for s,d in pairs if s.read_bytes() != d.read_bytes()]
    if bad: print("FAIL stale mirror:", *bad); sys.exit(1)
    print("PASS frames mirror in sync with protocol/")
    sys.exit(0)
for s,d in pairs: shutil.copyfile(s,d)
print("mirrored frames.c/h -> firmware/esp32/lib/asif_frames/")
