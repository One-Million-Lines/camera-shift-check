# Camera health measurement contract

The `check` command consumes two same-size grayscale images, a JSON policy and a destination directory. Use an immobile reference target with nonrepeating texture. Reference and capture should represent the same camera/fixture configuration. Avoid recalibrating the reference to a degraded image.

| Policy field | Meaning |
| --- | --- |
| search_px | Maximum absolute integer offset searched in each axis |
| sample_step | Pixel stride used for central-region matching |
| max_shift_px | Maximum accepted Euclidean translation magnitude |
| min_correlation | Minimum normalized similarity at the best offset |
| min_peak_margin | Minimum gap between best peak and strongest distinct peak |
| max_brightness_delta | Maximum absolute mean intensity difference, 0–255 scale |
| min_focus_ratio | Minimum current/reference Laplacian variance |
| max_clipping_increase | Maximum increase in near-saturated pixel fraction |

Matching uses a fixed reference interior with padding equal to search radius plus one pixel. Candidate offsets never access image coordinates outside the capture. Positive dx indicates content moved right, positive dy means down. A best match on the search boundary triggers review because the true displacement may exceed the search. Repeating or textureless targets may yield uncertain registration.

Focus and intensity are calculated at the chosen alignment, on the same sampled reference positions. These metrics are diagnostic when registration is uncertain. Near saturation is defined as ≤4 or ≥251. Metrics are measured in pixel/intensity units and are not calibrated displacement in millimeters.

Outputs: check.json, index.html, reference.png and capture.png. SHA-256 identifies the original input files and policy. The demo is deterministic. Exit 0 means pass, 1 means review, 2 means invocation or input error.

For production validation, use controlled camera displacement and lens/lighting perturbations, record a baseline of repeat healthy captures and measure nuisance alerts and detection repeatability. Estimate physical displacement only after calibration. Apply the policy under the equipment owner's maintenance and inspection workflow.
