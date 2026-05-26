"""Hetzner DNS API (dns.hetzner.com/api/v1) — tool implementations.

This is the public DNS service offered by Hetzner. It uses a *different*
token from the Cloud API — create one at https://dns.hetzner.com/settings/api-token.
Authentication is via the ``Auth-API-Token`` header (not Bearer).
"""

from __future__ import annotations

from typing import Any

from .http_client import AsyncHetznerClient

DNS_BASE_URL = "https://dns.hetzner.com/api/v1"


class DNSClient(AsyncHetznerClient):
    def __init__(self, token: str | None) -> None:
        super().__init__(DNS_BASE_URL, "Auth-API-Token", token)


# ---------------------------------------------------------------------------
# Zones
# ---------------------------------------------------------------------------

async def list_zones(
    client: DNSClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    search_name: str | None = None,
) -> Any:
    """List DNS zones."""
    return await client.request("GET", "/zones", params={
        "page": page, "per_page": per_page,
        "name": name, "search_name": search_name,
    })


async def get_zone(client: DNSClient, *, zone_id: str) -> Any:
    """Get a single DNS zone by ID."""
    return await client.request("GET", f"/zones/{zone_id}")


async def create_zone(
    client: DNSClient,
    *,
    name: str,
    ttl: int | None = None,
) -> Any:
    """Create a DNS zone for a domain (e.g. 'example.com')."""
    body: dict[str, Any] = {"name": name}
    if ttl is not None:
        body["ttl"] = ttl
    return await client.request("POST", "/zones", json=body)


async def update_zone(
    client: DNSClient,
    *,
    zone_id: str,
    name: str | None = None,
    ttl: int | None = None,
) -> Any:
    """Update a DNS zone."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if ttl is not None:
        body["ttl"] = ttl
    return await client.request("PUT", f"/zones/{zone_id}", json=body)


async def delete_zone(client: DNSClient, *, zone_id: str) -> Any:
    """Delete a DNS zone. All records in the zone are also removed."""
    return await client.request("DELETE", f"/zones/{zone_id}")


async def export_zone_file(client: DNSClient, *, zone_id: str) -> Any:
    """Export the zone as a BIND-format zone file (string)."""
    return await client.request("GET", f"/zones/{zone_id}/export")


async def import_zone_file(
    client: DNSClient,
    *,
    zone_id: str,
    zone_file: str,
) -> Any:
    """Import records into an existing zone from a BIND zone file (replaces all records)."""
    # This endpoint uses text/plain body, so we go via the underlying client directly.
    token = client._require_token()  # noqa: SLF001 (intentional)
    http = await client._get_client()  # noqa: SLF001
    resp = await http.request(
        "POST",
        f"/zones/{zone_id}/import",
        headers={
            "Auth-API-Token": token,
            "Content-Type": "text/plain",
        },
        content=zone_file.encode("utf-8"),
    )
    return AsyncHetznerClient._handle_response(resp)


async def validate_zone_file(
    client: DNSClient,
    *,
    zone_file: str,
) -> Any:
    """Validate a BIND zone file without importing it."""
    token = client._require_token()  # noqa: SLF001
    http = await client._get_client()  # noqa: SLF001
    resp = await http.request(
        "POST",
        "/zones/file/validate",
        headers={
            "Auth-API-Token": token,
            "Content-Type": "text/plain",
        },
        content=zone_file.encode("utf-8"),
    )
    return AsyncHetznerClient._handle_response(resp)


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------

async def list_records(
    client: DNSClient,
    *,
    zone_id: str | None = None,
    page: int | None = None,
    per_page: int | None = None,
) -> Any:
    """List DNS records. If ``zone_id`` is provided, filter to that zone."""
    return await client.request("GET", "/records", params={
        "zone_id": zone_id, "page": page, "per_page": per_page,
    })


async def get_record(client: DNSClient, *, record_id: str) -> Any:
    """Get a single DNS record by ID."""
    return await client.request("GET", f"/records/{record_id}")


async def create_record(
    client: DNSClient,
    *,
    zone_id: str,
    type: str,
    name: str,
    value: str,
    ttl: int | None = None,
) -> Any:
    """Create a DNS record. type e.g. 'A','AAAA','CNAME','MX','TXT','NS','SRV','CAA'."""
    body: dict[str, Any] = {
        "zone_id": zone_id,
        "type": type,
        "name": name,
        "value": value,
    }
    if ttl is not None:
        body["ttl"] = ttl
    return await client.request("POST", "/records", json=body)


async def update_record(
    client: DNSClient,
    *,
    record_id: str,
    zone_id: str,
    type: str,
    name: str,
    value: str,
    ttl: int | None = None,
) -> Any:
    """Update a DNS record. All fields are required by the API."""
    body: dict[str, Any] = {
        "zone_id": zone_id,
        "type": type,
        "name": name,
        "value": value,
    }
    if ttl is not None:
        body["ttl"] = ttl
    return await client.request("PUT", f"/records/{record_id}", json=body)


async def delete_record(client: DNSClient, *, record_id: str) -> Any:
    """Delete a DNS record."""
    return await client.request("DELETE", f"/records/{record_id}")


async def bulk_create_records(
    client: DNSClient,
    *,
    records: list[dict[str, Any]],
) -> Any:
    """Create multiple DNS records in one call. Each item: {zone_id,type,name,value[,ttl]}."""
    return await client.request("POST", "/records/bulk", json={"records": records})


async def bulk_update_records(
    client: DNSClient,
    *,
    records: list[dict[str, Any]],
) -> Any:
    """Update multiple DNS records in one call. Each item must include ``id``."""
    return await client.request("PUT", "/records/bulk", json={"records": records})


# ---------------------------------------------------------------------------
# Primary servers
# ---------------------------------------------------------------------------

async def list_primary_servers(
    client: DNSClient,
    *,
    zone_id: str | None = None,
) -> Any:
    """List secondary-DNS primary servers configured for zones."""
    return await client.request("GET", "/primary_servers", params={"zone_id": zone_id})


async def get_primary_server(client: DNSClient, *, primary_server_id: str) -> Any:
    """Get a single primary server by ID."""
    return await client.request("GET", f"/primary_servers/{primary_server_id}")


async def create_primary_server(
    client: DNSClient,
    *,
    zone_id: str,
    address: str,
    port: int = 53,
) -> Any:
    """Register a primary server for a secondary DNS zone."""
    return await client.request("POST", "/primary_servers", json={
        "zone_id": zone_id, "address": address, "port": port,
    })


async def update_primary_server(
    client: DNSClient,
    *,
    primary_server_id: str,
    zone_id: str,
    address: str,
    port: int = 53,
) -> Any:
    """Update a primary server."""
    return await client.request("PUT", f"/primary_servers/{primary_server_id}", json={
        "zone_id": zone_id, "address": address, "port": port,
    })


async def delete_primary_server(client: DNSClient, *, primary_server_id: str) -> Any:
    """Delete a primary server."""
    return await client.request("DELETE", f"/primary_servers/{primary_server_id}")
