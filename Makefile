.PHONY: setup lint test data train-bert train-llm eval tables serve clean

PYTHON ?= python3
VENV ?= .venv
VENV_BIN := $(VENV)/bin
PIP := $(VENV_BIN)/pip
PYTEST := $(if $(wildcard $(VENV_BIN)/pytest),$(VENV_BIN)/pytest,pytest)
RUFF := $(if $(wildcard $(VENV_BIN)/ruff),$(VENV_BIN)/ruff,ruff)

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -r requirements.lock
	$(PIP) install --no-deps --no-build-isolation -e .

lint:
	$(RUFF) check src tests
	$(RUFF) format --check src tests

test:
	$(PYTEST)

data:
	@echo "Data preparation pipeline will be implemented in Milestone M1 (m1-data-eval)."

train-bert:
	@echo "System B (BERT NER) training script will be implemented in Milestone M2 (m2-baselines)."

train-llm:
	@echo "System C (QLoRA LLM) training script will be implemented in Milestone M3 (m3-qlora)."

eval:
	@echo "Shared evaluation harness will be implemented in Milestone M1 (m1-data-eval)."

tables:
	@echo "Results table generator will be implemented in Milestone M2/M6."

serve:
	@echo "FastAPI + Gradio service will be implemented in Milestone M5 (m5-api-demo)."

clean:
	rm -rf $(VENV) .pytest_cache .ruff_cache build dist src/*.egg-info
