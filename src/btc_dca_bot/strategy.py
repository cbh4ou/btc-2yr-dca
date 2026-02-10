from dataclasses import dataclass
from enum import Enum

import pandas as pd


class AccumulationZone(Enum):
    """Market zones for accumulation strategy."""

    AGGRESSIVE = "aggressive"
    STANDARD = "standard"
    STOP = "stop"


@dataclass
class StrategySignal:
    """Signal output from strategy analysis."""

    current_price: float
    green_line: float
    red_line: float
    zone: AccumulationZone
    distance_to_green_pct: float
    distance_to_red_pct: float
    should_buy: bool


class MAMultiplierStrategy:
    """2-Year Moving Average Multiplier strategy implementation."""

    MA_PERIOD_DAYS = 730
    MULTIPLIER = 5.0

    def __init__(self) -> None:
        """Initialize strategy."""
        pass

    def calculate_green_line(self, historical_data: pd.DataFrame) -> float:
        """Calculate 730-day Simple Moving Average (Green Line).

        Args:
            historical_data: DataFrame with 'close' prices.

        Returns:
            Green Line value (730-day SMA).
        """
        closes = historical_data["close"].astype(float)
        return float(closes.mean())

    def calculate_red_line(self, green_line: float) -> float:
        """Calculate Red Line (5x multiplier of Green Line).

        Args:
            green_line: Green Line value.

        Returns:
            Red Line value.
        """
        return green_line * self.MULTIPLIER

    def calculate_zone(
        self, current_price: float, green_line: float, red_line: float
    ) -> AccumulationZone:
        """Determine accumulation zone based on price vs MA lines.

        Args:
            current_price: Current Bitcoin price.
            green_line: Green Line (730-day SMA).
            red_line: Red Line (5x multiplier).

        Returns:
            AccumulationZone enum value.
        """
        if current_price < green_line:
            return AccumulationZone.AGGRESSIVE
        elif current_price < red_line:
            return AccumulationZone.STANDARD
        else:
            return AccumulationZone.STOP

    def calculate_distance(self, price: float, ma_value: float) -> float:
        """Calculate percentage distance from price to MA line.

        Args:
            price: Current price.
            ma_value: Moving average value.

        Returns:
            Distance as percentage (positive = above, negative = below).
        """
        return ((price - ma_value) / ma_value) * 100.0

    def analyze(self, current_price: float, historical_data: pd.DataFrame) -> StrategySignal:
        """Analyze current market conditions and generate signal.

        Args:
            current_price: Current Bitcoin price.
            historical_data: DataFrame with historical price data.

        Returns:
            StrategySignal with all calculated values.
        """
        green_line = self.calculate_green_line(historical_data)
        red_line = self.calculate_red_line(green_line)
        zone = self.calculate_zone(current_price, green_line, red_line)

        distance_to_green = self.calculate_distance(current_price, green_line)
        distance_to_red = self.calculate_distance(current_price, red_line)

        should_buy = zone in (AccumulationZone.AGGRESSIVE, AccumulationZone.STANDARD)

        return StrategySignal(
            current_price=current_price,
            green_line=green_line,
            red_line=red_line,
            zone=zone,
            distance_to_green_pct=distance_to_green,
            distance_to_red_pct=distance_to_red,
            should_buy=should_buy,
        )
