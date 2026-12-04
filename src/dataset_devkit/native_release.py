"""Plan per-recording Monocam and LiDAR downloads from their published manifests."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal

from huggingface_hub import HfApi, hf_hub_download

from dataset_devkit.decoded_manifest import PublicArtifact
from dataset_devkit.huggingface_acquisition import VerifiedHfFileCache
from dataset_devkit.identifiers import validate_safe_segment
from dataset_devkit.repository_paths import validate_repo_file_path

NativeRelease = Literal["monocam", "lidar"]

_REPOSITORIES = {
    "monocam": "gagandeepreehal/indus-ad-monocam",
    "lidar": "gagandeepreehal/indus-ad-3d",
}


@dataclass(frozen=True, slots=True)
class NativeReleasePlan:
    repo_id: str
    revision: str
    recording_id: str
    files: tuple[PublicArtifact, ...]


def _artifact(value: object, prefix: str, suffix: str) -> PublicArtifact:
    if not isinstance(value, dict):
        raise ValueError("expected an artifact in the release manifest")
    path = value.get("path")
    size = value.get("size")
    digest = value.get("sha256")
    if (
        not isinstance(path, str)
        or not path.startswith(prefix)
        or not path.endswith(suffix)
        or type(size) is not int
        or size <= 0
        or not isinstance(digest, str)
        or re.fullmatch(r"[0-9a-f]{64}", digest) is None
    ):
        raise ValueError("invalid release artifact path, size, or digest")
    validate_repo_file_path(path)
    return PublicArtifact(path, size, digest)


def _paths_for_monocam(row: dict[str, object], recording_id: str) -> list[PublicArtifact]:
    files = row.get("files")
    video = row.get("video")
    if not isinstance(files, list) or not isinstance(video, dict):
        raise ValueError("Monocam manifest lacks its file list or video")
    result: list[PublicArtifact] = []
    videos: list[PublicArtifact] = []
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            raise ValueError("invalid Monocam artifact entry")
        path = item["path"]
        if path.startswith("data/tables/"):
            result.append(_artifact(item, "data/tables/", ".parquet"))
        elif path.startswith(
            ("data/annotations/camera/dense-index/", "data/annotations/camera/frame-labels/")
        ):
            result.append(_artifact(item, "data/annotations/camera/", ".parquet"))
        elif path.startswith(
            ("data/annotations/camera/depth/", "data/annotations/camera/semantic/")
        ):
            result.append(_artifact(item, "data/annotations/camera/", ".tar"))
        elif path.startswith("data/videos/cam_front/"):
            videos.append(_artifact(item, "data/videos/cam_front/", ".mp4"))
    if (
        len(videos) != 1
        or videos[0].path != video.get("path")
        or PurePosixPath(videos[0].path).stem != recording_id
    ):
        raise ValueError("Monocam video does not match the selected recording")
    return [*result, *videos]


def _paths_for_lidar(row: dict[str, object], recording_id: str) -> list[PublicArtifact]:
    archives = row.get("payload_archives")
    if not isinstance(archives, list) or not archives:
        raise ValueError("LiDAR manifest lacks payload archives")
    tables = [
        _artifact(row.get("scan_index"), "data/tables/lidar-scans/", ".parquet"),
        _artifact(row.get("calibration_table"), "data/tables/lidar-calibrations/", ".parquet"),
    ]
    payloads = [_artifact(item, "data/lidar/", ".tar") for item in archives]
    if any(PurePosixPath(table.path).stem != f"part-{recording_id}" for table in tables):
        raise ValueError("LiDAR tables do not match the selected recording")
    if any(PurePosixPath(item.path).parent.name != recording_id for item in payloads):
        raise ValueError("LiDAR archive does not match the selected recording")
    return [*tables, *payloads]


def plan_native_release(release: NativeRelease, recording_id: str) -> NativeReleasePlan:
    """Resolve the current revision and read only the release manifest."""
    validate_safe_segment(recording_id)
    repo_id = _REPOSITORIES[release]
    filename = (
        f"data/manifests/monocam-layout-{recording_id}.json"
        if release == "monocam"
        else "data/manifests/lidar-extraction.jsonl"
    )
    try:
        revision = HfApi().dataset_info(repo_id, revision="main").sha
        if revision is None or re.fullmatch(r"[0-9a-f]{40}", revision) is None:
            raise ValueError("Hugging Face did not return a full commit SHA")
        manifest = Path(hf_hub_download(repo_id, filename, revision=revision, repo_type="dataset"))
    except Exception as error:
        raise ValueError(
            f"could not read {release} manifest for {recording_id}: {error}"
        ) from error
    rows = (
        [json.loads(line) for line in manifest.read_text().splitlines()]
        if release == "lidar"
        else [json.loads(manifest.read_text())]
    )
    matches = [
        row for row in rows if isinstance(row, dict) and row.get("recording_id") == recording_id
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one manifest entry for {recording_id}")
    files = (
        _paths_for_monocam(matches[0], recording_id)
        if release == "monocam"
        else _paths_for_lidar(matches[0], recording_id)
    )
    if len({item.path for item in files}) != len(files):
        raise ValueError("release manifest contains duplicate paths")
    return NativeReleasePlan(repo_id, revision, recording_id, tuple(files))


def download_native_release(
    plan: NativeReleasePlan, cache_dir: Path, *, include_payloads: bool = False
) -> dict[str, str]:
    """Download selected artifacts into the verified cache, with media opt-in."""
    cache = VerifiedHfFileCache(cache_dir)
    return {
        item.path: str(
            cache.acquire(repo_id=plan.repo_id, revision=plan.revision, artifact=item).path
        )
        for item in plan.files
        if include_payloads or item.path.endswith(".parquet")
    }
