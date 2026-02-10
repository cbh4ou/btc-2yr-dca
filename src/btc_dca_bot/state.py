import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class PortfolioState:
    """Portfolio state tracking for DCA bot."""

    total_usd_spent: float = 0.0
    total_btc_bought: float = 0.0
    total_trades: int = 0
    state_file: Path | None = field(default=None, repr=False)

    @property
    def average_buy_price(self) -> float:
        """Calculate volume-weighted average buy price."""
        if self.total_btc_bought == 0:
            return 0.0
        return self.total_usd_spent / self.total_btc_bought

    def calculate_pnl(self, current_price: float) -> tuple[float, float]:
        """Calculate unrealized PnL.

        Args:
            current_price: Current Bitcoin price.

        Returns:
            Tuple of (pnl_usd, pnl_percentage).
        """
        if self.total_btc_bought == 0:
            return 0.0, 0.0

        current_value = self.total_btc_bought * current_price
        pnl_usd = current_value - self.total_usd_spent
        pnl_pct = (pnl_usd / self.total_usd_spent) * 100.0

        return pnl_usd, pnl_pct

    def record_trade(self, usd_amount: float, btc_amount: float) -> None:
        """Record a completed trade and update state.

        Args:
            usd_amount: USD spent.
            btc_amount: BTC received.
        """
        self.total_usd_spent += usd_amount
        self.total_btc_bought += btc_amount
        self.total_trades += 1

        if self.state_file:
            self.save()

    def to_dict(self) -> dict:
        """Convert state to dictionary for serialization."""
        return {
            "total_usd_spent": self.total_usd_spent,
            "total_btc_bought": self.total_btc_bought,
            "total_trades": self.total_trades,
            "average_buy_price": self.average_buy_price,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PortfolioState":
        """Create state from dictionary."""
        return cls(
            total_usd_spent=data.get("total_usd_spent", 0.0),
            total_btc_bought=data.get("total_btc_bought", 0.0),
            total_trades=data.get("total_trades", 0),
        )

    def save(self) -> None:
        """Save state to file using atomic write pattern."""
        if not self.state_file:
            return

        self.state_file.parent.mkdir(parents=True, exist_ok=True)

        fd, temp_path = tempfile.mkstemp(dir=self.state_file.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(self.to_dict(), f, indent=2)
            os.replace(temp_path, self.state_file)
        except Exception:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            raise

    @classmethod
    def load(cls, state_file: Path) -> "PortfolioState":
        """Load state from file or return fresh state.

        Args:
            state_file: Path to state file.

        Returns:
            PortfolioState instance.
        """
        if not state_file.exists():
            return cls(state_file=state_file)

        with open(state_file) as f:
            data = json.load(f)

        state = cls.from_dict(data)
        state.state_file = state_file
        return state
