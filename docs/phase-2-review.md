# Phase 2 development review

## Analytical correctness

The public NLM subset is source-locked, 55 distinct grayscale radiographs; 55 AppleDouble/macOS sidecars are not image decoding failures. The real similarity experiment uses 33/11/11 source images and 759/132/132 pairs. BuildML logistic regression classifies 129/132 test pairs correctly; validation-selected Hamming threshold 29 classifies 128/132. Original threshold 8 detects 44/77 related pairs; threshold 16 detects 53/77. The application default remains 8. Different-source pairs are assumed negative, patient disjointness is not established, and aspect ratio is invariant for the transformations. This is a controlled engineering experiment on real images, not a clinical duplicate validation.

The audit adds conservative current-exam technique extraction (abstains on ambiguous/historical clauses), structured view contradictions and exact/display duplicate cross-partition checks. Seeded synthetic fixture increases from 13 to 16 flags, all matched in run 48271724861. Exhaustive vectorised candidate search was compared with a brute-force oracle. 2,000-record and 100,000-finding budgets are explicit; no truncated successful output.

## Engineering

Run 48272118047: 32 tests passed, 16/16 seeded flags, all browser checks passed, including priority, next awaiting review, partition and report-technique evidence, journal persistence, export, draft preservation, four viewport widths and keyboard skip. Review state and history now load from a single transaction; the journal returns its own committed revision. Further full-corpus and concurrent write stress testing remain required.

## Research data and design

Open-i XML acquisition succeeded: 3,955 parsed reports, no failed XML. First independent projection-label parser failed the join; revised identifier normalisation must be independently verified. The available reference labels distinguish frontal and lateral, not AP versus PA. No restricted MIMIC data were accessed. No full trained view classifier or clinical multimodal model is claimed.

The new workbench preserves the existing dark film-viewer design and adds a review progress strip, priority filter, next-review navigation, cross-partition evidence and report-technique metadata. Browser screenshots are generated from synthetic fixtures only; visually inspect the committed captures before acceptance.

## Release gate

Draft PR remains open. Main remains unchanged. No licence or formal accessibility certification selected. A genuine score of 18/20 and user acceptance remain mandatory.

## Additional review

The public similarity workflow passed (48271821088), the strict Open-i metadata workflow passed (48272798958), and the updated reviewer regression (48273898079) passed 35 tests and 16/16 injected flags. The later report acquisition was interrupted by an upstream disconnect. The public metadata results remain source-specific, not a claim of continuous availability. The screenshot review identified excess single-image height, narrow metadata wrapping and an intrinsic image overflow introduced by fixed-height sizing. Responsive jump navigation and containment tests address these; fresh capture inspection remains required. The separate portfolio/projection-pilot branch contains the bounded real-image experiment, not yet accepted into the review station. No patient-disjoint, clinical classification or formal accessibility claim is made.
