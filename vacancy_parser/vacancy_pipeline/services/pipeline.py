import hashlib
import logging
from datetime import datetime, date
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

from vacancy_pipeline.domain.models import Vacancy, FitResult
from vacancy_pipeline.ports.extractor import TextExtractor
from vacancy_pipeline.ports.parser import VacancyParser
from vacancy_pipeline.ports.evaluator import FitEvaluator
from vacancy_pipeline.services.cache import ResultCache

logger = logging.getLogger(__name__)

DATE_FMT = "%d/%m/%Y"

_EXPIRED_RESULT = FitResult(
    decision="SKIPPED_EXPIRED",
    reasoning="Closing date has passed",
)


class Pipeline:

    def __init__(
        self,
        extractor: TextExtractor,
        parser: VacancyParser,
        evaluator: FitEvaluator,
        cache: Optional[ResultCache] = None,
        text_dir: Optional[Path] = None,
    ):
        self.extractor = extractor
        self.parser = parser
        self.evaluator = evaluator
        self.cache = cache
        self.text_dir = text_dir

    def _is_expired(self, vacancy: Vacancy) -> bool:
        if not vacancy.closing_date:
            return False
        try:
            return datetime.strptime(vacancy.closing_date, DATE_FMT).date() < date.today()
        except ValueError:
            return False

    def run(self, pdf_paths: List[Path], cv_text: str) -> Iterator[Tuple[Vacancy, FitResult]]:
        cv_hash = hashlib.sha256(cv_text.encode()).hexdigest()[:16]

        for i, path in enumerate(pdf_paths, 1):
            raw = self.extractor.extract(path)
            if not raw:
                logger.warning(f"No text extracted from {path.name}, skipping")
                continue

            vacancy = self.parser.parse(raw, f"job{i}.txt")

            if self.text_dir:
                self.text_dir.mkdir(parents=True, exist_ok=True)
                (self.text_dir / f"job{i}.txt").write_text(raw, encoding="utf-8")

            if self._is_expired(vacancy):
                logger.info(f"Skipping expired: {vacancy.title} (closed {vacancy.closing_date})")
                yield vacancy, _EXPIRED_RESULT
                continue

            if self.cache:
                cached = self.cache.get(vacancy.com_number, cv_hash)
                if cached:
                    logger.info(f"Cache hit: {vacancy.com_number}")
                    yield vacancy, cached
                    continue

            logger.info(f"Evaluating {vacancy.com_number or path.name}...")
            result = self.evaluator.evaluate(cv_text, raw)
            logger.info(f"  -> {result.decision} (score={result.score})")

            if self.cache and result.decision != "ERROR":
                self.cache.set(vacancy.com_number, cv_hash, result)

            yield vacancy, result
