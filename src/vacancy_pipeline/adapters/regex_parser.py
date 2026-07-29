import re
from vacancy_pipeline.domain.models import Vacancy
from vacancy_pipeline.ports.parser import VacancyParser


def _flip_date(dmy: str) -> str:
    """Convert dd/mm/yyyy to yyyy/mm/dd for proper lexicographic sorting."""
    parts = dmy.split("/")
    if len(parts) == 3:
        return f"{parts[2]}/{parts[1]}/{parts[0]}"
    return dmy


class RegexParser(VacancyParser):

    def parse(self, text: str, filename: str) -> Vacancy:
        def find(pattern, default=""):
            m = re.search(pattern, text, re.I)
            return m.group(1).strip() if m else default

        def find_date(pattern):
            raw = find(pattern)
            return _flip_date(raw) if raw else ""

        closing_raw = find(r"closing date for registration is\s+(\d{2}/\d{2}/\d{4})")

        return Vacancy(
            file=filename,
            com_number=find(r"Vacancy notice\s+(COM/\d+/\d+)"),
            title=find(r"(?:Published\))\s*\n+([^\n]{5,})"),
            unit=find(r"\n([A-Z]{2,}\.[A-Z0-9.]+[^\n]+)\n"),
            location=find(r"\n([A-Z][A-Z]+\([A-Za-z]+\))\n"),
            grade=find(r"\((AD\d+(?:/AD\d+)?)\)"),
            pub_from=find_date(r"from\s+(\d{2}/\d{2}/\d{4})"),
            pub_to=find_date(r"to\s+(\d{2}/\d{2}/\d{4})"),
            closing_date=_flip_date(closing_raw) if closing_raw else None,
            job_id=find(r"Job ID:\s+(\d+)"),
            management_job=find(r"Management job:\s+(yes|no)"),
            budget=find(r"Budget:\s+(\w+)"),
            contact_email=find(r"([a-zA-Z0-9._%+\-]+@ec\.europa\.eu)"),
            raw_text=text,
        )
