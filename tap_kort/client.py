"""REST client helpers for Payfirma transaction service."""

from __future__ import annotations

from datetime import timezone
from typing import Any, Dict, Iterable, Optional

import requests
from hotglue_singer_sdk.exceptions import FatalAPIError, RetriableAPIError
from hotglue_singer_sdk.streams import RESTStream

from tap_kort.auth import PayfirmaAuthenticator
from tap_kort.urls import resolve_env_url

DEFAULT_API_BASE_URL = "https://apigateway.payfirma.com/transaction-service"


class PayfirmaStream(RESTStream):
    """Base stream class for Payfirma API requests."""

    rest_method = "GET"

    @property
    def url_base(self) -> str:
        base_url = self.config.get("api_base_url", DEFAULT_API_BASE_URL)
        return resolve_env_url(base_url, bool(self.config.get("isSandbox", False)))

    @property
    def authenticator(self) -> PayfirmaAuthenticator:
        return PayfirmaAuthenticator.create_for_stream(self)

    @property
    def http_headers(self) -> dict:
        headers = {"Accept": "application/json"}
        if "user_agent" in self.config:
            headers["User-Agent"] = self.config["user_agent"]
        return headers

    def get_url_params(
        self, context: Optional[dict], next_page_token: Optional[Any]
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {"limit": self.config.get("page_size", 200)}
        start_time = self.get_starting_timestamp(context)
        if start_time:
            params["from_date"] = start_time.astimezone(timezone.utc).strftime("%Y-%m-%d")
        if next_page_token:
            params["after"] = next_page_token
        return params

    def get_next_page_token(
        self, response: requests.Response, previous_token: Optional[Any]
    ) -> Optional[Any]:
        body = response.json()
        if isinstance(body, dict):
            return body.get("after")
        return None

    def validate_response(self, response: requests.Response) -> None:
        if response.status_code in self.extra_retry_statuses or 500 <= response.status_code < 600:
            raise RetriableAPIError(self.response_error_message(response), response)
        if 400 <= response.status_code < 500:
            raise FatalAPIError(self.response_error_message(response))

    def parse_response(self, response: requests.Response) -> Iterable[dict]:
        body = response.json()
        if isinstance(body, list):
            yield from body
            return
        if not isinstance(body, dict):
            return
        for key in ("entities", "transactions", "data", "result"):
            records = body.get(key)
            if isinstance(records, list):
                yield from records
                return
