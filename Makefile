## Phalanx — federated learning on the latest Flower (flwr 1.42 app-model).
## An OTel-observable FL research testbed: a federated LoRA fine-tune of a tiny BERT,
## aggregating only the adapters.
##
## Common targets:
##   make sync     Install dependencies (every extra + dev group)
##   make lint     ruff format --check + ruff check + ty + actionlint
##   make zizmor   Security scan of the GitHub Actions workflows
##   make test     Run the test suite
##   make smoke    Fast 2-round federated simulation (sanity check)
##   make run      Full federated simulation (flwr run, streamed)
##   make trace    Run with console OTel traces (no collector needed)
##   make otel-up      Start Jaeger for traces (UI :16686, OTLP :4317)
##   make otel-aspire  Start Aspire Dashboard for traces + metrics (UI :18888, OTLP :18889)
##   make otel-down    Stop both
##   make audit    Security scan (pip-audit)
##
## Simulation knobs: app config via --run-config 'num-server-rounds=5 partitioner="iid"';
## federation size via --federation-config 'num-supernodes=10' (see FEDCFG below).

.PHONY: help sync lint zizmor fmt test test-cov run smoke trace otel-up otel-aspire otel-down audit docs clean
.DEFAULT_GOAL := help

export UV_PROJECT_ENVIRONMENT ?= .venv
# Run inside the project env with the model/data stack present (torch + HF).
UVX := uv run --no-active --all-extras
# Simulation Runtime settings: SuperLink state since flwr 1.28, so pass per run.
FEDCFG := --federation-config "num-supernodes=5 client-resources-num-cpus=2 client-resources-num-gpus=0.0"
# Advisories pip-audit may skip: each needs a reason and a recheck date. The pyproject
# [tool.uv] overrides reach the ray, datasets and fsspec fixes.
# CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9, added 2026-12-22): pillow <=13.0.0 ImageMath I-mode
# divide/modulo by -1 can raise SIGFPE. No fixed release yet; phalanx and its deps
# (torchvision, transformers, matplotlib) never call PIL.ImageMath.
# https://github.com/advisories/GHSA-rr9w-vmjp-9cg9
# Re-check when pillow ships a fix (13.1.0 is due 2027-01-02), then bump and drop this (#151).
AUDIT_IGNORES := GHSA-rr9w-vmjp-9cg9

help:                      ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort \
		| awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-12s\033[0m %s\n",$$1,$$2}'

sync:                      ## Install all dependencies (torch: CPU, CUDA 13 on Linux aarch64)
	uv sync --all-extras

lint:                      ## ruff format check + ruff lint + ty type-check + actionlint
	uv run --no-active ruff format --check .
	uv run --no-active ruff check .
	uv run --no-active ty check
	uv run --no-active actionlint

zizmor:                    ## Security scan of .github/workflows/ (online audits need GH_TOKEN)
	uv run --no-active zizmor .github/workflows/

fmt:                       ## Apply ruff formatting + autofixes
	uv run --no-active ruff format .
	uv run --no-active ruff check --fix .

test:                      ## Run the test suite
	$(UVX) python -m pytest

test-cov:                  ## Run the test suite with coverage
	$(UVX) python -m pytest --cov=phalanx --cov-report=term-missing

run:                       ## Full federated simulation (flwr run, streamed)
	$(UVX) flwr run . local --stream $(FEDCFG)

smoke:                     ## Fast 2-round federated simulation (sanity check)
	$(UVX) flwr run . local --stream $(FEDCFG) --run-config "num-server-rounds=2 global-eval-size=500"

trace:                     ## Run with console OTel traces (no collector needed)
	OTEL_TRACES_EXPORTER=console $(UVX) flwr run . local --stream $(FEDCFG)

otel-up:                   ## Start Jaeger (traces): UI localhost:16686, OTLP localhost:4317
	docker compose up -d --wait jaeger

otel-aspire:               ## Start Aspire Dashboard (traces + metrics): UI :18888, OTLP :18889
	docker compose --profile aspire up -d --wait aspire

otel-down:                 ## Stop the local OTel backends
	docker compose --profile aspire down

audit:                     ## Security scan (pip-audit over the locked deps)
	$(UVX) pip-audit $(addprefix --ignore-vuln ,$(AUDIT_IGNORES))

docs:                      ## Serve the Zensical docs site locally
	uv run --no-active zensical serve

clean:                     ## Remove caches + build artifacts
	rm -rf .ruff_cache .pytest_cache .hypothesis dist build site
	find . -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
	@find logs -name 'dev-*-*.log' ! -name '*-latest.log' -mtime +30 -delete 2>/dev/null || true
