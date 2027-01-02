"""Run the headless MeshForge checks against one Blender executable, in isolated settings.

python tools/run_blender_checks.py <path-to-blender.exe> <name> [--zip <release.zip>]

Steps: integration suite; GLB round trip (build + verify in separate processes); LOD material
and fingerprint material/UV regressions; if --zip
is given, install the ZIP into a fresh isolated config, run the installed-package check,
then remove it with `extension remove`. Logs go to dist/checks/<name>/. Exit 0 only if all pass.
The GUI undo check needs a display and is run separately (tests/bl/undo_check.py).
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TESTS = os.path.join(ROOT, "tests", "bl")


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        raise SystemExit(__doc__)
    blender, name = args[0], args[1]
    zip_path = args[args.index("--zip") + 1] if "--zip" in args else None
    out = os.path.join(ROOT, "dist", "checks", name)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    iso = tempfile.mkdtemp(prefix="mf_iso_")
    for sub in ("config", "extensions", "scripts"):
        os.makedirs(os.path.join(iso, sub))
    env = dict(os.environ, BLENDER_USER_CONFIG=os.path.join(iso, "config"),
               BLENDER_USER_EXTENSIONS=os.path.join(iso, "extensions"),
               BLENDER_USER_SCRIPTS=os.path.join(iso, "scripts"))
    results = {}

    def blender_run(label, extra, log_path, timeout=900):
        """extra is the full Blender argument list after -b --factory-startup; log_path is what the script writes."""
        try:
            p = subprocess.run([blender, "-b", "--factory-startup", *extra], env=env,
                               capture_output=True, text=True, timeout=timeout)
            code = p.returncode
        except subprocess.TimeoutExpired:
            code = f"TIMEOUT after {timeout}s"
        text = open(log_path, encoding="utf-8").read() if os.path.exists(log_path) else ""
        ok = code == 0 and "END_OK" in text
        results[label] = ok
        print(f"{label}: {'PASS' if ok else 'FAIL'} (exit {code})", flush=True)
        return text

    integ = os.path.join(out, "integration.log")
    text = blender_run("integration", ["--python", os.path.join(TESTS, "run_bl_tests.py"), "--", integ], integ)
    print("   " + next((l for l in text.splitlines() if l.startswith("SUMMARY")), "no SUMMARY"))

    rt = os.path.join(out, "roundtrip")
    os.makedirs(rt)
    rb = os.path.join(out, "rt_build.log")
    rv = os.path.join(out, "rt_verify.log")
    blender_run("roundtrip_build", ["--python", os.path.join(TESTS, "lod_export_roundtrip.py"), "--", "build", rt, rb], rb)
    blender_run("roundtrip_verify", ["--python", os.path.join(TESTS, "lod_export_roundtrip.py"), "--", "verify", rt, rv], rv)

    for reg in ("lod_material_regression", "fingerprint_material_regression"):
        rl = os.path.join(out, f"{reg}.log")
        blender_run(reg, ["--python", os.path.join(TESTS, f"{reg}.py"), "--", os.path.join(out, reg), rl], rl)

    if zip_path:
        try:
            ok = subprocess.run([blender, "-b", "--factory-startup", "--command", "extension", "install-file",
                                 "-r", "user_default", "-e", zip_path], env=env, capture_output=True, text=True, timeout=600).returncode == 0
        except subprocess.TimeoutExpired:
            ok = False
        results["install"] = ok
        print(f"install: {'PASS' if ok else 'FAIL'}", flush=True)
        if ok:
            ic = os.path.join(out, "installed.log")
            blender_run("installed_check", ["--python", os.path.join(TESTS, "check_installed_zip.py"), "--", ic], ic)
            rm = subprocess.run([blender, "-b", "--factory-startup", "--command", "extension", "remove", "--no-prefs", "meshforge"],
                                env=env, capture_output=True, text=True, timeout=600).returncode == 0
            results["uninstall"] = rm
            print(f"uninstall: {'PASS' if rm else 'FAIL'}", flush=True)

    shutil.rmtree(iso, ignore_errors=True)
    failed = [k for k, v in results.items() if not v]
    print("RESULT " + ("ALL PASS" if not failed else f"FAILED: {failed}"), flush=True)
    sys.exit(0 if not failed else 1)


if __name__ == "__main__":
    main()
