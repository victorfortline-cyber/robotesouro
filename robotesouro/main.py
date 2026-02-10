from __future__ import annotations

import argparse
import logging
import time

from .alerts import AlertService
from .bot import InvestmentBot
from .broker import BrokerClient
from .config import load_config
from .data_source import TesouroDataSource
from .strategy import InvestmentStrategy


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        handlers=[
            logging.FileHandler("robotesouro.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def build_bot() -> InvestmentBot:
    config = load_config()
    data_source = TesouroDataSource(config.datasource)
    strategy = InvestmentStrategy(config.strategy)
    broker = BrokerClient(config.broker)
    alerts = AlertService(config.alert)
    return InvestmentBot(config, data_source, strategy, broker, alerts)


def run_once() -> None:
    bot = build_bot()
    bot.run_cycle()


def run_scheduler(interval_days: int = 30) -> None:
    bot = build_bot()
    interval_seconds = interval_days * 24 * 60 * 60

    while True:
        bot.run_cycle()
        time.sleep(interval_seconds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Robô automático para Tesouro Direto")
    parser.add_argument(
        "--mode",
        choices=["once", "scheduler"],
        default="once",
        help="Executa uma vez ou em loop periódico",
    )
    parser.add_argument(
        "--interval-days",
        type=int,
        default=30,
        help="Intervalo em dias para o modo scheduler",
    )
    return parser.parse_args()


def main() -> None:
    configure_logging()
    args = parse_args()

    if args.mode == "once":
        run_once()
    else:
        run_scheduler(interval_days=args.interval_days)


if __name__ == "__main__":
    main()
