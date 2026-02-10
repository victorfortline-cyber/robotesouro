from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List

from .config import StrategyConfig
from .models import Bond, Order, Position


@dataclass(slots=True)
class RebalanceAction:
    bond_type: str
    drift_pct_points: float
    amount_to_buy: float


class InvestmentStrategy:
    def __init__(self, config: StrategyConfig):
        self._config = config

    def choose_bonds(self, bonds: Iterable[Bond]) -> Dict[str, Bond]:
        selected: Dict[str, Bond] = {}
        for bond in bonds:
            target_type = bond.bond_type
            if target_type not in self._config.allocation_targets:
                continue

            current = selected.get(target_type)
            if current is None or bond.annual_rate > current.annual_rate:
                selected[target_type] = bond
        return selected

    def build_monthly_orders(self, selected_bonds: Dict[str, Bond]) -> List[Order]:
        orders: List[Order] = []
        for bond_type, target_weight in self._config.allocation_targets.items():
            bond = selected_bonds.get(bond_type)
            if not bond:
                continue

            amount = self._config.monthly_contribution * target_weight
            quantity = amount / bond.buy_price if bond.buy_price else 0
            orders.append(Order(bond_code=bond.code, amount_brl=amount, quantity=quantity, side="BUY"))
        return orders

    def compute_allocation(self, positions: Iterable[Position]) -> Dict[str, float]:
        by_type = defaultdict(float)
        total = 0.0
        for pos in positions:
            value = pos.market_value
            by_type[pos.bond_type] += value
            total += value

        if total == 0:
            return {k: 0.0 for k in self._config.allocation_targets}

        return {bond_type: (value / total) for bond_type, value in by_type.items()}

    def evaluate_rebalance(self, positions: Iterable[Position], selected_bonds: Dict[str, Bond]) -> List[RebalanceAction]:
        current = self.compute_allocation(positions)
        tolerance = self._config.rebalance_tolerance_pct / 100
        actions: list[RebalanceAction] = []

        current_total = sum(pos.market_value for pos in positions)
        for bond_type, target_weight in self._config.allocation_targets.items():
            current_weight = current.get(bond_type, 0.0)
            drift = target_weight - current_weight
            if abs(drift) < tolerance:
                continue

            if drift > 0:
                bond = selected_bonds.get(bond_type)
                if not bond:
                    continue
                amount_needed = drift * current_total
                actions.append(
                    RebalanceAction(
                        bond_type=bond_type,
                        drift_pct_points=drift * 100,
                        amount_to_buy=max(amount_needed, 0.0),
                    )
                )
        return actions
