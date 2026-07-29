import time
import logging
from typing import List, Optional
from openai import OpenAI
from vacancy_pipeline.ports.cover_letter_generator import CoverLetterGenerator

logger = logging.getLogger(__name__)

_DEFAULT_PROMPT = (
    "You are an EU application advisor. Adapt the cover letter template to the specific job. "
    "Return only the cover letter text."
)


class OpenAICoverLetterGenerator(CoverLetterGenerator):

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        system_prompt: Optional[str] = None,
        max_retries: int = 3,
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.system_prompt = system_prompt or _DEFAULT_PROMPT
        self.max_retries = max_retries

    def generate(
        self,
        cv_text: str,
        job_text: str,
        template: str,
        strengths: List[str],
        gaps: List[str],
    ) -> str:
        strengths_block = "\n".join(f"- {s}" for s in strengths) or "None identified"
        gaps_block = "\n".join(f"- {g}" for g in gaps) or "None identified"
        user_message = (
            f"CANDIDATE CV:\n{cv_text}\n\n"
            f"JOB NOTICE:\n{job_text}\n\n"
            f"COVER LETTER TEMPLATE:\n{template}\n\n"
            f"MATCHING STRENGTHS:\n{strengths_block}\n\n"
            f"GAPS TO ADDRESS:\n{gaps_block}"
        )

        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    temperature=0.5,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                logger.debug(f"Cover letter attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2)

        logger.warning("Cover letter generation failed after %d retries", self.max_retries)
        return ""
