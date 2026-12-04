# Validity, sanity, quarantine, and publication gating

`evaluate_validity(result, config)` reports validity for each selected camera batch and its poses. A batch is one logical sample. An enabled reason on any camera or pose makes the sample invalid. Grid misses stay in the audit.

## Invalidity observations

| Code | Measurement and semantics |
| --- | --- |
| `gnss_source_invalid` | The pose is unavailable or either bracketing fix is invalid. |
| `position_sigma_exceeded` | Any interpolated axis exceeds `gnss.position_sigma_max_m`. |
| `orientation_variance_exceeded` | The largest finite value in interpolated `orientation_error` exceeds `gnss.orientation_variance_max`. |
| `gnss_sync_gap_exceeded` | The larger bracketing gap exceeds `gnss.sync_gap_max_ms`. |
| `camera_timestamp_non_monotonic` | A camera timestamp is equal to or earlier than the previous timestamp for that camera. |
| `camera_timestamp_gap_exceeded` | A camera timestamp gap exceeds `frame_validity.camera_timestamp_gap_max_ms`. |
| `missing_required_camera` | A camera listed in `required_cameras` is absent. |
| `grid_miss` | No camera batch falls within the target grid timestamp tolerance. |

Configure these codes under `frame_validity.invalidate_on`. Every observed reason is recorded, including disabled reasons. A measured value must strictly exceed its threshold to trigger an `*_exceeded` reason. Required camera names are matched exactly, including case.

## Retain and drop

`retain_for_audit` keeps invalid samples and working images in the audit. `drop` keeps the reason records and removes only verified images owned by the current invocation. Both modes submit valid samples as final candidates. Cleanup debt blocks publication.

## Nonstructural sanity

Configure each check as `error`, `warn`, or `off`:

- `empty_selected_grid`
- `empty_final_candidates`
- `all_gnss_sources_invalid`
- `zero_required_camera_coverage`

An error quarantines the recording. A warning stays in the audit and the recording can continue. Camera coverage is measured before retention or drop. Structural failures, including malformed input and integrity mismatches, always stop that recording.

## Quarantine report contract

Each failure gets a versioned JSON report with source identity, stage, category, exception, validity details and artifact handling. Categories are `structural`, `sanity` and `unexpected`. Report write failures are tracked separately from the recording error.

## Independent recordings and the partial-export gate

The coordinator processes recordings independently. With `allow_partial_export=false`, any failed recording blocks publication. With partial export enabled, only successful recordings can be published, provided each failure report persisted and cleanup is complete. Selection and final relational validation still gate the whole build.

The exported `mz_extensions/validity.json` contains recording observations, grid and sample audits, policies, and scene-level aggregates.
