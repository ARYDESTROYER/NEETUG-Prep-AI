.PHONY: install install-web migrate seed test test-all test-web lint lint-web format check check-all check-web dependencies run run-web worker beat

install:
	uv sync --frozen --all-groups

install-web:
	cd web && npm ci

migrate:
	uv run python manage.py migrate

seed:
	uv run python manage.py seed_neetpg

test:
	uv run pytest -q

test-all:
	uv run pytest -n auto --cov --cov-report=term-missing --cov-report=xml

test-web:
	cd web && npm test

lint:
	uv run ruff check .
	uv run ruff format --check .

lint-web:
	cd web && npm run lint
	cd web && npm run typecheck

format:
	uv run ruff check --fix .
	uv run ruff format .

dependencies:
	uv export --quiet --frozen --no-dev --no-emit-project --format requirements-txt --output-file /tmp/neetpg-requirements.txt
	uv run pip-audit --no-deps --disable-pip --requirement /tmp/neetpg-requirements.txt

check: lint test-all
	uv lock --check
	uv run mypy accounts assessments common curriculum learning question_bank tutor config
	uv run python manage.py makemigrations --check --dry-run
	uv run python manage.py spectacular --file /tmp/neetpg-schema.yaml --validate
	DJANGO_DEBUG=false DJANGO_SECRET_KEY=local-check-B7q4Vx9L2m8R5s1K6z3N0p7T4w8F2h9C5d1J6y3Q0-secret-not-for-production DJANGO_SECURE_SSL_REDIRECT=true DJANGO_ALLOWED_HOSTS=api.example.test CACHE_URL=redis://cache.example.test:6379/2 DATABASE_URL=postgresql://ci:ci@127.0.0.1:5432/ci PUBLIC_BASE_URL=https://api.example.test uv run python manage.py check --deploy
	uv run bandit -q -c pyproject.toml -r accounts assessments common curriculum learning question_bank tutor
	$(MAKE) dependencies

check-all: check check-web

check-web: lint-web test-web
	cd web && npm audit --omit=dev --audit-level=moderate

run:
	uv run python manage.py runserver

run-web:
	cd web && npm run dev

worker:
	uv run celery -A config worker --loglevel=INFO

beat:
	uv run celery -A config beat --loglevel=INFO
