from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict

from dotenv import load_dotenv


@dataclass(slots=True)
class StrategyConfig:
    objective: str
    allocation_targets: Dict[str, float]
    risk_tolerance: str
    monthly_contribution: float
    rebalance_tolerance_pct: float
    target_duration_years: int


@dataclass(slots=True)
class DataSourceConfig:
    tesouro_rates_url: str
    request_timeout_seconds: int = 15


@dataclass(slots=True)
class BrokerConfig:
    base_url: str
    api_key: str
    api_secret: str
    account_id: str
    allow_live_orders: bool


@dataclass(slots=True)
class AlertConfig:
    email_enabled: bool
    email_from: str
    email_to: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    telegram_enabled: bool
    telegram_bot_token: str
    telegram_chat_id: str


@dataclass(slots=True)
class AppConfig:
    strategy: StrategyConfig
    datasource: DataSourceConfig
    broker: BrokerConfig
    alert: AlertConfig


_DEF_RATES_URL = "https://www.tesourodireto.com.br/json/treasurybondsinfo.json"


def _bool_env(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _float_env(name: str, default: float) -> float:
    value = os.getenv(name)
    return float(value) if value is not None else default


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    return int(value) if value is not None else default


def load_config() -> AppConfig:
    load_dotenv()

    allocation_targets = {
        "SELIC": _float_env("ALLOC_SELIC", 0.40),
        "IPCA": _float_env("ALLOC_IPCA", 0.40),
        "PREFIXADO": _float_env("ALLOC_PREFIXADO", 0.20),
    }

    return AppConfig(
        strategy=StrategyConfig(
            objective=os.getenv("STRATEGY_OBJECTIVE", "liquidez_diaria"),
            allocation_targets=allocation_targets,
            risk_tolerance=os.getenv("RISK_TOLERANCE", "moderado"),
            monthly_contribution=_float_env("MONTHLY_CONTRIBUTION", 1000.0),
            rebalance_tolerance_pct=_float_env("REBALANCE_TOLERANCE_PCT", 10.0),
            target_duration_years=_int_env("TARGET_DURATION_YEARS", 5),
        ),
        datasource=DataSourceConfig(
            tesouro_rates_url=os.getenv("TESOURO_RATES_URL", _DEF_RATES_URL),
            request_timeout_seconds=_int_env("REQUEST_TIMEOUT_SECONDS", 15),
        ),
        broker=BrokerConfig(
            base_url=os.getenv("BROKER_BASE_URL", "https://api.sua-corretora.com"),
            api_key=os.getenv("BROKER_API_KEY", ""),
            api_secret=os.getenv("BROKER_API_SECRET", ""),
            account_id=os.getenv("BROKER_ACCOUNT_ID", ""),
            allow_live_orders=_bool_env("ALLOW_LIVE_ORDERS", False),
        ),
        alert=AlertConfig(
            email_enabled=_bool_env("EMAIL_ENABLED", False),
            email_from=os.getenv("EMAIL_FROM", ""),
            email_to=os.getenv("EMAIL_TO", ""),
            smtp_host=os.getenv("SMTP_HOST", ""),
            smtp_port=_int_env("SMTP_PORT", 587),
            smtp_user=os.getenv("SMTP_USER", ""),
            smtp_password=os.getenv("SMTP_PASSWORD", ""),
            telegram_enabled=_bool_env("TELEGRAM_ENABLED", False),
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
        ),
    )
