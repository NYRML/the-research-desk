"""Validate ticker identity and exchange using Yahoo Finance metadata."""

from typing import Any

import yfinance as yf

from app.schemas import Exchange, normalize_ticker

VALIDATED = "VALIDATED"
INVALID = "INVALID"
UNVERIFIED = "UNVERIFIED"

EXCHANGE_IDENTIFIERS = {
    Exchange.NSE: {"NSI", "NSE", "NSEI"},
    Exchange.NASDAQ: {
        "NMS", "NGM", "NCM", "NASDAQ",
        "NASDAQGS", "NASDAQGM", "NASDAQCM",
    },
    Exchange.NYSE: {"NYQ", "NYSE"},
}


def _get_metadata(symbol: str) -> dict[str, Any]:
    return yf.Ticker(symbol).get_info() or {}


def _identify_exchange(info: dict[str, Any]) -> Exchange | None:
    code = str(info.get("exchange") or "").upper()
    full_name = str(info.get("fullExchangeName") or "").upper()

    for exchange, identifiers in EXCHANGE_IDENTIFIERS.items():
        if code in identifiers or full_name in identifiers:
            return exchange

    if "NASDAQ" in full_name:
        return Exchange.NASDAQ
    if "NEW YORK STOCK EXCHANGE" in full_name:
        return Exchange.NYSE
    if full_name == "NSE":
        return Exchange.NSE

    return None


def _alternate_symbol(ticker: str, exchange: Exchange) -> str | None:
    cleaned = ticker.strip().upper()

    if exchange == Exchange.NSE:
        return cleaned.removesuffix(".NS")

    if not cleaned.endswith(".NS"):
        return f"{cleaned}.NS"

    return None


def validate_instrument(ticker: str, exchange: Exchange) -> dict[str, str]:
    """Verify equity type and exchange. Missing metadata is UNVERIFIED."""
    normalized = normalize_ticker(ticker, exchange)

    try:
        info = _get_metadata(normalized)
    except Exception as exc:
        return {
            "status": UNVERIFIED,
            "message": f"Market-data provider could not verify listing: {exc}",
        }

    quote_type = str(info.get("quoteType") or "").upper()
    actual_exchange = _identify_exchange(info)

    if quote_type and quote_type != "EQUITY":
        return {
            "status": INVALID,
            "message": (
                f"{normalized} is not an equity instrument "
                f"(provider type: {quote_type})."
            ),
        }

    if quote_type == "EQUITY" and actual_exchange == exchange:
        return {
            "status": VALIDATED,
            "message": (
                f"{normalized} verified as an equity listed on {exchange.value}."
            ),
        }

    alternate = _alternate_symbol(ticker, exchange)

    if alternate and not quote_type:
        try:
            alternate_info = _get_metadata(alternate)
            alternate_type = str(
                alternate_info.get("quoteType") or ""
            ).upper()
            alternate_exchange = _identify_exchange(alternate_info)

            if alternate_type == "EQUITY" and alternate_exchange:
                return {
                    "status": INVALID,
                    "message": (
                        f"{ticker.upper()} appears to be listed on "
                        f"{alternate_exchange.value}, not {exchange.value}. "
                        "Check the selected exchange."
                    ),
                }
        except Exception:
            pass

    if quote_type == "EQUITY" and actual_exchange:
        return {
            "status": INVALID,
            "message": (
                f"{normalized} is listed on {actual_exchange.value}, "
                f"not the selected exchange {exchange.value}."
            ),
        }

    return {
        "status": UNVERIFIED,
        "message": (
            f"Could not verify {normalized} as an equity listed on "
            f"{exchange.value}. Provider returned insufficient metadata."
        ),
    }
