build:
	mkdir -p ./backend/mongodb
	docker compose build

run: build
	docker compose up -d