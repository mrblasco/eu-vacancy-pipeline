import json
import logging
from pathlib import Path

from vacancy_pipeline.adapters.pdf_extractor import PdfExtractor
from vacancy_pipeline.adapters.regex_parser import RegexParser
from vacancy_pipeline.adapters.openai_evaluator import OpenAIEvaluator
from vacancy_pipeline.adapters.openai_cover_letter_generator import OpenAICoverLetterGenerator
from vacancy_pipeline.services.pipeline import Pipeline
from vacancy_pipeline.services.cache import ResultCache
from vacancy_pipeline.settings import Settings
from vacancy_pipeline.reporters.html import generate as generate_dashboard

BASE = Path(__file__).resolve().parents[2]  # vacancy_parser/../ = project root


def _generate_cover_letters(
    records: list,
    raw_texts: dict,
    cv_text: str,
    settings,
    logger,
) -> None:
    template_path = BASE / "data" / "cover_letter_template.txt"
    if not template_path.exists():
        logger.warning(
            "Cover letter template not found at %s — skipping cover letter generation. "
            "Copy data/cover_letter_template.example.txt to data/cover_letter_template.txt to enable.",
            template_path,
        )
        return

    template = template_path.read_text(encoding="utf-8")
    cl_prompt_path = BASE / "prompts" / "cover_letter_generator_v1.txt"
    cl_system_prompt = None
    if cl_prompt_path.exists():
        cl_system_prompt = cl_prompt_path.read_text(encoding="utf-8")

    generator = OpenAICoverLetterGenerator(
        api_key=settings.openai_api_key,
        model=settings.cover_letter_model,
        system_prompt=cl_system_prompt,
        max_retries=settings.max_retries,
    )

    cover_letters_dir = BASE / "output" / "cover_letters"
    cover_letters_dir.mkdir(parents=True, exist_ok=True)

    for record in records:
        if record.get("result", {}).get("decision") != "APPLY":
            continue

        com = record.get("com_number", record.get("file", "unknown"))
        com_safe = com.replace("/", "_")
        out_path = cover_letters_dir / f"{com_safe}.md"
        rel_path = f"output/cover_letters/{com_safe}.md"

        if out_path.exists():
            logger.info(f"Cover letter exists, skipping: {out_path.name}")
            cover_letter_text = out_path.read_text(encoding="utf-8")
            record["cover_letter_path"] = rel_path
            record["cover_letter"] = cover_letter_text
            continue

        job_text = raw_texts.get(com, "")
        result = record["result"]
        logger.info(f"Generating cover letter for {com}...")
        text = generator.generate(
            cv_text=cv_text,
            job_text=job_text,
            template=template,
            strengths=result.get("matching_strengths", []),
            gaps=result.get("gaps", []),
        )

        if text:
            out_path.write_text(text, encoding="utf-8")
            record["cover_letter_path"] = rel_path
            record["cover_letter"] = text
            logger.info(f"  -> saved {out_path.name}")
        else:
            logger.warning(f"  -> cover letter generation failed for {com}")


def main():
    settings = Settings()

    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logger = logging.getLogger("vacancy-pipeline")

    notices_dir = BASE / "data" / "notices"
    cv_path = BASE / "data" / "cv.txt"
    text_dir = BASE / "data" / "vacancies"
    cache_path = BASE / "output" / "cache" / "vacancies.json"
    output_path = BASE / "output" / "vacancies.json"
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
    raw_texts = {}  # com_number -> raw job text, kept in memory for cover letter generation
    for vacancy, result in pipeline.run(pdfs, cv_text):
        record = vacancy.model_dump(exclude={"raw_text"})
        record["result"] = result.model_dump()
        records.append(record)
        if vacancy.com_number:
            raw_texts[vacancy.com_number] = vacancy.raw_text

    _generate_cover_letters(records, raw_texts, cv_text, settings, logger)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    logger.info(f"Wrote {len(records)} records to {output_path}")

    generate_dashboard(records, BASE / "output" / "dashboard.html")


if __name__ == "__main__":
    main()
