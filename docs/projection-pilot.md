# Public frontal/lateral view pilot

This experimental branch is separate from the review station while the full source download and model evaluation are unverified. The NLM reference files distinguish frontal and lateral only. AP/PA must not be inferred or represented as independently validated classes.

Select 200 report groups with one independently labelled image of each view per report. Split report groups before acquisition, 60/20/20. The source metadata digests are pinned; the original NLM PNG archive is streamed to temporary storage under a 2 GiB bound and hashed. Decode only selected images. Exclude entire groups for missing, unreadable, repeated archive IDs or identical byte/display images. Compare aspect-only, central-crop pooled intensity/edge, and combined BuildML logistic regressions. All preprocessing is fitted on training only. Report grouping is not verified patient grouping.

No raw records, source pixels, features or trained weights are published. The sample selection is not representative of all Open-i studies. This is an engineering research experiment, not clinical software.
