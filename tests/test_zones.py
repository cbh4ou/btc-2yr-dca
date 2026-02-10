"""Integration tests for zone detection with CSV data."""

from btc_dca_bot.data_fetcher import CSVDataFetcher
from btc_dca_bot.strategy import AccumulationZone, MAMultiplierStrategy


class TestZoneDetection:
    """Integration tests to verify zone detection with known price points."""

    def test_aggressive_zone_from_csv(self) -> None:
        """Verify bot identifies Aggressive zone when price < Green Line."""
        fetcher = CSVDataFetcher("./test_data/test_zones.csv")
        strategy = MAMultiplierStrategy()

        # The CSV has prices that vary; find a point where price < MA
        data = fetcher.fetch_historical_data("BTC/USD", days=730)
        current_price = 20000.0  # Low price

        signal = strategy.analyze(current_price, data)

        assert signal.zone == AccumulationZone.AGGRESSIVE
        assert signal.should_buy is True

    def test_standard_zone_from_csv(self) -> None:
        """Verify bot identifies Standard DCA zone."""
        fetcher = CSVDataFetcher("./test_data/test_zones.csv")
        strategy = MAMultiplierStrategy()

        data = fetcher.fetch_historical_data("BTC/USD", days=730)
        # Use a price slightly above the average but below 5x
        ma = strategy.calculate_green_line(data)
        current_price = ma * 2  # Between Green and Red

        signal = strategy.analyze(current_price, data)

        assert signal.zone == AccumulationZone.STANDARD
        assert signal.should_buy is True

    def test_stop_zone_from_csv(self) -> None:
        """Verify bot identifies Stop zone when price >= Red Line."""
        fetcher = CSVDataFetcher("./test_data/test_zones.csv")
        strategy = MAMultiplierStrategy()

        data = fetcher.fetch_historical_data("BTC/USD", days=730)
        ma = strategy.calculate_green_line(data)
        red_line = strategy.calculate_red_line(ma)
        current_price = red_line * 1.1  # Above Red

        signal = strategy.analyze(current_price, data)

        assert signal.zone == AccumulationZone.STOP
        assert signal.should_buy is False
