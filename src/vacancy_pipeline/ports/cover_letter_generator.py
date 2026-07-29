from typing import List


class CoverLetterGenerator:
    def generate(
        self,
        cv_text: str,
        job_text: str,
        template: str,
        strengths: List[str],
        gaps: List[str],
    ) -> str:
        raise NotImplementedError
