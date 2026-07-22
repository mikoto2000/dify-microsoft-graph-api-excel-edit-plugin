from __future__ import annotations

import time
import urllib.parse
from typing import Any, Mapping

import requests
from dify_plugin import ToolProvider
from dify_plugin.entities.oauth import ToolOAuthCredentials
from dify_plugin.errors.tool import ToolProviderCredentialValidationError, ToolProviderOAuthError


class ExcelMcpProvider(ToolProvider):
    _AUTHORITY = "https://login.microsoftonline.com"

    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        endpoint = str(credentials.get("excel_mcp_url", "")).strip()
        if not endpoint:
            raise ToolProviderCredentialValidationError("excel_mcp_url is required")
        if not endpoint.startswith(("http://", "https://")):
            raise ToolProviderCredentialValidationError("excel_mcp_url must start with http:// or https://")

    def _oauth_get_authorization_url(self, redirect_uri: str, system_credentials: Mapping[str, Any]) -> str:
        self._validate_oauth_system_credentials(system_credentials)
        tenant_id = self._required(system_credentials, "tenant_id")
        scope = self._oauth_scope(system_credentials)
        params = {
            "client_id": self._required(system_credentials, "client_id"),
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "response_mode": "query",
            "scope": scope,
            "prompt": "select_account",
        }
        return f"{self._AUTHORITY}/{urllib.parse.quote(tenant_id)}/oauth2/v2.0/authorize?{urllib.parse.urlencode(params)}"

    def _oauth_get_credentials(
        self,
        redirect_uri: str,
        system_credentials: Mapping[str, Any],
        request: Any,
    ) -> ToolOAuthCredentials:
        code = self._get_query_value(request, "code")
        if not code:
            error = self._get_query_value(request, "error") or "missing_code"
            description = self._get_query_value(request, "error_description") or "OAuth callback did not include code"
            raise ToolProviderOAuthError(f"{error}: {description}")

        token = self._request_token(system_credentials, {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "scope": self._oauth_scope(system_credentials),
        })
        return ToolOAuthCredentials(credentials=self._to_credentials(token, system_credentials))

    def _oauth_refresh_credentials(
        self,
        redirect_uri: str,
        system_credentials: Mapping[str, Any],
        credentials: Mapping[str, Any],
    ) -> ToolOAuthCredentials:
        refresh_token = credentials.get("refresh_token")
        if not refresh_token:
            raise ToolProviderOAuthError("refresh_token is missing")

        token = self._request_token(system_credentials, {
            "grant_type": "refresh_token",
            "refresh_token": str(refresh_token),
            "scope": self._oauth_scope(system_credentials),
        })
        result = self._to_credentials(token, system_credentials)
        if not result.get("refresh_token"):
            result["refresh_token"] = str(refresh_token)
        return ToolOAuthCredentials(credentials=result)

    def _request_token(self, system_credentials: Mapping[str, Any], values: dict[str, str]) -> dict[str, Any]:
        tenant_id = self._required(system_credentials, "tenant_id")
        values.update({
            "client_id": self._required(system_credentials, "client_id"),
            "client_secret": self._required(system_credentials, "client_secret"),
        })
        response = requests.post(
            f"{self._AUTHORITY}/{urllib.parse.quote(tenant_id)}/oauth2/v2.0/token",
            data=values,
            timeout=30,
        )
        if not response.ok:
            raise ToolProviderOAuthError(f"Microsoft token request failed: {response.status_code} {response.text}")
        return response.json()

    @staticmethod
    def _to_credentials(token: Mapping[str, Any], system_credentials: Mapping[str, Any]) -> dict[str, str]:
        access_token = token.get("access_token")
        if not access_token:
            raise ToolProviderOAuthError("Microsoft token response did not include access_token")
        return {
            "access_token": str(access_token),
            "refresh_token": str(token.get("refresh_token", "")),
            "expires_at": str(int(time.time()) + int(token.get("expires_in", 3600))),
            "excel_mcp_url": ExcelMcpProvider._required(system_credentials, "excel_mcp_url"),
            "request_timeout_seconds": str(system_credentials.get("request_timeout_seconds", "60") or "60"),
        }

    @staticmethod
    def _validate_oauth_system_credentials(system_credentials: Mapping[str, Any]) -> None:
        endpoint = ExcelMcpProvider._required(system_credentials, "excel_mcp_url")
        if not endpoint.startswith(("http://", "https://")):
            raise ToolProviderOAuthError("excel_mcp_url must start with http:// or https://")
        ExcelMcpProvider._required(system_credentials, "tenant_id")
        ExcelMcpProvider._required(system_credentials, "client_id")
        ExcelMcpProvider._required(system_credentials, "client_secret")
        ExcelMcpProvider._required(system_credentials, "excel_mcp_scope")

    @staticmethod
    def _oauth_scope(system_credentials: Mapping[str, Any]) -> str:
        excel_scope = ExcelMcpProvider._required(system_credentials, "excel_mcp_scope")
        return f"openid profile offline_access {excel_scope}"

    @staticmethod
    def _required(values: Mapping[str, Any], name: str) -> str:
        value = str(values.get(name, "")).strip()
        if not value:
            raise ToolProviderOAuthError(f"{name} is required")
        return value

    @staticmethod
    def _get_query_value(request: Any, name: str) -> str | None:
        for source in ExcelMcpProvider._query_sources(request):
            value = ExcelMcpProvider._read_query_value(source, name)
            if value is not None:
                return value
        return None

    @staticmethod
    def _query_sources(request: Any) -> list[Any]:
        sources: list[Any] = [request]
        for attr in ("query_params", "query", "args", "params", "GET"):
            if hasattr(request, attr):
                sources.append(getattr(request, attr))
        if isinstance(request, Mapping):
            for key in ("query_params", "query", "args", "params", "GET"):
                if key in request:
                    sources.append(request[key])
        for attr in ("url", "uri"):
            value = getattr(request, attr, None)
            if value:
                sources.append(str(value))
        return sources

    @staticmethod
    def _read_query_value(source: Any, name: str) -> str | None:
        if source is None:
            return None
        if isinstance(source, str):
            parsed = urllib.parse.urlparse(source)
            query = parsed.query if parsed.query else source
            values = urllib.parse.parse_qs(query).get(name)
            return str(values[0]) if values else None
        if isinstance(source, Mapping):
            if name not in source:
                return None
            return ExcelMcpProvider._normalize_query_value(source[name])
        getter = getattr(source, "get", None)
        if callable(getter):
            try:
                return ExcelMcpProvider._normalize_query_value(getter(name))
            except Exception:
                return None
        return None

    @staticmethod
    def _normalize_query_value(value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, (list, tuple)):
            if not value:
                return None
            return ExcelMcpProvider._normalize_query_value(value[0])
        text = str(value)
        return text if text else None
