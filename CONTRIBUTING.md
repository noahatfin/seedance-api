# Contributing

## Development Setup

1. Clone the repo
2. Set up Python environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Set up frontend:
   ```bash
   cd web && npm install && cd ..
   ```
4. Start Redis:
   ```bash
   docker run -d -p 6379:6379 redis:7-alpine
   ```
5. Run tests:
   ```bash
   pytest tests/ -v
   ```

## Making Changes

- Write tests for new features
- Run `pytest tests/ -v` before submitting
- Build frontend: `cd web && npm run build`
- Follow existing code patterns

## Pull Requests

- Keep PRs focused on a single change
- Include tests for new functionality
- Update documentation if needed
