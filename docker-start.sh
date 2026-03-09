#!/bin/bash

# AI Collections Agent - Docker Quick Start Script

set -e

echo "🚀 AI Collections Agent - Docker Setup"
echo "======================================"
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Error: Docker is not installed"
    echo "Please install Docker from https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Error: Docker Compose is not installed"
    echo "Please install Docker Compose from https://docs.docker.com/compose/install/"
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  Warning: .env file not found"
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "✅ Created .env file"
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env and configure the following required variables:"
    echo "   - GOOGLE_CLOUD_PROJECT"
    echo "   - GOOGLE_APPLICATION_CREDENTIALS"
    echo "   - PINECONE_API_KEY"
    echo "   - PINECONE_ENVIRONMENT"
    echo "   - IMAP_HOST, IMAP_USERNAME, IMAP_PASSWORD"
    echo "   - SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD"
    echo "   - COLLECTOR_EMAIL"
    echo ""
    read -p "Press Enter after you've configured .env, or Ctrl+C to exit..."
fi

echo "📦 Building Docker images..."
docker-compose build

echo ""
echo "🚀 Starting services..."
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be healthy..."
sleep 10

# Check service health
echo ""
echo "🔍 Checking service status..."
docker-compose ps

echo ""
echo "📊 Running database migrations..."
docker-compose exec -T app alembic upgrade head

echo ""
echo "✅ Setup complete!"
echo ""
echo "📍 Application is running at: http://localhost:8000"
echo "📍 Health check: http://localhost:8000/health"
echo ""
echo "Useful commands:"
echo "  View logs:        docker-compose logs -f"
echo "  Stop services:    docker-compose down"
echo "  Restart:          docker-compose restart"
echo "  Shell access:     docker-compose exec app bash"
echo ""
echo "For more information, see docs/docker-deployment.md"
