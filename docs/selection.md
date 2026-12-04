# Features, filtering, and scenario selection

Feature computation uses validated scenes and their selected samples.

## Real-time trajectory features

Each logical sample contributes exactly one trajectory observation. `reference_camera_channel`
with policy `require` demands that exact channel in every sample. Policy
`lexicographic_fallback` chooses the lexicographically first `(channel, camera_index)` and records
the channels used plus the fallback count. The observation uses that camera's integer nanosecond
timestamp and the official ego-pose `(x, y)` coordinates. Logical-grid intervals and configured
FPS are never used as elapsed trajectory time.

Integrated INDUS-AD and decoded V2 use recording-local ENU for motion features. Legacy MCAP uses Web Mercator, whose planar distance scale varies with latitude. Check `mz_extensions/source.json` for the pose frame.

Segment duration is the positive difference between consecutive real timestamps in seconds.
Distance is planar Euclidean distance in the declared pose frame. `mean_speed_mps` is the arithmetic mean of the
segment speeds; median and maximum are calculated over the same segment population.
`time_weighted_speed_mps` is separately named and equals total distance divided by total real
duration. A one-sample scene has zero finite duration, distance, and speed. Zero-distance segments
have zero speed and curvature.

Quaternion input is normalized `(w, x, y, z)`. Yaw follows a right-handed ENU frame, so positive
shortest signed yaw change is left and negative change is right. Heading deltas are unwrapped into
`[-pi, pi]`; net change is the signed sum and total change is the sum of absolute deltas. Signed
curvature is heading delta divided by segment distance.

`stationary` means no segment exceeds `stationary_speed_mps` with the configured minimum movement;
otherwise the scene is `moving`. `stopping` and `starting` record moving-to-stationary and
stationary-to-moving segment transitions. Direction tags use the absolute net heading change:
straight is inclusive at its maximum, turn is inclusive at its minimum, and curvature occupies the
configured middle band. Straight, turn, and curvature tags are mutually exclusive. Coverage tags
are `camera_coverage_complete`/`camera_coverage_partial`; GNSS state tags are `gnss_valid`,
`gnss_partial`, or `gnss_invalid`.

Threshold comparisons are direct: straight is `<=` its maximum, turn is `>=` its minimum, and
curvature is `>=` its minimum only after the straight and turn checks. No hidden tolerance widens
these boundaries.

Source-GNSS ratio, expected/present camera coverage, and synchronization error are computed from
the validated scene evidence. The sync population contains one grid error per source sample plus one
camera error per present camera record; it is independent of the trajectory reference channel.
Malformed or non-increasing reference observations fail feature computation.

## Declarative filters

An empty `filters` object accepts everything. Duration, scene-valid and source-GNSS-valid ratios,
overall/per-channel camera coverage, maximum synchronization error (milliseconds), distance, tags, human labels, and
exact scene-token/source-digest/repository-path blacklists are independent criteria. Every configured
criterion is evaluated, so one rejected scene may carry multiple stable `RejectionReason` records.
Rejection records identify the scene, measured value, and threshold.

## Ordered exact-quota rules

Rules match computed tags and human labels separately with `required_any_*`, `required_all_*`, and
`excluded_*`; optional `filters` add metric constraints. Rules run in configuration order. Eligible,
currently unassigned scenes are ranked by SHA-256 over canonical JSON containing the integer seed,
rule index/name, scene token, and source fingerprint.

Each rule selects up to `quota` scenes. With the default `strict_quotas: true`, a deficit raises `ScenarioQuotaError`. A zero quota selects nothing. The selection audit records eligibility, rank, and assignments.

Copy [`examples/scenario_templates.json`](../examples/scenario_templates.json) for the canonical
Straight, Stopping, Left Turn, Right Turn, Left Curvature, Right Curvature, and annotation-label
rules. Quotas are explicit zero placeholders and must be replaced for a selecting configuration.
