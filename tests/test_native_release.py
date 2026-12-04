from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from huggingface_hub import HfApi

from dataset_devkit import native_release
from dataset_devkit.decoded_manifest import PublicArtifact
from dataset_devkit.huggingface_acquisition import VerifiedHfFileCache


@pytest.mark.parametrize("release", ["monocam", "lidar"])
def test_metadata_download_never_fetches_payloads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, release: native_release.NativeRelease
) -> None:
    recording_id = "recording-one"
    if release == "monocam":
        table = "data/tables/gnss/bucket=00/part-recording-one.parquet"
        payload = "data/videos/cam_front/00/recording-one.mp4"
    else:
        table = "data/tables/lidar-scans/bucket=00/part-recording-one.parquet"
        payload = "data/lidar/bucket=00/recording-one/part-0000.tar"

    def file(path: str) -> dict[str, object]:
        return {"path": path, "size": 10, "sha256": "a" * 64}

    row: dict[str, object] = {"recording_id": recording_id}
    if release == "monocam":
        row.update({"files": [file(table), file(payload)], "video": {"path": payload}})
    else:
        row.update(
            {
                "scan_index": file(table),
                "calibration_table": file(
                    "data/tables/lidar-calibrations/part-recording-one.parquet"
                ),
                "payload_archives": [file(payload)],
            }
        )
    manifest = tmp_path / "manifest"
    manifest.write_text(json.dumps(row))
    lookups = []

    def resolve(self: object, repo_id: str, *, revision: str) -> SimpleNamespace:
        lookups.append((repo_id, revision))
        return SimpleNamespace(sha="f" * 40)

    def download(repo_id: str, filename: str, *, revision: str, repo_type: str) -> str:
        assert revision == "f" * 40
        assert repo_type == "dataset"
        assert filename.startswith("data/manifests/")
        return str(manifest)

    acquired = []

    def acquire(self: object, **kwargs: object) -> SimpleNamespace:
        assert kwargs["revision"] == "f" * 40
        artifact = kwargs["artifact"]
        assert isinstance(artifact, PublicArtifact)
        acquired.append(artifact.path)
        return SimpleNamespace(path=tmp_path / "cached")

    monkeypatch.setattr(HfApi, "dataset_info", resolve)
    monkeypatch.setattr(native_release, "hf_hub_download", download)
    monkeypatch.setattr(VerifiedHfFileCache, "acquire", acquire)
    plan = native_release.plan_native_release(release, recording_id)
    assert len(lookups) == 1
    assert {file.path for file in plan.files} >= {table, payload}
    native_release.download_native_release(plan, tmp_path)
    assert table in acquired
    assert payload not in acquired
