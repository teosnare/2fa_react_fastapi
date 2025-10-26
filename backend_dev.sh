#!/bin/bash

docker compose -f docker-mongo.yaml up -d
cd backend
MONGODB_HOST=localhost poetry run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000