<!-- Context: project-intelligence/technical | Priority: critical | Version: 1.0 | Updated: 2026-02-09 -->

# Technical Domain

**Purpose**: Tech stack, architecture, development patterns for this project.
**Last Updated**: 2026-02-09

## Quick Reference
**Update Triggers**: Tech stack changes | New patterns | Architecture decisions
**Audience**: Developers, AI agents

## Primary Stack
| Layer | Technology | Version | Rationale |
|-------|-----------|---------|-----------|
| Language | Python | 3.13+ | Core logic, type safety (mypy) |
| Exchange API | CCXT | 4.2+ | Unified exchange interface |
| Data Analysis | Pandas, NumPy | 2.1+, 1.26+ | Moving average calculations |
| Package Manager | uv | Latest | Fast, reliable dependency management |
| Deployment | Docker | Compose | Isolation, easy deployment |

## Code Patterns
### Core Logic (Strategy Pattern)
```python
@dataclass
class StrategySignal:
    should_buy: bool
    price: float
    # ... other fields

class MAMultiplierStrategy:
    """Strategy implementation."""
    
    def analyze(self, current_price: float, historical_data: pd.DataFrame) -> StrategySignal:
        """Analyze market data and return signal."""
        # Calculate indicators
        # Determine zone
        return StrategySignal(...)
```

### Component Pattern (Factory/DI)
```python
class DataFetcher(ABC):
    @abstractmethod
    def fetch_data(self) -> float: ...

def create_data_fetcher(config: dict) -> DataFetcher:
    """Factory creating appropriate implementation."""
    if config.get("mock"):
        return CSVDataFetcher(config["path"])
    return CCXTDataFetcher(config["exchange_id"])
```

## Naming Conventions
| Type | Convention | Example |
|------|-----------|---------|
| Files | snake_case | `data_fetcher.py`, `main.py` |
| Classes | PascalCase | `ExchangeWrapper`, `DCABot` |
| Functions | snake_case | `create_data_fetcher`, `_execute_buy` |
| Constants | UPPER_CASE | `accumulations_zone.AGGRESSIVE` |
| Exceptions | PascalCase | `ExchangeError` |

## Code Standards
1. **Type Safety**: strict `mypy` configuration (no `Any` unless necessary).
2. **Docstrings**: Google-style docstrings for all functions/classes.
3. **Formatting**: `ruff` with line-length 100.
4. **State Management**: `dataclass` for state, atomic file writes.
5. **Error Handling**: Custom exceptions (`ExchangeError`), exponential backoff.
6. **Config**: Environment variables (via `os.getenv`).

## Security Requirements
1. **Secrets**: API keys/secrets MUST come from environment variables.
2. **Hardcoding**: NO hardcoded credentials in source code.
3. **Shutdown**: Graceful handling of SIGINT/SIGTERM.
4. **Isolation**: Run in Docker container.
5. **Permissions**: Exchange API keys should be read/trade only (no withdraw).

## 📂 Codebase References
| Context | Implementation | Description |
|---------|----------------|-------------|
| **Strategy** | `src/btc_dca_bot/strategy.py` | Core buy/sell logic |
| **Exchange** | `src/btc_dca_bot/exchange.py` | CCXT wrapper & retry logic |
| **Data** | `src/btc_dca_bot/data_fetcher.py` | Abstract fetcher & implementations |
| **State** | `src/btc_dca_bot/state.py` | Portfolio state persistence |
| **Config** | `src/btc_dca_bot/main.py` | Env var loading & validation |

## Related Files
- [Navigation](navigation.md)
