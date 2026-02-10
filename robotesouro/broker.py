from __future__ import annotations

import logging
from dataclasses import replace
from typing import List

import requests

from .config import BrokerConfig
from .models import Order, Position

logger = logging.getLogger(__name__)


class BrokerClient:
    """Cliente de corretora com fallback simulado para desenvolvimento."""

    def __init__(self, config: BrokerConfig):
        self._config = config
        self._simulated_cash = 10_000.0
        self._simulated_positions = [
            Position(bond_code="SELIC_2029", bond_type="SELIC", quantity=3.0, average_price=145.0),
            Position(bond_code="IPCA_2035", bond_type="IPCA", quantity=1.5, average_price=2800.0),
        ]

    def supports_scheduled_orders(self) -> bool:
        return True

    def get_cash_balance(self) -> float:
        if not self._config.allow_live_orders:
            return self._simulated_cash

        endpoint = f"{self._config.base_url}/accounts/{self._config.account_id}/balance"
        resp = requests.get(endpoint, headers=self._headers(), timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return float(data["cash_balance"])

    def get_positions(self) -> List[Position]:
        if not self._config.allow_live_orders:
            return [replace(pos) for pos in self._simulated_positions]

        endpoint = f"{self._config.base_url}/accounts/{self._config.account_id}/positions"
        resp = requests.get(endpoint, headers=self._headers(), timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return [
            Position(
                bond_code=item["bond_code"],
                bond_type=item["bond_type"],
                quantity=float(item["quantity"]),
                average_price=float(item["average_price"]),
            )
            for item in data["positions"]
        ]

    def place_order(self, order: Order) -> dict:
        if not self._config.allow_live_orders:
            logger.info("[SIMULAÇÃO] Ordem executada: %s", order)
            self._simulated_cash -= order.amount_brl
            self._simulated_positions.append(
                Position(
                    bond_code=order.bond_code,
                    bond_type=order.bond_code.split("_")[0],
                    quantity=order.quantity,
                    average_price=(order.amount_brl / order.quantity) if order.quantity else 0,
                )
            )
            return {"status": "filled", "mode": "simulation", "order": order}

        endpoint = f"{self._config.base_url}/accounts/{self._config.account_id}/orders"
        payload = {
            "bond_code": order.bond_code,
            "amount": order.amount_brl,
            "quantity": order.quantity,
            "side": order.side,
        }
        resp = requests.post(endpoint, headers=self._headers(), json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def _headers(self) -> dict:
        return {
            "X-API-KEY": self._config.api_key,
            "X-API-SECRET": self._config.api_secret,
            "Content-Type": "application/json",
        }
