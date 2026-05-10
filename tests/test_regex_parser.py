import pytest
from vacancy_pipeline.adapters.regex_parser import RegexParser

parser = RegexParser()

# Minimal fixture that exercises all regex patterns
SAMPLE = """
European Commission

 Vacancy notice COM/2025/123 (Status: Published)

SENIOR POLICY ANALYST (AD7/AD9)
GROW.A.1 Internal Market Policy
BRUSSELS(Belgium)
COM number: COM/2025/123 Publication: from 01/04/2025 to 15/04/2025 until 12.00 hours

Job Properties
 Job ID: 100001
 Job available from: 01/05/2025
 Management job: no
 Budget: Admin
 Security clearance required: no

The closing date for registration is 15/04/2025.

Contact: john.doe@ec.europa.eu
"""

MANAGEMENT_SAMPLE = SAMPLE.replace("Management job: no", "Management job: yes")
MISSING_FIELDS_SAMPLE = "Some random text with no structured fields."


def test_com_number():
    v = parser.parse(SAMPLE, "job1.txt")
    assert v.com_number == "COM/2025/123"


def test_title():
    v = parser.parse(SAMPLE, "job1.txt")
    assert "POLICY ANALYST" in v.title


def test_grade():
    v = parser.parse(SAMPLE, "job1.txt")
    assert v.grade == "AD7/AD9"


def test_location():
    v = parser.parse(SAMPLE, "job1.txt")
    assert v.location == "BRUSSELS(Belgium)"


def test_closing_date():
    v = parser.parse(SAMPLE, "job1.txt")
    assert v.closing_date == "15/04/2025"


def test_job_id():
    v = parser.parse(SAMPLE, "job1.txt")
    assert v.job_id == "100001"


def test_management_job_no():
    v = parser.parse(SAMPLE, "job1.txt")
    assert v.management_job == "no"


def test_management_job_yes():
    v = parser.parse(MANAGEMENT_SAMPLE, "job2.txt")
    assert v.management_job == "yes"


def test_budget():
    v = parser.parse(SAMPLE, "job1.txt")
    assert v.budget == "Admin"


def test_contact_email():
    v = parser.parse(SAMPLE, "job1.txt")
    assert v.contact_email == "john.doe@ec.europa.eu"


def test_pub_dates():
    v = parser.parse(SAMPLE, "job1.txt")
    assert v.pub_from == "01/04/2025"
    assert v.pub_to == "15/04/2025"


def test_filename_preserved():
    v = parser.parse(SAMPLE, "job42.txt")
    assert v.file == "job42.txt"


def test_missing_fields_return_defaults():
    v = parser.parse(MISSING_FIELDS_SAMPLE, "job0.txt")
    assert v.com_number == ""
    assert v.title == ""
    assert v.closing_date is None
    assert v.raw_text == MISSING_FIELDS_SAMPLE
