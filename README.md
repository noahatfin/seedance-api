# Seedance API

REST API wrapping ByteDance Jimeng's Seedance 2.0 / 2.0 Fast video generation.

## Quick Start

```bash
cp .env.example .env
# Edit .env with your Redis URL and admin key

docker compose up
```

API available at `http://localhost:8000`.

## Usage

### Create API Key (admin)

```bash
curl -X POST http://localhost:8000/v1/admin/api-keys \
  -H "Authorization: Bearer YOUR_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "My App"}'
```

### Add Jimeng Account (admin)

```bash
curl -X POST http://localhost:8000/v1/admin/accounts \
  -H "Authorization: Bearer YOUR_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "Account 1", "cookies": "SESSION_COOKIE_HERE"}'
```

### Submit Video Generation

```bash
curl -X POST http://localhost:8000/v1/generations \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "seedance-2.0-fast",
    "mode": "universal",
    "prompt": "A cat dancing on a table",
    "reference_images": ["https://example.com/cat.png"],
    "webhook_url": "https://myapp.com/callback"
  }'
```

### Check Status

```bash
curl http://localhost:8000/v1/generations/gen_abc123 \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest tests/ -v
```

## Deployment (Railway)

Deploy 4 services: `api`, `worker`, `redis`, `beat`. See `docker-compose.yml` for service definitions.
