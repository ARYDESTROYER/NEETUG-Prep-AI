LOCAL_COMPOSE = docker compose -f compose.yaml -f compose.local.yaml

.PHONY: install install-web migrate seed seed-mock seed-mock-dry-run audit-mock audit-mock-db seed-preview seed-preview-dry-run audit-preview audit-preview-db compose-seed-preview compose-audit-preview compose-up-preview test test-all test-web lint lint-web format check check-all check-web dependencies backup-restore-drill run run-web worker beat

install:
	uv sync --frozen --all-groups

install-web:
	cd web && npm ci

migrate:
	uv run python manage.py migrate

seed:
	uv run python manage.py seed_neetpg

seed-mock:
	uv run python manage.py seed_neetpg_mock_v1

seed-mock-dry-run:
	uv run python manage.py seed_neetpg_mock_v1 --dry-run

audit-mock:
	uv run python manage.py audit_neetpg_mock_v1

audit-mock-db:
	uv run python manage.py audit_neetpg_mock_v1 --database

seed-preview:
	uv run python manage.py seed_neetpg_local_preview

seed-preview-dry-run:
	uv run python manage.py seed_neetpg_local_preview --dry-run

audit-preview:
	uv run python manage.py audit_neetpg_mock_v1
	uv run python manage.py audit_neetpg_requested_concepts_v1
	uv run python manage.py audit_neetpg_high_weightage_v1
	uv run python manage.py audit_neetpg_image_v1

audit-preview-db:
	uv run python manage.py audit_neetpg_mock_v1 --database
	uv run python manage.py audit_neetpg_requested_concepts_v1 --database
	uv run python manage.py audit_neetpg_high_weightage_v1 --database
	uv run python manage.py audit_neetpg_image_v1 --database

compose-seed-preview:
	$(LOCAL_COMPOSE) exec -T api uv run --no-sync python manage.py seed_neetpg_local_preview

compose-audit-preview:
	$(LOCAL_COMPOSE) exec -T api uv run --no-sync python manage.py audit_neetpg_mock_v1 --database
	$(LOCAL_COMPOSE) exec -T api uv run --no-sync python manage.py audit_neetpg_requested_concepts_v1 --database
	$(LOCAL_COMPOSE) exec -T api uv run --no-sync python manage.py audit_neetpg_high_weightage_v1 --database
	$(LOCAL_COMPOSE) exec -T api uv run --no-sync python manage.py audit_neetpg_image_v1 --database

compose-up-preview:
	$(LOCAL_COMPOSE) up --build --detach --wait
	$(MAKE) compose-seed-preview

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

backup-restore-drill:
	uv run python ops/backup_restore_drill.py

check: lint test-all
	uv lock --check
	uv run mypy accounts assessments common curriculum learning question_bank tutor config ops
	uv run python manage.py makemigrations --check --dry-run
	uv run python manage.py spectacular --file /tmp/neetpg-schema.yaml --validate
	DJANGO_DEBUG=false DJANGO_SECRET_KEY=local-check-B7q4Vx9L2m8R5s1K6z3N0p7T4w8F2h9C5d1J6y3Q0-secret-not-for-production GATEWAY_CLIENT_IDENTITY_SECRET=local-check-independent-gateway-signing-secret-B8r2Q9m4V7x1 DJANGO_SECURE_SSL_REDIRECT=true DJANGO_ALLOWED_HOSTS=api.example.test CACHE_URL=redis://cache.example.test:6379/2 DATABASE_URL=postgresql://ci:ci@127.0.0.1:5432/ci PUBLIC_BASE_URL=https://api.example.test uv run python manage.py check --deploy
	uv run bandit -q -c pyproject.toml -r accounts assessments common curriculum learning question_bank tutor ops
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
