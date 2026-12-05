DC = docker compose --env-file .env -f docker-compose.yml
DEV = $(DC) -f docker-compose.dev.yml
.PHONY: config build up dev down logs test migrate backup
config:
	$(DC) config --quiet
build:
	$(DC) build
up:
	$(DC) up -d --wait
dev:
	$(DEV) up -d --build --wait
down:
	$(DC) down
logs:
	$(DC) logs --tail=50 -f backend
test:
	bash scripts/test.sh
migrate:
	$(DC) run --rm migrate
backup:
	bash deploy/backup.sh
