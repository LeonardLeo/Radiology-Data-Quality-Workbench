# Budget-matched annotation experiment

Research question: does uncertainty-based selection achieve better classification quality than random selection for a fixed label budget?

Use the same pinned 55-image frontal subset as the real similarity study, five fixed source-image splits (seeds 17, 31, 53, 79, 101), and identical initial labels within each paired strategy trial. Exclude aspect difference because the earlier controlled transformations preserved it by construction. All preprocessing sees only training-pool features, including unlabelled features. The label budget is eight initial labelled pairs (four per class) plus 48 queried pairs in batches of eight. Mask all other training labels. Both strategies use the same BuildML logistic active learner and label/refit API; only selection differs (margin query versus random sample without replacement).

Report macro-F1 at each budget on validation and score test once per fixed final budget. No selection on test, no claim of statistical significance from dependent repeated splits, no estimated human labour savings. The simulated oracle knows whether a transformation originated from the same source; different-image comparisons are presumed negatives, not manually verified. The initial stratified seed is an explicitly idealised starting condition. This is a small real-image engineering study, not clinical validation.

No raw images, labels, feature rows, trained weights or record identifiers are exported.
