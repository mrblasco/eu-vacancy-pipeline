from vacancy_pipeline.domain.models import Vacancy


class VacancyParser:
    def parse(self, text: str, filename: str) -> Vacancy:
        raise NotImplementedError
