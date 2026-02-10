import logging
import random
import time
from collections.abc import Callable
from typing import Any, cast

import ccxt


class ExchangeError(Exception):
    """Custom exception for exchange-related errors."""

    pass


class ExchangeWrapper:
    """Wrapper for CCXT exchange with error handling and sandbox support."""

    def __init__(
        self,
        exchange_id: str,
        api_key: str | None = None,
        api_secret: str | None = None,
        passphrase: str | None = None,
        sandbox: bool = False,
    ) -> None:
        """Initialize exchange wrapper.

        Args:
            exchange_id: CCXT exchange identifier.
            api_key: API key for authentication.
            api_secret: API secret for authentication.
            passphrase: Optional passphrase for exchanges requiring it.
            sandbox: Whether to use sandbox mode.
        """
        exchange_class = getattr(ccxt, exchange_id)
        config: dict[str, Any] = {"enableRateLimit": True}

        if api_key:
            config["apiKey"] = api_key
        if api_secret:
            config["secret"] = api_secret
        if passphrase:
            config["password"] = passphrase

        self.exchange = exchange_class(config)

        if sandbox:
            self.exchange.set_sandbox_mode(True)

        self.logger = logging.getLogger(__name__)

    def _execute_with_backoff(
        self, operation: str, func: Callable[[], Any], max_retries: int = 5
    ) -> Any:
        """Execute exchange operation with exponential backoff.

        Args:
            operation: Name of operation for logging.
            func: Function to execute.
            max_retries: Maximum retry attempts.

        Returns:
            Result from function.

        Raises:
            ExchangeError: If all retries exhausted.
        """
        base_delay = 2.0
        max_delay = 300.0  # 5 minutes

        for attempt in range(max_retries):
            try:
                return func()
            except ccxt.NetworkError as e:
                delay = min(base_delay * (2**attempt), max_delay)
                delay = delay * (0.5 + random.random())  # Add jitter

                self.logger.warning(
                    f"{operation} failed (attempt {attempt + 1}/{max_retries}): {e}"
                )

                if attempt < max_retries - 1:
                    self.logger.info(f"Retrying in {delay:.1f}s...")
                    time.sleep(delay)
                else:
                    raise ExchangeError(
                        f"{operation} failed after {max_retries} attempts: {e}"
                    ) from e

            except ccxt.ExchangeError as e:
                self.logger.error(f"{operation} exchange error: {e}")
                raise ExchangeError(f"{operation} failed: {e}") from e

        raise ExchangeError(f"{operation} failed after {max_retries} attempts")

    def fetch_balance(self) -> dict[str, Any]:
        """Fetch account balance."""
        return cast(
            dict[str, Any],
            self._execute_with_backoff("fetch_balance", self.exchange.fetch_balance),
        )

    def fetch_ticker(self, symbol: str) -> dict[str, Any]:
        """Fetch ticker data for symbol."""
        return cast(
            dict[str, Any],
            self._execute_with_backoff(
                f"fetch_ticker({symbol})", lambda: self.exchange.fetch_ticker(symbol)
            ),
        )

    def create_market_buy_order(self, symbol: str, amount_usd: float) -> dict[str, Any]:
        """Create a market buy order.

        Args:
            symbol: Trading pair symbol.
            amount_usd: Amount in USD to spend.

        Returns:
            Order response from exchange.

        Raises:
            ExchangeError: If order creation fails.
        """
        ticker = self.fetch_ticker(symbol)
        current_price = float(ticker["last"])
        amount_btc = amount_usd / current_price

        self.logger.info(
            f"Creating market buy order: {amount_usd:.2f} USD @ ~{current_price:.2f} = {amount_btc:.8f} BTC"
        )

        return cast(
            dict[str, Any],
            self._execute_with_backoff(
                f"create_order({symbol})",
                lambda: self.exchange.create_market_buy_order(symbol, amount_btc),
            ),
        )

    def check_sufficient_funds(self, symbol: str, amount_usd: float) -> bool:
        """Check if sufficient USD balance for trade.

        Args:
            symbol: Trading pair (used to determine quote currency).
            amount_usd: Amount needed.

        Returns:
            True if sufficient funds available.
        """
        try:
            balance = self.fetch_balance()
            quote_currency = symbol.split("/")[1]
            available = balance.get("free", {}).get(quote_currency, 0)

            return float(available) >= amount_usd
        except Exception as e:
            self.logger.error(f"Failed to check balance: {e}")
            return False
