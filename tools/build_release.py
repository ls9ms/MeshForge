"""Build the release ZIP with Blender's own `extension build`, then validate it.

Stages the package (meshforge/ plus the root LICENSE) in dist/stage, so the official
builder includes the license. Writes the ZIP and a .sha256 next to it. Nothing is
published or pushed.

python tools/build_release.py <path-to-blender-executable>
"""
import hashlib
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PKG = os.path.join(ROOT, "meshforge")
STAGE = os.path.join(ROOT, "dist", "stage")
OUT = os.path.join(ROOT, "dist", "release")
FIXED_MTIME = 1767225600  # 2026-01-01 00:00:00 UTC


def run(args):
    print("$ " + " ".join(args), flush=True)
    p = subprocess.run(args, capture_output=True, text=True)
    text = (p.stdout or "") + (p.stderr or "")
    print(text.strip(), flush=True)
    if p.returncode != 0:
        raise SystemExit(f"command failed with exit {p.returncode}")
    return text


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    blender = sys.argv[1]
    if os.path.exists(STAGE):
        shutil.rmtree(STAGE)
    shutil.copytree(PKG, os.path.join(STAGE, "meshforge"),
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(os.path.join(ROOT, "LICENSE"), os.path.join(STAGE, "meshforge", "LICENSE"))
    # Fixed modification times so the archive bytes depend only on content, not checkout time.
    for dirpath, _dirs, files in os.walk(STAGE):
        for name in files:
            os.utime(os.path.join(dirpath, name), (FIXED_MTIME, FIXED_MTIME))
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    src = os.path.join(STAGE, "meshforge")
    run([blender, "-b", "--factory-startup", "--command", "extension", "build",
         "--source-dir", src, "--output-dir", OUT])
    zips = [f for f in os.listdir(OUT) if f.endswith(".zip")]
    if len(zips) != 1:
        raise SystemExit(f"expected one ZIP in {OUT}, found {zips}")
    zip_path = os.path.join(OUT, zips[0])
    run([blender, "-b", "--factory-startup", "--command", "extension", "validate", zip_path])
    digest = hashlib.sha256(open(zip_path, "rb").read()).hexdigest()
    with open(zip_path + ".sha256", "w", encoding="utf-8") as fh:
        fh.write(f"{digest}  {zips[0]}\n")
    print(f"ZIP {zip_path}")
    print(f"SHA256 {digest}")


if __name__ == "__main__":
    main()
