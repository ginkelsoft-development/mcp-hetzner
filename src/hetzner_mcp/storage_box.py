"""Hetzner Storage Box API (api.hetzner.com/v1) — tool implementations.

The Storage Box API lives under api.hetzner.com (a separate host from
api.hetzner.cloud). It uses Bearer token authentication. Tokens are
created in the Hetzner Console under "API Tokens".
"""

from __future__ import annotations

from typing import Any

from .http_client import AsyncHetznerClient

STORAGE_BOX_BASE_URL = "https://api.hetzner.com/v1"


class StorageBoxClient(AsyncHetznerClient):
    def __init__(self, token: str | None) -> None:
        super().__init__(STORAGE_BOX_BASE_URL, "Authorization", token)


# ---------------------------------------------------------------------------
# Storage boxes
# ---------------------------------------------------------------------------

async def list_storage_boxes(
    client: StorageBoxClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    label_selector: str | None = None,
    sort: str | None = None,
) -> Any:
    """List Storage Boxes in the project."""
    return await client.request("GET", "/storage_boxes", params={
        "page": page, "per_page": per_page,
        "name": name, "label_selector": label_selector, "sort": sort,
    })


async def get_storage_box(client: StorageBoxClient, *, storage_box_id: int) -> Any:
    """Get a single Storage Box by ID."""
    return await client.request("GET", f"/storage_boxes/{storage_box_id}")


