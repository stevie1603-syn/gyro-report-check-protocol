#!/usr/bin/env python3
"""GYRO Report Check - minimal deterministic gates for AI-assisted reports. v0.1

Commands:
  python gyro_report_check.py sums TABLE.csv --tolerance T
  python gyro_report_check.py sources SOURCES.txt [--timeout S]

G1 sums: every declared total must equal the sum of its rows.
  TABLE.csv columns: group,label,value,kind   (kind = item | total)
  Each group has one or more items and exactly one total.
  diff == 0          -> PASS
  0 < diff <= T      -> WARN  (rounding: a human must accept it)
  diff > T           -> FAIL
  The tolerance T is declared by the user. It is never guessed by the tool.

G2 sources: every cited source must exist and open.
  SOURCES.txt: one URL or DOI per line (lines starting with # are ignored).
  A DOI is checked through https://doi.org/<DOI>.
  HTTP 200-399       -> PASS  (the source exists; whether it supports the claim is for G3)
  HTTP 404 / 410     -> FAIL  (the source does not exist)
  anything else      -> WARN  (could not verify automatically: a human must open it)

Exit code: 0 if no FAIL, 2 if at least one FAIL or an input error.
Nothing is ever modified: the tool only reads its inputs and prints a JSON report.
"""
import argparse
import csv
import hashlib
import json
import sys
import urllib.error
import urllib.request
from decimal import Decimal, InvalidOperation

__version__ = "0.1"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def gate_sums(path, tolerance):
    if tolerance is None or tolerance < 0:
        raise ValueError("--tolerance must be declared and >= 0")
    tol = Decimal(str(tolerance))
    groups = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = {"group", "label", "value", "kind"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing columns: {sorted(missing)}")
        for n, row in enumerate(reader, start=2):
            kind = row["kind"].strip().lower()
            if kind not in ("item", "total"):
                raise ValueError(f"line {n}: kind must be item or total, found {row['kind']!r}")
            try:
                value = Decimal(row["value"].strip())
            except InvalidOperation:
                raise ValueError(f"line {n}: value is not a number: {row['value']!r}")
            g = groups.setdefault(row["group"].strip(), {"items": [], "totals": []})
            g["items" if kind == "item" else "totals"].append((row["label"].strip(), value))
    if not groups:
        raise ValueError("no rows found")
    results = []
    for name, g in groups.items():
        if len(g["totals"]) != 1 or not g["items"]:
            raise ValueError(f"group {name!r}: needs at least one item and exactly one total")
        computed = sum(v for _, v in g["items"])
        label, declared = g["totals"][0]
        diff = abs(computed - declared)
        verdict = "PASS" if diff == 0 else ("WARN" if diff <= tol else "FAIL")
        results.append({
            "group": name,
            "items": {lbl: str(v) for lbl, v in g["items"]},
            "computed_total": str(computed),
            "declared_total": str(declared),
            "difference": str(computed - declared),
            "G1": verdict,
        })
    worst = "FAIL" if any(r["G1"] == "FAIL" for r in results) else (
        "WARN" if any(r["G1"] == "WARN" for r in results) else "PASS")
    return {"gate": "G1_sums", "input": path, "input_sha256": sha256_file(path),
            "tolerance": str(tol), "groups": results, "G1": worst}


def check_url(url, timeout):
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "gyro-report-check/" + __version__})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception as e:  # network error, timeout, TLS, DNS...
        return "WARN", f"not verifiable automatically: {type(e).__name__}"
    if 200 <= code < 400:
        return "PASS", f"HTTP {code}"
    if code in (404, 410):
        return "FAIL", f"HTTP {code}: source not found"
    return "WARN", f"HTTP {code}: open it manually"


def gate_sources(path, timeout):
    results = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            url = s if s.lower().startswith(("http://", "https://")) else "https://doi.org/" + s.removeprefix("doi:").strip()
            verdict, detail = check_url(url, timeout)
            results.append({"source": s, "checked_url": url, "G2": verdict, "detail": detail})
    if not results:
        raise ValueError("no sources found")
    worst = "FAIL" if any(r["G2"] == "FAIL" for r in results) else (
        "WARN" if any(r["G2"] == "WARN" for r in results) else "PASS")
    return {"gate": "G2_sources", "input": path, "input_sha256": sha256_file(path),
            "sources": results, "G2": worst,
            "note": "G2 PASS proves a source exists, not that it supports the claim: that is G3 (human)."}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("sums")
    s.add_argument("table")
    s.add_argument("--tolerance", type=float, required=True, help="maximum accepted rounding difference (declared by the user)")
    r = sp.add_parser("sources")
    r.add_argument("sources")
    r.add_argument("--timeout", type=float, default=15.0)
    args = p.parse_args()
    try:
        if args.cmd == "sums":
            report = gate_sums(args.table, args.tolerance)
            failed = report["G1"] == "FAIL"
        else:
            report = gate_sources(args.sources, args.timeout)
            failed = report["G2"] == "FAIL"
    except (OSError, ValueError) as e:
        report, failed = {"status": "FAIL", "error": str(e)}, True
    report["tool"] = "gyro_report_check " + __version__
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
