# Phase 3 quality assessment — 9 December 2026

The project is a research data-quality workbench. A portfolio release is not a clinical release, and the criteria must not be conflated.

## Analytical verification

- Caption-aware NLM metadata run 48274390797: 3,955 parsed reports, 7,460 uniquely linked reference-labelled images, 3,296 comparable caption view sets (2,715 exact / 570 partial / 11 disjoint). These are report-level sets, not independently adjudicated error labels.
- Real-image similarity run 48271821088: 55 distinct source images, 1,023 pairs, source-image-separated partitions. Calibrated hash 128/132 vs BuildML 129/132 test correct. Aspect-preserving transforms create a possible shortcut; no superiority claim.
- Active-learning run 48276081658: five source-image splits, eight initial labels plus 48 queries per policy, five features excluding aspect difference. Final mean test macro-F1 0.95197 margin vs 0.93257 random, four wins and one loss. Simulated labels, dependent repeated splits, no statistical significance or human labour claim.
- Projection pilot run 48274150203: 400/400 decoded, 200 report groups split 120/40/40, 80 held-out images. Aspect-only accuracy 77.5%, pixel/edge and combined accuracy 100%. The original source archive is now pinned. Patient-level grouping, near duplicates, acquisition shortcuts and external clinical generalisation remain unresolved. No model deployed.
- Multi-source evidence triage excludes a mismatched study's report, supports multi-view descriptions and explicit optional prediction abstention. The further real-data experiment (branch portfolio/consistency-research, run 48278089349) is separate and not yet verified.

## Engineering verification

- Capacity run 48276436360: 2,000 decoded generated 128x128 images; 1,999,000 possible pairs; exhaustive oracle match; exactly two seeded observations. One runner measured 2.165s full audit, 1.276s brute-force pair scan, 0.147s vectorised scan. No extrapolation to medical-image throughput.
- Regression run 48277784638: 53 tests, 16/16 seeded flags, browser interaction checks across four widths, research dossier and aggregate download, no external requests or page errors.
- Offline authorised review tests cover workspace boundaries, revision conflicts, 8 concurrent same-revision writers (one successful), wrong-report exclusion and no source body/preview export. The private workspace is not a compliance or encryption solution; no credentialed MIMIC data accessed.
- Browser review server remains synthetic-only, with an aggregate research dossier; private review operates offline through the separate CLI.

## Visual and documentation verification

- Source-bound captures from workflow 48277784714: eight committed PNGs, manifest records their SHA-256 hashes, dimensions and executable source revision.
- The contained single-image view was checked visually after its sizing correction. Research dossier desktop and mobile captures were inspected before the projection addition; the projection-inclusive desktop dossier was also inspected. The final mobile capture and complete visual acceptance still require review.
- Public aggregate snapshot contains exact results from successful workflow logs with run IDs, source revisions and archive hashes. Snapshot reconciliation tests passed. The README links the research methodology and private review instructions.

## Provisional score

| Category | Score / 4 |
|---|---:|
| Analytical depth | 3.50 |
| Software engineering | 3.75 |
| Practical usefulness | 3.50 |
| Visual design and usability | 3.50 |
| Documentation and reproducibility | 3.50 |
| Total | 17.75 / 20 |

Do not credit the unverified fresh-group experiment. Final acceptance requires successful experimental evaluation (or transparent disposition if the result is negative), an independent full review of final screenshots and regression, licence decision and user visual acceptance. No clinical performance, formal accessibility certification or production security claim. Main remains unchanged.