async def create_storage_box(
    client: StorageBoxClient,
    *,
    name: str,
    location: str,
    storage_box_type: str,
    password: str | None = None,
    ssh_keys: list[str] | None = None,
    access_settings: dict[str, Any] | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Create a new Storage Box.

    ``location`` e.g. 'fsn1' | 'nbg1' | 'hel1'.
    ``storage_box_type`` e.g. 'bx11' (1TB), 'bx21' (5TB), 'bx31' (10TB), 'bx41' (20TB).
    """
    body: dict[str, Any] = {
        "name": name,
        "location": location,
        "storage_box_type": storage_box_type,
    }
    for k, v in {
        "password": password,
        "ssh_keys": ssh_keys,
        "access_settings": access_settings,
        "labels": labels,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request("POST", "/storage_boxes", json=body)


async def update_storage_box(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    name: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update a Storage Box's name or labels."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if labels is not None:
        body["labels"] = labels
    return await client.request("PUT", f"/storage_boxes/{storage_box_id}", json=body)


async def delete_storage_box(client: StorageBoxClient, *, storage_box_id: int) -> Any:
    """Delete a Storage Box. This permanently destroys all data!"""
    return await client.request("DELETE", f"/storage_boxes/{storage_box_id}")


# Storage box actions -------------------------------------------------------

async def _sb_action(
    client: StorageBoxClient,
    storage_box_id: int,
    action: str,
    body: dict[str, Any] | None = None,
) -> Any:
    return await client.request(
        "POST", f"/storage_boxes/{storage_box_id}/actions/{action}", json=body,
    )


async def reset_storage_box_password(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    password: str | None = None,
) -> Any:
    """Reset the password for a Storage Box."""
    body = {"password": password} if password is not None else None
    return await _sb_action(client, storage_box_id, "reset_password", body)


async def update_storage_box_access_settings(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    samba_enabled: bool | None = None,
    ssh_enabled: bool | None = None,
    webdav_enabled: bool | None = None,
    zfs_enabled: bool | None = None,
    reachable_externally: bool | None = None,
) -> Any:
    """Toggle protocol availability and external reachability for a Storage Box."""
    body: dict[str, Any] = {}
    for k, v in {
        "samba_enabled": samba_enabled,
        "ssh_enabled": ssh_enabled,
        "webdav_enabled": webdav_enabled,
        "zfs_enabled": zfs_enabled,
        "reachable_externally": reachable_externally,
    }.items():
        if v is not None:
            body[k] = v
    return await _sb_action(client, storage_box_id, "update_access_settings", body)


async def change_storage_box_type(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    storage_box_type: str,
) -> Any:
    """Resize a Storage Box by changing its type (bx11 -> bx21 etc.)."""
    return await _sb_action(
        client, storage_box_id, "change_type", {"storage_box_type": storage_box_type},
    )


async def rollback_storage_box_to_snapshot(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    snapshot_id: int,
) -> Any:
    """Rollback a Storage Box to a snapshot. Existing data after that snapshot is lost."""
    return await _sb_action(
        client, storage_box_id, "rollback_to_snapshot", {"snapshot": snapshot_id},
    )


# ---------------------------------------------------------------------------
# Sub-accounts
# ---------------------------------------------------------------------------

async def list_sub_accounts(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    page: int | None = None,
    per_page: int | None = None,
) -> Any:
    """List sub-accounts of a Storage Box."""
    return await client.request(
        "GET", f"/storage_boxes/{storage_box_id}/sub_accounts",
        params={"page": page, "per_page": per_page},
    )


async def get_sub_account(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    sub_account_id: int,
) -> Any:
    """Get a single sub-account."""
    return await client.request(
        "GET", f"/storage_boxes/{storage_box_id}/sub_accounts/{sub_account_id}",
    )


async def create_sub_account(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    home_directory: str,
    password: str | None = None,
    ssh_keys: list[str] | None = None,
    access_settings: dict[str, Any] | None = None,
    description: str | None = None,
    labels: dict[str, str] | None = None,
    readonly: bool | None = None,
) -> Any:
    """Create a sub-account scoped to ``home_directory`` within the Storage Box."""
    body: dict[str, Any] = {"home_directory": home_directory}
    for k, v in {
        "password": password,
        "ssh_keys": ssh_keys,
        "access_settings": access_settings,
        "description": description,
        "labels": labels,
        "readonly": readonly,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request(
        "POST", f"/storage_boxes/{storage_box_id}/sub_accounts", json=body,
    )


async def update_sub_account(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    sub_account_id: int,
    description: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update a sub-account."""
    body: dict[str, Any] = {}
    if description is not None:
        body["description"] = description
    if labels is not None:
        body["labels"] = labels
    return await client.request(
        "PUT", f"/storage_boxes/{storage_box_id}/sub_accounts/{sub_account_id}", json=body,
    )


async def delete_sub_account(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    sub_account_id: int,
) -> Any:
    """Delete a sub-account."""
    return await client.request(
        "DELETE", f"/storage_boxes/{storage_box_id}/sub_accounts/{sub_account_id}",
    )


async def reset_sub_account_password(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    sub_account_id: int,
    password: str | None = None,
) -> Any:
    """Reset a sub-account's password."""
    body = {"password": password} if password is not None else None
    return await client.request(
        "POST",
        f"/storage_boxes/{storage_box_id}/sub_accounts/{sub_account_id}/actions/reset_password",
        json=body,
    )


async def update_sub_account_access_settings(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    sub_account_id: int,
    home_directory: str | None = None,
    samba_enabled: bool | None = None,
    ssh_enabled: bool | None = None,
    webdav_enabled: bool | None = None,
    readonly: bool | None = None,
    reachable_externally: bool | None = None,
) -> Any:
    """Update a sub-account's access / protocol settings."""
    body: dict[str, Any] = {}
    for k, v in {
        "home_directory": home_directory,
        "samba_enabled": samba_enabled,
        "ssh_enabled": ssh_enabled,
        "webdav_enabled": webdav_enabled,
        "readonly": readonly,
        "reachable_externally": reachable_externally,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request(
        "POST",
        f"/storage_boxes/{storage_box_id}/sub_accounts/{sub_account_id}/actions/update_access_settings",
        json=body,
    )


# ---------------------------------------------------------------------------
# Snapshots
# ---------------------------------------------------------------------------

async def list_snapshots(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    page: int | None = None,
    per_page: int | None = None,
) -> Any:
    """List snapshots of a Storage Box."""
    return await client.request(
        "GET", f"/storage_boxes/{storage_box_id}/snapshots",
        params={"page": page, "per_page": per_page},
    )


async def get_snapshot(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    snapshot_id: int,
) -> Any:
    """Get a single snapshot."""
    return await client.request(
        "GET", f"/storage_boxes/{storage_box_id}/snapshots/{snapshot_id}",
    )


async def create_snapshot(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    description: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Create an on-demand snapshot of a Storage Box."""
    body: dict[str, Any] = {}
    if description is not None:
        body["description"] = description
    if labels is not None:
        body["labels"] = labels
    return await client.request(
        "POST", f"/storage_boxes/{storage_box_id}/snapshots", json=body or None,
    )


async def update_snapshot(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    snapshot_id: int,
    description: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update a snapshot's description or labels."""
    body: dict[str, Any] = {}
    if description is not None:
        body["description"] = description
    if labels is not None:
        body["labels"] = labels
    return await client.request(
        "PUT", f"/storage_boxes/{storage_box_id}/snapshots/{snapshot_id}", json=body,
    )


async def delete_snapshot(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    snapshot_id: int,
) -> Any:
    """Delete a snapshot."""
    return await client.request(
        "DELETE", f"/storage_boxes/{storage_box_id}/snapshots/{snapshot_id}",
    )


# ---------------------------------------------------------------------------
# Snapshot plans (automatic snapshots)
# ---------------------------------------------------------------------------

async def get_snapshot_plan(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
) -> Any:
    """Get the automatic snapshot plan for a Storage Box."""
    return await client.request("GET", f"/storage_boxes/{storage_box_id}/snapshot_plan")


async def update_snapshot_plan(
    client: StorageBoxClient,
    *,
    storage_box_id: int,
    max_snapshots: int | None = None,
    minute: int | None = None,
    hour: int | None = None,
    day_of_week: int | None = None,
    day_of_month: int | None = None,
) -> Any:
    """Configure the automatic snapshot schedule for a Storage Box.

    Unset fields default to wildcard (-1 in some encodings). Pass ``max_snapshots=0``
    to effectively disable retention.
    """
    body: dict[str, Any] = {}
    for k, v in {
        "max_snapshots": max_snapshots,
        "minute": minute,
        "hour": hour,
        "day_of_week": day_of_week,
        "day_of_month": day_of_month,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request(
        "PUT", f"/storage_boxes/{storage_box_id}/snapshot_plan", json=body,
    )


# ---------------------------------------------------------------------------
# Storage box types & locations (read-only catalogue)
# ---------------------------------------------------------------------------

async def list_storage_box_types(
    client: StorageBoxClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
) -> Any:
    """List available Storage Box types (bx11, bx21, bx31, bx41) and pricing."""
    return await client.request("GET", "/storage_box_types", params={
        "page": page, "per_page": per_page, "name": name,
    })


async def list_storage_box_locations(
    client: StorageBoxClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
) -> Any:
    """List locations where Storage Boxes can be provisioned."""
    return await client.request("GET", "/locations", params={
        "page": page, "per_page": per_page, "name": name,
    })
