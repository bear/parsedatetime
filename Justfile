# Development tasks. Run `just` to list them.
# Everything runs through uv against the locked environment (uv.lock).

uv := "uv run --locked"

[private]
default:
    @just --list

# print tool versions
info:
    @uv --version
    @{{uv}} python --version

# create or update the locked dev environment
env: info
    uv sync --locked

# remove build output and bytecode
clean:
    rm -r -f build dist
    find . -name '*.pyc' -delete
    find . -name '*.pyo' -delete
    find . -name '*~' -delete

# check style (ruff) and types (mypy)
lint: clean
    {{uv}} ruff format --check parsedatetime tests
    {{uv}} ruff check parsedatetime tests tools
    {{uv}} mypy parsedatetime tests

# run the tests
test: clean
    {{uv}} pytest

# run the tests with a coverage report
coverage: clean
    {{uv}} coverage run --source=parsedatetime -m pytest
    {{uv}} coverage html
    {{uv}} coverage report

# lint and verify the sdist contents
check: lint
    {{uv}} check-manifest

# build the sdist and wheel and validate them
build: check
    {{uv}} python -m build
    {{uv}} twine check dist/*

# upload to PyPI by hand (releases normally use the publish workflow)
upload: build
    {{uv}} twine upload dist/*

# compare the working tree with a released version (see tools/prerelease)
prerelease baseline:
    cd tools/prerelease && {{uv}} --project ../.. just all {{baseline}}

# the weekly checks (timing and ICU drift) against a release, or "latest"
prerelease-weekly baseline="latest":
    cd tools/prerelease && {{uv}} --project ../.. just weekly {{baseline}}
