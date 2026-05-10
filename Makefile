PY = .venv/bin/python3

help:
	@echo "Available commands:"
	@echo "  setup     - Create venv, install dependencies and package"
	@echo "  import    - Copy PDFs from ~/Download/ to notices/"
	@echo "  run       - Run full pipeline: extract, evaluate, generate, open dashboard"
	@echo "  rerun     - Clear past results and re-evaluate from scratch"
	@echo "  pipeline  - Extract PDFs, evaluate fit, write vacancies.json"
	@echo "  generate  - Regenerate dashboard.html from existing vacancies.json"
	@echo "  test      - Run test suite"
	@echo "  view      - Open dashboard in browser"

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt
	.venv/bin/pip install -e vacancy_parser/

import:
	@ls ~/Download/vacancyNoti.*.pdf | wc -l
	cp ~/Download/vacancyNoti.*.pdf notices/

run: pipeline view

rerun: clean run

clean:
	rm -f vacancies.json output/cache.json
	rm -f data/vacancies/*.txt

pipeline:
	$(PY) -m vacancy_pipeline.cli

generate:
	$(PY) -m vacancy_pipeline.reporters.html

test:
	$(PY) -m pytest tests/ -v

view:
	open dashboard.html
