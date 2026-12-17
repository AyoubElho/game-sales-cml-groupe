SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
IMAGE ?= game-sales-cml
.PHONY: check build test experiment reproduce
check:
	@command -v git >/dev/null
	@command -v docker >/dev/null
	@docker info >/dev/null
build: check
	docker build -t $(IMAGE) .
test:
	docker run --rm --network none $(IMAGE) python -m unittest discover -s tests -v
experiment:
	mkdir -p reports
	docker run --rm --network none --user "$$(id -u):$$(id -g)" -e GITHUB_SHA="$$(git rev-parse HEAD)" -v "$$PWD/reports:/app/reports" $(IMAGE)
reproduce:
	mkdir -p reports
	{ $(MAKE) build && $(MAKE) test && $(MAKE) experiment && echo "Reproduction completed. Results: reports/"; } 2>&1 | tee reports/reproduce.log
