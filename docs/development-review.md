# Development review — foundation and review station

The main branch is intentionally unchanged. Development takes place on portfolio/research-workbench.

## First analytical review
Initial workflow 48268832879: 11 tests passed; all 13 controlled faults matched; 29 of 30 generated images decoded; four of five pydicom fixtures decoded, with one unsupported/non-image object. No clinical performance inference is supported. The second test run 48269591603 passed 17 unit tests including source-disjoint calibration, malformed manifests and stale decision identity checks.

## Second engineering review
Initial Playwright installation failed on ubuntu-latest (Ubuntu 26.04). Pinning Ubuntu 24.04 resolved installation. Browser verification then caught a missing HTML textarea name, so its value was not included in FormData. This is fixed and the browser test now asserts the actual response status. Pending successful regression.

## Third design review
The design uses a dark film-viewer surface, a triage queue, central image comparison and an evidence/decision panel. No remote fonts, images or analytics. A screenshot from a partially successful browser run is not final acceptance. Full keyboard, responsive and interaction regression plus visual inspection remain required.

## Remaining research scope
Public radiograph probe and BuildML experiment must be verified; credentialed MIMIC evaluation is not available. Paired real-image/report validation, trained view classification, multimodal fusion, active-learning experiments, scale testing and independent review labels are outstanding. No licence or release approval is implied.
