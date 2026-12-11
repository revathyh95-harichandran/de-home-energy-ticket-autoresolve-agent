# Each target is one plain command; on Windows without make, run the command after the colon by hand.
PYTHON ?= python

.PHONY: setup data test lint

setup:
	$(PYTHON) -m pip install -r requirements.txt

data:
	$(PYTHON) -m data_gen.generate

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m bandit -q -r data_gen resolver -x tests
