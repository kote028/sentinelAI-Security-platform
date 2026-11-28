"""Bounded review of the two bundled translation units. Findings need review."""

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = {"telemetry": "telemetry.c", "telemetry-checked": "telemetry_checked.c"}
RULES = (
    (
        re.compile(r"\bstrcpy\s*\("),
        "Unbounded string copy",
        "high",
        "CWE-120",
        "Validate the source length against the destination capacity, including its terminator.",
    ),
    (
        re.compile(r"\bprintf\s*\(\s*[a-zA-Z_]"),
        "Variable format string",
        "medium",
        "CWE-134",
        'Pass a fixed format string such as "%s" and provide the text as data.',
    ),
)


def samples():
    return [
        {"id": key, "name": name, "filename": name, "source": (ROOT / "samples" / name).read_text()}
        for key, name in SAMPLES.items()
    ]


def _run(args):
    return subprocess.run(
        args, capture_output=True, text=True, timeout=12, cwd=ROOT / "samples", check=False
    )


def scan(sample_id):
    if sample_id not in SAMPLES:
        raise ValueError("Unknown bundled sample")
    filename = SAMPLES[sample_id]
    source = (ROOT / "samples" / filename).read_text()
    lines = source.splitlines()
    findings = []
    tools = {"SentinelAI rules": "completed"}

    def add(title, severity, cwe, line, remediation, origin, confidence):
        if 1 <= line <= len(lines):
            findings.append(
                dict(
                    title=title,
                    severity=severity,
                    cwe=cwe,
                    line=line,
                    evidence=lines[line - 1].strip(),
                    remediation=remediation,
                    origin=origin,
                    confidence=confidence,
                    status="suspected",
                    filename=filename,
                )
            )

    for i, line in enumerate(lines, 1):
        for pattern, title, severity, cwe, fix in RULES:
            if pattern.search(line):
                add(title, severity, cwe, i, fix, "SentinelAI rules", 0.75)

    for name in ("cppcheck", "clang-tidy", "semgrep"):
        binary = shutil.which(name)
        if not binary:
            tools[name] = "unavailable"
            continue
        try:
            if name == "cppcheck":
                proc = _run(
                    [
                        binary,
                        "--enable=warning,style,portability",
                        "--xml",
                        "--xml-version=2",
                        filename,
                    ]
                )
                if proc.returncode:
                    raise ValueError("tool error")
                for err in ElementTree.fromstring(proc.stderr).findall(".//error"):
                    loc = err.find("location")
                    if loc is not None and loc.get("file") == filename:
                        add(
                            err.get("msg"),
                            "medium",
                            "CWE-" + err.get("cwe") if err.get("cwe") else None,
                            int(loc.get("line")),
                            "Verify the diagnostic and compiler assumptions.",
                            name,
                            0.65,
                        )
            elif name == "clang-tidy":
                proc = _run(
                    [
                        binary,
                        "-checks=-*,clang-analyzer-security.*,bugprone-*",
                        filename,
                        "--",
                        "-std=c11",
                    ]
                )
                if proc.returncode:
                    raise ValueError("tool error")
                for number, message in re.findall(
                    r"(?:^|/)" + re.escape(filename) + r":(\d+):\d+: warning: (.+)",
                    proc.stdout,
                    re.M,
                ):
                    add(
                        message,
                        "medium",
                        None,
                        int(number),
                        "Review the cited diagnostic.",
                        name,
                        0.65,
                    )
            else:
                config = str(Path(__file__).with_name("rules.yml"))
                proc = _run(
                    [
                        binary,
                        "scan",
                        "--metrics=off",
                        "--disable-version-check",
                        "--config",
                        config,
                        "--json",
                        filename,
                    ]
                )
                if proc.returncode:
                    raise ValueError("tool error")
                payload = json.loads(proc.stdout)
                if payload.get("errors"):
                    raise ValueError("incomplete scan")
                for row in payload["results"]:
                    add(
                        "Unbounded string copy",
                        "high",
                        "CWE-120",
                        row["start"]["line"],
                        RULES[0][-1],
                        name,
                        0.75,
                    )
            tools[name] = "completed"
        except (ValueError, KeyError, OSError, ElementTree.ParseError, subprocess.TimeoutExpired):
            tools[name] = "failed"

    # Preserve each tool as evidence when it independently flags the same weakness.
    unique = {}
    for item in findings:
        key = (item["line"], item["cwe"] or item["title"])
        if key in unique:
            unique[key]["origins"].append(item["origin"])
        else:
            item["origins"] = [item["origin"]]
            unique[key] = item
    return dict(
        sample_id=sample_id,
        filename=filename,
        source=source,
        sha256=hashlib.sha256(source.encode()).hexdigest(),
        tools=tools,
        findings=list(unique.values()),
    )
