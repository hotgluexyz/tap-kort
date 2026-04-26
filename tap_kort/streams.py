"""Stream definitions for tap-kort."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from hotglue_singer_sdk import typing as th

from tap_kort.client import PayfirmaStream


class TransactionsStream(PayfirmaStream):
    """Pull transaction records from Payfirma transaction service."""

    name = "transactions"
    path = "/transaction"
    primary_keys = ["transaction_id"]
    replication_key = "date"
    records_jsonpath = "$[*]"

    schema = th.PropertiesList(
        th.Property("transaction_id", th.StringType, required=True),
        th.Property("amount", th.NumberType),
        th.Property("email", th.StringType),
        th.Property("country", th.StringType),
        th.Property("captured", th.BooleanType),
        th.Property("date", th.DateTimeType),
        th.Property("transaction_time", th.IntegerType),
        th.Property("transaction_type", th.StringType),
        th.Property("transaction_success", th.BooleanType),
        th.Property("transaction_result", th.StringType),
        th.Property("processor_auth_code", th.StringType),
        th.Property("transaction_source", th.StringType),
        th.Property("test_mode", th.BooleanType),
        th.Property("card_type", th.StringType),
        th.Property("card_suffix", th.StringType),
        th.Property("currency", th.StringType),
        th.Property("card_expiry", th.StringType),
        th.Property("user_id", th.IntegerType),
        th.Property("sales_person", th.StringType),
        th.Property("amount_refunded", th.NumberType),
        th.Property("amount_tax", th.NumberType),
        th.Property("amount_tip", th.NumberType),
        th.Property("amount_surcharge", th.NumberType),
        th.Property("amount_cashback", th.NumberType),
        th.Property("id", th.IntegerType),
    ).to_dict()

    def post_process(self, row: dict, context: Optional[dict] = None) -> dict:
        row["date"] = self._normalize_transaction_time(row.get("transaction_time"))
        return row

    @staticmethod
    def _normalize_transaction_time(transaction_time) -> Optional[str]:
        if transaction_time is None:
            return None
        try:
            timestamp_ms = int(transaction_time)
        except (TypeError, ValueError):
            return None
        return datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc).isoformat()