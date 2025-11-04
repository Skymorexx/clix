.PHONY: help install dev dev-api dev-gui test test-coverage lint format check build build-api build-gui clean docker-build docker-up docker-down

# Default target
help:
	@echo "Anket Parser Monorepo - Available commands:"
	@echo ""
	@echo "  make install         - Install all dependencies (Python + Node.js)"
	@echo "  make dev            - Run API + GUI in development mode"
	@echo "  make dev-api        - Run only API in development mode"
	@echo "  make dev-gui        - Run only GUI in development mode"
	@echo ""
	@echo "  make test           - Run all tests"
	@echo "  make test-coverage  - Run tests with coverage report"
	@echo ""
	@echo "  make lint           - Run linters (ruff)"
	@echo "  make format         - Format code (black + prettier)"
	@echo "  make check          - Run lint + format checks"
	@echo ""
	@echo "  make build          - Build API + GUI for production"
	@echo "  make build-api      - Build API with PyInstaller"
	@echo "  make build-gui      - Build GUI with Tauri"
	@echo ""
	@echo "  make clean          - Clean build artifacts"
	@echo "  make docker-build   - Build Docker images"
	@echo "  make docker-up      - Start Docker services"
	@echo "  make docker-down    - Stop Docker services"

# Installation
install:
	@echo "Installing Python dependencies..."
	pip install -e ".[dev,build]"
	@echo "Installing Node.js dependencies..."
	cd apps/gui && npm install
	@echo "Installation complete!"

# Development
dev:
	@echo "Starting API and GUI in development mode..."
	@echo "API will run on http://localhost:8000"
	@echo "GUI will run on http://localhost:1420"
	@$(MAKE) -j 2 dev-api dev-gui

dev-api:
	@echo "Starting FastAPI development server..."
	cd apps/api && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-gui:
	@echo "Starting Tauri development server..."
	cd apps/gui && npm run tauri:dev

# Testing
test:
	@echo "Running tests..."
	pytest

test-coverage:
	@echo "Running tests with coverage..."
	pytest --cov=apps.api --cov=packages.core --cov-report=html --cov-report=term

# Linting and Formatting
lint:
	@echo "Running ruff..."
	ruff check apps/api packages/core packages/schemas

format:
	@echo "Formatting Python code with black..."
	black apps/api packages/core packages/schemas
	@echo "Formatting TypeScript code with prettier..."
	cd apps/gui && npm run format

check: lint
	@echo "Running format checks..."
	black --check apps/api packages/core packages/schemas
	@echo "All checks passed!"

# Building
build: build-api build-gui
	@echo "Build complete!"

build-api:
	@echo "Building API with PyInstaller..."
	pyinstaller --onefile \
		--name anket-parser-api \
		--add-data "packages/schemas/definitions:packages/schemas/definitions" \
		apps/api/app/main.py
	@echo "API build complete! Binary: dist/anket-parser-api"

build-gui:
	@echo "Building GUI with Tauri..."
	cd apps/gui && npm run tauri:build
	@echo "GUI build complete! Check apps/gui/src-tauri/target/release/"

# Cleaning
clean:
	@echo "Cleaning build artifacts..."
	rm -rf build/ dist/ *.egg-info
	rm -rf apps/api/build apps/api/dist apps/api/*.egg-info
	rm -rf apps/gui/dist apps/gui/src-tauri/target
	rm -rf .pytest_cache .coverage htmlcov
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	@echo "Clean complete!"

# Docker
docker-build:
	@echo "Building Docker images..."
	docker-compose build

docker-up:
	@echo "Starting Docker services..."
	docker-compose up -d

docker-down:
	@echo "Stopping Docker services..."
	docker-compose down

# Utility targets
.PHONY: api-shell gui-shell
api-shell:
	cd apps/api && python

gui-shell:
	cd apps/gui && npm run dev
