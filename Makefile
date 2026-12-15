.DEFAULT_GOAL := help
PYTHON ?= python

.PHONY: help setup dev test lint build

help:
	@$(PYTHON) tools/tasks.py --help

setup:
	$(PYTHON) tools/tasks.py setup

dev:
	$(PYTHON) tools/tasks.py dev

test:
	$(PYTHON) tools/tasks.py test

lint:
	$(PYTHON) tools/tasks.py lint

build:
	$(PYTHON) tools/tasks.py build
