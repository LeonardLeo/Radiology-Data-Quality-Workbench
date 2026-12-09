# Public frontal/lateral view pilot

The pilot was executed on experimental revision 02d2ae0feff5fe10173e71b81d0301d27263dee6, workflow 48274150203. The reproducible protocol is now included in the development branch. The downloaded image archive is additionally locked to its observed digest. No model is deployed in the review station. The NLM reference files distinguish frontal and lateral only. AP/PA must not be inferred or represented as independently validated classes.

Select 200 report groups with one independently labelled image of each view per report. Split report groups before acquisition, 60/20/20. The source metadata digests are pinned; the original NLM PNG archive is streamed to temporary storage under a 2 GiB bound and hashed. Decode only selected images. Exclude entire groups for missing, unreadable, repeated archive IDs or identical byte/display images. Compare aspect-only, central-crop pooled intensity/edge, and combined BuildML logistic regressions. All preprocessing is fitted on training only. Report grouping is not verified patient grouping.

No raw records, source pixels, features or trained weights are published. The sample selection is not representative of all Open-i studies. This is an engineering research experiment, not clinical software.

## Executed result

The 1,360,814,128-byte archive SHA-256 is baf3abfe19ba5d58efe69002aed1e71aa2e6d5efb3238db9adcac210ad44bdf2. All 400 selected RGB PNGs decoded and were converted to grayscale for features. 120/40/40 report groups yielded 240/80/80 images. No groups were excluded by byte/display identity checks. Aspect-only validation/test accuracy: 72.5%/77.5%. Pixel/edge and combined models: 100% on both holdouts. This is an exploratory single-archive result on a balanced paired-report subset, not patient-disjoint clinical validation. Acquisition and view-related shortcuts, near duplicates and generalisation across institutions remain unresolved.
