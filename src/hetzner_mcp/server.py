"""MCP server wiring: registers all Hetzner tools onto a FastMCP instance.

The server is transport-agnostic — both stdio and streamable-HTTP transports
are launched from ``__main__.py``.

All client instances are created lazily and cached in module-level state.
This means the server starts fast even if some API tokens are missing —
only the actual tool call fails with a clear error.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

from mcp.server.fastmcp import FastMCP

from . import cloud, dns, storage_box
from .http_client import HetznerAPIError

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

@dataclass
class Config:
    hcloud_token: str | None = None
    hdns_token: str | None = None
    hetzner_token: str | None = None

    @classmethod
    def from_env(cls) -> Config:
        return cls(
            hcloud_token=os.environ.get("HCLOUD_TOKEN"),
            hdns_token=os.environ.get("HDNS_TOKEN"),
            hetzner_token=os.environ.get("HETZNER_TOKEN"),
        )


# ---------------------------------------------------------------------------
# Lazy client accessors
# ---------------------------------------------------------------------------

class _Clients:
    """Holds lazily-created API clients, plus shutdown bookkeeping."""

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self._cloud: cloud.CloudClient | None = None
        self._dns: dns.DNSClient | None = None
        self._storage_box: storage_box.StorageBoxClient | None = None

    def cloud(self) -> cloud.CloudClient:
        if self._cloud is None:
            self._cloud = cloud.CloudClient(self.cfg.hcloud_token)
        return self._cloud

    def dns(self) -> dns.DNSClient:
        if self._dns is None:
            self._dns = dns.DNSClient(self.cfg.hdns_token)
        return self._dns

    def storage_box(self) -> storage_box.StorageBoxClient:
        if self._storage_box is None:
            self._storage_box = storage_box.StorageBoxClient(self.cfg.hetzner_token)
        return self._storage_box

    async def aclose(self) -> None:
        for c in (self._cloud, self._dns, self._storage_box):
            if c is not None:
                await c.aclose()


def _safe_call(fn):
    """Wrap a tool coroutine to turn HetznerAPIError into a structured JSON error.

    MCP clients render exceptions as opaque strings; returning a dict is friendlier.
    """

    async def wrapper(*args, **kwargs) -> Any:
        try:
            return await fn(*args, **kwargs)
        except HetznerAPIError as exc:
            return {
                "error": True,
                "status": exc.status,
                "message": exc.message,
                "details": exc.payload,
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "error": True,
                "status": 0,
                "message": f"{type(exc).__name__}: {exc}",
            }

    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    return wrapper


# ---------------------------------------------------------------------------
# Tool registration
# ---------------------------------------------------------------------------

def build_server(cfg: Config | None = None) -> FastMCP:
    """Build a FastMCP server with all Hetzner tools registered."""
    cfg = cfg or Config.from_env()
    clients = _Clients(cfg)

    mcp = FastMCP(
        name="hetzner-mcp",
        instructions=(
            "Hetzner MCP server. Exposes the Hetzner Cloud API "
            "(api.hetzner.cloud), the Hetzner DNS API (dns.hetzner.com) "
            "and the Storage Box API (api.hetzner.com). "
            "Tools are prefixed with 'cloud_', 'dns_' or 'sb_' so the "
            "intended API is always clear."
        ),
    )

    # --- Cloud tools --------------------------------------------------------

    def _bind_cloud(fn, name: str, *, async_only_kwargs: bool = True):
        """Register a cloud.* function as an MCP tool with name ``cloud_<name>``."""
        @_safe_call
        async def tool(**kwargs):
            return await fn(clients.cloud(), **kwargs)

        tool.__name__ = f"cloud_{name}"
        tool.__doc__ = fn.__doc__
        # Reuse the original signature so FastMCP infers parameters correctly.
        import inspect
        sig = inspect.signature(fn)
        params = [p for p in sig.parameters.values() if p.name != "client"]
        tool.__signature__ = sig.replace(parameters=params)
        mcp.tool(name=f"cloud_{name}")(tool)
        return tool

    # Servers
    _bind_cloud(cloud.list_servers, "list_servers")
    _bind_cloud(cloud.get_server, "get_server")
    _bind_cloud(cloud.create_server, "create_server")
    _bind_cloud(cloud.update_server, "update_server")
    _bind_cloud(cloud.delete_server, "delete_server")
    _bind_cloud(cloud.power_on_server, "power_on_server")
    _bind_cloud(cloud.power_off_server, "power_off_server")
    _bind_cloud(cloud.shutdown_server, "shutdown_server")
    _bind_cloud(cloud.reboot_server, "reboot_server")
    _bind_cloud(cloud.reset_server, "reset_server")
    _bind_cloud(cloud.reset_server_password, "reset_server_password")
    _bind_cloud(cloud.enable_server_rescue, "enable_server_rescue")
    _bind_cloud(cloud.disable_server_rescue, "disable_server_rescue")
    _bind_cloud(cloud.create_server_image, "create_server_image")
    _bind_cloud(cloud.rebuild_server, "rebuild_server")
    _bind_cloud(cloud.change_server_type, "change_server_type")
    _bind_cloud(cloud.enable_server_backup, "enable_server_backup")
    _bind_cloud(cloud.disable_server_backup, "disable_server_backup")
    _bind_cloud(cloud.get_server_metrics, "get_server_metrics")

    # SSH keys
    _bind_cloud(cloud.list_ssh_keys, "list_ssh_keys")
    _bind_cloud(cloud.get_ssh_key, "get_ssh_key")
    _bind_cloud(cloud.create_ssh_key, "create_ssh_key")
    _bind_cloud(cloud.update_ssh_key, "update_ssh_key")
    _bind_cloud(cloud.delete_ssh_key, "delete_ssh_key")

    # Volumes
    _bind_cloud(cloud.list_volumes, "list_volumes")
    _bind_cloud(cloud.get_volume, "get_volume")
    _bind_cloud(cloud.create_volume, "create_volume")
    _bind_cloud(cloud.update_volume, "update_volume")
    _bind_cloud(cloud.delete_volume, "delete_volume")
    _bind_cloud(cloud.attach_volume, "attach_volume")
    _bind_cloud(cloud.detach_volume, "detach_volume")
    _bind_cloud(cloud.resize_volume, "resize_volume")

    # Networks
    _bind_cloud(cloud.list_networks, "list_networks")
    _bind_cloud(cloud.get_network, "get_network")
    _bind_cloud(cloud.create_network, "create_network")
    _bind_cloud(cloud.update_network, "update_network")
    _bind_cloud(cloud.delete_network, "delete_network")
    _bind_cloud(cloud.add_network_subnet, "add_network_subnet")
    _bind_cloud(cloud.delete_network_subnet, "delete_network_subnet")
    _bind_cloud(cloud.attach_server_to_network, "attach_server_to_network")
    _bind_cloud(cloud.detach_server_from_network, "detach_server_from_network")

    # Firewalls
    _bind_cloud(cloud.list_firewalls, "list_firewalls")
    _bind_cloud(cloud.get_firewall, "get_firewall")
    _bind_cloud(cloud.create_firewall, "create_firewall")
    _bind_cloud(cloud.update_firewall, "update_firewall")
    _bind_cloud(cloud.delete_firewall, "delete_firewall")
    _bind_cloud(cloud.set_firewall_rules, "set_firewall_rules")
    _bind_cloud(cloud.apply_firewall_to_resources, "apply_firewall_to_resources")
    _bind_cloud(cloud.remove_firewall_from_resources, "remove_firewall_from_resources")

    # Load balancers
    _bind_cloud(cloud.list_load_balancers, "list_load_balancers")
    _bind_cloud(cloud.get_load_balancer, "get_load_balancer")
    _bind_cloud(cloud.create_load_balancer, "create_load_balancer")
    _bind_cloud(cloud.update_load_balancer, "update_load_balancer")
    _bind_cloud(cloud.delete_load_balancer, "delete_load_balancer")
    _bind_cloud(cloud.add_lb_target, "add_lb_target")
    _bind_cloud(cloud.remove_lb_target, "remove_lb_target")
    _bind_cloud(cloud.add_lb_service, "add_lb_service")
    _bind_cloud(cloud.delete_lb_service, "delete_lb_service")

    # Floating IPs
    _bind_cloud(cloud.list_floating_ips, "list_floating_ips")
    _bind_cloud(cloud.get_floating_ip, "get_floating_ip")
    _bind_cloud(cloud.create_floating_ip, "create_floating_ip")
    _bind_cloud(cloud.update_floating_ip, "update_floating_ip")
    _bind_cloud(cloud.delete_floating_ip, "delete_floating_ip")
    _bind_cloud(cloud.assign_floating_ip, "assign_floating_ip")
    _bind_cloud(cloud.unassign_floating_ip, "unassign_floating_ip")

    # Primary IPs
    _bind_cloud(cloud.list_primary_ips, "list_primary_ips")
    _bind_cloud(cloud.get_primary_ip, "get_primary_ip")
    _bind_cloud(cloud.create_primary_ip, "create_primary_ip")
    _bind_cloud(cloud.update_primary_ip, "update_primary_ip")
    _bind_cloud(cloud.delete_primary_ip, "delete_primary_ip")
    _bind_cloud(cloud.assign_primary_ip, "assign_primary_ip")
    _bind_cloud(cloud.unassign_primary_ip, "unassign_primary_ip")

    # Placement groups
    _bind_cloud(cloud.list_placement_groups, "list_placement_groups")
    _bind_cloud(cloud.get_placement_group, "get_placement_group")
    _bind_cloud(cloud.create_placement_group, "create_placement_group")
    _bind_cloud(cloud.update_placement_group, "update_placement_group")
    _bind_cloud(cloud.delete_placement_group, "delete_placement_group")

    # Images, ISOs, catalogue
    _bind_cloud(cloud.list_images, "list_images")
    _bind_cloud(cloud.get_image, "get_image")
    _bind_cloud(cloud.update_image, "update_image")
    _bind_cloud(cloud.delete_image, "delete_image")
    _bind_cloud(cloud.list_isos, "list_isos")
    _bind_cloud(cloud.list_server_types, "list_server_types")
    _bind_cloud(cloud.list_locations, "list_locations")
    _bind_cloud(cloud.list_datacenters, "list_datacenters")

    # Certificates
    _bind_cloud(cloud.list_certificates, "list_certificates")
    _bind_cloud(cloud.get_certificate, "get_certificate")
    _bind_cloud(cloud.create_certificate, "create_certificate")
    _bind_cloud(cloud.delete_certificate, "delete_certificate")

    # Actions
    _bind_cloud(cloud.list_actions, "list_actions")
    _bind_cloud(cloud.get_action, "get_action")

    # --- DNS tools ----------------------------------------------------------

    def _bind_dns(fn, name: str):
        @_safe_call
        async def tool(**kwargs):
            return await fn(clients.dns(), **kwargs)

        tool.__name__ = f"dns_{name}"
        tool.__doc__ = fn.__doc__
        import inspect
        sig = inspect.signature(fn)
        params = [p for p in sig.parameters.values() if p.name != "client"]
        tool.__signature__ = sig.replace(parameters=params)
        mcp.tool(name=f"dns_{name}")(tool)
        return tool

    _bind_dns(dns.list_zones, "list_zones")
    _bind_dns(dns.get_zone, "get_zone")
    _bind_dns(dns.create_zone, "create_zone")
    _bind_dns(dns.update_zone, "update_zone")
    _bind_dns(dns.delete_zone, "delete_zone")
    _bind_dns(dns.export_zone_file, "export_zone_file")
    _bind_dns(dns.import_zone_file, "import_zone_file")
    _bind_dns(dns.validate_zone_file, "validate_zone_file")

    _bind_dns(dns.list_records, "list_records")
    _bind_dns(dns.get_record, "get_record")
    _bind_dns(dns.create_record, "create_record")
    _bind_dns(dns.update_record, "update_record")
    _bind_dns(dns.delete_record, "delete_record")
    _bind_dns(dns.bulk_create_records, "bulk_create_records")
    _bind_dns(dns.bulk_update_records, "bulk_update_records")

    _bind_dns(dns.list_primary_servers, "list_primary_servers")
    _bind_dns(dns.get_primary_server, "get_primary_server")
    _bind_dns(dns.create_primary_server, "create_primary_server")
    _bind_dns(dns.update_primary_server, "update_primary_server")
    _bind_dns(dns.delete_primary_server, "delete_primary_server")

    # --- Storage Box tools --------------------------------------------------

    def _bind_sb(fn, name: str):
        @_safe_call
        async def tool(**kwargs):
            return await fn(clients.storage_box(), **kwargs)

        tool.__name__ = f"sb_{name}"
        tool.__doc__ = fn.__doc__
        import inspect
        sig = inspect.signature(fn)
        params = [p for p in sig.parameters.values() if p.name != "client"]
        tool.__signature__ = sig.replace(parameters=params)
        mcp.tool(name=f"sb_{name}")(tool)
        return tool

    _bind_sb(storage_box.list_storage_boxes, "list_storage_boxes")
    _bind_sb(storage_box.get_storage_box, "get_storage_box")
    _bind_sb(storage_box.create_storage_box, "create_storage_box")
    _bind_sb(storage_box.update_storage_box, "update_storage_box")
    _bind_sb(storage_box.delete_storage_box, "delete_storage_box")
    _bind_sb(storage_box.reset_storage_box_password, "reset_storage_box_password")
    _bind_sb(storage_box.update_storage_box_access_settings, "update_storage_box_access_settings")
    _bind_sb(storage_box.change_storage_box_type, "change_storage_box_type")
    _bind_sb(storage_box.rollback_storage_box_to_snapshot, "rollback_storage_box_to_snapshot")

    _bind_sb(storage_box.list_sub_accounts, "list_sub_accounts")
    _bind_sb(storage_box.get_sub_account, "get_sub_account")
    _bind_sb(storage_box.create_sub_account, "create_sub_account")
    _bind_sb(storage_box.update_sub_account, "update_sub_account")
    _bind_sb(storage_box.delete_sub_account, "delete_sub_account")
    _bind_sb(storage_box.reset_sub_account_password, "reset_sub_account_password")
    _bind_sb(storage_box.update_sub_account_access_settings, "update_sub_account_access_settings")

    _bind_sb(storage_box.list_snapshots, "list_snapshots")
    _bind_sb(storage_box.get_snapshot, "get_snapshot")
    _bind_sb(storage_box.create_snapshot, "create_snapshot")
    _bind_sb(storage_box.update_snapshot, "update_snapshot")
    _bind_sb(storage_box.delete_snapshot, "delete_snapshot")

    _bind_sb(storage_box.get_snapshot_plan, "get_snapshot_plan")
    _bind_sb(storage_box.update_snapshot_plan, "update_snapshot_plan")

    _bind_sb(storage_box.list_storage_box_types, "list_storage_box_types")
    _bind_sb(storage_box.list_storage_box_locations, "list_storage_box_locations")

    # --- Health check -------------------------------------------------------

    @mcp.tool(name="hetzner_health")
    async def hetzner_health() -> dict[str, Any]:
        """Report which API tokens are configured. Does not make network calls."""
        return {
            "hcloud_token_configured": bool(cfg.hcloud_token),
            "hdns_token_configured": bool(cfg.hdns_token),
            "hetzner_token_configured": bool(cfg.hetzner_token),
            "endpoints": {
                "cloud": cloud.CLOUD_BASE_URL,
                "dns": dns.DNS_BASE_URL,
                "storage_box": storage_box.STORAGE_BOX_BASE_URL,
            },
        }

    # Attach clients to server for shutdown access from __main__
    mcp._hetzner_clients = clients  # type: ignore[attr-defined]

    return mcp


def serialize_tool_catalogue(mcp: FastMCP) -> str:
    """Return a JSON string describing every registered tool. Useful for testing."""
    # FastMCP keeps tools in its tool manager.
    tools = []
    for t in mcp._tool_manager.list_tools():  # type: ignore[attr-defined]
        tools.append({
            "name": t.name,
            "description": (t.description or "").splitlines()[0] if t.description else "",
        })
    return json.dumps(tools, indent=2)
