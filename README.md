# Camera Shift Check

[![Tests](https://github.com/One-Million-Lines/camera-shift-check/actions/workflows/ci.yml/badge.svg)](https://github.com/One-Million-Lines/camera-shift-check/actions)

Industrial computer vision · camera station health · MIT · Python 3.10+

Detect changes to a fixed industrial inspection camera before they corrupt model predictions. Use an approved reference capture of a stationary target to measure translational displacement, illumination change, focus degradation and clipping.

## Quick start

```bash
python -m camera_shift_check demo --out output/demo
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

Open `output/demo/shift/index.html` for the measured displacement and image comparison. Other report folders cover healthy, dim, blur and glare scenarios. The examples are generated locally using actual pixel computations.

![Reference target with controlled translation](docs/shift/capture.png)

[Shift example report](docs/shift/index.html) · [Measurement contract](docs/contract.md) · [Related engineering projects](docs/portfolio.md)

## Use your own captures

Put a textured, fixed target in the inspection region and capture a known-good reference using the intended camera configuration. Acquire another image with unchanged target placement. Crop both images to the same region using a consistent process.

```bash
python -m pip install '.[images]'
camera-shift-check check reference.png current.png --policy examples/policy.json --out output/check
```

The standard-library core reads the generated P5 PGM format and writes PNG report previews. The optional Pillow extra supports PNG, JPEG and TIFF input. Both images must have identical dimensions.

## Measurements

| Check | Method |
| --- | --- |
| Translation | Zero-mean normalized cross-correlation across integer offsets |
| Match reliability | Best correlation, gap to a distinct alternative peak, search-boundary check |
| Illumination | Signed mean intensity difference on the aligned central region |
| Focus | Ratio of Laplacian variance to known-good target |
| Clipping | Change in near-black or near-white pixel fraction |

The local fixture contains a three-pixel horizontal and two-pixel vertical displacement, a dimmer capture, blur and synthetic glare. The report labels suspicious observations as REVIEW. A PASS means the configured checks passed for this capture.

```mermaid
flowchart LR
  A[Reference target] --> R[Registration]
  B[Current capture] --> R
  R --> H[Health metrics]
  H --> P[Policy checks]
  P --> C[Pass or review]
```

This reference-target method requires a fixed target and bounded shift, with no rotation or scale estimation. Blur, clipping, lighting and scene changes can influence registration and focus together. Use the report to investigate camera conditions. Calibrate thresholds with physical observations before relying on them for maintenance decisions.

## Integration

Camera health findings can accompany inspection events evaluated by [Inspection Gate](https://github.com/One-Million-Lines/inspection-gate). Record camera settings, reference ID and calibration version along with the result. Use a stable scene or fiducial during an idle or maintenance window when the production process permits.

## Calibration target image set

| Reference | Translated capture | Defocus | Overexposure |
| --- | --- | --- | --- |
| ![Reference](examples/synthetic_images/reference.png) | ![Translated capture](examples/synthetic_images/shifted.png) | ![Defocus](examples/synthetic_images/defocused.png) | ![Overexposure](examples/synthetic_images/overexposed.png) |

Six PNG frames represent a textured fixed calibration target and controlled acquisition changes. The manifest supplies expected decisions and a known five-pixel horizontal, minus three-pixel vertical shift. The test recovers that displacement and checks lighting, blur and clipping flags.

All images are deterministic, procedurally generated test fixtures with explicit expected results. They do not represent photographs of customer equipment. The images, manifest and generation script are committed to the repository.

```bash
python -m pip install -r requirements-test.txt
python -m camera_shift_check check examples/synthetic_images/reference.png examples/synthetic_images/shifted.png --policy examples/synthetic_images/policy.json --out output/calibration-check
python -m unittest discover -s tests -v
```

The source generator can be run with `python -m examples.generate_synthetic_images` from the repository root. Existing committed fixtures can be tested without regenerating them. See the manifest under `examples/synthetic_images/` for sample-level context and expected results.

## License

MIT. All demo images are procedurally generated. See [LICENSE](LICENSE).
