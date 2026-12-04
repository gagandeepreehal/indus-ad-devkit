# Camera and GNSS extraction

`RecordingExtractor` reads a verified MCAP and stages selected camera images. `DecodedRecordingExtractor` reads integrated INDUS-AD or decoded V2 MP4 and Parquet inputs. Both produce recording data for validity, scene selection and export.

## Required source streams

For MCAP, configure the exact camera and GNSS topics. Both use protobuf encoding and embedded descriptors.

- Camera messages use `autonome.CompressedVideos` and H.265 Annex-B access units. Camera names, dimensions, and calibration must stay consistent. Arrays for data, camera identity, timestamps and calibration must align by index.
- The native-calibration option accepts positive dimensions with the same aspect ratio. It scales pixel-valued intrinsics into the batch image coordinates.
- The explicit batch-time option covers descriptors without per-camera timestamps. It records `camera_timestamp_source="batch_timestamp"`.
- GNSS requires `timestamp`, `rec_timestamp`, `is_valid`, `lat_lon_ht`, `orientation`, `position_error`, and `orientation_error`. Index fixes by sensor `timestamp`. Keep duplicate or nonfinite values out of valid input. With the explicit receive-time compatibility option, missing `rec_timestamp` uses MCAP log time and records the substitution.

See [configuration](configuration.md#mcap-compatibility) for the compatibility options.

## Selection, decode, and pose output

The target grid starts at the first eligible batch. It uses rational periods and rounded integer nanoseconds. Use rates at or below 1 GHz and at most 10,000,000 targets. The nearest unused batch within tolerance wins. Ties choose the earlier batch. The audit includes selected batches, misses, unused batches and signed timing errors.

Only selected frames are staged as verified RGB JPEGs. A mismatch between packet and decoded frame counts fails extraction.

Each staged frame retains its grid target, batch time and effective camera time. Query poses at the effective camera time. GNSS interpolation uses bracketing fixes. Position and compatible numeric uncertainty use linear interpolation. Orientation uses shortest-path quaternion interpolation with `(w, x, y, z)`. Raw roll, pitch and yaw are active fixed-axis XYZ (`qz * qy * qx`). Poses outside the valid brackets are unavailable. Legacy raw MCAP positions are projected from EPSG:4326 to EPSG:3857.

## Decoded V2 synchronization, cameras, and GNSS

The six untilted cameras are selected by default. Select `cam_front_tilted` explicitly. Match decoded rows by camera and packet index. Use signed recording-relative nanoseconds for grid selection, GNSS bracketing and scene timestamps. Negative producer offsets stay in the source audit and are excluded from the export target grid.

Filter the selected GNSS channel. Preserve the published recording-local ENU origin and use its translation for `ego_pose` and motion features. Published global coordinates are one-metre context. Invalid fixes block interpolation.

## Structural failures

Malformed source schemas, inconsistent camera arrays or calibration, duplicate GNSS times, corrupt video, frame-count mismatches and unsafe or invalid staging produce `StructuralExtractionError`. For decoded inputs, catalog or input integrity mismatches and invalid local ENU also stop extraction. Valid but gapped camera time is evaluated by the [validity policy](validity.md).

See [timing and trimming](timing-and-trimming.md) for integrated INDUS-AD clocks and gap handling.
