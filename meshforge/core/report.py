"""Report generation. Pure logic: no bpy imports.

Outputs JSON (machine), CSV (per-object) and HTML (human). All user-controlled
text (object, material and image names) is escaped for its format. CSV cells
starting with = + - @ are neutralized so spreadsheets cannot run them as formulas.
Reports contain no file paths and no machine identifiers.
"""
from __future__ import annotations

import csv
import html
import io
import json
from dataclasses import asdict

from .budget import BudgetProfile
from .export_check import Issue
from .metrics import ImageInfo, ObjectMetrics, SceneSummary
from .rules import Finding

REPORT_SCHEMA = 1
GENERATOR = "MeshForge"
GENERATOR_VERSION = "1.0.0"

ASSUMPTIONS = [
    "Triangle counts are polygon fan triangulations (n-gon -> n-2 triangles).",
    "Evaluated counts come from the depsgraph at scan time; modifiers and geometry nodes are included.",
    "Texture memory is an uncompressed decoded estimate with a full mip chain (about 4/3 of base).",
    "Budget profiles are editable example defaults, not engine limits.",
    "Triangle counts are not frame-rate measurements.",
]


def build_report(*, timestamp_utc: str, blender_version: str, profile: BudgetProfile,
                 objects: list[ObjectMetrics], images: list[ImageInfo],
                 summary: SceneSummary, findings: list[Finding],
                 skipped: tuple[str, ...], export_issues: list[Issue] | None = None) -> dict:
    return {
        "schema": REPORT_SCHEMA,
        "generator": GENERATOR,
        "generator_version": GENERATOR_VERSION,
        "generated_utc": timestamp_utc,
        "blender_version": blender_version,
        "scope": "scene",
        "privacy": "Contains object, mesh, material and image names. No file paths or machine identifiers.",
        "profile": profile.to_dict(),
        "summary": asdict(summary),
        "findings": [asdict(f) for f in findings],
        "objects": [
            {
                "name": o.name,
                "mesh": o.mesh_name,
                "source_tris": o.source_tris,
                "evaluated_tris": o.evaluated_tris,
                "material_slots": o.material_slots,
                "materials": [m for m in o.material_key],
                "hidden": o.hidden,
                "eligible": o.eligible,
                "ineligible_reason": o.ineligible_reason,
                "degenerate_faces": o.degenerate_faces,
                "scale": list(o.scale),
            }
            for o in sorted(objects, key=lambda x: x.name)
        ],
        "images": [
            {"name": i.name, "width": i.width, "height": i.height, "missing": i.missing}
            for i in sorted(images, key=lambda x: x.name)
        ],
        "skipped": list(skipped),
        "export_issues": [asdict(i) for i in (export_issues or [])],
        "assumptions": ASSUMPTIONS,
    }


def to_json(report: dict) -> str:
    return json.dumps(report, indent=2, sort_keys=True) + "\n"


_FORMULA_PREFIX = ("=", "+", "-", "@")


def _csv_cell(value) -> str:
    text = "" if value is None else str(value)
    if text.startswith(_FORMULA_PREFIX):
        text = "'" + text
    return text


CSV_COLUMNS = ["name", "mesh", "source_tris", "evaluated_tris", "material_slots",
               "eligible", "ineligible_reason", "hidden", "degenerate_faces", "materials"]


def to_csv(report: dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(CSV_COLUMNS)
    for o in report["objects"]:
        writer.writerow([
            _csv_cell(o["name"]), _csv_cell(o["mesh"]), o["source_tris"], o["evaluated_tris"],
            o["material_slots"], "yes" if o["eligible"] else "no", _csv_cell(o["ineligible_reason"]),
            "yes" if o["hidden"] else "no", o["degenerate_faces"],
            _csv_cell(";".join(o["materials"])),
        ])
    return buf.getvalue()


def _e(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


_CSS = """
body{font:14px/1.4 system-ui,sans-serif;margin:24px;color:#1d1d1d;background:#fff}
h1{font-size:20px} h2{font-size:16px;margin-top:24px}
table{border-collapse:collapse;margin-top:8px} td,th{border:1px solid #ccc;padding:4px 8px;text-align:left;vertical-align:top}
th{background:#f2f2f2} .sev-critical{font-weight:bold;color:#8a0000} .sev-warning{color:#7a4a00} .sev-info{color:#23425e}
.muted{color:#555}
"""


def to_html(report: dict) -> str:
    s = report["summary"]
    parts = [
        "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">",
        f"<title>{_e(GENERATOR)} report</title><style>{_CSS}</style></head><body>",
        f"<h1>{_e(GENERATOR)} scene report</h1>",
        f"<p class=\"muted\">Generated {_e(report['generated_utc'])} · Blender {_e(report['blender_version'])} · "
        f"{_e(GENERATOR)} {_e(report['generator_version'])} · profile {_e(report['profile']['label'])}</p>",
        "<h2>Summary</h2><table>",
    ]
    for label, key in [("Mesh objects", "mesh_objects"), ("Unique meshes", "unique_meshes"),
                       ("Source triangles", "source_tris_total"), ("Evaluated triangles", "evaluated_tris_total"),
                       ("Unique materials", "unique_materials"), ("Unique images", "unique_images"),
                       ("Missing images", "missing_images"), ("Texture estimate (bytes)", "texture_bytes_estimate"),
                       ("Hidden objects", "hidden_objects")]:
        parts.append(f"<tr><th>{_e(label)}</th><td>{_e(f'{s[key]:,}')}</td></tr>")
    parts.append("</table><h2>Findings</h2>")
    if report["findings"]:
        parts.append("<table><tr><th>Rule</th><th>Severity</th><th>Title</th><th>Evidence</th>"
                     "<th>Affected</th><th>Suggestion</th><th>Risk</th></tr>")
        for f in report["findings"]:
            parts.append(
                f"<tr><td>{_e(f['rule_id'])}</td><td class=\"sev-{_e(f['severity'])}\">{_e(f['severity'])}</td>"
                f"<td>{_e(f['title'])}</td><td>{_e(f['evidence'])}</td>"
                f"<td>{_e(', '.join(f['objects']))}</td><td>{_e(f['suggestion'])}</td><td>{_e(f['risk'])}</td></tr>")
        parts.append("</table>")
    else:
        parts.append("<p>No findings.</p>")
    parts.append("<h2>Objects</h2><table><tr><th>Name</th><th>Mesh</th><th>Source tris</th>"
                 "<th>Evaluated tris</th><th>Materials</th><th>Eligible</th><th>Reason</th></tr>")
    for o in report["objects"]:
        src = f"{o['source_tris']:,}"
        evaluated = f"{o['evaluated_tris']:,}"
        eligible = "yes" if o["eligible"] else "no"
        parts.append(
            f"<tr><td>{_e(o['name'])}</td><td>{_e(o['mesh'])}</td><td>{_e(src)}</td>"
            f"<td>{_e(evaluated)}</td><td>{_e(', '.join(o['materials']))}</td><td>{eligible}</td>"
            f"<td>{_e(o['ineligible_reason'])}</td></tr>")
    parts.append("</table>")
    if report["skipped"]:
        parts.append("<h2>Skipped</h2><ul>" + "".join(f"<li>{_e(x)}</li>" for x in report["skipped"]) + "</ul>")
    parts.append("<h2>Assumptions and limits</h2><ul>" +
                 "".join(f"<li>{_e(a)}</li>" for a in report["assumptions"]) + "</ul>")
    parts.append(f"<p class=\"muted\">{_e(report['privacy'])}</p></body></html>\n")
    return "".join(parts)
