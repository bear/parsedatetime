.PHONY: dev info clean docs lint test

help:
	@echo "  dev         install all dev and production dependencies (virtualenv is assumed)"
	@echo "  clean       remove unwanted stuff"
	@echo "  lint        check style with flake8"
	@echo "  test        run tests"
	@echo "  build       generate source and wheel dist files"
	@echo "  upload      generate source and wheel dist files and upload them"

info:
	@uv --version
	@uv run python --version

env: info
	uv sync --locked

dev: env

clean:
	rm -fr build
	rm -fr dist
	find . -name '*.pyc' -exec rm -f {} \;
	find . -name '*.pyo' -exec rm -f {} \;
	find . -name '*~' -exec rm -f {} \;

docs:
	uv run --locked epydoc --html --config epydoc.conf

lint: clean
	uv run --locked flake8 parsedatetime  > violations.txt
	uv run --locked mypy parsedatetime   >> violations.txt

test: clean
	uv run --locked pytest

coverage: clean
	@uv run --locked coverage run --source=parsedatetime -m pytest
	@uv run --locked coverage html
	@uv run --locked coverage report

check: clean lint
	uv run --locked check-manifest

build: check
	uv run --locked python -m build
	uv run --locked twine check dist/*

# requires PyPI Twine - brew install pypi-twine
upload: build
	twine upload dist/*
