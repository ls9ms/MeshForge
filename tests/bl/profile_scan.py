"""Profile scan_objects on the 5,000-object synthetic scene. Run inside Blender.

blender-launcher.exe -b --factory-startup --python tests/bl/profile_scan.py -- <log>
"""
import cProfile
import io
import os
import pstats
import sys
import time

LOG = sys.argv[sys.argv.index("--") + 1]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_fh = open(LOG, "w", encoding="utf-8", buffering=1)

import bpy  # noqa: E402
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.dirname(__file__))
from benchmark_scene import build_scene  # noqa: E402
from meshforge.bl import scan  # noqa: E402

build_scene(bpy, 5000)
t0 = time.perf_counter()
scan.scan_objects(bpy.context)
_fh.write(f"WALL_NO_PROFILE {time.perf_counter() - t0:.3f}s\n")

prof = cProfile.Profile()
prof.enable()
scan.scan_objects(bpy.context)
prof.disable()
buf = io.StringIO()
pstats.Stats(prof, stream=buf).sort_stats("tottime").print_stats(12)
_fh.write(buf.getvalue())
_fh.write("END_OK\n")
_fh.close()
os._exit(0)
