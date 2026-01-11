# Makefile for AI Ticket Intelligence System
# Provides convenient commands for Docker operations

.PHONY: help build up down logs clean test migrate shell db-shell

# Default target
help:
	@echo "AI Ticket Intelligence System - Docker Commands"
	@echo ""
	@echo "Available commands:"
	@echo "  make build         - Build Docker images"
	@echo "  make up            - Start all services (development)"
	@echo "  make up-prod       - Start all services (production)"
	@echo "  make down          - Stop all services"
	@echo "  make restart       - Restart all services"
	@echo "  make logs          - View logs from all services"
	@echo "  make logs-app      - View application logs"
	@echo "  make logs-db       - View database logs"
	@echo "  make clean         - Stop and remove all containers, networks, and volumes"
	@echo "  make test          - Run tests inside container"
	@echo "  make migrate       - Run database migrations"
	@echo "  make migrate-create - Create new migration"
	@echo "  make shell         - Open shell in application container"
	@echo "  make db-shell      - Open PostgreSQL shell"
	@echo "  make mongo-shell   - Open MongoDB shell"
	@echo "  make ps            - List running containers"
	@echo "  make rebuild       - Rebuild and restart services"
	@echo ""

# Build Docker images
build:
	docker-compose build

# Start services in development mode
up:
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# Start services in production mode
up-prod:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Stop services
down:
	docker-compose down

# Restart services
restart: down up

# View logs
logs:
	docker-compose logs -f

# View application logs
logs-app:
	docker-compose logs -f app

# View database logs
logs-db:
	docker-compose logs -f postgres mongodb

# Clean everything
clean:
	docker-compose down -v --remove-orphans
	docker system prune -f

# Run tests
test:
	docker-compose exec app pytest tests/ -v

# Run database migrations
migrate:
	docker-compose run --rm migrations

# Create new migration
migrate-create:
	@read -p "Enter migration message: " message; \
	docker-compose exec app alembic revision --autogenerate -m "$$message"

# Open shell in application container
shell:
	docker-compose exec app bash

# Open PostgreSQL shell
db-shell:
	docker-compose exec postgres psql -U postgres -d ai_ticket_intelligence

# Open MongoDB shell
mongo-shell:
	docker-compose exec mongodb mongosh -u admin -p admin

# List running containers
ps:
	docker-compose ps

# Rebuild and restart
rebuild:
	docker-compose down
	docker-compose build --no-cache
	docker-compose up -d

# Initialize development environment
init-dev:
	@echo "Initializing development environment..."
	@cp .env.example .env
	@echo "Created .env file from .env.example"
	@echo "Please update .env with your API keys and configurations"
	@make build
	@make up
	@echo "Waiting for services to be ready..."
	@sleep 10
	@make migrate
	@echo "Development environment ready!"

# Health check
health:
	@echo "Checking service health..."
	@curl -f http://localhost:8000/health || echo "App is not responding"
	@docker-compose exec postgres pg_isready || echo "PostgreSQL is not ready"
	@docker-compose exec mongodb mongosh --eval "db.adminCommand('ping')" || echo "MongoDB is not ready"
