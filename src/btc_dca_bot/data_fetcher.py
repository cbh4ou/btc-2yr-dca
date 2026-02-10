from abc import ABC, abstractmethod
from pathlib import Path

import ccxt
import pandas as pd


class DataFetcher(ABC):
    """Abstract base class for Bitcoin price data sources."""

    @abstractmethod
    def fetch_historical_data(self, symbol: str, days: int = 730) -> pd.DataFrame:
        """Fetch historical OHLCV data.

        Args:
            symbol: Trading pair symbol (e.g., 'BTC/USD').
            days: Number of days of historical data to fetch.

        Returns:
            DataFrame with columns: timestamp, open, high, low, close, volume.
        """

    @abstractmethod
    def fetch_current_price(self, symbol: str) -> float:
        """Fetch the current price for a symbol.

        Args:
            symbol: Trading pair symbol (e.g., 'BTC/USD').

        Returns:
            Current price as float.
        """


class CCXTDataFetcher(DataFetcher):
    """Fetch data from cryptocurrency exchanges using CCXT."""

    def __init__(self, exchange_id: str) -> None:
        """Initialize with exchange ID.

        Args:
            exchange_id: CCXT exchange identifier (e.g., 'coinbase', 'kraken').
        """
        exchange_class = getattr(ccxt, exchange_id)
        self.exchange = exchange_class()

    def fetch_historical_data(self, symbol: str, days: int = 730) -> pd.DataFrame:
        """Fetch historical OHLCV data from exchange.

        Args:
            symbol: Trading pair symbol.
            days: Number of days of data.

        Returns:
            DataFrame with OHLCV data.
        """
        timeframe = "1d"
        limit = min(days, 1000)

        ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)

        df = pd.DataFrame(
            ohlcv,
            columns=["timestamp", "open", "high", "low", "close", "volume"],
        )
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")

        return df

    def fetch_current_price(self, symbol: str) -> float:
        """Fetch current price from exchange ticker.

        Args:
            symbol: Trading pair symbol.

        Returns:
            Current price.
        """
        ticker = self.exchange.fetch_ticker(symbol)
        return float(ticker["last"])


class CSVDataFetcher(DataFetcher):
    """Fetch data from a CSV file for testing."""

    def __init__(self, csv_path: str | Path) -> None:
        """Initialize with path to CSV file.

        Args:
            csv_path: Path to CSV file with OHLCV data.

        Raises:
            FileNotFoundError: If CSV file doesn't exist.
            ValueError: If CSV is missing required columns.
        """
        self.csv_path = Path(csv_path)

        if not self.csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_path}")

        self._data = self._load_data()

    def _load_data(self) -> pd.DataFrame:
        """Load and validate CSV data.

        Returns:
            DataFrame with OHLCV data.

        Raises:
            ValueError: If required columns are missing.
        """
        df = pd.read_csv(self.csv_path)

        required_columns = {"timestamp", "open", "high", "low", "close", "volume"}
        missing = required_columns - set(df.columns)
        if missing:
            raise ValueError(f"CSV missing required columns: {missing}")

        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.sort_values("timestamp").reset_index(drop=True)

        return df

    def fetch_historical_data(self, symbol: str, days: int = 730) -> pd.DataFrame:
        """Return historical data from CSV.

        Args:
            symbol: Trading pair symbol (ignored for CSV).
            days: Number of days of data to return.

        Returns:
            DataFrame with last 'days' rows of data.
        """
        return self._data.tail(days).copy()

    def fetch_current_price(self, symbol: str) -> float:
        """Return most recent close price from CSV.

        Args:
            symbol: Trading pair symbol (ignored for CSV).

        Returns:
            Most recent closing price.
        """
        return float(self._data["close"].iloc[-1])


def create_data_fetcher(
    exchange_id: str | None = None,
    csv_path: str | Path | None = None,
) -> DataFetcher:
    """Factory function to create appropriate data fetcher.

    Args:
        exchange_id: CCXT exchange ID for live data.
        csv_path: Path to CSV file for mock data.

    Returns:
        Configured DataFetcher instance.

    Raises:
        ValueError: If neither or both parameters are provided.
    """
    if csv_path:
        return CSVDataFetcher(csv_path)
    elif exchange_id:
        return CCXTDataFetcher(exchange_id)
    else:
        raise ValueError("Must provide either exchange_id or csv_path")
