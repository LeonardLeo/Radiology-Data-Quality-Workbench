# Research scope and acceptance

This is the fifth project in the portfolio research programme. The product is a research-data review tool, not diagnostic software. Maintain a separate branch until human visual acceptance and the 18/20 quality threshold.

## Five development rounds

1. Collection contract, bounded DICOM/PNG/JPEG decoding, deterministic synthetic data and independent seeded fault key.
2. Duplicate analysis, explicit report linkage, image metrics, DICOM header checks, calibration on separate samples; distinguish flags from findings confirmed by reviewers.
3. Review station, side-by-side comparison, decision persistence, keyboard/mobile operation, export and evidence.
4. Real public research-data validation, restricted-data local adapter, BuildML integration only where a verified API serves a defensible task; view model, multimodal fusion and active learning evaluated on independent splits.
5. Regression, accessibility, provenance, independent analytical review, screenshots and reproducible release.

Three quality reviews: analytical correctness and data boundaries; engineering/security/reproducibility; design/accessibility and documentation. Five categories scored out of four: analytical depth, engineering, practical usefulness, visual quality, and documentation. No score inflation or clinical claims. A human must approve the final design.

## Data boundaries

- Synthetic geometric phantoms are deliberately non-anatomical. Seeded flags test plumbing and controlled failure modes, not clinical performance.
- Pydicom technical fixtures are decoded locally for format coverage, not copied into the repository or exposed in the UI. See https://github.com/pydicom/pydicom-data.
- NLM provides a public 55-image frontal chest radiograph subset with lung masks: https://lhncbc.nlm.nih.gov/LHC-downloads/dataset.html. Review the collection-specific terms before acquiring it; no redistribution presumed.
- MIMIC-CXR DICOM and MIMIC-CXR-JPG are credentialed. Only authorised researchers may obtain and process them in their compliant local environment. Never upload records, images, reports or derived record-level outputs to GitHub, external AI services or public CI. https://physionet.org/content/mimic-cxr/2.1.0/ and https://www.physionet.org/news/post/llm-responsible-use/.
- Local audit command outputs aggregate counts, not source text, images, identifiers or findings. This is not a de-identification system; its input must already be authorised. No report text is used for disease inference.
- Public research experiments and BuildML integration have been executed; their scope and limitations are documented in the research dossier. No credentialed dataset has been accessed.
