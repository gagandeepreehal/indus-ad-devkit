# Camera and GNSS timing and trimming

Frame selection, synchronization, export timestamps, and pose queries use camera `rec_timestamp` (`rec_time_offset_ns`). GNSS uses payload `timestamp` from the main `gnss` channel (`time_offset_ns`). Keep `rec_gnss` separate.

```json
{
  "camera_batch_time_basis": "rec_time_offset_ns",
  "gnss_channel": "gnss",
  "gnss_time_basis": "time_offset_ns"
}
```

Both offsets use the same recording anchor and retain the source clock differences. Camera payload `timestamp` is a separate batch field and can be zero. Camera `rec_timestamp` must be consistent within a source channel and message index.

## Missing GNSS messages

Untimed rows marked `is_valid=false` create gaps between surrounding timed readings. The export trims affected leading or trailing batches and skips internal gaps. It retains source times and records excluded selections in the unused-batch audit. Timed invalid fixes also block interpolation.

Valid rows must contain the required fields. Contradictory origins, nonmonotonic timed fixes, and other structural errors fail validation. A scene needs enough usable timed GNSS data to export.
