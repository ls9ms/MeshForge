"""Report writer (bpy). Read-only: scans the scene and writes files to a chosen folder.

Verified headless via tests/bl/run_bl_tests.py (report case) and tests/bl/benchmark.py.
"""
from __future__ import annotations

import datetime as _dt
import os

import bpy

from ..core.budget import get_profile
from ..core.export_check import Issue
from ..core.plan import build_link_plan
from ..core.report import build_report, to_csv, to_html, to_json
from ..core.rules import evaluate
from ..core.metrics import summarize
from .scan import scan_images, scan_objects

FILE_STEM = "meshforge_report"


def gather(context, profile_key: str):
    profile = get_profile(profile_key)
    objects = scan_objects(context)
    images = scan_images()
    return profile, objects, images


def write_reports(context, out_dir: str, profile_key: str, export_issues: list[Issue] | None = None,
                  timestamp_utc: str | None = None) -> dict[str, str]:
    if not os.path.isdir(out_dir):
        raise ValueError(f"not a folder: {out_dir}")
    profile, objects, images = gather(context, profile_key)
    findings = evaluate(objects, images, profile)
    skipped = build_link_plan(objects).skipped
    stamp = timestamp_utc or _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    report = build_report(
        timestamp_utc=stamp,
        blender_version=bpy.app.version_string,
        profile=profile,
        objects=objects,
        images=images,
        summary=summarize(objects, images),
        findings=findings,
        skipped=skipped,
        export_issues=export_issues,
    )
    paths = {
        "json": os.path.join(out_dir, f"{FILE_STEM}.json"),
        "csv": os.path.join(out_dir, f"{FILE_STEM}_objects.csv"),
        "html": os.path.join(out_dir, f"{FILE_STEM}.html"),
    }
    payloads = {"json": to_json(report), "csv": to_csv(report), "html": to_html(report)}
    for key, path in paths.items():
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(payloads[key])
    return paths
