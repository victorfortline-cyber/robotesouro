from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class Bond:
    code: str
    name: str
    bond_type: str
    maturity_date: datetime
    annual_rate: float
    buy_price: float
    sell_price: float
    updated_at: datetime


@dataclass(slots=True)
class Position:
    bond_code: str
    bond_type: str
    quantity: float
    average_price: float

    @property
    def market_value(self) -> float:
        return self.quantity * self.average_price


@dataclass(slots=True)
class Order:
    bond_code: str
    amount_brl: float
    quantity: float
    side: str = "BUY"
