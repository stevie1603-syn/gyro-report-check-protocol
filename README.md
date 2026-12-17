# GYRO Report Check Protocol v0.1

**Before an AI-assisted report leaves: a machine redoes the sums, a machine opens the sources, a named person signs.**

> The AI proposes. A tool executes. A gate certifies.

## Why

In 2026 a A$166,000 consulting study for the Western Australian government was published with fabricated references and cost totals that did not add up. The firm had declared using generative AI for research, synthesis and editorial proofing. As reported by Guardian Australia:

| Table (A$m) | Components | Sum | Published total |
|---|---|---|---|
| Curtin–UWA, high scenario | 514 + 145 | 659 | **399** |
| Curtin–UWA–Murdoch, low scenario | 396 + 116 | 512 | **823** |

Both errors are found by an addition. No AI, no expert, no intuition needed. Just a gate that runs every time.

## Files

| File | What it is |
|---|---|
| `GYRO_Report_Check_Protocol_v0.1.md` | The protocol: invariants, gates, cycle, evidence, test cases |
| `gyro_report_check.py` | Reference tool, Python 3.9+, standard library only |
| `tests/` | Test cases: one must pass, one must warn, three must fail |

## Use

Export each table to CSV with columns `group,label,value,kind` (`kind` = `item` or `total`), and list your sources one per line (URL or DOI).

```bash
python3 gyro_report_check.py sums tests/deloitte_as_reported.csv --tolerance 0.5
python3 gyro_report_check.py sources tests/sources_example.txt
```

Outcomes are closed: **PASS**, **WARN** (a human must look), **FAIL** (the document goes back to its author). Exit code 2 on any FAIL.

## Gates

- **G1, sums (deterministic):** computed total vs declared total. Difference 0 = PASS; within the tolerance *you* declare = WARN (rounding); above = FAIL.
- **G2, sources (deterministic):** each URL opens, each DOI resolves on doi.org. 404/410 = FAIL; blocked or timed out = WARN, a human opens it.
- **G3, review (human):** a named person checks that the sources say what the report claims and that the reasoning holds, then signs. Only after G1 and G2.

## Limits

- G2 proves a source **exists**, not that it **supports** the claim. That is G3.
- The press figures in `tests/deloitte_as_reported.csv` were not checked against the original report PDF.
- Tables must be exported to CSV; extraction from PDF is not part of this tool.
- v0.1, experimental. Feedback and failure cases welcome.

Part of the GYRO protocols. See also the [GYRO AI Image Editing Protocol](https://github.com/stevie1603-syn/gyro-ai-image-editing-protocol).

MIT License · GyroSystem AI
