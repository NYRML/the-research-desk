"""Safe joblib persistence for trained ML pipelines and metadata."""

from __future__ import annotations

import logging
from pathlib import Path
import re
from typing import Any, Optional

import joblib

from app.ml.schemas import MLArtifactMetadata

logger = logging.getLogger(__name__)

DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[2] / "models"


def _safe_ticker_stem(normalized_ticker: str) -> str:
    """Sanitize ticker to a safe filename stem; never allow path traversal."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", normalized_ticker.strip().upper())
    cleaned = cleaned.replace("..", "_")
    if not cleaned:
        raise ValueError("Invalid ticker for model artifact.")
    return cleaned


def _artifact_paths(normalized_ticker: str, model_dir: Optional[Path] = None) -> tuple[Path, Path]:
    base = (model_dir or DEFAULT_MODEL_DIR).resolve()
    base.mkdir(parents=True, exist_ok=True)
    stem = _safe_ticker_stem(normalized_ticker)
    return base / f"{stem}_pipeline.joblib", base / f"{stem}_meta.joblib"


def save_artifact(
    pipeline: Any,
    metadata: MLArtifactMetadata,
    model_dir: Optional[Path] = None,
) -> None:
    """Persist sklearn Pipeline and metadata with joblib."""
    pipe_path, meta_path = _artifact_paths(metadata.normalized_ticker, model_dir)
    joblib.dump(pipeline, pipe_path)
    joblib.dump(metadata.model_dump(), meta_path)


def load_artifact(
    normalized_ticker: str,
    model_dir: Optional[Path] = None,
) -> Optional[tuple[Any, MLArtifactMetadata]]:
    """Load persisted pipeline and metadata; return None if missing or corrupt."""
    try:
        pipe_path, meta_path = _artifact_paths(normalized_ticker, model_dir)
        if not pipe_path.exists() or not meta_path.exists():
            return None
        pipeline = joblib.load(pipe_path)
        raw_meta = joblib.load(meta_path)
        metadata = MLArtifactMetadata.model_validate(raw_meta)
        return pipeline, metadata
    except Exception as exc:
        logger.warning("Failed to load ML artifact for %s: %s", normalized_ticker, exc)
        return None
