"""Shared async HTTP client wrapper used by all Hetzner API modules."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx


class HetznerAPIError(RuntimeError):
    """Raised when an upstream Hetzner API call fails."""

    def __init__(self, status: int, message: str, payload: Any = None) -> None:
        super().__init__(f"[{status}] {message}")
        self.status = status
        self.message = message
        self.payload = payload


class AsyncHetznerClient:
    """Thin async HTTP client tailored to Hetzner's REST APIs.

    All three Hetzner APIs (Cloud, DNS, Storage Box) follow the same
    request/response conventions: JSON bodies, sensible HTTP verbs,
    paginated list endpoints with ``page`` / ``per_page`` query params,
    and a uniform error envelope. This client centralises that.
    """

    def __init__(
        self,
        base_url: str,
        auth_header: str,
        token: str | None,
        *,
        timeout: float = 30.0,
        max_retries: int = 3,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.auth_header = auth_header
        self.token = token
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: httpx.AsyncClient | None = None

    def _require_token(self) -> str:
        if not self.token:
            raise HetznerAPIError(
                401,
                "Missing API token. Set the appropriate environment variable "
                "(HCLOUD_TOKEN / HDNS_TOKEN / HETZNER_TOKEN).",
            )
        return self.token

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={"User-Agent": "hetzner-mcp/0.1"},
            )
        return self._client

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
    ) -> Any:
        token = self._require_token()
        headers: dict[str, str] = {}
        if self.auth_header.lower() == "authorization":
            headers["Authorization"] = f"Bearer {token}"
        else:
            headers[self.auth_header] = token

        # Strip None values from params so callers can pass defaults safely.
        if params:
            params = {k: v for k, v in params.items() if v is not None}

        client = await self._get_client()
        last_exc: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                resp = await client.request(
                    method.upper(),
                    path,
                    params=params,
                    json=json,
                    headers=headers,
                )
            except httpx.HTTPError as exc:
                last_exc = exc
                await asyncio.sleep(0.5 * (2**attempt))
                continue

            # Retry on transient 5xx / 429
            if resp.status_code in (429, 502, 503, 504) and attempt < self.max_retries - 1:
                await asyncio.sleep(0.5 * (2**attempt))
                continue

            return self._handle_response(resp)

        raise HetznerAPIError(0, f"Network error after retries: {last_exc!r}")

    @staticmethod
    def _handle_response(resp: httpx.Response) -> Any:
        # 204 No Content
        if resp.status_code == 204 or not resp.content:
            if resp.is_success:
                return {"ok": True, "status": resp.status_code}
            raise HetznerAPIError(resp.status_code, resp.reason_phrase or "Empty error response")

        try:
            data = resp.json()
        except ValueError:
            text = resp.text
            if resp.is_success:
                return {"raw": text}
            raise HetznerAPIError(resp.status_code, text) from None

        if resp.is_success:
            return data

        # Try to extract a useful error message
        msg = "Unknown error"
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                msg = err.get("message") or err.get("code") or msg
            elif isinstance(err, str):
                msg = err
            elif "message" in data:
                msg = str(data["message"])
        raise HetznerAPIError(resp.status_code, msg, payload=data)
