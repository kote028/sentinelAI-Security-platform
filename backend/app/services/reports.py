import csv
import io
import json
from collections import Counter
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from fastapi.responses import Response
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def export(scan, fmt):
    findings = scan["findings"]
    counts = Counter(row["severity"] for row in findings)
    meta = dict(
        generated_at=datetime.now(timezone.utc).isoformat(),
        scope="Bundled translation unit reviewed statically",
        summary=f"{len(findings)} suspected findings across {len(counts)} severity levels.",
        severity_distribution=counts,
        limitations="Diagnostics require analyst verification. Missing tools reduce coverage.",
    )
    base = {**scan, **meta}
    if fmt == "json":
        content, media = json.dumps(base, indent=2), "application/json"
    elif fmt == "csv":
        out = io.StringIO()
        writer = csv.writer(out)
        fields = [
            "rule",
            "severity",
            "cwe",
            "line",
            "evidence",
            "origin",
            "confidence",
            "remediation",
            "status",
        ]
        writer.writerow(["sample", "scan_id", *fields])
        for f in findings:
            cells = [scan["sample_id"], scan["id"], *(f.get(k, "") for k in fields)]
            writer.writerow(
                [
                    "'" + v
                    if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t", "\r"))
                    else v
                    for v in cells
                ]
            )
        content, media = out.getvalue(), "text/csv"
    elif fmt == "sarif":
        results = [
            {
                "ruleId": f["cwe"] or f["rule"],
                "level": "warning",
                "message": {"text": f["rule"]},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": scan["filename"]},
                            "region": {"startLine": f["line"]},
                        }
                    }
                ],
                "properties": {
                    "origin": f["origin"],
                    "status": f["status"],
                    "remediation": f["remediation"],
                },
            }
            for f in findings
        ]
        content = json.dumps(
            {
                "version": "2.1.0",
                "runs": [
                    {
                        "tool": {"driver": {"name": "SentinelAI", "version": "0.1.0"}},
                        "results": results,
                    }
                ],
            }
        )
        media = "application/sarif+json"
    else:
        out = io.BytesIO()
        doc = SimpleDocTemplate(out, title="SentinelAI security assessment", author="SentinelAI")
        styles = getSampleStyleSheet()

        def p(value, style="BodyText"):
            return Paragraph(escape(str(value)), styles[style])

        story = [
            p("SentinelAI", "Title"),
            p("Firmware security assessment", "Heading1"),
            p(meta["summary"]),
            p(meta["scope"]),
            p(scan["filename"] + " | " + scan["created_at"]),
            p("SHA-256 " + scan["sha256"]),
            p("Generated " + meta["generated_at"]),
            p("Review coverage", "Heading2"),
            p(json.dumps(scan["tools"])),
            p("Model: " + scan["prediction"]["model"]),
            p("Review signal: " + scan["prediction"]["label"]),
        ]
        if counts:
            shades = {
                "critical": "#c74458",
                "high": "#c86920",
                "medium": "#9c820a",
                "low": "#4380a9",
                "info": "#687783",
            }
            chart = Drawing(320, 25)
            cursor = 0
            for level in shades:
                if count := counts.get(level):
                    width = 320 * count / len(findings)
                    chart.add(
                        Rect(
                            cursor,
                            0,
                            width,
                            20,
                            fillColor=colors.HexColor(shades[level]),
                            strokeWidth=0,
                        )
                    )
                    if width >= 40:
                        chart.add(
                            String(
                                cursor + 4,
                                6,
                                f"{level} {count}",
                                fontSize=8,
                                fillColor=colors.white,
                            )
                        )
                    cursor += width
            story.extend([Spacer(1, 3 * mm), chart])
            table = Table(
                [["Severity", "Suspected findings"], *sorted(counts.items())],
                colWidths=[60 * mm, 60 * mm],
            )
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#cceff4")),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                    ]
                )
            )
            story.extend([Spacer(1, 4 * mm), table])
        for f in findings:
            story.extend(
                [
                    p(f["rule"], "Heading3"),
                    p(
                        f"{f['origin']} | {f['cwe'] or 'unclassified'} | line {f['line']} | {f['status']}"
                    ),
                    p(f["evidence"], "Code"),
                    p(f["remediation"]),
                ]
            )
        story.extend([p("Assessment limitations", "Heading2"), p(meta["limitations"])])
        doc.build(story)
        content, media = out.getvalue(), "application/pdf"
    return Response(
        content,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="sentinel-{scan["id"]}.{fmt}"'},
    )
