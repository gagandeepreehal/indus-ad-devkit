# Deterministic scenes and annotation windows

Scenes use valid samples from one recording at a time.

## Configuration and integer time

`scenes.mode` is exactly `automatic`, `annotation_only`, or `hybrid` (the default). Set a stable `dataset_namespace` UUID, minimum and maximum durations, minimum sample count, maximum sample gap, and inter-scene skip. Set the annotation JSONL path, nearest-match tolerance, and before/after windows. Use JSON numbers that convert exactly to integer nanoseconds.

## Valid runs and automatic segmentation

Final valid logical samples must already be strictly ordered and unique by grid timestamp. A
consecutive gap strictly greater than `max_sample_gap_ms` starts a new valid run; equality remains
inside the run. Within each run the automatic algorithm is deliberately greedy:

1. Start at the first eligible sample.
2. Append samples while `timestamp - start <= max_duration`; equality is included.
3. Finalize immediately before the first sample that would exceed the maximum.
4. Keep the candidate only when both its duration and sample count meet their inclusive minima.
   Every sample in a rejected candidate is audited as `candidate_too_short`; it is consumed and
   never rebalanced into a neighbor.
5. After a kept scene, consume samples as `inter_scene_skip` until
   `next_timestamp - kept_end >= skip`; equality is eligible. Then repeat.

This also defines leftover behavior: a final short candidate is rejected intact. No balancing,
overlap, or sample reuse occurs.

Decoded V2 and integrated INDUS-AD use recording-relative timestamps.

## Annotation JSONL

The file is UTF-8 JSONL. Blank lines and lines whose first non-whitespace character is `#` are
ignored. Every other line is one object with exactly these keys:

```json
{"repo_path":"data/fleet/run.mcap","timestamp_ns":1720000000000000000,"labels":["turn","rain"]}
```

`repo_path` must be an exact validated `data/...mcap` repository path; basename and
prefix matching are never used. `timestamp_ns` is a nonnegative JSON integer (not a boolean,
float, or string). `labels` is a nonempty array of unique, trimmed, nonblank strings. Unknown or
duplicate JSON keys and duplicate `(repo_path, timestamp_ns, labels)` records are line-numbered
errors.

Parsing is binary streaming and never loads the complete file. Stable inclusive defaults bound
the file to 64 MiB, each physical line payload to 256 KiB, records to 250,000, labels per record
to 256, each label to 256 Unicode characters/1,024 UTF-8 bytes, and each repository path to 2,048
characters/4,096 bytes. The line limit excludes either an LF or CRLF terminator consistently; the
total-file limit includes every terminator byte. Exceeding any bound is a line-numbered format
error.

Each record is audited. The devkit matches the exact source path and nearest valid sample within tolerance. Ties choose the earlier sample. Matched rows retain the signed and absolute timing error.

A matched logical sample is the stable window anchor. The requested before/after interval is
clipped to that sample's valid run, so it cannot cross an invalid span, grid gap, configured
maximum gap, or recording boundary. Windows whose time boundaries overlap or touch are merged.
The merged window retains every source annotation token in line order and unions labels in first
appearance order. Annotation scenes may be shorter than automatic duration/sample minima.

## Modes

- `annotation_only` emits only merged annotation windows. Other final valid samples are
  `annotation_mode_excluded`.
- `automatic` parses and audits configured annotations, but annotation windows do not construct
  scenes and human labels are not attached to automatic scenes.
- `hybrid` constructs annotation scenes first. Their complete sample ranges are hard boundaries;
  automatic segmentation runs separately on each remaining range. Automatic scenes cannot
  overlap or bridge an annotation range.

## UUIDv5 graph and validation

Scene, sample, per-camera sample data, and annotation tokens use UUIDv5 with `scenes.dataset_namespace`. Tokens derive from source identity, configuration, and timestamps. Sample and per-camera chains stay within a scene. The sample-data timestamp comes from the actual camera frame. Human scene labels and computed tags are stored separately.
