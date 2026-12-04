# nuScenes export and Dataset SDK

The build writes a read-only nuScenes dataroot at `paths.output_dir/v1.0-trainval`. Use a new destination for each build.

## Official layout

The exporter writes all tables expected by the official nuScenes loader under
`v1.0-trainval`: `category`, `attribute`, `visibility`, `instance`, `sensor`,
`calibrated_sensor`, `ego_pose`, `log`, `scene`, `sample`, `sample_data`,
`sample_annotation`, and `map`. Camera-backed tables contain real selected evidence. Unsupported
object, lidar, and radar tables are valid empty JSON arrays; human labels are never converted into
fabricated object annotations.

The map table contains a `compatibility_scaffold` entry and a 1×1 PNG for the official loader. Camera channels use normalized `CAM_*` names. Find the source-to-export channel mapping in `mz_extensions/recordings.json`.

Official timestamps are integer microseconds (`timestamp_ns // 1000`). The extensions retain source nanoseconds. Camera poses use the effective camera timestamp and rotations use normalized `(w, x, y, z)` quaternions.

| Extension | Contents |
| --- | --- |
| `source.json`, `recordings.json`, `config.json` | Source type, privacy classification, pose frame, recording fingerprints, and build settings |
| `gnss.json`, `validity.json` | Poses, validity observations, and per-recording and per-scene audits |
| `tags.json`, `annotations.json`, `split.json` | Computed tags, human annotations, and scene splits |
| `pipeline_audit.json` | Scene chronology, filter decisions, and scenario selections |
| `validation.json`, `content_manifest.json` | Validation results, file hashes, and root content hash |

Integrated INDUS-AD and decoded V2 use the `privacy_transformed` classification and `recording_local_enu_v1` pose frame. In `gnss.json`, `translation_xyz_m` supplies the official ego translation, and the global east/north values provide one-metre context. Original MCAP uses `restricted_raw` and Web Mercator poses. The devkit verifies release controls and file integrity.

## Final validation, manifest, and publication

Before publication, the build validates table and image references, sample order, poses, and splits. It then opens the dataset and a selected image using the official nuScenes loader. Empty selections fail publication.

`content_manifest.json` records the size and SHA-256 of each published file except the manifest itself. `root_sha256` hashes the sorted manifest entries. The validated dataroot is published atomically.

### Publication threat model and read-only contract

Keep the published dataroot immutable and use a trusted output directory. Run validation and inspection with the dataroot path.

```bash
indus-ad validate --dataroot DATASET --version v1.0-trainval
indus-ad inspect --dataroot DATASET --version v1.0-trainval
```

Inspection reports validated table and image counts, camera channels, splits, source metadata, and the root content hash.

## Read-only SDK

Integrated schema 2.1 output adds `mz_extensions/indus_ad/contract.json`,
`camera_annotations.parquet`, `gnss_annotations.parquet`, and `dense_assets.parquet`.
Its immutable SDK APIs are `camera_annotation(frame_id)`,
`camera_annotations(recording_id=..., camera_name=...)`,
`gnss_annotation(recording_id, window_index)`, `gnss_annotations(recording_id=...)`,
`dense_asset(frame_id, kind)`, and `indus_ad_contract()` (a defensive dictionary copy).
See [annotation output](indus-ad.md#annotation-output) for the file layout and join rules.

`Dataset(dataroot, version="v1.0-trainval")` accepts `str` or `Path`, loads every official table
and extension, and rejects malformed JSON, unsafe versions or filenames, missing tokens, and
duplicate tokens. Its stable methods are:

- `table(table_name)`, `get(table_name, token)`, and
  `field2token(table_name, field_name, query)`;
- `scene_samples(scene_token)` with cycle, endpoint, scene, and count checks;
- `camera(sample_token, "CAM_*")` and `ego_pose(sample_data_token)`;
- `validity(scene_token)`, `recording_validity(source_digest)`, `tags(scene_token)`, and
  `annotations(scene_token)`;
- `annotation_records()`, `annotation_matches()`, `annotation_windows()`,
  `annotation_scene_references()`, individual annotation resolvers, and
  `scene_annotation_evidence(scene_token)`;
- `split(scene_token)` and `scenes_in_split("train" | "test")`;
- `recordings()`, `source_metadata()`, `validation_report()`, and `pipeline_audit()`.

JSON table and extension accessors return defensive deep copies; integrated annotation accessors return immutable typed records.
