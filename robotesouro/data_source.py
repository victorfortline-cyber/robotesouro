from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List

import requests

from .config import DataSourceConfig
from .models import Bond

logger = logging.getLogger(__name__)


class TesouroDataSource:
    """Cliente para consumir dados públicos de títulos do Tesouro Direto."""

    def __init__(self, config: DataSourceConfig):
        self._config = config

    def fetch_bonds(self) -> List[Bond]:
        logger.info("Coletando títulos em %s", self._config.tesouro_rates_url)
        try:
            response = requests.get(
                self._config.tesouro_rates_url,
                timeout=self._config.request_timeout_seconds,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; RoboTesouro/1.0)",
                    "Accept": "application/json,text/plain,*/*",
                    "Referer": "https://www.tesourodireto.com.br/",
                },
            )
            response.raise_for_status()
            payload = response.json()
            return self._parse_payload(payload)
        except (requests.RequestException, ValueError, json.JSONDecodeError) as exc:
            logger.warning("Falha ao consultar API pública (%s). Usando fallback local de dados.", exc)
            return self._load_fallback_payload()

    def _load_fallback_payload(self) -> List[Bond]:
        fallback_path = Path(__file__).with_name("sample_bonds.json")
        payload = json.loads(fallback_path.read_text(encoding="utf-8"))
        return self._parse_payload(payload)

    def _parse_payload(self, payload: dict) -> List[Bond]:
        if "response" in payload and "TrsrBdTradgList" in payload["response"]:
            return self._parse_tesouro_payload(payload)

        if "bonds" in payload:
            return self._parse_generic_payload(payload)

        raise ValueError("Formato de payload não reconhecido para títulos do Tesouro.")

    def _parse_tesouro_payload(self, payload: dict) -> List[Bond]:
        market = payload["response"]["TrsrBondMkt"]
        update_str = market["stm"]
        updated_at = datetime.fromisoformat(update_str.replace("Z", "+00:00"))

        bonds: list[Bond] = []
        for item in payload["response"]["TrsrBdTradgList"]:
            bond_name = item["TrsrBd"]["nm"]
            bond_code = str(item["TrsrBd"]["cd"])
            maturity_date = datetime.fromisoformat(item["TrsrBd"]["mtrtyDt"])

            annual_rate = float(item["TrsrBd"]["anulInvstmtRate"])
            buy_price = float(item["TrsrBd"]["untrInvstmtVal"])
            sell_price = float(item["TrsrBd"]["minRedVal"])

            bonds.append(
                Bond(
                    code=bond_code,
                    name=bond_name,
                    bond_type=self._infer_bond_type(bond_name),
                    maturity_date=maturity_date,
                    annual_rate=annual_rate,
                    buy_price=buy_price,
                    sell_price=sell_price,
                    updated_at=updated_at,
                )
            )

        return bonds

    @staticmethod
    def _parse_generic_payload(payload: dict) -> List[Bond]:
        bonds: list[Bond] = []
        for item in payload["bonds"]:
            bonds.append(
                Bond(
                    code=item["code"],
                    name=item["name"],
                    bond_type=item["type"],
                    maturity_date=datetime.fromisoformat(item["maturity_date"]),
                    annual_rate=float(item["annual_rate"]),
                    buy_price=float(item["buy_price"]),
                    sell_price=float(item.get("sell_price", item["buy_price"])),
                    updated_at=datetime.fromisoformat(item["updated_at"]),
                )
            )
        return bonds

    @staticmethod
    def _infer_bond_type(name: str) -> str:
        upper_name = name.upper()
        if "SELIC" in upper_name:
            return "SELIC"
        if "IPCA" in upper_name:
            return "IPCA"
        return "PREFIXADO"
