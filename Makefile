PYTHON ?= python

setup:
	$(PYTHON) -m venv .venv
	.venv/Scripts/python -m pip install --upgrade pip
	.venv/Scripts/python -m pip install -e .[dev]
	.venv/Scripts/python -m pip install streamlit==1.41.1 plotly==5.24.1

data:
	$(PYTHON) scripts/generate_data.py

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check src tests scripts app

run:
	$(PYTHON) -m streamlit run app/streamlit_app.py

eval:
	$(PYTHON) scripts/run_evaluation.py
