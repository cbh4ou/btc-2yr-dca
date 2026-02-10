<!-- Context: project-intelligence/navigation | Priority: critical | Version: 1.0 | Updated: 2026-02-09 -->

# Project Navigation

**Purpose**: Central hub for project documentation and key files.
**Last Updated**: 2026-02-09

## 🚀 Quick Routes

| Component | File Path | Description |
|-----------|-----------|-------------|
| **Entry Point** | `src/btc_dca_bot/main.py` | Bot lifecycle, config loading |
| **Strategy** | `src/btc_dca_bot/strategy.py` | 2-Year MA Multiplier logic |
| **Exchange** | `src/btc_dca_bot/exchange.py` | Exchange API interactions |
| **Tests** | `tests/` | Unit and integration tests |
| **Config** | `.env.example` | Environment variable template |
| **Docker** | `docker-compose.yml` | Deployment configuration |

## 📚 Deep Dives

- [Technical Domain](technical-domain.md) - Tech stack, patterns, standards

## 🔄 Workflow

1. **Development**: `uv run python -m btc_dca_bot.main` (with `MOCK_DATA_CSV`)
2. **Testing**: `uv run pytest`
3. **Linting**: `uv run ruff check .`
4. **Type Checking**: `uv run mypy src/btc_dca_bot`
5. **Deployment**: `docker-compose up -d`
