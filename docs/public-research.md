# Public radiograph research

NLM's 55-image contrast-enhanced frontal subset is distributed with lung masks.
Source: https://lhncbc.nlm.nih.gov/CHRB/CHRB-resources.html
Archive: https://data.lhncbc.nlm.nih.gov/public/chest-xray/indiana.zip
Reference: Xue et al., Cross Dataset Analysis of Domain Shift in CXR Lung Region Detection, Diagnostics (2023).

The strict public probe (run 48270474450) acquired 238,658,897 bytes, 462 entries and 340,255,156 declared expanded bytes. SHA-256: ebbeb9b01077839f2aed2925260ec8bd17a95416afcacfca5b775923a478387e. It decoded 55 of 110 image candidates. The other 55 were unsupported by the grayscale decoder; their exact role must be verified before treating them as failures.

The follow-up similarity study freezes this archive digest, inventories image modes, excludes identical display images, and retains only resized working arrays in memory. It compares seven controlled transformations with different-source image pairs. The split is made at source-image level before pair construction (60/20/20), not at pair level. No patient identifiers or patient-level grouping are inferred. BuildML uses explicit splits, train-only scaling and a logistic classifier. The hash-only threshold is selected on validation; thresholds 8 and 16 are additionally evaluated. No patient data, source files, feature rows, model weights or image previews are published; only aggregate results.

The original NLM Open-i corpus has independently visually assigned frontal/lateral labels: https://lhncbc.nlm.nih.gov/CHRB/CHRB-resources.html. These do not differentiate AP from PA. Full corpus acquisition and label joins are separate gates, and the Open-i FAQ was under maintenance when checked on 9 December 2026. Do not use filenames or assumed projections as clinical ground truth.
