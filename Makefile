PY = .venv/bin/python3
DASHBOARD = output/dashboard.html

help:
	@echo "Available commands:"
	@echo "  setup     - Create venv, install dependencies and package"
	@echo "  import    - Copy PDFs from ~/Download/ to notices/"
	@echo "  run       - Run full pipeline: extract, evaluate, generate, open dashboard"
	@echo "  rerun     - Clear past results and re-evaluate from scratch"
	@echo "  pipeline  - Extract PDFs, evaluate fit, write vacancies.json"
	@echo "  generate  - Regenerate dashboard.html from existing vacancies.json"
	@echo "  test      - Run test suite"
	@echo "  serve     - Start local server with edit + PDF generation support"
	@echo "  view      - Open dashboard in browser (read-only, no server)"

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt
	.venv/bin/pip install -e .

import:
	@mkdir -p notices
	@find ~/Downloads -name 'vacancyNotifi*' -exec cp {} notices \;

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

serve:
	$(PY) -m vacancy_pipeline.server

# ----- Dashboard -----
view: $(DASHBOARD)
	@open $<	

$(DASHBOARD): output/vacancies.json
	@echo "Generating dashboard..."
	$(PY) -m vacancy_pipeline.reporters.html

applications/%.pdf: output/cover_letters/%.md
	pandoc $< -o $@ \
		--pdf-engine=xelatex \
		-V documentclass=letter \
		-V mainfont="Avenir" \
		-V fontsize=11pt \
		-V geometry:"left=2.2cm,right=2.2cm,top=2.2cm,bottom=2.2cm" \
		-V linestretch=1.2 \
		-V colorlinks=false \
		-V lang=en-US

