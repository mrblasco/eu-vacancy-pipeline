from vacancy_pipeline.domain.models import FitResult


class FitEvaluator:
    def evaluate(self, cv_text: str, job_text: str) -> FitResult:
        raise NotImplementedError
