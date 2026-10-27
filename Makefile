.PHONY: all help dev prod test lint format migrate shell

all: help

help:
	@echo "Available commands:"
	@echo "  dev        - Start development environment"
	@echo "  prod       - Start production environment"
	@echo "  test       - Run tests"
	@echo "  lint       - Run linting"
	@echo "  format     - Format code"
	@echo "  migrate    - Run database migrations"
	@echo "  shell    - Open development shell"

dev:
	docker compose -f docker-compose.yml up --build

prod:
	docker compose -f docker-compose.prod.yml up --build

test:
	docker compose -f docker-compose.yml run --rm backend pytest -x
	# Also run frontend tests
	cd frontend && npm test -- --passWithNoTests

lint:
	docker compose -f docker-compose.yml run --rm backend ruff check src/
	cd frontend && npm run lint

format:
	docker compose -f docker-compose.yml run --rm backend ruff format src/
	cd frontend && npm run format

migrate:
	docker exec cine-platform-v2-backend-1 alembic upgrade head

shell:
	docker exec -it cine-platform-v2-backend-1 /bin/sh