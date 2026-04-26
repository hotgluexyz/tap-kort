"""KORT/Payfirma tap implementation."""

from __future__ import annotations

from typing import List

from hotglue_singer_sdk import Stream, Tap
from hotglue_singer_sdk import typing as th

from tap_kort.auth import PayfirmaAuthenticator
from tap_kort.streams import TransactionsStream
from tap_kort.urls import resolve_env_url

STREAM_TYPES = [TransactionsStream]


class TapKort(Tap):
    """Singer tap for Payfirma transactions."""

    name = "tap-kort"

    def __init__(
        self,
        config=None,
        catalog=None,
        state=None,
        parse_env_config=False,
        validate_config=True,
    ) -> None:
        self.config_file = config[0] if isinstance(config, list) and config else None
        super().__init__(config, catalog, state, parse_env_config, validate_config)

    @classmethod
    def access_token_support(cls, connector=None):
        authenticator = PayfirmaAuthenticator
        auth_endpoint = "https://auth.payfirma.com/oauth/token"
        if connector and connector.config:
            auth_endpoint = connector.config.get("auth_endpoint", auth_endpoint)
            auth_endpoint = resolve_env_url(
                auth_endpoint,
                bool(connector.config.get("isSandbox", False)),
            )
        return authenticator, auth_endpoint

    config_jsonschema = th.PropertiesList(
        th.Property("client_id", th.StringType, required=True),
        th.Property("client_secret", th.StringType, required=True),
        th.Property(
            "isSandbox",
            th.BooleanType,
            required=False,
            default=False,
            description="When true, replace payfirma hosts with sandbox-* hosts.",
        ),
        th.Property(
            "start_date",
            th.DateTimeType,
            required=False,
            description="The earliest transaction date to sync.",
            default="2020-01-01T00:00:00Z",
        ),
        th.Property(
            "page_size",
            th.IntegerType,
            required=False,
            default=200,
            description="Maximum number of transaction records per request.",
        ),
        th.Property(
            "api_base_url",
            th.StringType,
            required=False,
            description="Override Payfirma transaction service base URL.",
        ),
        th.Property(
            "auth_endpoint",
            th.StringType,
            required=False,
            description="Override Payfirma OAuth token endpoint.",
        ),
    ).to_dict()

    def discover_streams(self) -> List[Stream]:
        return [stream_class(tap=self) for stream_class in STREAM_TYPES]


if __name__ == "__main__":
    TapKort.cli()
