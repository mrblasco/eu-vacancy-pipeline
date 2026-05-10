import json
import logging
from pathlib import Path
from typing import Optional
from vacancy_pipeline.domain.models import FitResult

logger = logging.getLogger(__name__)


class ResultCache:

    def __init__(self, path: Path):
        self.path = path
        self._data: dict = {}
        if path.exists():
            try:
                with open(path, encoding="utf-8") as f:
                    self._data = json.load(f)
                logger.info(f"Loaded {len(self._data)} cached results from {path}")
            except Exception as e:
                logger.warning(f"Could not load cache: {e}")

    def _key(self, com_number: str, cv_hash: str) -> str:
        return f"{com_number}::{cv_hash}"

    def get(self, com_number: str, cv_hash: str) -> Optional[FitResult]:
        entry = self._data.get(self._key(com_number, cv_hash))
        if entry:
            return FitResult(**entry)
        return None

    def set(self, com_number: str, cv_hash: str, result: FitResult) -> None:
        self._data[self._key(com_number, cv_hash)] = result.model_dump()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2)
