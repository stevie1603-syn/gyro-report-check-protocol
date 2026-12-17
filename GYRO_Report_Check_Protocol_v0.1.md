# GYRO Report Check Protocol v0.1

**A report produced with AI does not leave until a machine has redone the sums, a machine has opened the sources, and a named person has signed.**

Written with the template of the *GYRO General Guide to Creating Protocols v0.1*.

```yaml
protocol:
  name: GYRO Report Check Protocol
  version: 0.1
  domain: reports, studies and documents with tables and citations, written or proofread with AI
  purpose: stop a document from leaving with totals that don't add up or sources that don't exist

objects:
  original: the draft report, read-only
  reference: tables exported to CSV (group,label,value,kind) + list of cited sources (URL or DOI)
  output: JSON gate reports + signed G3 verdict

invariants:
  - id: I1
    statement: every declared total equals the sum of its rows (within a tolerance declared by the user)
    verified_by: G1
  - id: I2
    statement: every cited source exists and opens
    verified_by: G2

tools:
  - id: T1
    does: recomputes every total and compares it with the declared one
    command: python gyro_report_check.py sums TABLE.csv --tolerance T
  - id: T2
    does: opens every URL, resolves every DOI through doi.org
    command: python gyro_report_check.py sources SOURCES.txt

cycle:
  - {step: 1, name: freeze draft, actor: human, produces: draft hash, tables CSV, sources list}
  - {step: 2, name: sums, actor: tool, produces: G1 report}
  - {step: 3, name: sources, actor: tool, produces: G2 report}
  - {step: 4, name: review and sign, actor: human, produces: G3 verdict with name}

gates:
  - {id: G1, after_step: 2, type: deterministic, check: computed total vs declared total,
     pass: "difference = 0", warn: "0 < difference <= tolerance (rounding, human accepts it)",
     fail: "difference > tolerance", on_fail: return_to_step 1 (author fixes the table)}
  - {id: G2, after_step: 3, type: deterministic, check: each source resolves,
     pass: "HTTP 200-399", warn: "not verifiable automatically (blocked, timeout): human opens it",
     fail: "HTTP 404/410: source does not exist", on_fail: return_to_step 1 (author fixes the citation)}
  - {id: G3, after_step: 4, type: human, check: the sources say what the report claims; the reasoning holds,
     pass: signed, warn: signed with notes, fail: rejected, on_fail: return_to_step 1}

evidence: [sha256 of draft, sha256 of tables CSV, sha256 of sources list,
           G1 report, G2 report, G3 verdict with name and date]

human_surface:
  decisions: [accept rounding WARNs (G1), open sources G2 could not verify, sign or reject (G3)]
  views: [table: computed vs declared totals, log: source status, approve_reject]
  alerts: [any G1 FAIL, any G2 FAIL]

test_cases:
  - {name: must_pass.csv, expected: PASS}
  - {name: rounding_warn.csv with tolerance 0.1, expected: WARN}
  - {name: deloitte_as_reported.csv, expected: FAIL}
  - {name: bad_input.csv (non-numeric value), expected: FAIL}
  - {name: sources_example.txt (one real DOI, one fabricated), expected: FAIL}
```

## Rules

- **G3 never runs before G1 and G2 pass.** The human does not redo sums: a machine does that, every time.
- **G2 PASS proves a source exists, not that it supports the claim.** That is G3's job.
- **The tolerance is declared by the user**, never guessed by the tool or by an AI.
- **An AI must not act as G1 or G2.** Proofreading AI output with AI is not a check.

## The case behind it

A consulting firm's A$166,000 cost-benefit study on merging three Western Australian universities was published with fabricated references and cost totals that did not match their own components. As reported by Guardian Australia, in one table A$514m + A$145m was published as A$399m instead of A$659m; in another, A$396m + A$116m was published as A$823m instead of A$512m.

`tests/deloitte_as_reported.csv` contains those figures as reported in the press (not checked against the original PDF). G1 fails both in milliseconds.
