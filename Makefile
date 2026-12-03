.DEFAULT_GOAL := help

DEEPSEEK_MODEL ?= deepseek-flash
NOTES_DIR ?= ./data

export DEEPSEEK_MODEL NOTES_DIR

.PHONY: help build cli cli-local telegram telegram-local stop

help:
	@echo "Targets: build, cli, cli-local, telegram, telegram-local, stop. Pass ARGS for options."

build:
	docker compose build cli

cli:
	docker compose run --rm --build -T cli $(ARGS)

cli-local:
	uv run --env-file .env recustos --model $(DEEPSEEK_MODEL) --notes "$(NOTES_DIR)" $(ARGS)

telegram:
	docker compose --profile telegram up -d --build telegram

telegram-local:
	uv run --env-file .env recustos-tg --model $(DEEPSEEK_MODEL) --notes "$(NOTES_DIR)" $(ARGS)

stop:
	docker compose stop telegram
