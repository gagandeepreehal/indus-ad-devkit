# Configuration

`dataset_config.json` is validated by the strict, versioned Pydantic `GlobalConfig` model. Schema
`"1.0"` is the legacy MCAP form, schema `"2.0"` selects decoded V2, and schema `"2.1"`
selects integrated INDUS-AD. Unknown keys are rejected. Relative paths resolve from
the directory containing the configuration file.

For integrated INDUS-AD with annotations, start with
[`examples/indus_ad_v21_config.json`](../examples/indus_ad_v21_config.json) and
[the integrated workflow](indus-ad.md). The MCAP example is
[`examples/dataset_config.json`](../examples/dataset_config.json), with placeholder repository
and revision values. Use the [generated configuration schema](../schema/dataset_config.schema.json)
for editor and CI checks.

## Hugging Face sources

For integrated Multicam, `source.revision` defaults to `main`. The Devkit resolves it to a
full commit SHA once per build and uses the resolved commit for downloads and provenance.
Supply a full lowercase 40-character SHA to reproduce a build against a specific release.

Original MCAP remains available through schema `"1.0"`:

```json
{
  "schema_version": "1.0",
  "huggingface": {
    "repo_id": "owner/dataset",
    "revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest_path": "manifest.jsonl"
  },
  "topics": {"camera": "rec_cameras", "gnss": "gnss"}
}
```

- `repo_id` is exactly `owner/name`.
- `revision` is a full lowercase 40-character commit SHA. Branches and tags are rejected.
- `manifest_path` is a normalized relative POSIX path without traversal, backslashes, query
  strings, fragments, or percent encoding.

`mcap_hf` and schema `"1.0"` MCAP configurations are always classified `restricted_raw`. Gating or
private repository access does not make their camera data anonymous. Private repositories use the
standard `huggingface_hub` login or environment. Do not add a token to the configuration.
Credential-shaped keys and values are rejected before model validation.

## Legacy decoded V2 configuration

Schema `2.0` reads decoded V2 at a pinned commit. It verifies release metadata and downloads the selected artifacts by catalog size and SHA-256. A failed verification stops the build.

## MCAP compatibility

Strict source-schema validation is the default. A release containing one of the observed legacy
schema variants can enable only the required compatibility paths:

```json
{
  "mcap_compatibility": {
    "compatible_gnss_numeric_types": true,
    "allow_gnss_rec_timestamp_log_time_fallback": true,
    "allow_native_camera_calibration_resolution": true,
    "allow_camera_timestamp_batch_fallback": true
  }
}
```

- `compatible_gnss_numeric_types` accepts required GNSS numeric fields encoded as protobuf
  `float` or `double` instead of requiring `double` exactly.
- `allow_gnss_rec_timestamp_log_time_fallback` uses the MCAP record `log_time` only when a GNSS
  message omits `rec_timestamp`, and records the substitution in `raw_identifiers`.
- `allow_native_camera_calibration_resolution` accepts positive, same-aspect-ratio intrinsic
  dimensions and scales the intrinsic matrix into the camera batch coordinate system.
- `allow_camera_timestamp_batch_fallback` uses the camera batch `timestamp` only when the
  descriptor has no per-camera `camera_timestamp` field, and records the timestamp source on each
  raw frame.

These values are part of the extraction cache identity. Changing any of them forces extraction
under a new cache key.

## MCAP repository manifest

The repository manifest is UTF-8 JSONL. Blank and comment-only lines are ignored. Every recording
row must provide these fields:

```json
{"repo_path":"data/2025-04-11/run.mcap","source_size":12,"sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}
```

`repo_path` must be an exact normalized `data/...mcap` path, `source_size` must be a positive JSON
integer, and `sha256` must be lowercase hexadecimal. Duplicate paths, malformed JSON, unsafe paths,
and invalid sizes or hashes fail the build. Extra provenance fields are ignored. Manifest order is
the build order; version 1 does not provide source selection or subsetting.

## Cache and provenance

The devkit verifies source files against the resolved revision and its manifest before download reuse. Acquisition and extraction use separate cache keys. Source fingerprints identify the dataset, commit, recording and verified artifacts. See [export and SDK](export.md#official-layout) for provenance in the output.

## Other sections

- `paths`: isolated work, cache, and output directories; overlaps are rejected.
- `topics`: schema `"1.0"` MCAP-only camera and GNSS topic names.
- `mcap_compatibility`: opt-in handling for the observed legacy source-schema variants.
- `downsampling`: positive target FPS and nonnegative timestamp tolerance.
- `image`: the version 1 JPEG quality contract.
- `gnss`, `frame_validity`, and `sanity_checks`: extraction validity and sanity policy.
- `scenes` and `annotations`: automatic, annotation-only, or hybrid scene construction.
- `tags`, `filters`, and `scenarios`: feature derivation, filtering, and exact-quota selection.
- `split`: deterministic scene-level train/test assignment.
- `execution`: worker count and partial-export policy.
- `quarantine`: mandatory isolated rejection output.
- `publication`: fixed version and no-overwrite publication contract.

See [timing and trimming](timing-and-trimming.md) for the integrated source clocks.

## Validation and schema regeneration

```bash
PYTHONPATH=src python -c 'from pathlib import Path; from dataset_devkit.config import load_config; load_config(Path("dataset_config.json"))'
PYTHONPATH=src python -m dataset_devkit.schema
pytest tests/test_schema.py
```
