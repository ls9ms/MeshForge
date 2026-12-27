"""Download an official Blender portable ZIP, verify its SHA-256, and extract it.

python tools/fetch_blender.py <official-url> <sha256> <dest-dir> [--local <zip>]

Only the exact URL/hash pair given is accepted. The hash is checked BEFORE extraction;
a mismatch deletes the download and exits 2. --local uses an already-downloaded ZIP
instead of the network (for local testing). Prints the path of blender.exe on success.
"""
import hashlib
import os
import shutil
import sys
import urllib.request
import zipfile

ALLOWED_HOSTS = ("mirror.blender.org", "download.blender.org", "plug-mirror.rcac.purdue.edu")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    args = sys.argv[1:]
    if len(args) < 3:
        raise SystemExit(__doc__)
    url, expected, dest = args[0], args[1].lower(), args[2]
    local = args[args.index("--local") + 1] if "--local" in args else None
    host = url.split("/")[2] if "://" in url else ""
    if not url.startswith("https://") or host not in ALLOWED_HOSTS:
        print(f"REFUSED: {url} is not an allowed official Blender host", file=sys.stderr)
        sys.exit(3)
    os.makedirs(dest, exist_ok=True)
    zip_path = os.path.join(dest, os.path.basename(url))
    got = None
    for attempt in range(1, 4):  # a corrupted transfer is retried; a persistent mismatch fails
        if local:
            shutil.copyfile(local, zip_path)
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "MeshForge-CI/1.0"})  # default urllib UA is refused (403)
            with urllib.request.urlopen(req, timeout=900) as r, open(zip_path, "wb") as f:
                shutil.copyfileobj(r, f)
        got = sha256_of(zip_path)
        if got == expected:
            break
        print(f"attempt {attempt}: CHECKSUM MISMATCH got {got}, expected {expected}", file=sys.stderr)
        os.remove(zip_path)
        if local:
            break
    else:
        print("giving up after 3 attempts", file=sys.stderr)
    if got != expected:
        sys.exit(2)
    print(f"SHA256 OK {got}")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dest)
    exe = os.path.join(dest, os.path.basename(url)[: -len("-windows-x64.zip")] + "-windows-x64", "blender.exe")
    if not os.path.exists(exe):
        print(f"blender.exe not found at expected path {exe}", file=sys.stderr)
        sys.exit(4)
    print(exe)


if __name__ == "__main__":
    main()
