# Annotation coverage and exact joins

Check how many labeled frames the selected camera and recording have in the [per-stream coverage table](https://huggingface.co/datasets/gagandeepreehal/indus-ad/blob/main/collateral/annotation-coverage.csv).

## Reproduce the source coverage audit

After installing the devkit and authenticating with an approved Hugging Face account:

```bash
python tools/audit_indus_ad_coverage.py \
  --repo-id gagandeepreehal/indus-ad \
  --revision main \
  --cache-dir var/coverage-cache \
  --output-dir var/coverage-report
```

The output directory must be absent. The command verifies controls and writes
`annotation-coverage.csv` (one row per available recording-camera stream) and
`annotation-coverage.json` (summary, checks and input hashes). It does not acquire
videos, recording-level sensor tables, or dense archives.

## Read a real source label

This example reads the sampled-label table directly, independently of export
sampling. It requires accepted gated access and reads the current release:

```python
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download

path = hf_hub_download(
    repo_id="gagandeepreehal/indus-ad",
    repo_type="dataset",
    revision="main",
    filename="data/viewer/camera-annotations/part-00000.parquet",
)
rows = pq.ParquetFile(path).read().to_pylist()
row = next(item for item in rows if item["camera_name"] == "cam_front")
print({key: row[key] for key in (
    "recording_id", "camera_name", "frame_id", "frame_index",
    "recording_offset_ns", "weather_label", "depth_p50",
)})
```

## Coverage after building a subset

The devkit joins labels to **actual selected camera frames** using exact recording,
camera and recording-relative timestamp identity. Downsampling can leave an export with zero matches even when the source has labels.

```python
from dataset_devkit import Dataset

dataset = Dataset("DATASET")
contract = dataset.indus_ad_contract()
print(contract["join_audit"])
labels = dataset.camera_annotations(camera_name="cam_front")
print("Joined front-camera labels:", len(labels))
if labels:
    label = labels[0]
    print(label.frame_id, label.annotation.weather)
    print(dataset.dense_asset(label.frame_id, "semantic"))
else:
    print("No front-camera labels matched the selected frames; inspect join_audit.")
```

The contract records available/joined camera labels and dense references for each
selected recording. Inspect those counts before using an export as supervision.
