# Public radiograph research

NLM's 55-image contrast-enhanced frontal subset is distributed with lung masks.
Source: https://lhncbc.nlm.nih.gov/CHRB/CHRB-resources.html
Archive: https://data.lhncbc.nlm.nih.gov/public/chest-xray/indiana.zip
Reference: Xue et al., Cross Dataset Analysis of Domain Shift in CXR Lung Region Detection, Diagnostics (2023).

The strict public probe (run 48270474450) acquired 238,658,897 bytes, 462 entries and 340,255,156 declared expanded bytes. SHA-256: ebbeb9b01077839f2aed2925260ec8bd17a95416afcacfca5b775923a478387e. It decoded 55 of 110 image candidates. The follow-up run 48271821088 identified the remaining 55 as macOS archive sidecars, not masks or failed radiographs. All 55 genuine PNGs are grayscale and distinct by canonical display digest. The strict probe now excludes sidecars explicitly and requires zero unsupported image candidates.

The follow-up similarity study freezes this archive digest, inventories image modes, excludes identical display images, and retains only resized working arrays in memory. It compares seven controlled transformations with different-source image pairs. The split is made at source-image level before pair construction (60/20/20), not at pair level. No patient identifiers or patient-level grouping are inferred. BuildML uses explicit splits, train-only scaling and a logistic classifier. The hash-only threshold is selected on validation; thresholds 8 and 16 are additionally evaluated. No patient data, source files, feature rows, model weights or image previews are published; only aggregate results.

The original NLM Open-i corpus has independently visually assigned frontal/lateral labels: https://lhncbc.nlm.nih.gov/CHRB/CHRB-resources.html. These do not differentiate AP from PA. Full corpus acquisition and label joins are separate gates, and the Open-i FAQ was under maintenance when checked on 9 December 2026. Do not use filenames or assumed projections as clinical ground truth.

## First real-image results

Run 48271821088: source images 33/11/11, pair counts 759/132/132. On 132 test pairs (77 transformations of the same original and 55 different-image comparisons), the hash-only baseline at threshold 29 (selected on validation) correctly classified 128/132, versus 129/132 for BuildML logistic regression. At the current threshold 8, recall was 44/77 and no comparison image was flagged; at threshold 16 recall was 53/77, again with no comparison flags. The calibrated threshold 29 detected 75/77 and flagged 2/55 comparison pairs. BuildML test accuracy was 97.73%, macro-F1 0.9767 and ROC-AUC 0.9981. This small experiment cannot establish superiority, patient independence or clinical duplicate accuracy. Aspect difference is invariant for the controlled transformations and may make this experiment easier; ablation and grouped resampling are required before deployment.

## Open-i reports

Run 48272530124 acquired the official report archive (1,112,632 bytes, SHA-256 8fb6de7eec73d8c3665067ad4bb003ccd57f971ae316d2642e1627ac7268667a) and parsed all 3,955 XML reports without a parser failure. The initial label parser failed to recognise both public view-label CSVs. The canonical identifier parser now handles the optional CXR prefix; the subsequent successful real-data gate is recorded below.

The corrected real metadata gate (48272798958) reconciled 7,460 unique labelled image/report links. There were 3,863 recognised frontal labels and 3,688 lateral labels, four conflicting identities, 83 unlinked unambiguous labels, eight report-linked images without an unambiguous label, and no multiple-report links among 7,468 report-linked images. The 3,955 reports included 105 without image links, 530 without a populated findings section, and 34 without a populated impression section. These are structural observations, not confirmed clinical errors. The initial conservative technique extractor found no explicit technique/title fields in the XML schema; image captions are assessed separately as report-level descriptions, not independent per-image ground truth.

The later caption-aware acquisition run 48273897761 failed on an upstream RemoteDisconnected error despite both reference label files matching prior digests. The verified earlier reconciliation remains valid for its pinned source; the updated caption-specific comparison was subsequently verified in the retry recorded below. The downloader now retries transient failures at most three times. The strict data gate remains separate from software regression.

The caption-aware retry 48274390797 succeeded: 3,302 reports had consistent explicit caption view descriptions, 3,296 comparable sets, 2,715 exact, 570 partial and 11 disjoint agreements. Caption descriptions are report-level sets, not adjudicated per-image truth. The 400-image projection pilot 48274150203 is documented separately in [projection-pilot.md](projection-pilot.md).
