.PHONY: install test lint demo demo-ollama

install:
	pip install -e ".[dev]"

test:
	pytest

lint:
	ruff check . && ruff format --check .

demo:
	python -m iot_incident_agent demo --out docs

demo-ollama:
	python -m iot_incident_agent demo --out docs --llm ollama --model llama3.2
