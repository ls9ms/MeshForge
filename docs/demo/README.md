# Synthetic demo: measured run

Reproduce the numbers in the main README with one headless Blender run. Geometry counts only: this is not a frame-rate, GPU, or game-engine measurement.

## Requirements

- Blender 4.2 LTS or later (tested: 4.2.23 LTS, Windows x64, official portable build).
- The repository checked out at its root. No other files are needed; the scene is generated in code.

## Run

From the repository root, with the log written outside the repository (so the tracked log is not overwritten):

```powershell
blender -b --factory-startup --python-exit-code 1 --python docs/demo/measure_demo.py -- "$env:TEMP\meshforge_demo_log.txt"
```

Replace `blender` with the path to your Blender executable. The script writes one line per step to the log and exits with code 0 only if every expected metric matched: all 18 expected values in the script, including exact triangle counts, the relink count, the originals' triangle count, and the LOD breakdown per level. Any mismatch, exception, or failure to write the log prints `FAILED` and exits with code 1.

To compare with the tracked log, run `fc.exe` on the two files (the printed lines must match, ignoring line endings).

## What the scene is

- 200 UV spheres (16 x 8 segments, 224 triangles each), built from 10 base shapes.
- Even objects (100) each own a mesh datablock: 100 datablocks.
- Odd objects (100) reuse 5 shared mesh datablocks.
- Total mesh datablocks used by the scene: **105**.

## Measured results (sanitized log: `measured_run_log.txt`)

| Step | Result |
|---|---|
| Before | 200 objects, **105 mesh datablocks**, 44,800 triangles |
| Optimized copies | **100 eligible** objects in 5 duplicate groups of 20; apply creates 100 copies; **95 relinked**; the copies use **5 mesh datablocks** |
| Originals after apply | 200 objects, 44,800 triangles, unchanged |
| LODs | **300 LOD objects** (LOD1 11,200 + LOD2 5,600 + LOD3 2,200 = 19,000 triangles); 100 sources skipped (shared mesh data) |

Triangle sums for the optimized copies are per object (22,400); the copies share 5 mesh datablocks, so unique mesh storage is much smaller.

## Not measured

Frame rate, GPU memory, engine import or load time, visual quality, performance on other hardware. Triangle counts describe geometry only.
