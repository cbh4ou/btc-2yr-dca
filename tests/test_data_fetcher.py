"""Unit tests for data fetching module."""

import tempfile
from pathlib import Path

import pytest

from btc_dca_bot.data_fetcher import (
    CSVDataFetcher,
    DataFetcher,
    create_data_fetcher,
)


class TestCSVDataFetcher:
    """Test suite for CSVDataFetcher."""

    @pytest.fixture
    def sample_csv(self) -> Path:
        """Create a temporary CSV file for testing."""
        csv_content = """timestamp,open,high,low,close,volume
2024-01-01,42000.0,43000.0,41000.0,42500.0,1000.0
2024-01-02,42500.0,43500.0,42000.0,43000.0,1100.0
2024-01-03,43000.0,44000.0,42500.0,43500.0,1200.0
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write(csv_content)
            return Path(f.name)

    @pytest.fixture
    def large_csv(self) -> Path:
        """Create a CSV with many rows for historical data testing."""
        lines = ["timestamp,open,high,low,close,volume"]
        base_price = 30000.0
        for i in range(800):
            price = base_price + i * 100
            date = f"2022-01-{i % 30 + 1:02d}" if i < 30 else f"2022-02-{i % 28 + 1:02d}"
            lines.append(f"{date},{price},{price * 1.01},{price * 0.99},{price},{1000 + i}")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("\n".join(lines))
            return Path(f.name)

    def test_load_csv(self, sample_csv: Path) -> None:
        """Test loading data from CSV file."""
        fetcher = CSVDataFetcher(sample_csv)

        data = fetcher.fetch_historical_data("BTC/USD", days=3)

        assert len(data) == 3
        assert list(data.columns) == ["timestamp", "open", "high", "low", "close", "volume"]
        assert data["close"].iloc[-1] == 43500.0

    def test_current_price(self, sample_csv: Path) -> None:
        """Test fetching current price returns latest close."""
        fetcher = CSVDataFetcher(sample_csv)

        price = fetcher.fetch_current_price("BTC/USD")

        assert price == 43500.0

    def test_fetch_limited_days(self, large_csv: Path) -> None:
        """Test fetching limited number of days."""
        fetcher = CSVDataFetcher(large_csv)

        data = fetcher.fetch_historical_data("BTC/USD", days=30)

        assert len(data) == 30

    def test_fetch_more_than_available(self, sample_csv: Path) -> None:
        """Test requesting more days than available returns all data."""
        fetcher = CSVDataFetcher(sample_csv)

        data = fetcher.fetch_historical_data("BTC/USD", days=100)

        assert len(data) == 3  # Only 3 rows in sample

    def test_missing_file_raises_error(self) -> None:
        """Test that missing CSV file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            CSVDataFetcher("/nonexistent/path/data.csv")

    def test_invalid_csv_raises_error(self) -> None:
        """Test that CSV with missing columns raises ValueError."""
        invalid_csv = "timestamp,close\n2024-01-01,100.0"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write(invalid_csv)
            path = Path(f.name)

        with pytest.raises(ValueError) as exc_info:
            CSVDataFetcher(path)

        assert "missing required columns" in str(exc_info.value).lower()


class TestCreateDataFetcher:
    """Test suite for factory function."""

    def test_create_csv_fetcher(self) -> None:
        """Test factory creates CSVDataFetcher when csv_path provided."""
        csv_content = "timestamp,open,high,low,close,volume\n2024-01-01,1,2,3,4,5"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write(csv_content)
            path = Path(f.name)

        fetcher = create_data_fetcher(csv_path=path)

        assert isinstance(fetcher, CSVDataFetcher)

    def test_create_requires_exchange_or_csv(self) -> None:
        """Test factory raises error when neither exchange nor CSV provided."""
        with pytest.raises(ValueError) as exc_info:
            create_data_fetcher()

        assert "must provide" in str(exc_info.value).lower()

    def test_data_fetcher_is_abstract(self) -> None:
        """Test that DataFetcher cannot be instantiated directly."""
        with pytest.raises(TypeError):
            DataFetcher()
