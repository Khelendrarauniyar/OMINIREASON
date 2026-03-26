#!/usr/bin/env python
from __future__ import annotations

import argparse
import sys
from pathlib import Path


MODEL_ID = "Qwen/Qwen3-Omni-30B-A3B-Thinking"
MODEL_DIR_NAME = "Qwen3-Omni-30B-A3B-Thinking"
EXPECTED_SHARDS = 16


def _ensure_modelscope() -> None:
    try:
        import modelscope  # noqa: F401
    except Exception as exc:
        raise SystemExit(
            "modelscope is not installed. Install it with: "
            f"{sys.executable} -m pip install -U modelscope"
        ) from exc


def _read_index_referenced_files(model_dir: Path) -> set[str]:
    index_path = model_dir / "model.safetensors.index.json"
    if not index_path.exists():
        return set()

    import json

    try:
        body = json.loads(index_path.read_text(encoding="utf-8"))
    except Exception:
        return set()

    weight_map = body.get("weight_map")
    if not isinstance(weight_map, dict):
        return set()

    refs = {str(v) for v in weight_map.values() if isinstance(v, str)}
    return refs


def _local_shard_files(model_dir: Path) -> set[str]:
    return {p.name for p in model_dir.glob("model-*-of-00016.safetensors") if p.is_file()}


def _is_complete(model_dir: Path, expected_shards: int) -> tuple[bool, str]:
    if not model_dir.exists():
        return False, "model directory does not exist"

    refs = _read_index_referenced_files(model_dir)
    shards = _local_shard_files(model_dir)

    if refs:
        missing = sorted(name for name in refs if not (model_dir / name).exists())
        if missing:
            return False, f"missing {len(missing)} shard(s) referenced in index"
        return True, f"index check passed ({len(refs)} shard references)"

    if len(shards) >= expected_shards:
        return True, f"fallback shard count passed ({len(shards)} >= {expected_shards})"

    return False, f"incomplete shard count ({len(shards)} / {expected_shards})"


def _human_gb(total_bytes: int) -> str:
    return f"{total_bytes / (1024 ** 3):.2f} GB"


def _candidate_model_dirs(cache_root: Path) -> list[Path]:
    org = MODEL_ID.split("/", 1)[0]
    return [
        cache_root / MODEL_DIR_NAME,
        cache_root / org / MODEL_DIR_NAME,
    ]


def _resolve_model_dir(cache_root: Path) -> Path:
    candidates = _candidate_model_dirs(cache_root)
    for path in candidates:
        if path.exists():
            return path
    return candidates[-1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Download or resume Qwen3-Omni Thinking model")
    parser.add_argument(
        "--cache-root",
        default="data/models",
        help="ModelScope cache root (default: data/models)",
    )
    parser.add_argument(
        "--expected-shards",
        type=int,
        default=EXPECTED_SHARDS,
        help=f"Expected safetensor shard count (default: {EXPECTED_SHARDS})",
    )
    args = parser.parse_args()

    expected_shards = max(1, int(args.expected_shards))

    cache_root = Path(args.cache_root)
    cache_root.mkdir(parents=True, exist_ok=True)
    model_dir = _resolve_model_dir(cache_root)

    print("=" * 80)
    print("Thinking model download/resume")
    print("=" * 80)
    print(f"Model: {MODEL_ID}")
    print(f"Cache root: {cache_root.resolve()}")
    print(f"Target dir: {model_dir.resolve()}")

    _ensure_modelscope()

    complete_before, reason_before = _is_complete(model_dir, expected_shards)
    if complete_before:
        print(f"Already complete: {reason_before}")
        return

    print(f"Current state: {reason_before}")
    print("Starting/resuming download from ModelScope...")

    from modelscope import snapshot_download

    path = snapshot_download(
        model_id=MODEL_ID,
        cache_dir=str(cache_root),
        revision="master",
    )
    print(f"Download API returned path: {path}")

    model_dir = _resolve_model_dir(cache_root)

    complete_after, reason_after = _is_complete(model_dir, expected_shards)
    total_bytes = sum(p.stat().st_size for p in model_dir.rglob("*") if p.is_file()) if model_dir.exists() else 0
    shard_count = len(_local_shard_files(model_dir))

    print("-" * 80)
    print(f"Shard count: {shard_count}")
    print(f"Size: {_human_gb(total_bytes)}")
    print(f"Integrity: {reason_after}")

    if not complete_after:
        raise SystemExit("Thinking model is still incomplete. Re-run this command to resume.")

    print("Thinking model download complete and verified.")


if __name__ == "__main__":
    main()
