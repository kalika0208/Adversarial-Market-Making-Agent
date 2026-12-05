PY ?= python3
export PYTHONPATH := src

.PHONY: run test bench docker-run

# One command: builds nothing, installs nothing beyond requirements.txt, runs the
# sample tournament end-to-end (seconds; hard budget 3 minutes) and the test suite.
run:
	$(PY) -m mm.cli run --profile sample

test:
	$(PY) -m pytest -q

# Full benchmark: held-out seeds, ablations, latency percentiles, scaling (~5 min)
bench:
	$(PY) -m mm.cli bench

docker-run:
	docker build -t yubi-mm . && docker run --rm yubi-mm
