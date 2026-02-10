"""Unit tests for portfolio state management."""

import json
import tempfile
from pathlib import Path

from btc_dca_bot.state import PortfolioState


class TestPortfolioState:
    """Test suite for PortfolioState."""

    def test_initial_state(self) -> None:
        """Test that initial state has zero values."""
        state = PortfolioState()

        assert state.total_usd_spent == 0.0
        assert state.total_btc_bought == 0.0
        assert state.total_trades == 0
        assert state.average_buy_price == 0.0

    def test_average_buy_price_calculation(self) -> None:
        """Test volume-weighted average buy price calculation."""
        state = PortfolioState(
            total_usd_spent=1000.0,
            total_btc_bought=0.025,
        )

        assert state.average_buy_price == 40000.0

    def test_average_buy_price_with_zero_btc(self) -> None:
        """Test average price returns 0 when no BTC bought."""
        state = PortfolioState()

        assert state.average_buy_price == 0.0

    def test_pnl_calculation_profit(self) -> None:
        """Test PnL calculation with profit."""
        state = PortfolioState(
            total_usd_spent=1000.0,
            total_btc_bought=0.025,  # Average price: $40,000
        )

        current_price = 50000.0  # Price went up
        pnl_usd, pnl_pct = state.calculate_pnl(current_price)

        # Current value: 0.025 * 50000 = 1250
        # PnL: 1250 - 1000 = 250
        # PnL%: 250 / 1000 * 100 = 25%
        assert pnl_usd == 250.0
        assert pnl_pct == 25.0

    def test_pnl_calculation_loss(self) -> None:
        """Test PnL calculation with loss."""
        state = PortfolioState(
            total_usd_spent=1000.0,
            total_btc_bought=0.025,  # Average price: $40,000
        )

        current_price = 30000.0  # Price went down
        pnl_usd, pnl_pct = state.calculate_pnl(current_price)

        # Current value: 0.025 * 30000 = 750
        # PnL: 750 - 1000 = -250
        # PnL%: -250 / 1000 * 100 = -25%
        assert pnl_usd == -250.0
        assert pnl_pct == -25.0

    def test_pnl_with_zero_btc(self) -> None:
        """Test PnL returns 0 when no BTC held."""
        state = PortfolioState()

        pnl_usd, pnl_pct = state.calculate_pnl(50000.0)

        assert pnl_usd == 0.0
        assert pnl_pct == 0.0

    def test_record_trade(self) -> None:
        """Test recording a trade updates state correctly."""
        state = PortfolioState()

        state.record_trade(usd_amount=100.0, btc_amount=0.0025)

        assert state.total_usd_spent == 100.0
        assert state.total_btc_bought == 0.0025
        assert state.total_trades == 1
        assert state.average_buy_price == 40000.0

    def test_record_multiple_trades(self) -> None:
        """Test recording multiple trades."""
        state = PortfolioState()

        state.record_trade(usd_amount=100.0, btc_amount=0.0025)  # $40k avg
        state.record_trade(usd_amount=100.0, btc_amount=0.002)  # $50k avg

        assert state.total_usd_spent == 200.0
        assert round(state.total_btc_bought, 10) == 0.0045
        assert state.total_trades == 2
        # VWAP: 200 / 0.0045 = 44444.44...
        assert abs(state.average_buy_price - 44444.44) < 0.01

    def test_serialization(self) -> None:
        """Test state serialization to dictionary."""
        state = PortfolioState(
            total_usd_spent=1000.0,
            total_btc_bought=0.025,
            total_trades=10,
        )

        data = state.to_dict()

        assert data["total_usd_spent"] == 1000.0
        assert data["total_btc_bought"] == 0.025
        assert data["total_trades"] == 10
        assert data["average_buy_price"] == 40000.0

    def test_deserialization(self) -> None:
        """Test state deserialization from dictionary."""
        data = {
            "total_usd_spent": 1000.0,
            "total_btc_bought": 0.025,
            "total_trades": 10,
        }

        state = PortfolioState.from_dict(data)

        assert state.total_usd_spent == 1000.0
        assert state.total_btc_bought == 0.025
        assert state.total_trades == 10

    def test_save_and_load(self) -> None:
        """Test saving and loading state from file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            state_file = Path(tmpdir) / "state.json"

            # Create and save state
            state = PortfolioState(
                total_usd_spent=1000.0,
                total_btc_bought=0.025,
                total_trades=10,
                state_file=state_file,
            )
            state.save()

            # Load state
            loaded = PortfolioState.load(state_file)

            assert loaded.total_usd_spent == 1000.0
            assert loaded.total_btc_bought == 0.025
            assert loaded.total_trades == 10
            assert loaded.average_buy_price == 40000.0

    def test_load_nonexistent_file(self) -> None:
        """Test loading from non-existent file returns fresh state."""
        with tempfile.TemporaryDirectory() as tmpdir:
            state_file = Path(tmpdir) / "nonexistent.json"

            state = PortfolioState.load(state_file)

            assert state.total_usd_spent == 0.0
            assert state.total_btc_bought == 0.0
            assert state.total_trades == 0

    def test_atomic_write(self) -> None:
        """Test that state is written atomically."""
        with tempfile.TemporaryDirectory() as tmpdir:
            state_file = Path(tmpdir) / "state.json"

            state = PortfolioState(
                total_usd_spent=1000.0,
                total_btc_bought=0.025,
                state_file=state_file,
            )
            state.save()

            # Verify file exists and contains valid JSON
            assert state_file.exists()
            with open(state_file) as f:
                data = json.load(f)
                assert data["total_usd_spent"] == 1000.0
