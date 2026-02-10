import logging
import os
import sys
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from .state import PortfolioState
from .strategy import AccumulationZone, StrategySignal


class DashboardLogger:
    """Structured logging with dashboard output for DCA bot."""

    def __init__(self, log_level: str | None = None) -> None:
        """Initialize logger with configurable level.

        Args:
            log_level: Log level (DEBUG, INFO, WARNING, ERROR). Defaults to env var or INFO.
        """
        self.log_level = log_level or os.getenv("LOG_LEVEL", "INFO").upper()
        self._setup_logging()

    def _setup_logging(self) -> None:
        """Configure logging format and level."""
        level = getattr(logging, self.log_level, logging.INFO)

        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)

        root_logger = logging.getLogger()
        root_logger.setLevel(level)

        root_logger.handlers.clear()
        root_logger.addHandler(handler)

        self.logger = logging.getLogger(__name__)

    def log_trade(
        self,
        symbol: str,
        usd_amount: float,
        btc_amount: float,
        price: float,
        order_id: str | None = None,
    ) -> None:
        """Log trade execution details.

        Args:
            symbol: Trading pair.
            usd_amount: USD spent.
            btc_amount: BTC received.
            price: Execution price.
            order_id: Exchange order ID.
        """
        self.logger.info("=" * 60)
        self.logger.info("TRADE EXECUTED")
        self.logger.info(f"Symbol: {symbol}")
        self.logger.info(f"USD Spent: ${usd_amount:.2f}")
        self.logger.info(f"BTC Received: {btc_amount:.8f}")
        self.logger.info(f"Execution Price: ${price:,.2f}")
        if order_id:
            self.logger.info(f"Order ID: {order_id}")
        self.logger.info("=" * 60)

    def log_skip(self, reason: str) -> None:
        """Log when a cycle is skipped.

        Args:
            reason: Reason for skipping.
        """
        self.logger.info(f"Cycle skipped: {reason}")

    def log_error(self, error: Exception, context: str = "") -> None:
        """Log error with context.

        Args:
            error: Exception that occurred.
            context: Description of what was being attempted.
        """
        if context:
            self.logger.error(f"Error during {context}: {error}")
        else:
            self.logger.error(f"Error: {error}")

    def log_dashboard(
        self,
        signal: StrategySignal,
        state: PortfolioState,
        is_test_mode: bool = False,
    ) -> None:
        """Print comprehensive status dashboard.

        Args:
            signal: Strategy signal with current analysis.
            state: Current portfolio state.
            is_test_mode: Whether running in test mode.
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        pnl_usd, pnl_pct = state.calculate_pnl(signal.current_price)

        zone_labels = {
            AccumulationZone.AGGRESSIVE: "🟢 AGGRESSIVE ACCUMULATION",
            AccumulationZone.STANDARD: "🟡 STANDARD DCA",
            AccumulationZone.STOP: "🔴 STOP ACCUMULATION",
        }

        lines = [
            "",
            "╔" + "═" * 58 + "╗",
            "║" + " BITCOIN DCA BOT - STATUS DASHBOARD".center(58) + "║",
            "╠" + "═" * 58 + "╣",
            f"║ Timestamp: {now:<47} ║",
            "╠" + "═" * 58 + "╣",
            "║ MARKET DATA".ljust(59) + "║",
            f"║ Current Price: ${signal.current_price:>15,.2f} USD             ║",
            f"║ Green Line (2Y MA): ${signal.green_line:>15,.2f} USD        ║",
            f"║ Red Line (5x): ${signal.red_line:>15,.2f} USD             ║",
            "╠" + "═" * 58 + "╣",
            "║ ZONE ANALYSIS".ljust(59) + "║",
            f"║ Current Zone: {zone_labels[signal.zone]:<45} ║",
            f"║ Distance to Green: {signal.distance_to_green_pct:>+8.2f}%                         ║",
            f"║ Distance to Red: {signal.distance_to_red_pct:>+8.2f}%                           ║",
            "╠" + "═" * 58 + "╣",
            "║ PORTFOLIO STATE".ljust(59) + "║",
            f"║ Total USD Spent: ${state.total_usd_spent:>15,.2f}             ║",
            f"║ Total BTC Bought: {state.total_btc_bought:>15.8f} BTC           ║",
            f"║ Average Buy Price: ${state.average_buy_price:>15,.2f} USD        ║",
            f"║ PnL: ${pnl_usd:>+15,.2f} USD ({pnl_pct:+.2f}%)      ║",
            f"║ Total Trades: {state.total_trades:>15}                        ║",
            "╠" + "═" * 58 + "╣",
        ]

        if is_test_mode:
            lines.append("║ 🧪 TEST MODE - No real funds at risk".ljust(59) + "║")
            lines.append("╚" + "═" * 58 + "╝")
        else:
            lines.append("║ 🔴 LIVE MODE - Real funds in use".ljust(59) + "║")
            lines.append("╚" + "═" * 58 + "╝")

        lines.append("")

        for line in lines:
            self.logger.info(line)

    def log_startup(self, config: Mapping[str, Any]) -> None:
        """Log bot startup with configuration.

        Args:
            config: Configuration dictionary.
        """
        self.logger.info("=" * 60)
        self.logger.info("BITCOIN DCA ACCUMULATION BOT")
        self.logger.info("Strategy: 2-Year MA Multiplier")
        self.logger.info("=" * 60)
        for key, value in config.items():
            self.logger.info(f"{key}: {value}")
        self.logger.info("=" * 60)
