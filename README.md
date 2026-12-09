# Radiology Data Quality Workbench

Medical imaging collections bring together image files, study metadata and associated reports. Missing links, inconsistent view labels, unsupported encodings and repeated images can undermine research before model training begins.

This workbench checks these problems and provides a review queue with evidence for each flag. It separates automated observations from human decisions.

## Run the synthetic demonstration

Requires Python 3.11 or 3.12.

```sh
python -m pip install -r requirements.txt
python -m radiology_qc.demo
python -m radiology_qc.server
```

Open http://127.0.0.1:8000. The demonstration generates abstract geometric images, not patient radiographs. Its fault key is separate from the audit engine. Review notes stay in a local SQLite journal.

## Research checks

- Bounded decoding of single-frame, uncompressed grayscale DICOM and PNG/JPEG images, including RGB images whose three channels are identical. True colour and mismatched extensions are rejected.
- File-byte and normalised-display hashes, plus 128-bit perceptual similarity.
- Explicit image/report study and view consistency; conservative extraction from current-exam technique sections, missing reports and selected DICOM attributes.
- Exact and normalised duplicate leakage across explicitly declared train/validation/test partitions.
- Display variation, resolution and edge-response screening.
- Prioritised evidence and persistent review decisions.

Display normalisation is a research preview, not a diagnostic rendering or a substitute for DICOM windowing. Similarity and image statistics are screening heuristics, not proof of duplication, poor acquisition or pathology. Explicit report metadata checks do not infer radiological findings.

## Review station

![Synthetic duplicate inspection](docs/screenshots/duplicate-inspection.png)

[Partition overlap](docs/screenshots/partition-overlap.png) · [Report technique](docs/screenshots/report-technique.png) · [Mobile review](docs/screenshots/station-390.png) · [Capture provenance](docs/screenshots/manifest.json)

## Validation

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m radiology_qc.public_probe
```

The public probe exercises locally bundled third-party DICOM technical fixtures and reports aggregate decoder coverage. The synthetic evaluation measures agreement with a controlled fault key; unseeded flags are not independently adjudicated false positives.

For a locally authorised collection, prepare a manifest in its root with the same structure as the generated manifest and run:

```sh
python -m radiology_qc.local_audit /path/to/collection --confirm-local-authorisation
```

This prints aggregate counts only. Do not submit patient data, MIMIC records or review notes to this repository or external services. The local audit accepts at most 2,000 records (100,000 finding limit) per invocation; a complete clinical-corpus validation and credentialed dataset adapters are future work. The search is exhaustive, not approximate; excessive finding counts abort rather than silently truncate.

[Scope, validation gates and data sources](docs/PROJECT_PLAN.md)

## Similarity experiments

```sh
python -m radiology_qc.calibrate
python -m pip install -r requirements-ml.txt
python -m radiology_qc.ml_experiment
```

The first experiment varies a perceptual distance threshold on source-disjoint geometric image populations. The second compares a BuildML classifier using four image-pair features with a hash-only baseline. Both are synthetic experiments; they do not validate clinical image duplication or diagnose image findings. See [validation protocol](docs/validation-protocol.md).

## Public-data experiments

Open the **Research evidence** page in the local workbench to inspect the frozen aggregate results, source-run links, comparison curves and limitations. No source records are served.

The source-locked Indiana subset contains 55 distinct grayscale radiographs. The larger public Open-i metadata reconciliation links 7,460 images to reports and independent frontal/lateral reference labels. Aggregate results, caveats and source hashes are in [public research](docs/public-research.md).

The public reference labels do not independently differentiate AP from PA. A 400-image frontal/lateral pilot used report-group-separated partitions and compared aspect, pixel/edge and combined BuildML classifiers. See [projection protocol and limitations](docs/projection-pilot.md). The model is not deployed in the review station. A follow-up independent sklearn implementation on 600 further images (300 new report groups) correctly classified 119/120 held-out images. Combining image and metadata evidence flagged 384/384 injected faults across four scenarios, compared with 294/384 metadata-only and 192/384 image-policy flags. These are controlled corruptions of 96 caption-compatible records, not adjudicated clinical errors. See [multimodal study](docs/fusion-study.md).

## Authorised local collection review

The browser demonstration remains synthetic-only. For a collection you are authorised to handle, the offline CLI can create a private review workspace, list candidate discrepancies, inspect technical evidence and record revisioned dispositions. It never starts a web server or copies source images or report bodies.

```sh
python -m radiology_qc.local_review --confirm-local-authorisation init /authorised/collection /private/review-workspace
python -m radiology_qc.local_review --confirm-local-authorisation list /private/review-workspace --status pending --limit 20
python -m radiology_qc.local_review --confirm-local-authorisation inspect /private/review-workspace FINDING_ID
python -m radiology_qc.local_review --confirm-local-authorisation decide /private/review-workspace FINDING_ID --revision 0 --decision defer
python -m radiology_qc.local_review --confirm-local-authorisation summary /private/review-workspace
```

Use only an approved local environment and a private directory outside Git checkouts. Record identifiers, file fingerprints and reviewer notes in this workspace can still be sensitive. The CLI is not a de-identification, encryption, access-control or compliance solution. Do not upload the workspace or its output to GitHub, AI services, public CI or other unauthorised destinations. See [local review protocol](docs/local-review.md).

[Research evidence screenshot](docs/screenshots/research-1440.png) · [Mobile research evidence](docs/screenshots/research-390.png)

[Budget-matched annotation protocol](docs/annotation-study.md) · [Public research evidence](docs/public-research.md)

The lightweight application test suite runs with requirements-dev.txt. To test the optional research contracts, also install requirements-ml.txt and run `python -m pytest -q tests_ml`.

## Licence and source terms

The original software is licensed under [Apache License 2.0](LICENSE). Third-party software, data, images and reports retain their own licences and conditions. See [source attribution and reuse boundaries](docs/source-attribution.md). No rights to redistribute third-party radiographs or reports are granted by this repository.
