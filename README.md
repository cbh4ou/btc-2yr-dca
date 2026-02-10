# Bitcoin DCA Bot

Automated Bitcoin accumulation using the [2-Year MA Multiplier strategy](https://www.lookintobitcoin.com/charts/bitcoin-investor-tool/).

## How It Works

| Price vs Green Line (2Y MA) | Action |
|----------------------------|--------|
| Below Green Line | **Aggressive buy** - historically good entry |
| Between Green and Red (5x MA) | **Normal buy** - standard DCA |
| Above Red Line | **Stop buying** - market may be overheated |

## Quick Start

### 1. Run with Mock Data (No API keys needed)

```bash
# Copy config
cp .env.example .env

# Edit .env to use mock data
MOCK_DATA_CSV=./test_data/test_zones.csv
TEST_MODE=true

# Run
uv run python -m btc_dca_bot.main
```

### 2. Run with Real Exchange

```bash
# Edit .env
EXCHANGE_ID=coinbase
EXCHANGE_API_KEY=your_key
EXCHANGE_API_SECRET=your_secret
ORDER_SIZE_USD=100

# Run
uv run python -m btc_dca_bot.main
```

## Common Commands

```bash
# Run tests
uv run pytest

# Run with Docker
docker-compose up
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `EXCHANGE_ID` | coinbase | Exchange (coinbase, kraken, etc) |
| `ORDER_SIZE_USD` | 100 | USD to spend per trade |
| `CHECK_INTERVAL_SECONDS` | 86400 | How often to check/buy (24 hours) |
| `TEST_MODE` | false | Use exchange sandbox |
| `MOCK_DATA_CSV` | - | Path to CSV for testing |

## Testing

```bash
# Test with mock data (no API keys)
MOCK_DATA_CSV=./test_data/test_zones.csv TEST_MODE=true uv run python -m btc_dca_bot.main

# Run unit tests
uv run pytest

# Run type check (using ty)
uv run ty check .
```

## ⚠️ Warnings

- **Test first**: Use `TEST_MODE=true` and mock data before using real funds
- **No stop-loss**: This is buy-only; it won't sell if price drops
- **Monitor it**: Check logs regularly with `docker-compose logs -f`

## Project Structure

```
src/btc_dca_bot/
  main.py         # Bot entry point
  strategy.py     # Buy/sell logic
  exchange.py     # Exchange API wrapper
  data_fetcher.py # Get price data (CSV or API)
  state.py        # Save portfolio data
  logger.py       # Console output
```

## License

MIT
