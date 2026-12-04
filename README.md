# INDUS-AD Devkit

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Devkit checks](https://github.com/gagandeepreehal/indus-ad-devkit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/gagandeepreehal/indus-ad-devkit/actions/workflows/ci.yml)
[![Release: v0.1.2 alpha prerelease](https://img.shields.io/badge/release-v0.1.2%20alpha%20prerelease-orange)](https://github.com/gagandeepreehal/indus-ad-devkit/releases/tag/v0.1.2)
![Platform: Linux and macOS](https://img.shields.io/badge/platform-Linux%20%7C%20macOS-lightgrey)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE.md)

Build nuScenes-compatible camera and GNSS subsets from Multicam or Sample, or select native Monocam and LiDAR files by recording.

## Quickstart

Use Python 3.12 on Linux or macOS. Request [INDUS-AD access on Hugging Face](https://huggingface.co/datasets/gagandeepreehal/indus-ad) before running the example.

```bash
git clone https://github.com/gagandeepreehal/indus-ad-devkit.git
cd indus-ad-devkit
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
hf auth login
cp examples/indus_ad_v21_config.json dataset_config.json
cp examples/indus_ad_annotations.jsonl annotations.jsonl
indus-ad build --config dataset_config.json
indus-ad validate --dataroot var/indus-ad-datasets/v1.0-trainval --version v1.0-trainval
indus-ad inspect --dataroot var/indus-ad-datasets/v1.0-trainval --version v1.0-trainval
```

The official nuScenes loader requires NumPy <2. The `dataset-devkit` command is also available for existing scripts.

## Source dataset

Join video, timing, calibration, GNSS, and sampled annotations by `recording_id`. See the [dataset guide](https://indusad.gagandeepreehal.com/docs/indus-ad.html) for release coverage and field tables.

![Six camera views from Bengaluru](docs/assets/indus-ad-surround-view.png)

[Image attribution](docs/assets/SOURCES.md) · [Dataset privacy and takedown](https://indusad.gagandeepreehal.com/docs/DATASET_PRIVACY_AND_TAKEDOWN.html)

## Choose a source

The Multicam example uses `source.revision: "main"`. The devkit records the resolved commit. Set a full commit SHA to reproduce a build.

| Release | Workflow |
| --- | --- |
| [Multicam](https://huggingface.co/datasets/gagandeepreehal/indus-ad) | Camera/GNSS export with [indus_ad_v21_config.json](examples/indus_ad_v21_config.json) |
| [Sample](https://huggingface.co/datasets/gagandeepreehal/indus-ad-sample) | Same export workflow. See the [Sample configuration changes](docs/indus-ad.md#build-from-sample). |
| [Monocam](https://huggingface.co/datasets/gagandeepreehal/indus-ad-monocam) | Native front-camera, GNSS, timing, and annotation files with `indus-ad fetch monocam` |
| [3D](https://huggingface.co/datasets/gagandeepreehal/indus-ad-3d) | Native LiDAR scan index, calibration and TARs with `indus-ad fetch lidar` |
| Original MCAP | [Existing MCAP configuration](examples/dataset_config.json) |

## Configure a subset

Set the recording IDs, camera lists, and scenario quotas in the example configuration. An empty rules list selects zero scenes. See [configuration](docs/configuration.md) and [annotation joins](docs/annotation-coverage.md).

## Native Monocam and LiDAR files

Plan a download by recording ID. The command reads the manifest and prints the resolved revision, paths, sizes, and checksums.

```bash
indus-ad fetch monocam --recording-id 009d166b357a1e29117a6d4c
indus-ad fetch lidar --recording-id 13-54-05.989-ef644bcba8d2e75a927420ae450726ee
```

Add `--cache-dir var/source-cache` to download and verify metadata. Add `--include-payloads` to also download the MP4 or native LiDAR TAR files.

## Output and validation

A successful build publishes `paths.output_dir/v1.0-trainval`:

```text
v1.0-trainval/
├── maps/
├── samples/
├── mz_extensions/
└── v1.0-trainval/       # official JSON tables
```

`mz_extensions/` contains provenance, selection and validity reports, and pseudo-label tables. Build into a new destination to change the output. The CLI emits JSON and exits with status `2` for configuration errors or `1` for build or validation failures.

## Python SDK

```python
from dataset_devkit import Dataset

dataset = Dataset("var/indus-ad-datasets/v1.0-trainval")
scene = dataset.table("scene")[0]
sample = dataset.scene_samples(scene["token"])[0]
front = dataset.camera(sample["token"], "CAM_FRONT")
pose = dataset.ego_pose(front["token"])

labels = dataset.camera_annotations(camera_name="cam_front")
if labels:
    print(labels[0].annotation.weather)
```

See the [SDK guide](docs/export.md#read-only-sdk) for annotation lookups, splits, and audit access.

## Documentation

| Guide | Contents |
| --- | --- |
| [Troubleshooting](docs/troubleshooting.md) | Access, supported Python, source-layout errors, selection and disk usage |
| [Annotation coverage](docs/annotation-coverage.md) | Sparse pseudo-label coverage and exact joins |
| [Integrated INDUS-AD](docs/indus-ad.md) | Annotation layers, joins, dense references, and companion GNSS |
| [Configuration](docs/configuration.md) | Sources, paths, sensors, and policies |
| [Extraction](docs/extraction.md) | Camera decoding, GNSS interpolation, and staging |
| [Timing and trimming](docs/timing-and-trimming.md) | Source clocks and how exports handle gaps |
| [Validity](docs/validity.md) | Quality rules, quarantine, and partial publication |
| [Scenes](docs/scenes.md) | Automatic, annotation-driven, and hybrid scenes |
| [Selection](docs/selection.md) | Features, filters, quotas, and splitting |
| [Export and SDK](docs/export.md) | Tables, extensions, validation, and publication |

## Development

```bash
python -m pip install -e '.[dev]'
pytest -q
ruff check src tests
mypy
python -m dataset_devkit.schema
git diff --exit-code schema/dataset_config.schema.json
python -m build --no-isolation
```

For a tiny offline decoded build:

```bash
python tools/decoded_fixture_smoke.py /tmp/dataset-devkit-fixture
```

The fixture destination must be absent; the script prints the published dataroot.

## Citation and license

Cite the dataset release and identify this devkit by repository URL and release tag or commit.

The devkit software uses the [MIT License](LICENSE.md). The source data and publisher preview images use [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See the [dataset card](https://huggingface.co/datasets/gagandeepreehal/indus-ad) for access and attribution.
