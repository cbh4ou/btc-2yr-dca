#!/usr/bin/env python3
"""Bitcoin DCA Accumulation Bot - Main entry point."""

import os
import signal
import sys
import time
from pathlib import Path
from typing import Any, NotRequired, TypedDict

from btc_dca_bot import (
    AccumulationZone,
    DashboardLogger,
    ExchangeError,
    ExchangeWrapper,
    MAMultiplierStrategy,
    PortfolioState,
    StrategySignal,
    create_data_fetcher,
)


class BotConfig(TypedDict):
    EXCHANGE_ID: str
    TRADING_SYMBOL: str
    ORDER_SIZE_USD: float
    CHECK_INTERVAL_SECONDS: int
    TEST_MODE: bool
    LOG_LEVEL: str
    STATE_FILE: Path
    MOCK_DATA_CSV: NotRequired[Path]


class DCABot:
    """Bitcoin DCA Accumulation Bot implementation."""

    config: BotConfig

    def __init__(self) -> None:
        """Initialize bot with configuration."""
        self._load_config()
        self.logger = DashboardLogger(self.config.get("LOG_LEVEL", "INFO"))
        self.strategy = MAMultiplierStrategy()
        self.running = True
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)

    def _load_config(self) -> None:
        """Load configuration from environment variables."""
        # Exchange credentials are only required when not using mock CSV data
        mock_csv = os.getenv("MOCK_DATA_CSV")
        if not mock_csv:
            required_vars = ["EXCHANGE_ID", "EXCHANGE_API_KEY", "EXCHANGE_API_SECRET"]
            missing = [var for var in required_vars if not os.getenv(var)]
            if missing:
                raise ValueError(f"Missing required environment variables: {missing}")

        self.config = {
            "EXCHANGE_ID": os.getenv("EXCHANGE_ID", "coinbase"),
            "TRADING_SYMBOL": os.getenv("TRADING_SYMBOL", "BTC/USD"),
            "ORDER_SIZE_USD": float(os.getenv("ORDER_SIZE_USD", "100")),
            "CHECK_INTERVAL_SECONDS": int(os.getenv("CHECK_INTERVAL_SECONDS", "86400")),
            "TEST_MODE": os.getenv("TEST_MODE", "false").lower() == "true",
            "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
            "STATE_FILE": Path(os.getenv("STATE_FILE", "./data/portfolio_state.json")),
        }

        mock_csv = os.getenv("MOCK_DATA_CSV")
        if mock_csv:
            self.config["MOCK_DATA_CSV"] = Path(mock_csv)

    def _handle_shutdown(self, signum: int, _: Any) -> None:
        """Handle shutdown signals gracefully."""
        # Reset signal handlers to default to prevent duplicate messages
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        self.logger.logger.info(f"Received signal {signum}, shutting down...")
        self.running = False

    def _initialize_components(self) -> None:
        if "MOCK_DATA_CSV" in self.config:
            self.data_fetcher = create_data_fetcher(csv_path=self.config["MOCK_DATA_CSV"])
            self.logger.logger.info(f"Using mock data from {self.config['MOCK_DATA_CSV']}")
            self.exchange = None
        else:
            self.data_fetcher = create_data_fetcher(exchange_id=self.config["EXCHANGE_ID"])
            self.exchange = ExchangeWrapper(
                exchange_id=self.config["EXCHANGE_ID"],
                api_key=os.getenv("EXCHANGE_API_KEY"),
                api_secret=os.getenv("EXCHANGE_API_SECRET"),
                passphrase=os.getenv("EXCHANGE_PASSPHRASE"),
                sandbox=self.config["TEST_MODE"],
            )
        self.state = PortfolioState.load(self.config["STATE_FILE"])

    def _execute_cycle(self) -> None:
        """Execute one heartbeat cycle."""
        try:
            symbol = self.config["TRADING_SYMBOL"]
            current_price = self.data_fetcher.fetch_current_price(symbol)
            historical_data = self.data_fetcher.fetch_historical_data(
                symbol, days=self.strategy.MA_PERIOD_DAYS
            )
            signal = self.strategy.analyze(current_price, historical_data)
            self.logger.log_dashboard(signal, self.state, self.config["TEST_MODE"])
            if signal.should_buy:
                self._execute_buy(signal)
            else:
                self.logger.log_skip(f"Price >= Red Line (${signal.red_line:,.2f}) - STOP zone")

        except Exception as e:
            self.logger.log_error(e, "heartbeat cycle")

    def _execute_buy(self, signal: StrategySignal) -> None:
        """Execute market buy order."""
        symbol = self.config["TRADING_SYMBOL"]
        order_size = self.config["ORDER_SIZE_USD"]

        zone_name = "AGGRESSIVE" if signal.zone == AccumulationZone.AGGRESSIVE else "STANDARD"
        self.logger.logger.info(f"Accumulation zone: {zone_name}")

        if self.exchange is None:
            self._simulate_buy(signal, order_size)
            return

        try:
            if not self.exchange.check_sufficient_funds(symbol, order_size):
                self.logger.logger.error("Insufficient funds for purchase")
                return
            order = self.exchange.create_market_buy_order(symbol, order_size)
            executed_price = float(order.get("price", signal.current_price))
            btc_received = float(order.get("filled", order_size / executed_price))
            self.state.record_trade(order_size, btc_received)
            self.logger.log_trade(
                symbol=symbol,
                usd_amount=order_size,
                btc_amount=btc_received,
                price=executed_price,
                order_id=order.get("id"),
            )

        except ExchangeError as e:
            self.logger.log_error(e, "order execution")

    def _simulate_buy(self, signal: StrategySignal, order_size: float) -> None:
        """Simulate a buy order for mock data testing."""
        executed_price = signal.current_price
        btc_received = order_size / executed_price
        self.state.record_trade(order_size, btc_received)
        self.logger.log_trade(
            symbol=self.config["TRADING_SYMBOL"],
            usd_amount=order_size,
            btc_amount=btc_received,
            price=executed_price,
            order_id="MOCK-ORDER",
        )

    def run(self) -> None:
        """Run the main heartbeat loop."""
        self.logger.log_startup(self.config)
        self._initialize_components()

        self.logger.logger.info("Bot started - entering heartbeat loop")
        self.logger.logger.info(f"Check interval: {self.config['CHECK_INTERVAL_SECONDS']}s")

        while self.running:
            self._execute_cycle()

            if self.running:
                time.sleep(self.config["CHECK_INTERVAL_SECONDS"])

        self.logger.logger.info("Bot shutdown complete")


def main() -> int:
    """Main entry point."""
    try:
        bot = DCABot()
        bot.run()
        return 0
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
