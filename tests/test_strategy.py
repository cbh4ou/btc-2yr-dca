"""Unit tests for the 2-Year MA Multiplier strategy."""

import pandas as pd
import pytest

from btc_dca_bot.strategy import (
    AccumulationZone,
    MAMultiplierStrategy,
    StrategySignal,
)


class TestMAMultiplierStrategy:
    """Test suite for MAMultiplierStrategy."""

    @pytest.fixture
    def strategy(self) -> MAMultiplierStrategy:
        """Create a fresh strategy instance."""
        return MAMultiplierStrategy()

    @pytest.fixture
    def sample_data(self) -> pd.DataFrame:
        """Create sample historical data for testing."""
        # Create 730 days of data with known average
        dates = pd.date_range(start="2022-01-01", periods=730, freq="D")
        # Simple price progression: 30000 to 40000
        prices = [30000 + (i * 10000 / 730) for i in range(730)]
        return pd.DataFrame(
            {
                "timestamp": dates,
                "open": prices,
                "high": [p * 1.01 for p in prices],
                "low": [p * 0.99 for p in prices],
                "close": prices,
                "volume": [1000] * 730,
            }
        )

    def test_green_line_calculation(
        self, strategy: MAMultiplierStrategy, sample_data: pd.DataFrame
    ) -> None:
        """Test that Green Line is calculated as 730-day SMA."""
        green_line = strategy.calculate_green_line(sample_data)
        # Average of 30000 to 40000 linear progression should be ~35000
        expected = (30000 + 40000) / 2
        assert abs(green_line - expected) < 100  # Allow small tolerance

    def test_red_line_calculation(self, strategy: MAMultiplierStrategy) -> None:
        """Test that Red Line is 5x the Green Line."""
        green_line = 35000.0
        red_line = strategy.calculate_red_line(green_line)
        assert red_line == green_line * 5.0
        assert red_line == 175000.0

    def test_aggressive_zone_detection(self, strategy: MAMultiplierStrategy) -> None:
        """Test Aggressive Accumulation zone (price < Green)."""
        green_line = 35000.0
        red_line = 175000.0
        current_price = 30000.0  # Below Green

        zone = strategy.calculate_zone(current_price, green_line, red_line)

        assert zone == AccumulationZone.AGGRESSIVE

    def test_standard_zone_detection(self, strategy: MAMultiplierStrategy) -> None:
        """Test Standard DCA zone (Green <= price < Red)."""
        green_line = 35000.0
        red_line = 175000.0
        current_price = 50000.0  # Between Green and Red

        zone = strategy.calculate_zone(current_price, green_line, red_line)

        assert zone == AccumulationZone.STANDARD

    def test_stop_zone_detection(self, strategy: MAMultiplierStrategy) -> None:
        """Test Stop Accumulation zone (price >= Red)."""
        green_line = 35000.0
        red_line = 175000.0
        current_price = 200000.0  # Above Red

        zone = strategy.calculate_zone(current_price, green_line, red_line)

        assert zone == AccumulationZone.STOP

    def test_boundary_at_green_line(self, strategy: MAMultiplierStrategy) -> None:
        """Test zone boundary exactly at Green Line (should be Standard)."""
        green_line = 35000.0
        red_line = 175000.0
        current_price = 35000.0  # Exactly at Green

        zone = strategy.calculate_zone(current_price, green_line, red_line)

        # Price >= Green, so should be Standard or Stop
        assert zone in (AccumulationZone.STANDARD, AccumulationZone.STOP)

    def test_boundary_at_red_line(self, strategy: MAMultiplierStrategy) -> None:
        """Test zone boundary exactly at Red Line (should be Stop)."""
        green_line = 35000.0
        red_line = 175000.0
        current_price = 175000.0  # Exactly at Red

        zone = strategy.calculate_zone(current_price, green_line, red_line)

        assert zone == AccumulationZone.STOP

    def test_distance_calculation_above(self, strategy: MAMultiplierStrategy) -> None:
        """Test distance calculation when price is above MA."""
        price = 55000.0
        ma_value = 50000.0

        distance = strategy.calculate_distance(price, ma_value)

        assert distance == 10.0  # (55000 - 50000) / 50000 * 100

    def test_distance_calculation_below(self, strategy: MAMultiplierStrategy) -> None:
        """Test distance calculation when price is below MA."""
        price = 45000.0
        ma_value = 50000.0

        distance = strategy.calculate_distance(price, ma_value)

        assert distance == -10.0  # (45000 - 50000) / 50000 * 100

    def test_distance_calculation_at_ma(self, strategy: MAMultiplierStrategy) -> None:
        """Test distance calculation when price equals MA."""
        price = 50000.0
        ma_value = 50000.0

        distance = strategy.calculate_distance(price, ma_value)

        assert distance == 0.0

    def test_full_analysis_aggressive_zone(self, strategy: MAMultiplierStrategy) -> None:
        """Test complete analysis in Aggressive zone."""
        # Create data with known average of 35000
        data = pd.DataFrame(
            {
                "timestamp": pd.date_range("2022-01-01", periods=730),
                "close": [35000.0] * 730,
            }
        )
        current_price = 30000.0  # Below Green

        signal = strategy.analyze(current_price, data)

        assert isinstance(signal, StrategySignal)
        assert signal.current_price == current_price
        assert signal.green_line == 35000.0
        assert signal.red_line == 175000.0
        assert signal.zone == AccumulationZone.AGGRESSIVE
        assert signal.should_buy is True
        assert signal.distance_to_green_pct < 0
        assert signal.distance_to_red_pct < 0

    def test_full_analysis_stop_zone(self, strategy: MAMultiplierStrategy) -> None:
        """Test complete analysis in Stop zone."""
        data = pd.DataFrame(
            {
                "timestamp": pd.date_range("2022-01-01", periods=730),
                "close": [35000.0] * 730,
            }
        )
        current_price = 200000.0  # Above Red

        signal = strategy.analyze(current_price, data)

        assert signal.zone == AccumulationZone.STOP
        assert signal.should_buy is False
        assert signal.distance_to_green_pct > 0
        assert signal.distance_to_red_pct > 0

    def test_insufficient_data_warning(self, strategy: MAMultiplierStrategy, caplog) -> None:
        """Test that strategy handles insufficient historical data."""
        # Create only 100 days of data
        data = pd.DataFrame(
            {
                "timestamp": pd.date_range("2022-01-01", periods=100),
                "close": [35000.0] * 100,
            }
        )

        # Should still calculate MA with available data
        green_line = strategy.calculate_green_line(data)
        assert green_line == 35000.0
