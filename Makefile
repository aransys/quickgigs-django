# Common developer commands for QuickGigs.
# Run `make help` to see what's available.

PYTHON ?= python
MANAGE = $(PYTHON) manage.py

.PHONY: help install dev run migrate makemigrations shell test lint format check \
        clean docker-build docker-up docker-down docker-logs collectstatic superuser \
        assets css css-watch seed

help:  ## Show this help.
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage: make <target>\n\nTargets:\n"} \
	    /^[a-zA-Z_-]+:.*?##/ { printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

install:  ## Install runtime + dev dependencies into the current Python env.
	pip install -U pip
	pip install -r requirements.txt -r requirements-dev.txt

dev: install  ## Bootstrap a local dev environment (install + migrate).
	$(MANAGE) migrate

run:  ## Run the Django dev server on http://localhost:8000.
	$(MANAGE) runserver 0.0.0.0:8000

migrate:  ## Apply database migrations.
	$(MANAGE) migrate

makemigrations:  ## Generate migrations from current models.
	$(MANAGE) makemigrations

shell:  ## Open a Django shell.
	$(MANAGE) shell

superuser:  ## Create an admin superuser.
	$(MANAGE) createsuperuser

collectstatic:  ## Collect static assets into STATIC_ROOT.
	$(MANAGE) collectstatic --noinput

test:  ## Run the test suite.
	pytest

lint:  ## Lint the codebase with ruff.
	ruff check .

format:  ## Format the codebase with ruff.
	ruff format .

check: lint  ## Run all static checks.
	$(MANAGE) check --deploy --fail-level WARNING || true

clean:  ## Remove caches and build artifacts (does not touch your database).
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -prune -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -prune -exec rm -rf {} +
	rm -rf .coverage htmlcov staticfiles

# ----- Front-end assets --------------------------------------------------------
# Tailwind's standalone CLI (no Node needed) is downloaded into .bin/ and
# verified against the release checksums. Alpine and the Inter font are
# vendored into static/ so pages don't depend on third-party CDNs.

TAILWIND_VERSION := v3.4.17
ALPINE_VERSION   := 3.13.5
INTER_VERSION    := 5.1.0
TAILWIND         := .bin/tailwindcss

UNAME_S := $(shell uname -s)
UNAME_M := $(shell uname -m)
ifeq ($(UNAME_S),Darwin)
  TW_OS := macos
else
  TW_OS := linux
endif
ifneq (,$(filter $(UNAME_M),arm64 aarch64))
  TW_ARCH := arm64
else
  TW_ARCH := x64
endif
TW_ASSET := tailwindcss-$(TW_OS)-$(TW_ARCH)
TW_URL   := https://github.com/tailwindlabs/tailwindcss/releases/download/$(TAILWIND_VERSION)

$(TAILWIND):
	mkdir -p .bin
	curl -fsSL -o $@ $(TW_URL)/$(TW_ASSET)
	curl -fsSL $(TW_URL)/sha256sums.txt | grep -E " (\./)?$(TW_ASSET)$$" \
	  | sed -E 's|(\./)?$(TW_ASSET)$$|$@|' | shasum -a 256 -c -
	chmod +x $@

assets: $(TAILWIND)  ## Download Tailwind CLI, Alpine.js and the Inter font, then build CSS.
	mkdir -p static/js static/fonts
	curl -fsSL -o static/js/alpine.min.js \
	  https://cdn.jsdelivr.net/npm/alpinejs@$(ALPINE_VERSION)/dist/cdn.min.js
	curl -fsSL -o static/fonts/inter-latin-wght-normal.woff2 \
	  https://cdn.jsdelivr.net/npm/@fontsource-variable/inter@$(INTER_VERSION)/files/inter-latin-wght-normal.woff2
	$(MAKE) css

css: $(TAILWIND)  ## Build static/css/app.css (minified). Re-run after editing templates.
	$(TAILWIND) -c tailwind.config.js -i assets/tailwind.css -o static/css/app.css --minify

css-watch: $(TAILWIND)  ## Rebuild CSS automatically while you edit templates.
	$(TAILWIND) -c tailwind.config.js -i assets/tailwind.css -o static/css/app.css --watch

seed:  ## Load demo users, gigs and applications (safe to re-run).
	$(MANAGE) seed_demo

docker-build:  ## Build the Docker image.
	docker compose build

docker-up:  ## Start the dev stack (web + Postgres).
	docker compose up

docker-down:  ## Stop the dev stack.
	docker compose down

docker-logs:  ## Tail logs from the web service.
	docker compose logs -f web
