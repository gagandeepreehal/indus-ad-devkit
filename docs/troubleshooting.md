# Troubleshooting

## Access denied or gated repository

Request access on the dataset's Hugging Face page. Once approved, run
`hf auth login` with the approved account. Keep access tokens out of issues
and configuration files.

## Python or NumPy installation failures

Use Python 3.12 on Linux or macOS in a fresh virtual environment. Python 3.13
and 3.14 are unsupported. The official nuScenes loader requires NumPy below 2;
do not bypass its dependency requirements or disable the format check.

## No scenes selected

Start from the current release's `examples/indus_ad_v21_config.json` and its
annotation companion. Scenario rules need a positive quota; an empty rules
list does not select scenes. Check selection and validity reports before
changing quality thresholds. A `train` storage label is not a benchmark split.

## Source timing or GNSS parsing fails

Use the configured camera and GNSS time fields and preserve local ENU origins. Invalid timed GNSS fixes block interpolation. Untimed invalid rows create gaps that can be trimmed or skipped. Missing fields on valid fixes, changing origins or malformed times cause errors. See [timing and trimming](timing-and-trimming.md).

## Few or no labels after frame selection

Pseudo-labels are sparse and vary by camera. Frame downsampling can omit every
labeled frame in a recording. Inspect `join_audit` and the annotation coverage
report. Missing labels are not negative ground truth. Dense archives are not
downloaded unless explicitly requested.

## Disk space or download failures

Begin with the one-recording example. Allow space for cached downloads, staged JPEGs, and the final export. Reuse the cache for repeat builds at the same source revision. If downloads fail, check access and connectivity before retrying.

## External drives

Keep the image and work cache on a native filesystem such as APFS on macOS. The `BuildRuntime` cache-location hook lets you keep source downloads on an attached drive and the image cache on a native filesystem.

## Sharing a reproducible report

Include the devkit release, source revision, date-free recording IDs, Python
and operating-system versions, a minimal config and relevant error. Keep
credentials, precise locations and privacy concerns out of public issues.
