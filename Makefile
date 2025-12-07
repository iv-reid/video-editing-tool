# Family Face Swap - Makefile
#
# Developer ergonomics for common tasks.
#
# Usage:
#   make roop        - Launch ROOP GUI
#   make simswap     - Run SimSwap (requires T, S, O variables)
#   make test        - Run tests
#   make fmt         - Format code
#   make clean       - Clean outputs and temp files
#   make help        - Show this help

.PHONY: help roop simswap simswap-demo test fmt lint clean setup

# Environment names
ENV_SIM := simswap-env
ENV_ROOP := roop-env

# Default target
.DEFAULT_GOAL := help

help:
	@echo "Family Face Swap - Available targets:"
	@echo ""
	@echo "  make roop              - Launch ROOP GUI"
	@echo "  make simswap T=... S=... O=...  - Run SimSwap swap"
	@echo "  make simswap-demo      - Run SimSwap with example files"
	@echo "  make test              - Run tests"
	@echo "  make fmt               - Format code with black"
	@echo "  make lint              - Lint code with ruff"
	@echo "  make clean             - Clean outputs and temp files"
	@echo "  make setup             - Run setup script"
	@echo ""
	@echo "SimSwap variables:"
	@echo "  T - Target video path"
	@echo "  S - Source face image path"
	@echo "  O - Output video path"
	@echo ""
	@echo "Example:"
	@echo "  make simswap T=data/source_videos/clip.mp4 S=data/faces/adult.jpg O=data/outputs/result.mp4"

roop:
	@echo "Launching ROOP GUI..."
	@echo "Instructions:"
	@echo "  1. Load source face image"
	@echo "  2. Load target video"
	@echo "  3. Click 'Swap'"
	@echo "  4. Export result"
	@echo ""
	conda run -n $(ENV_ROOP) python roop/run.py

simswap:
	@if [ -z "$(T)" ] || [ -z "$(S)" ] || [ -z "$(O)" ]; then \
		echo "ERROR: Missing required variables"; \
		echo "Usage: make simswap T=<target> S=<source> O=<output>"; \
		exit 1; \
	fi
	@echo "Running SimSwap..."
	@echo "  Target: $(T)"
	@echo "  Source: $(S)"
	@echo "  Output: $(O)"
	conda run -n $(ENV_SIM) python run_swap.py \
		--engine simswap \
		--target "$(T)" \
		--source "$(S)" \
		--out "$(O)" \
		--simswap-size 512

simswap-demo:
	@echo "Running SimSwap demo (requires example files)..."
	@if [ ! -f "data/source_videos/demo.mp4" ]; then \
		echo "ERROR: data/source_videos/demo.mp4 not found"; \
		echo "Place a demo video at data/source_videos/demo.mp4"; \
		exit 1; \
	fi
	@if [ ! -f "data/faces/demo.jpg" ]; then \
		echo "ERROR: data/faces/demo.jpg not found"; \
		echo "Place a demo face image at data/faces/demo.jpg"; \
		exit 1; \
	fi
	$(MAKE) simswap T=data/source_videos/demo.mp4 S=data/faces/demo.jpg O=data/outputs/demo_result.mp4

test:
	@echo "Running tests..."
	@if [ ! -d "tests" ]; then \
		echo "No tests directory found. Skipping."; \
	else \
		conda run -n $(ENV_SIM) pytest -v tests/; \
	fi

fmt:
	@echo "Formatting code with black..."
	@if command -v black >/dev/null 2>&1; then \
		black .; \
		echo "✓ Code formatted"; \
	else \
		echo "black not installed. Install with: pip install black"; \
	fi

lint:
	@echo "Linting code with ruff..."
	@if command -v ruff >/dev/null 2>&1; then \
		ruff check --fix . || true; \
		echo "✓ Linting complete"; \
	else \
		echo "ruff not installed. Install with: pip install ruff"; \
	fi

clean:
	@echo "Cleaning outputs and temp files..."
	rm -rf data/outputs/*
	rm -rf tmp/*
	rm -rf logs/*
	rm -f *.log
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✓ Cleaned"

setup:
	@echo "Running setup script..."
	@if [ -f "setup.sh" ]; then \
		bash setup.sh; \
	else \
		echo "ERROR: setup.sh not found"; \
		exit 1; \
	fi

# Batch processing example
batch:
	@echo "Running batch processing..."
	@if [ -f "scripts/batch_swap.sh" ]; then \
		bash scripts/batch_swap.sh simswap; \
	else \
		echo "ERROR: scripts/batch_swap.sh not found"; \
		exit 1; \
	fi
