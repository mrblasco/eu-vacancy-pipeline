import json
import time
import logging
from typing import Optional
from openai import OpenAI
from vacancy_pipeline.ports.evaluator import FitEvaluator
from vacancy_pipeline.domain.models import FitResult

logger = logging.getLogger(__name__)

# Fallback prompt — prefer loading from prompts/fit_evaluator_v1.txt via cli.py
_DEFAULT_PROMPT = """
You are an EU recruiting advisor. Evaluate whether the candidate should apply to the job.
Return JSON only: {"decision":"APPLY"|"NO_APPLY"|"SKIP"|"ERROR","score":0-100,
"matching_strengths":[],"gaps":[],"missing_keywords":[],"reasoning":"","proceed_to_agent2":false}
"""


class OpenAIEvaluator(FitEvaluator):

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

    def evaluate(self, cv_text: str, job_text: str) -> FitResult:
        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    temperature=0.2,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": f"CANDIDATE CV:\n{cv_text}\n\nJOB NOTICE:\n{job_text}"},
                    ],
                )
                data = json.loads(response.choices[0].message.content)
                return FitResult(**data)
            except Exception as e:
                logger.debug(f"OpenAI attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2)

        logger.warning("OpenAI evaluation failed after %d retries", self.max_retries)
        return FitResult(decision="ERROR", reasoning="failed after retries")
