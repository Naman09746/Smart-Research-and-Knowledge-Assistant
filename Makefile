.PHONY: run worker test build down logs

run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

worker:
	celery -A ingestion.worker worker --loglevel=info

build:
	docker-compose up --build -d

down:
	docker-compose down

logs:
	docker-compose logs -f api

test:
	pytest -v --disable-warnings
