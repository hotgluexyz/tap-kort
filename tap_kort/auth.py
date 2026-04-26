"""OAuth authentication for Payfirma."""

from __future__ import annotations

import json

import requests
from hotglue_singer_sdk.authenticators import OAuthAuthenticator, SingletonMeta
from hotglue_singer_sdk.exceptions import RetriableAPIError
from hotglue_singer_sdk.helpers._util import utc_now
from hotglue_singer_sdk.tap_base import InvalidCredentialsError
from tap_kort.urls import resolve_env_url


class PayfirmaAuthenticator(OAuthAuthenticator, metaclass=SingletonMeta):
    """OAuth authenticator for Payfirma client-credentials flow."""

    @property
    def oauth_request_body(self) -> dict:
        # Payfirma docs specify these values as token endpoint parameters.
        return {
            "grant_type": "client_credentials",
            "client_id": self.config["client_id"],
            "client_secret": self.config["client_secret"],
        }

    def request_auth(self) -> tuple[str, str]:
        return self.config["client_id"], self.config["client_secret"]

    @classmethod
    def create_for_stream(cls, stream) -> "PayfirmaAuthenticator":
        base_auth_endpoint = stream.config.get(
            "auth_endpoint",
            "https://auth.payfirma.com/oauth/token",
        )
        auth_endpoint = resolve_env_url(
            base_auth_endpoint,
            bool(stream.config.get("isSandbox", False)),
        )
        return cls(stream=stream, auth_endpoint=auth_endpoint)

    def update_access_token_locally(self) -> None:
        """Refresh OAuth token and classify auth failures accurately."""
        request_time = utc_now()
        token_response = requests.post(
            self.auth_endpoint,
            params=self.oauth_request_payload,
            data={},
            auth=self.request_auth(),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        if 400 <= token_response.status_code < 500:
            raise InvalidCredentialsError(
                f"Payfirma auth failed [{token_response.status_code}]: {token_response.text}"
            )
        if token_response.status_code >= 500:
            raise RetriableAPIError(
                f"Payfirma auth temporary failure [{token_response.status_code}]: "
                f"{token_response.text}"
            )

        try:
            token_response.raise_for_status()
            token_json = token_response.json()
        except requests.JSONDecodeError as exc:
            raise RetriableAPIError("Payfirma auth returned non-JSON response.") from exc
        except requests.HTTPError as exc:
            raise RetriableAPIError(
                f"Payfirma auth request failed: {token_response.text}"
            ) from exc

        expires_in = token_json.get("expires_in", self._default_expiration)
        self.access_token = token_json["access_token"]
        self.expires_in = (
            None
            if expires_in is None
            else int(expires_in) + int(request_time.timestamp())
        )
        self.last_refreshed = request_time

        self._tap._config["access_token"] = token_json["access_token"]
        self._tap._config["expires_in"] = self.expires_in
        if self._tap.config_file is not None:
            with open(self._tap.config_file, "w") as outfile:
                json.dump(self._tap._config, outfile, indent=4)
