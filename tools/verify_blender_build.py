"""Confirm a Blender executable starts and reports the expected version.

python tools/verify_blender_build.py <blender.exe> <expected-version e.g. 4.2.23> <log-path>

Runs `blender -b --factory-startup --version` with a timeout and writes the full result to
<log-path>. Exactly one status line is printed and written:
  VERSION_OK            exit 0 and the first line is "Blender <expected-version>"
  STARTUP_TIMEOUT       no exit within the timeout
  STARTUP_FAILURE       nonzero exit (code shown in decimal and hex); no version line
  VERSION_MISMATCH      exit 0 but the reported version differs
Exit status is 0 only for VERSION_OK.
"""
import os
import subprocess
import sys

TIMEOUT_S = 180


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    exe, expected, log_path = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
    cmd = [exe, "-b", "--factory-startup", "--version"]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        code, out, err = None, e.stdout or "", e.stderr or ""
        status = "STARTUP_TIMEOUT"
    else:
        first = next((line.strip() for line in out.splitlines() if line.strip()), "")
        if code != 0:
            status = "STARTUP_FAILURE"
        elif first == f"Blender {expected}" or first.startswith(f"Blender {expected} "):
            status = "VERSION_OK"
        else:
            status = "VERSION_MISMATCH"
    if status == "STARTUP_TIMEOUT":
        detail = f"timeout after {TIMEOUT_S}s"
    elif status == "STARTUP_FAILURE":
        detail = f"exit {code} (0x{code & 0xFFFFFFFF:08X})"
    else:
        detail = f"exit {code}"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(f"STATUS {status}\nEXPECTED {expected}\nDETAIL {detail}\nCOMMAND {' '.join(cmd)}\n")
        f.write("--- stdout ---\n" + (out or "") + "\n--- stderr ---\n" + (err or "") + "\n")
    print(f"{status} expected={expected} {detail}")
    sys.exit(0 if status == "VERSION_OK" else 1)


if __name__ == "__main__":
    main()
