# Each target is one plain command; on Windows without make, run the command after the colon by hand.
PYTHON ?= python

.PHONY: setup data test lint eval eval-agent smoke dbt app api

setup:
	$(PYTHON) -m pip install -r requirements.txt

data:
	$(PYTHON) -m data_gen.generate

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m bandit -q -r data_gen resolver eval api app scripts

# Rules mode needs no key. Add the model modes when a key (agent) or Ollama (agent_local) is available.
eval:
	$(PYTHON) -m eval.run_eval --modes rules

eval-agent:
	$(PYTHON) -m eval.run_eval --modes agent

smoke:
	$(PYTHON) -m eval.run_eval --smoke

dbt:
	$(PYTHON) scripts/run_dbt.py

app:
	$(PYTHON) -m streamlit run app/streamlit_app.py

api:
	$(PYTHON) -m uvicorn api.main:app --reload
