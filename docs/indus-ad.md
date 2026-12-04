# Integrated INDUS-AD workflow

Start with the [README quickstart](../README.md#quickstart) and [schema 2.1 example](../examples/indus_ad_v21_config.json). For a front-only export from Multicam or Sample, set both `source.cameras` and `frame_validity.required_cameras` to `["cam_front"]`. Add `cam_front_tilted` to include the tilted camera. The separate Monocam release uses [native download](../README.md#native-monocam-and-lidar-files).

## Build from Sample

Copy the example configuration to a fresh working directory. Change `source.repo_id` to
`gagandeepreehal/indus-ad-sample` and set `source.recording_ids` to
`["15-04-30.906-aaa83e5e82fabb1caa4d8a3aff0bb0b7"]`. Request access to the
Sample repo, then use the same build, validate, and inspect commands.

## Calibration and timing

The adapter uses the corrected camera matrices. It converts the left-handed front-reference frame to export ego axes (X forward, Y left, Z up) and translations to metres. The `resize` policy scales intrinsics and preserves distortion coefficients. [Camera extrinsics](https://indusad.gagandeepreehal.com/docs/CAMERA_EXTRINSICS.html)

See [camera and GNSS timing](timing-and-trimming.md) for the time fields and gap rules. Poses and motion features use recording-local ENU coordinates.

## Annotation output

Camera labels join selected sample data by exact recording ID, camera channel, and
recording-relative nanoseconds. Dense references also retain frame index and frame
ID. GNSS windows use recording-relative bounds. See [annotation coverage](annotation-coverage.md)
for the per-stream coverage table, a source-label example, and export join auditing.

Model outputs are machine-generated weak pseudo-labels. Human scene labels remain
in `mz_extensions/annotations.json`; official `sample_annotation.json` is empty.
The integrated export adds:

```text
mz_extensions/indus_ad/contract.json
mz_extensions/indus_ad/camera_annotations.parquet
mz_extensions/indus_ad/gnss_annotations.parquet
mz_extensions/indus_ad/dense_assets.parquet
```

Parquet has fixed schemas and deterministic row ordering. The contract binds the
source revision, annotation schema digest, selected layers, counts, and join audit.
Final publication includes these files in the content manifest.

See [SDK methods](export.md#read-only-sdk) for querying these files. Dense semantic and depth payloads default to `none`. Set `selected_frames` and include `camera_scalar` in `annotation_layers` to materialize selected members. This can require downloading whole archives. Scalar image-quality fields remain available when semantic fractions are disabled.

## Companion GNSS labels

Optional GNSS scenario labels use `annotation_layers: [..., "gnss_scenarios"]`
and `gnss_annotation_source` together. The companion declares its own `repo_id`,
immutable `revision`, `contract: "indus_ad_gnss_annotations_v1"`, and
`expected_source_revision` equal to the integrated dataset revision. Its Parquet
files below `data/` must follow the exact companion schema. The adapter verifies
their source revision, recording ownership, relative bounds, and unique window
identities against the selected sensor recording. A production companion release
is not configured in the example.
