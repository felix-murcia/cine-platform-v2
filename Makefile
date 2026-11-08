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
	# La suite hace create_all/drop_all: usar base desechable, nunca la de la app.
	docker compose -f docker-compose.yml exec -T postgres sh -c 'psql -U "$$POSTGRES_USER" -d postgres -tc "SELECT 1 FROM pg_database WHERE datname='"'"'cine_platform_test'"'"'" | grep -q 1 || createdb -U "$$POSTGRES_USER" cine_platform_test'
	TEST_DATABASE_URL=$${TEST_DATABASE_URL:-postgresql://cine_user:dev_pass@localhost:5440/cine_platform_test} python3 -m pytest -x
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