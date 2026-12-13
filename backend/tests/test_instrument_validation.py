from unittest.mock import patch

from app.providers.instrument import validate_instrument
from app.schemas import Exchange


def test_valid_nse_instrument():
    info = {
        "quoteType": "EQUITY",
        "exchange": "NSI",
        "fullExchangeName": "NSE",
    }

    with patch(
        "app.providers.instrument._get_metadata",
        return_value=info,
    ):
        result = validate_instrument("RELIANCE", Exchange.NSE)

    assert result["status"] == "VALIDATED"


def test_valid_nasdaq_instrument():
    info = {
        "quoteType": "EQUITY",
        "exchange": "NMS",
        "fullExchangeName": "NasdaqGS",
    }

    with patch(
        "app.providers.instrument._get_metadata",
        return_value=info,
    ):
        result = validate_instrument("AAPL", Exchange.NASDAQ)

    assert result["status"] == "VALIDATED"


def test_nse_request_for_nasdaq_stock_detected():
    apple = {
        "quoteType": "EQUITY",
        "exchange": "NMS",
        "fullExchangeName": "NasdaqGS",
    }

    with patch(
        "app.providers.instrument._get_metadata",
        side_effect=[{}, apple],
    ):
        result = validate_instrument("AAPL", Exchange.NSE)

    assert result["status"] == "INVALID"
    assert "NASDAQ" in result["message"]


def test_missing_metadata_is_unverified():
    with patch(
        "app.providers.instrument._get_metadata",
        return_value={},
    ):
        result = validate_instrument("MODI", Exchange.NSE)

    assert result["status"] == "UNVERIFIED"


def test_provider_error_is_unverified():
    with patch(
        "app.providers.instrument._get_metadata",
        side_effect=TimeoutError("timeout"),
    ):
        result = validate_instrument("RELIANCE", Exchange.NSE)

    assert result["status"] == "UNVERIFIED"
