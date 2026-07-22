from __future__ import annotations

import json
import uuid
from typing import Any, Mapping

import requests


class ExcelMcpClientError(RuntimeError):
    pass


class ExcelMcpClient:
    def __init__(self, endpoint: str, access_token: str, timeout_seconds: float = 60) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.access_token = access_token
        self.timeout_seconds = timeout_seconds

    def call_tool(self, name: str, arguments: Mapping[str, Any]) -> Any:
        payload = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": dict(arguments),
            },
        }
        response = requests.post(
            self.endpoint,
            headers={
                "Authorization": f"Bearer {self.access_token}",
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=self.timeout_seconds,
        )
        if not response.ok:
            raise ExcelMcpClientError(f"Excel MCP request failed: {response.status_code} {response.text}")
        return self._parse_response(response)

    @staticmethod
    def _parse_response(response: requests.Response) -> Any:
        content_type = response.headers.get("content-type", "")
        text = response.text
        if "text/event-stream" in content_type or text.lstrip().startswith("event:") or text.lstrip().startswith("data:"):
            for line in text.splitlines():
                line = line.strip()
                if line.startswith("data:"):
                    data = line[len("data:"):].strip()
                    if data and data != "[DONE]":
                        return ExcelMcpClient._extract_jsonrpc(json.loads(data))
            raise ExcelMcpClientError("Excel MCP SSE response did not contain data")
        return ExcelMcpClient._extract_jsonrpc(response.json())

    @staticmethod
    def _extract_jsonrpc(message: Mapping[str, Any]) -> Any:
        if "error" in message and message["error"]:
            raise ExcelMcpClientError(f"Excel MCP returned error: {message['error']}")
        result = message.get("result")
        if isinstance(result, Mapping) and "content" in result:
            content = result.get("content")
            if isinstance(content, list) and content:
                first = content[0]
                if isinstance(first, Mapping) and first.get("type") == "text":
                    text = first.get("text", "")
                    try:
                        return json.loads(text)
                    except Exception:
                        return text
        return result


def client_from_runtime(runtime: Any) -> ExcelMcpClient:
    credentials = getattr(runtime, "credentials", {}) or {}
    provider_credentials = getattr(runtime, "provider_credentials", {}) or {}
    endpoint = str(provider_credentials.get("excel_mcp_url") or credentials.get("excel_mcp_url") or "").strip()
    if not endpoint:
        raise ExcelMcpClientError("excel_mcp_url is required. Set it in the provider OAuth settings and authorize again.")
    access_token = str(credentials.get("access_token", "")).strip()
    if not access_token:
        raise ExcelMcpClientError("OAuth access_token is missing. Authorize the provider in Dify first.")
    timeout = provider_credentials.get("request_timeout_seconds") or credentials.get("request_timeout_seconds") or 60
    try:
        timeout_seconds = float(timeout)
    except Exception:
        timeout_seconds = 60
    return ExcelMcpClient(endpoint, access_token, timeout_seconds)
