# Portfolio release candidate — 9 December 2026

Executable revision: 623c5734469d7908bfb9703aaa36836f4397a1c7.
Screenshot evidence revision: 9f8476570d8bf37ed615580c5bd0b4037b7d8d6b. The intervening commit changes only the eight captures and manifest.

## Review 1 — analytical correctness and data boundaries

All six aggregate sections in research-results.json were independently compared against their successful workflow logs and source commit IDs. All 55 top-level aggregate fields (including nested contents) matched exactly, with no mismatches.

| Study | Executed run | Scope |
|---|---|---|
| Metadata | 48274390797 | 3,955 reports, 7,460 unique labelled links; 3,296 comparable caption sets |
| Similarity | 48271821088 | 55 source images, 1,023 pairs; 129/132 classifier versus 128/132 calibrated hash |
| Annotation | 48276081658 | Five paired source splits, identical budget of 56 labels; mean final macro-F1 0.9520 vs 0.9326 |
| Capacity | 48276436360 | 2,000 generated records, 1,999,000 possible pairs; exact exhaustive-oracle agreement |
| Projection | 48274150203 | 400 selected images from 200 report groups; 80 held-out images |
| Fusion | 48278089349 | 600 images from 300 additional report groups; 119/120 held-out correct |

The controlled corruption totals were independently recomputed: combined 384/384, metadata 294/384, image policy 192/384, no flags on the 96 unchanged controls. These are repeated corruptions of 96 eligible records, not 384 independent observations or adjudicated clinical errors. The selected threshold was 0.50 and no predictions abstained. The one test error was outside the eligible controlled cohort. Seven natural review conflicts are not confirmed errors. The original and follow-up projection populations differ by report group, not verified patient or institution. Near duplicate and cross-study exact identity independence are not established. No experimental model is deployed.

## Review 2 — engineering and reproducibility

Final regression 48281857884: 57 core tests passed, all 16 seeded flags matched, DICOM technical probe, calibration and browser checks passed, zero page errors or external browser requests. Optional ML contracts 48281614148 passed three tests; the ML contract files and research algorithms are unchanged on the executable revision. Strict public acquisition 48281857804 and synthetic BuildML experiment 48281857974 passed. The final capacity rerun 48282492568 passed with 2,000/2,000 files decoded, 1,999,000 possible pairs and exact oracle agreement. Observed timings: 1.645s full audit, 0.931s brute-force and 0.119s vectorised search, on generated 128x128 images only. Final regression rerun 48282492507 passed 57 core tests, 16/16 seeded flags and browser checks; strict source probe 48282492697 and BuildML rerun 48282492566 also passed.

The bounded decoder hashes and decodes the same byte snapshot, rejects mismatched extensions, unsupported colour, oversized inputs and absolute collection paths. Identical RGB channels are accepted as grayscale. Local review snapshots have a checked SHA-256 sidecar (accidental-change detection, not an authenticated signature); notes may be entered through an interactive non-echoed prompt. Rule version 1.3.0 requires regeneration of pre-release workspaces rather than silent migration. Optional ML tests are explicitly isolated from the core suite; the dependency-collection failure and stale RGB test were corrected. The malformed intermediate screenshot workflow was also corrected before final verification.

The browser serves only its generated synthetic dataset and aggregate research results. Private collection review remains a separate offline CLI, not an encryption, de-identification, access-control or regulatory compliance solution. No credentialed data have been acquired. Concurrent same-revision writer rejection has been tested; this is not a production multi-user security assessment.

## Review 3 — visual design, accessibility and documentation

Screenshot workflow 48281857800 passed and committed eight source-bound captures. All eight were visually inspected, and each PNG's SHA-256 and dimensions were independently recomputed from its repository bytes and matched the manifest. The review station and six-section research dossier retain their distinct charcoal/amber design. The mobile tables wrap within their viewport, the image containment fix is visible, and the research dossier exposes method limitations and run provenance. Four responsive widths (320/390/768/1440), keyboard skip navigation, controls, draft persistence, decision revisions, filtering, aggregate download and return navigation passed Chromium automation. The mobile dossier is long, and formal WCAG conformance, screen-reader and cross-browser testing have not been established.

## Score — portfolio research scope, not clinical readiness

| Category | Score / 4 | Deduction |
|---|---:|---|
| Analytical depth | 3.75 | Same-source generalisation and independent patient grouping not established; controls simulated |
| Software engineering | 3.75 | Bounded collection size, decoder scope and local-only security model |
| Practical usefulness | 3.50 | Real private review is CLI-only; experimental model not deployed |
| Visual design and usability | 3.50 | Mobile dossier length and no formal accessibility conformance |
| Documentation and reproducibility | 3.75 | Remote archive availability and no independent external replication |
| Total | 18.25 / 20 | Portfolio threshold met |

The score is an assistant assessment based on the executed evidence, not certification. On 9 December 2026 the owner approved the visual design, the proposed Apache-2.0 licence for original software and proceeding with the release. The licence is included; upstream software and source datasets retain their own terms. Do not use clinical, patient-level, adoption or human labour-saving claims. Final pull request head/base confirmation and merge are recorded in the pull request history.
