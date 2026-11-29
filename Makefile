.DEFAULT_GOAL := help

OLLAMA_MODEL ?= qwen2.5:3b
OLLAMA_PORT ?= 11435
NOTES_DIR ?= ./data

export OLLAMA_MODEL OLLAMA_PORT NOTES_DIR

.PHONY: help ollama model build cli cli-local stop

help:
	@echo "Targets: ollama, model, build, cli, cli-local, stop. Pass ARGS for CLI options."

ollama:
	docker volume create ollama
	docker compose up -d --wait ollama

model:
	docker compose exec ollama ollama pull $(OLLAMA_MODEL)

build:
	docker compose build cli

cli:
	docker compose run --rm --build cli $(ARGS)

stop:
	docker compose stop ollama
