"""Build a reproducible extension ZIP and its SHA-256.

Usage: python tools/build_extension.py
Output: dist/meshforge-<version>.zip and .sha256 (files sorted, fixed timestamps).
"""
import hashlib
import os
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PKG = os.path.join(ROOT, "meshforge")
DIST = os.path.join(ROOT, "dist")
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def read_version() -> str:
    with open(os.path.join(PKG, "blender_manifest.toml"), encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("version"):
                return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit("version not found in manifest")


def main() -> int:
    version = read_version()
    os.makedirs(DIST, exist_ok=True)
    zip_path = os.path.join(DIST, f"meshforge-{version}.zip")
    files = []
    for dirpath, dirnames, filenames in os.walk(PKG):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for fn in sorted(filenames):
            if fn.endswith(".pyc"):
                continue
            full = os.path.join(dirpath, fn)
            # Blender requires blender_manifest.toml at the ZIP root, so paths are relative to PKG.
            files.append((os.path.relpath(full, PKG).replace(os.sep, "/"), full))
    license_path = os.path.join(ROOT, "LICENSE")
    if not os.path.isfile(license_path):
        raise SystemExit("LICENSE missing at repository root; refusing to build an unlicensed package")
    files.append(("LICENSE", license_path))
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for arc, full in files:
            info = zipfile.ZipInfo(arc, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(full, "rb") as fh:
                zf.writestr(info, fh.read())
    digest = hashlib.sha256(open(zip_path, "rb").read()).hexdigest()
    with open(zip_path + ".sha256", "w", encoding="utf-8") as fh:
        fh.write(f"{digest}  {os.path.basename(zip_path)}\n")
    print(zip_path)
    print(digest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
