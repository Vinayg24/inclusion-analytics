# Makefile for Inclusion Analytics ML Package

PYTHON ?= python

.PHONY: help install train-attrition train-platform train-promotion train-platform-promotion fairness-audit test check clean

help:
	@echo "Available commands:"
	@echo "  make install                  Install ML dependencies from requirements.txt"
	@echo "  make train-platform           Train platform Attrition Risk model (v1.0.0)"
	@echo "  make train-platform-promotion Train platform Promotion Velocity model (v1.0.0)"
	@echo "  make fairness-audit           Run comprehensive Fairlearn audit & mitigation suite"
	@echo "  make test                     Run comprehensive pytest verification suite"
	@echo "  make check                    Execute all tests, model training, and fairness audit"
	@echo "  make clean                    Remove temporary artifacts and cache"

install:
	$(PYTHON) -m pip install -r requirements.txt

train-attrition:
	$(PYTHON) -m ml.src.train_attrition

train-platform:
	$(PYTHON) -m ml.src.train_platform

train-promotion:
	$(PYTHON) -m ml.src.train_promotion

train-platform-promotion:
	$(PYTHON) -m ml.src.train_platform_promotion

fairness-audit:
	$(PYTHON) -m ml.src.run_fairness_audit

test:
	pytest ml/tests -v

check: test train-platform train-platform-promotion fairness-audit

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +

