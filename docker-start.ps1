# AI Collections Agent - Docker Quick Start Script (PowerShell)

$ErrorActionPreference = "Stop"

Write-Host "🚀 AI Collections Agent - Docker Setup" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# Check if Docker is installed
try {
    docker --version | Out-Null
} catch {
    Write-Host "❌ Error: Docker is not installed" -ForegroundColor Red
    Write-Host "Please install Docker from https://docs.docker.com/get-docker/"
    exit 1
}

# Check if Docker Compose is installed
try {
    docker-compose --version | Out-Null
} catch {
    try {
        docker compose version | Out-Null
    } catch {
        Write-Host "❌ Error: Docker Compose is not installed" -ForegroundColor Red
        Write-Host "Please install Docker Compose from https://docs.docker.com/compose/install/"
        exit 1
    }
}

# Check if .env file exists
if (-not (Test-Path .env)) {
    Write-Host "⚠️  Warning: .env file not found" -ForegroundColor Yellow
    Write-Host "Creating .env from .env.example..."
    Copy-Item .env.example .env
    Write-Host "✅ Created .env file" -ForegroundColor Green
    Write-Host ""
    Write-Host "⚠️  IMPORTANT: Please edit .env and configure the following required variables:" -ForegroundColor Yellow
    Write-Host "   - GOOGLE_CLOUD_PROJECT"
    Write-Host "   - GOOGLE_APPLICATION_CREDENTIALS"
    Write-Host "   - PINECONE_API_KEY"
    Write-Host "   - PINECONE_ENVIRONMENT"
    Write-Host "   - IMAP_HOST, IMAP_USERNAME, IMAP_PASSWORD"
    Write-Host "   - SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD"
    Write-Host "   - COLLECTOR_EMAIL"
    Write-Host ""
    Read-Host "Press Enter after you've configured .env, or Ctrl+C to exit"
}

Write-Host "📦 Building Docker images..." -ForegroundColor Cyan
docker-compose build

Write-Host ""
Write-Host "🚀 Starting services..." -ForegroundColor Cyan
docker-compose up -d

Write-Host ""
Write-Host "⏳ Waiting for services to be healthy..." -ForegroundColor Cyan
Start-Sleep -Seconds 10

# Check service health
Write-Host ""
Write-Host "🔍 Checking service status..." -ForegroundColor Cyan
docker-compose ps

Write-Host ""
Write-Host "📊 Running database migrations..." -ForegroundColor Cyan
docker-compose exec -T app alembic upgrade head

Write-Host ""
Write-Host "✅ Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "📍 Application is running at: http://localhost:8000" -ForegroundColor Cyan
Write-Host "📍 Health check: http://localhost:8000/health" -ForegroundColor Cyan
Write-Host ""
Write-Host "Useful commands:" -ForegroundColor Yellow
Write-Host "  View logs:        docker-compose logs -f"
Write-Host "  Stop services:    docker-compose down"
Write-Host "  Restart:          docker-compose restart"
Write-Host "  Shell access:     docker-compose exec app bash"
Write-Host ""
Write-Host "For more information, see docs/docker-deployment.md"
