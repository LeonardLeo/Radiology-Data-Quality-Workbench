# Validation protocol

## Controlled fault key
Thirty deterministic abstract patterns exercise file-level faults, report-link inconsistencies and duplicate pairs. A separate list identifies intentionally injected rule/record combinations. A hit is an exact rule and record-set match. Unseeded observations are not adjudicated false positives; they remain candidates for review.

## Similarity threshold study
Use 40 original patterns for calibration and another 40 disjoint originals for evaluation. Five transformations per original (JPEG encoding, brightness, blur, resize, translation) create 200 related pairs in each population. All 780 unordered pairs of distinct originals serve as unrelated comparisons. Candidate thresholds range 0–16 bits. Select the best calibration recall minus false positive rate (lower threshold breaks ties). Evaluate both the selected and the fixed workbench threshold of eight on the untouched population.

This is an engineering stress test, not a representative clinical validation. Unrelated random geometric patterns are relatively easy negatives. A future real-image study must include different studies with similar anatomy, acquisition and device settings, plus manual adjudication of candidate pairs.

## BuildML
The optional pinned BuildML experiment compares four interpretable image pair features with a simple hash-distance threshold. Each of train, validation and test has 36 different original pattern seeds. Related pairs are created within each source population; unrelated pairs never cross partitions. The input features contain no source identity or seeded rule label. Use BuildML's explicit split, train-only scaling and a logistic classifier. The baseline threshold is selected on validation and scored once on test. Report both models without claiming an improvement in advance.

This is an initial image-feature experiment. It does not implement or validate a trained AP/PA/lateral classifier, full image/report multimodal fusion or active learning.

## Public technical data
The bundled pydicom test files exercise real DICOM decoder paths. The optional NLM archive probe reports source hash, size, candidate and decoder counts and dimensions only. It excludes explicitly named mask paths, never extracts arbitrary archive paths, and does not save clinical previews or distribute source files. NLM advertises 55 frontal radiographs with masks; the exact archive layout and image mode must be reconciled against this count before using it as a research cohort.

## Review and release
The public UI serves only generated synthetic runs on loopback and stores local review notes. Browser validation covers selection, comparisons, transformations, draft preservation, decisions and revision persistence, empty states, download, widths and keyboard navigation. These checks are not formal accessibility certification. Independently inspect actual captures before claiming visual acceptance.
