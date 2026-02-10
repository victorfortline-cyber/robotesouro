from __future__ import annotations

import logging
from datetime import datetime

from .alerts import AlertService
from .broker import BrokerClient
from .config import AppConfig
from .data_source import TesouroDataSource
from .models import Order
from .strategy import InvestmentStrategy

logger = logging.getLogger(__name__)


class InvestmentBot:
    def __init__(
        self,
        config: AppConfig,
        data_source: TesouroDataSource,
        strategy: InvestmentStrategy,
        broker: BrokerClient,
        alerts: AlertService,
    ):
        self._config = config
        self._data_source = data_source
        self._strategy = strategy
        self._broker = broker
        self._alerts = alerts

    def run_cycle(self) -> None:
        logger.info("Iniciando ciclo do robô em %s", datetime.now().isoformat())

        try:
            bonds = self._data_source.fetch_bonds()
            selected = self._strategy.choose_bonds(bonds)

            self._alert_rate_changes(selected)

            monthly_orders = self._strategy.build_monthly_orders(selected)
            self._execute_orders(monthly_orders, reason="aporte mensal")

            positions = self._broker.get_positions()
            rebalance_actions = self._strategy.evaluate_rebalance(positions, selected)

            rebalance_orders: list[Order] = []
            for action in rebalance_actions:
                bond = selected.get(action.bond_type)
                if not bond or action.amount_to_buy <= 0:
                    continue
                qty = action.amount_to_buy / bond.buy_price
                rebalance_orders.append(Order(bond_code=bond.code, amount_brl=action.amount_to_buy, quantity=qty))

            self._execute_orders(rebalance_orders, reason="rebalanceamento")

            logger.info("Ciclo finalizado com sucesso.")
        except Exception as exc:
            logger.exception("Falha no ciclo do robô: %s", exc)
            self._alerts.send("❌ Erro no robô Tesouro", f"Falha no ciclo automático: {exc}")

    def _execute_orders(self, orders: list[Order], reason: str) -> None:
        if not orders:
            logger.info("Nenhuma ordem para %s.", reason)
            return

        if not self._broker.supports_scheduled_orders():
            logger.warning("A corretora não suporta agendamento de ordens.")
            self._alerts.send("⚠️ Corretora sem agendamento", "Não foi possível agendar ordens automáticas.")
            return

        cash = self._broker.get_cash_balance()
        required = sum(order.amount_brl for order in orders)

        if cash < required:
            msg = f"Saldo insuficiente para {reason}. Saldo: R$ {cash:.2f}, necessário: R$ {required:.2f}."
            logger.warning(msg)
            self._alerts.send("⚠️ Saldo insuficiente", msg)
            return

        for order in orders:
            result = self._broker.place_order(order)
            logger.info("Ordem executada (%s): %s", reason, result)
            self._alerts.send(
                "✅ Ordem executada",
                f"Ordem de {reason} executada para título {order.bond_code} no valor de R$ {order.amount_brl:.2f}",
            )

    def _alert_rate_changes(self, selected_bonds: dict) -> None:
        threshold = 0.5
        for bond_type, bond in selected_bonds.items():
            if bond.annual_rate >= threshold:
                self._alerts.send(
                    "📈 Taxa relevante detectada",
                    f"Título {bond.name} ({bond_type}) com taxa anual de {bond.annual_rate:.2f}%.",
                )
