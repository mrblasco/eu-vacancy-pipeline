import json
import logging
from pathlib import Path

from vacancy_pipeline.adapters.pdf_extractor import PdfExtractor
from vacancy_pipeline.adapters.regex_parser import RegexParser
from vacancy_pipeline.adapters.openai_evaluator import OpenAIEvaluator
from vacancy_pipeline.services.pipeline import Pipeline
from vacancy_pipeline.services.cache import ResultCache
from vacancy_pipeline.settings import Settings
from vacancy_pipeline.reporters.html import generate as generate_dashboard

BASE = Path(__file__).resolve().parents[2]  # vacancy_parser/../ = project root


def main():
    settings = Settings()

    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logger = logging.getLogger("vacancy-pipeline")

    notices_dir = BASE / "notices"
    cv_path = BASE / "data" / "cv.txt"
    text_dir = BASE / "data" / "vacancies"
    cache_path = BASE / "output" / "cache.json"
    output_path = BASE / "vacancies.json"
    prompt_path = BASE / "prompts" / "fit_evaluator_v1.txt"

    pdfs = sorted(notices_dir.glob("*.pdf"))
    if not pdfs:
        logger.error(f"No PDFs found in {notices_dir}")
        return

    if not cv_path.exists():
        raise FileNotFoundError(f"CV not found: {cv_path}")

    cv_text = cv_path.read_text(encoding="utf-8")
    logger.info(f"Loaded CV ({len(cv_text)} chars)")

    system_prompt = None
    if prompt_path.exists():
        system_prompt = prompt_path.read_text(encoding="utf-8")
        logger.info(f"Loaded prompt from {prompt_path.name}")
    else:
        logger.warning(f"Prompt file not found at {prompt_path}, using built-in default")

    pipeline = Pipeline(
        extractor=PdfExtractor(),
        parser=RegexParser(),
        evaluator=OpenAIEvaluator(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            system_prompt=system_prompt,
            max_retries=settings.max_retries,
        ),
        cache=ResultCache(cache_path),
        text_dir=text_dir,
    )

    records = []
    for vacancy, result in pipeline.run(pdfs, cv_text):
        record = vacancy.model_dump(exclude={"raw_text"})
        record["result"] = result.model_dump()
        records.append(record)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    logger.info(f"Wrote {len(records)} records to {output_path}")

    generate_dashboard(records, BASE / "dashboard.html")


if __name__ == "__main__":
    main()
