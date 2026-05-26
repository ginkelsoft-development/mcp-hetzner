"""Hetzner Cloud API (api.hetzner.cloud/v1) — tool implementations.

Covers servers, server actions, SSH keys, images, ISOs, volumes,
networks, firewalls, load balancers, floating IPs, primary IPs,
placement groups, certificates, datacenters, locations and server types.

The tools are intentionally written as plain async functions taking
JSON-friendly kwargs. They are registered into the MCP server in
``server.py``.
"""

from __future__ import annotations

from typing import Any

from .http_client import AsyncHetznerClient

CLOUD_BASE_URL = "https://api.hetzner.cloud/v1"


class CloudClient(AsyncHetznerClient):
    def __init__(self, token: str | None) -> None:
        super().__init__(CLOUD_BASE_URL, "Authorization", token)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _list_params(
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    label_selector: str | None = None,
    sort: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    return {
        "page": page,
        "per_page": per_page,
        "name": name,
        "label_selector": label_selector,
        "sort": sort,
        "status": status,
    }


# ---------------------------------------------------------------------------
# Servers
# ---------------------------------------------------------------------------

async def list_servers(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    label_selector: str | None = None,
    status: str | None = None,
    sort: str | None = None,
) -> Any:
    """List cloud servers in the project. Supports filtering by name, label_selector and status."""
    return await client.request("GET", "/servers", params=_list_params(
        page=page, per_page=per_page, name=name,
        label_selector=label_selector, status=status, sort=sort,
    ))


async def get_server(client: CloudClient, *, server_id: int) -> Any:
    """Get a single cloud server by its numeric ID."""
    return await client.request("GET", f"/servers/{server_id}")


async def create_server(
    client: CloudClient,
    *,
    name: str,
    server_type: str,
    image: str,
    location: str | None = None,
    datacenter: str | None = None,
    ssh_keys: list[Any] | None = None,
    user_data: str | None = None,
    networks: list[int] | None = None,
    firewalls: list[dict[str, int]] | None = None,
    volumes: list[int] | None = None,
    labels: dict[str, str] | None = None,
    start_after_create: bool | None = None,
    placement_group: int | None = None,
    public_net: dict[str, Any] | None = None,
    automount: bool | None = None,
) -> Any:
    """Create a cloud server. ``server_type`` e.g. 'cx22', ``image`` e.g. 'ubuntu-24.04'."""
    body: dict[str, Any] = {
        "name": name,
        "server_type": server_type,
        "image": image,
    }
    for k, v in {
        "location": location,
        "datacenter": datacenter,
        "ssh_keys": ssh_keys,
        "user_data": user_data,
        "networks": networks,
        "firewalls": firewalls,
        "volumes": volumes,
        "labels": labels,
        "start_after_create": start_after_create,
        "placement_group": placement_group,
        "public_net": public_net,
        "automount": automount,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request("POST", "/servers", json=body)


async def update_server(
    client: CloudClient,
    *,
    server_id: int,
    name: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update a cloud server's name or labels."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if labels is not None:
        body["labels"] = labels
    return await client.request("PUT", f"/servers/{server_id}", json=body)


async def delete_server(client: CloudClient, *, server_id: int) -> Any:
    """Delete (destroy) a cloud server. This is irreversible."""
    return await client.request("DELETE", f"/servers/{server_id}")


# Server actions ------------------------------------------------------------

async def _server_action(
    client: CloudClient,
    server_id: int,
    action: str,
    body: dict[str, Any] | None = None,
) -> Any:
    return await client.request("POST", f"/servers/{server_id}/actions/{action}", json=body)


async def power_on_server(client: CloudClient, *, server_id: int) -> Any:
    """Power on a stopped cloud server."""
    return await _server_action(client, server_id, "poweron")


async def power_off_server(client: CloudClient, *, server_id: int) -> Any:
    """Hard power-off a cloud server (does not gracefully shutdown)."""
    return await _server_action(client, server_id, "poweroff")


async def shutdown_server(client: CloudClient, *, server_id: int) -> Any:
    """ACPI shutdown a cloud server (graceful)."""
    return await _server_action(client, server_id, "shutdown")


async def reboot_server(client: CloudClient, *, server_id: int) -> Any:
    """ACPI reboot a cloud server (graceful)."""
    return await _server_action(client, server_id, "reboot")


async def reset_server(client: CloudClient, *, server_id: int) -> Any:
    """Hardware reset a cloud server."""
    return await _server_action(client, server_id, "reset")


async def reset_server_password(client: CloudClient, *, server_id: int) -> Any:
    """Reset root password (Linux only). New password is returned in the response."""
    return await _server_action(client, server_id, "reset_password")


async def enable_server_rescue(
    client: CloudClient,
    *,
    server_id: int,
    type: str | None = "linux64",
    ssh_keys: list[int] | None = None,
) -> Any:
    """Enable rescue mode for a cloud server. Reboot required to enter rescue."""
    body: dict[str, Any] = {"type": type} if type else {}
    if ssh_keys is not None:
        body["ssh_keys"] = ssh_keys
    return await _server_action(client, server_id, "enable_rescue", body or None)


async def disable_server_rescue(client: CloudClient, *, server_id: int) -> Any:
    """Disable rescue mode for a cloud server."""
    return await _server_action(client, server_id, "disable_rescue")


async def create_server_image(
    client: CloudClient,
    *,
    server_id: int,
    description: str | None = None,
    type: str | None = "snapshot",
    labels: dict[str, str] | None = None,
) -> Any:
    """Create a snapshot or backup image from a server."""
    body: dict[str, Any] = {"type": type} if type else {}
    if description is not None:
        body["description"] = description
    if labels is not None:
        body["labels"] = labels
    return await _server_action(client, server_id, "create_image", body or None)


async def rebuild_server(
    client: CloudClient,
    *,
    server_id: int,
    image: str | int,
) -> Any:
    """Rebuild a server from an image (destroys all data on the boot volume)."""
    return await _server_action(client, server_id, "rebuild", {"image": image})


async def change_server_type(
    client: CloudClient,
    *,
    server_id: int,
    server_type: str,
    upgrade_disk: bool = True,
) -> Any:
    """Change the type (size) of a server. Server must be powered off."""
    return await _server_action(
        client, server_id, "change_type",
        {"server_type": server_type, "upgrade_disk": upgrade_disk},
    )


async def enable_server_backup(client: CloudClient, *, server_id: int) -> Any:
    """Enable automatic backups for a server (incurs additional cost)."""
    return await _server_action(client, server_id, "enable_backup")


async def disable_server_backup(client: CloudClient, *, server_id: int) -> Any:
    """Disable automatic backups for a server."""
    return await _server_action(client, server_id, "disable_backup")


async def get_server_metrics(
    client: CloudClient,
    *,
    server_id: int,
    type: str,
    start: str,
    end: str,
    step: int | None = None,
) -> Any:
    """Get server metrics. type one of: cpu, disk, network. start/end RFC3339."""
    params = {"type": type, "start": start, "end": end, "step": step}
    return await client.request("GET", f"/servers/{server_id}/metrics", params=params)


# ---------------------------------------------------------------------------
# SSH Keys
# ---------------------------------------------------------------------------

async def list_ssh_keys(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    fingerprint: str | None = None,
    label_selector: str | None = None,
) -> Any:
    """List SSH keys in the project."""
    return await client.request("GET", "/ssh_keys", params={
        "page": page, "per_page": per_page, "name": name,
        "fingerprint": fingerprint, "label_selector": label_selector,
    })


async def get_ssh_key(client: CloudClient, *, ssh_key_id: int) -> Any:
    """Get a single SSH key by ID."""
    return await client.request("GET", f"/ssh_keys/{ssh_key_id}")


async def create_ssh_key(
    client: CloudClient,
    *,
    name: str,
    public_key: str,
    labels: dict[str, str] | None = None,
) -> Any:
    """Add an SSH public key to the project."""
    body: dict[str, Any] = {"name": name, "public_key": public_key}
    if labels is not None:
        body["labels"] = labels
    return await client.request("POST", "/ssh_keys", json=body)


async def update_ssh_key(
    client: CloudClient,
    *,
    ssh_key_id: int,
    name: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update an SSH key's name or labels."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if labels is not None:
        body["labels"] = labels
    return await client.request("PUT", f"/ssh_keys/{ssh_key_id}", json=body)


async def delete_ssh_key(client: CloudClient, *, ssh_key_id: int) -> Any:
    """Delete an SSH key from the project."""
    return await client.request("DELETE", f"/ssh_keys/{ssh_key_id}")


# ---------------------------------------------------------------------------
# Volumes
# ---------------------------------------------------------------------------

async def list_volumes(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    status: str | None = None,
    label_selector: str | None = None,
) -> Any:
    """List block-storage volumes."""
    return await client.request("GET", "/volumes", params={
        "page": page, "per_page": per_page, "name": name,
        "status": status, "label_selector": label_selector,
    })


async def get_volume(client: CloudClient, *, volume_id: int) -> Any:
    """Get a single volume by ID."""
    return await client.request("GET", f"/volumes/{volume_id}")


async def create_volume(
    client: CloudClient,
    *,
    name: str,
    size: int,
    location: str | None = None,
    server: int | None = None,
    format: str | None = None,
    automount: bool | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Create a volume. size is in GB. Either ``location`` or ``server`` is required."""
    body: dict[str, Any] = {"name": name, "size": size}
    for k, v in {
        "location": location,
        "server": server,
        "format": format,
        "automount": automount,
        "labels": labels,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request("POST", "/volumes", json=body)


async def update_volume(
    client: CloudClient,
    *,
    volume_id: int,
    name: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update a volume's name or labels."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if labels is not None:
        body["labels"] = labels
    return await client.request("PUT", f"/volumes/{volume_id}", json=body)


async def delete_volume(client: CloudClient, *, volume_id: int) -> Any:
    """Delete a volume. Volume must be detached first."""
    return await client.request("DELETE", f"/volumes/{volume_id}")


async def attach_volume(
    client: CloudClient,
    *,
    volume_id: int,
    server_id: int,
    automount: bool | None = None,
) -> Any:
    """Attach a volume to a server."""
    body: dict[str, Any] = {"server": server_id}
    if automount is not None:
        body["automount"] = automount
    return await client.request("POST", f"/volumes/{volume_id}/actions/attach", json=body)


async def detach_volume(client: CloudClient, *, volume_id: int) -> Any:
    """Detach a volume from its current server."""
    return await client.request("POST", f"/volumes/{volume_id}/actions/detach")


async def resize_volume(client: CloudClient, *, volume_id: int, size: int) -> Any:
    """Resize a volume. Can only grow, not shrink. Filesystem grow happens online."""
    return await client.request("POST", f"/volumes/{volume_id}/actions/resize", json={"size": size})


# ---------------------------------------------------------------------------
# Networks
# ---------------------------------------------------------------------------

async def list_networks(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    label_selector: str | None = None,
) -> Any:
    """List private networks."""
    return await client.request("GET", "/networks", params={
        "page": page, "per_page": per_page, "name": name,
        "label_selector": label_selector,
    })


async def get_network(client: CloudClient, *, network_id: int) -> Any:
    """Get a single private network by ID."""
    return await client.request("GET", f"/networks/{network_id}")


async def create_network(
    client: CloudClient,
    *,
    name: str,
    ip_range: str,
    subnets: list[dict[str, Any]] | None = None,
    routes: list[dict[str, Any]] | None = None,
    expose_routes_to_vswitch: bool | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Create a private network. ``ip_range`` e.g. '10.0.0.0/16'."""
    body: dict[str, Any] = {"name": name, "ip_range": ip_range}
    for k, v in {
        "subnets": subnets,
        "routes": routes,
        "expose_routes_to_vswitch": expose_routes_to_vswitch,
        "labels": labels,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request("POST", "/networks", json=body)


async def update_network(
    client: CloudClient,
    *,
    network_id: int,
    name: str | None = None,
    labels: dict[str, str] | None = None,
    expose_routes_to_vswitch: bool | None = None,
) -> Any:
    """Update a network's name, labels or vSwitch route exposure."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if labels is not None:
        body["labels"] = labels
    if expose_routes_to_vswitch is not None:
        body["expose_routes_to_vswitch"] = expose_routes_to_vswitch
    return await client.request("PUT", f"/networks/{network_id}", json=body)


async def delete_network(client: CloudClient, *, network_id: int) -> Any:
    """Delete a network. All attached subnets are removed."""
    return await client.request("DELETE", f"/networks/{network_id}")


async def add_network_subnet(
    client: CloudClient,
    *,
    network_id: int,
    type: str,
    network_zone: str,
    ip_range: str | None = None,
    vswitch_id: int | None = None,
) -> Any:
    """Add a subnet to a network. type: 'cloud' | 'server' | 'vswitch'."""
    body: dict[str, Any] = {"type": type, "network_zone": network_zone}
    if ip_range is not None:
        body["ip_range"] = ip_range
    if vswitch_id is not None:
        body["vswitch_id"] = vswitch_id
    return await client.request("POST", f"/networks/{network_id}/actions/add_subnet", json=body)


async def delete_network_subnet(
    client: CloudClient,
    *,
    network_id: int,
    ip_range: str,
) -> Any:
    """Remove a subnet from a network by its ip_range."""
    return await client.request(
        "POST", f"/networks/{network_id}/actions/delete_subnet",
        json={"ip_range": ip_range},
    )


async def attach_server_to_network(
    client: CloudClient,
    *,
    server_id: int,
    network_id: int,
    ip: str | None = None,
    alias_ips: list[str] | None = None,
) -> Any:
    """Attach a server to a private network."""
    body: dict[str, Any] = {"network": network_id}
    if ip is not None:
        body["ip"] = ip
    if alias_ips is not None:
        body["alias_ips"] = alias_ips
    return await client.request(
        "POST", f"/servers/{server_id}/actions/attach_to_network", json=body,
    )


async def detach_server_from_network(
    client: CloudClient,
    *,
    server_id: int,
    network_id: int,
) -> Any:
    """Detach a server from a private network."""
    return await client.request(
        "POST", f"/servers/{server_id}/actions/detach_from_network",
        json={"network": network_id},
    )


# ---------------------------------------------------------------------------
# Firewalls
# ---------------------------------------------------------------------------

async def list_firewalls(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    label_selector: str | None = None,
) -> Any:
    """List firewalls."""
    return await client.request("GET", "/firewalls", params={
        "page": page, "per_page": per_page, "name": name,
        "label_selector": label_selector,
    })


async def get_firewall(client: CloudClient, *, firewall_id: int) -> Any:
    """Get a single firewall by ID."""
    return await client.request("GET", f"/firewalls/{firewall_id}")


async def create_firewall(
    client: CloudClient,
    *,
    name: str,
    rules: list[dict[str, Any]] | None = None,
    apply_to: list[dict[str, Any]] | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Create a firewall with optional rules and resource bindings."""
    body: dict[str, Any] = {"name": name}
    if rules is not None:
        body["rules"] = rules
    if apply_to is not None:
        body["apply_to"] = apply_to
    if labels is not None:
        body["labels"] = labels
    return await client.request("POST", "/firewalls", json=body)


async def update_firewall(
    client: CloudClient,
    *,
    firewall_id: int,
    name: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update a firewall's name or labels."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if labels is not None:
        body["labels"] = labels
    return await client.request("PUT", f"/firewalls/{firewall_id}", json=body)


async def delete_firewall(client: CloudClient, *, firewall_id: int) -> Any:
    """Delete a firewall. Must be detached from all resources first."""
    return await client.request("DELETE", f"/firewalls/{firewall_id}")


async def set_firewall_rules(
    client: CloudClient,
    *,
    firewall_id: int,
    rules: list[dict[str, Any]],
) -> Any:
    """Replace all rules of a firewall with the given list."""
    return await client.request(
        "POST", f"/firewalls/{firewall_id}/actions/set_rules",
        json={"rules": rules},
    )


async def apply_firewall_to_resources(
    client: CloudClient,
    *,
    firewall_id: int,
    apply_to: list[dict[str, Any]],
) -> Any:
    """Apply a firewall to the given resources (servers or label_selectors)."""
    return await client.request(
        "POST", f"/firewalls/{firewall_id}/actions/apply_to_resources",
        json={"apply_to": apply_to},
    )


async def remove_firewall_from_resources(
    client: CloudClient,
    *,
    firewall_id: int,
    remove_from: list[dict[str, Any]],
) -> Any:
    """Remove a firewall from the given resources."""
    return await client.request(
        "POST", f"/firewalls/{firewall_id}/actions/remove_from_resources",
        json={"remove_from": remove_from},
    )


# ---------------------------------------------------------------------------
# Load Balancers
# ---------------------------------------------------------------------------

async def list_load_balancers(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    label_selector: str | None = None,
) -> Any:
    """List load balancers."""
    return await client.request("GET", "/load_balancers", params={
        "page": page, "per_page": per_page, "name": name,
        "label_selector": label_selector,
    })


async def get_load_balancer(client: CloudClient, *, load_balancer_id: int) -> Any:
    """Get a single load balancer by ID."""
    return await client.request("GET", f"/load_balancers/{load_balancer_id}")


async def create_load_balancer(
    client: CloudClient,
    *,
    name: str,
    load_balancer_type: str,
    location: str | None = None,
    network_zone: str | None = None,
    algorithm: dict[str, Any] | None = None,
    services: list[dict[str, Any]] | None = None,
    targets: list[dict[str, Any]] | None = None,
    public_interface: bool | None = None,
    network: int | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Create a load balancer. Either ``location`` or ``network_zone`` is required."""
    body: dict[str, Any] = {"name": name, "load_balancer_type": load_balancer_type}
    for k, v in {
        "location": location,
        "network_zone": network_zone,
        "algorithm": algorithm,
        "services": services,
        "targets": targets,
        "public_interface": public_interface,
        "network": network,
        "labels": labels,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request("POST", "/load_balancers", json=body)


async def update_load_balancer(
    client: CloudClient,
    *,
    load_balancer_id: int,
    name: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update a load balancer's name or labels."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if labels is not None:
        body["labels"] = labels
    return await client.request("PUT", f"/load_balancers/{load_balancer_id}", json=body)


async def delete_load_balancer(client: CloudClient, *, load_balancer_id: int) -> Any:
    """Delete a load balancer."""
    return await client.request("DELETE", f"/load_balancers/{load_balancer_id}")


async def add_lb_target(
    client: CloudClient,
    *,
    load_balancer_id: int,
    type: str,
    server: dict[str, Any] | None = None,
    label_selector: dict[str, Any] | None = None,
    ip: dict[str, Any] | None = None,
    use_private_ip: bool | None = None,
) -> Any:
    """Add a target. ``type`` one of: server | label_selector | ip."""
    body: dict[str, Any] = {"type": type}
    for k, v in {
        "server": server, "label_selector": label_selector,
        "ip": ip, "use_private_ip": use_private_ip,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request(
        "POST", f"/load_balancers/{load_balancer_id}/actions/add_target", json=body,
    )


async def remove_lb_target(
    client: CloudClient,
    *,
    load_balancer_id: int,
    type: str,
    server: dict[str, Any] | None = None,
    label_selector: dict[str, Any] | None = None,
    ip: dict[str, Any] | None = None,
) -> Any:
    """Remove a target from a load balancer."""
    body: dict[str, Any] = {"type": type}
    for k, v in {"server": server, "label_selector": label_selector, "ip": ip}.items():
        if v is not None:
            body[k] = v
    return await client.request(
        "POST", f"/load_balancers/{load_balancer_id}/actions/remove_target", json=body,
    )


async def add_lb_service(
    client: CloudClient,
    *,
    load_balancer_id: int,
    protocol: str,
    listen_port: int,
    destination_port: int,
    proxyprotocol: bool | None = None,
    http: dict[str, Any] | None = None,
    health_check: dict[str, Any] | None = None,
) -> Any:
    """Add a service to a load balancer."""
    body: dict[str, Any] = {
        "protocol": protocol,
        "listen_port": listen_port,
        "destination_port": destination_port,
    }
    for k, v in {
        "proxyprotocol": proxyprotocol, "http": http, "health_check": health_check,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request(
        "POST", f"/load_balancers/{load_balancer_id}/actions/add_service", json=body,
    )


async def delete_lb_service(
    client: CloudClient,
    *,
    load_balancer_id: int,
    listen_port: int,
) -> Any:
    """Remove a service from a load balancer by its listen port."""
    return await client.request(
        "POST", f"/load_balancers/{load_balancer_id}/actions/delete_service",
        json={"listen_port": listen_port},
    )


# ---------------------------------------------------------------------------
# Floating IPs
# ---------------------------------------------------------------------------

async def list_floating_ips(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    label_selector: str | None = None,
) -> Any:
    """List floating IPs."""
    return await client.request("GET", "/floating_ips", params={
        "page": page, "per_page": per_page, "name": name,
        "label_selector": label_selector,
    })


async def get_floating_ip(client: CloudClient, *, floating_ip_id: int) -> Any:
    """Get a single floating IP by ID."""
    return await client.request("GET", f"/floating_ips/{floating_ip_id}")


async def create_floating_ip(
    client: CloudClient,
    *,
    type: str,
    home_location: str | None = None,
    server: int | None = None,
    name: str | None = None,
    description: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Create a floating IP. type: 'ipv4' | 'ipv6'. Either home_location or server required."""
    body: dict[str, Any] = {"type": type}
    for k, v in {
        "home_location": home_location, "server": server,
        "name": name, "description": description, "labels": labels,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request("POST", "/floating_ips", json=body)


async def update_floating_ip(
    client: CloudClient,
    *,
    floating_ip_id: int,
    name: str | None = None,
    description: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update a floating IP's name, description or labels."""
    body: dict[str, Any] = {}
    for k, v in {"name": name, "description": description, "labels": labels}.items():
        if v is not None:
            body[k] = v
    return await client.request("PUT", f"/floating_ips/{floating_ip_id}", json=body)


async def delete_floating_ip(client: CloudClient, *, floating_ip_id: int) -> Any:
    """Delete a floating IP."""
    return await client.request("DELETE", f"/floating_ips/{floating_ip_id}")


async def assign_floating_ip(
    client: CloudClient,
    *,
    floating_ip_id: int,
    server_id: int,
) -> Any:
    """Assign a floating IP to a server."""
    return await client.request(
        "POST", f"/floating_ips/{floating_ip_id}/actions/assign",
        json={"server": server_id},
    )


async def unassign_floating_ip(client: CloudClient, *, floating_ip_id: int) -> Any:
    """Unassign a floating IP from its current server."""
    return await client.request("POST", f"/floating_ips/{floating_ip_id}/actions/unassign")


# ---------------------------------------------------------------------------
# Primary IPs
# ---------------------------------------------------------------------------

async def list_primary_ips(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    label_selector: str | None = None,
) -> Any:
    """List primary IPs."""
    return await client.request("GET", "/primary_ips", params={
        "page": page, "per_page": per_page, "name": name,
        "label_selector": label_selector,
    })


async def get_primary_ip(client: CloudClient, *, primary_ip_id: int) -> Any:
    """Get a single primary IP by ID."""
    return await client.request("GET", f"/primary_ips/{primary_ip_id}")


async def create_primary_ip(
    client: CloudClient,
    *,
    type: str,
    assignee_type: str = "server",
    assignee_id: int | None = None,
    datacenter: str | None = None,
    name: str | None = None,
    auto_delete: bool | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Create a primary IP. type: ipv4 | ipv6."""
    body: dict[str, Any] = {"type": type, "assignee_type": assignee_type}
    for k, v in {
        "assignee_id": assignee_id, "datacenter": datacenter,
        "name": name, "auto_delete": auto_delete, "labels": labels,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request("POST", "/primary_ips", json=body)


async def update_primary_ip(
    client: CloudClient,
    *,
    primary_ip_id: int,
    name: str | None = None,
    auto_delete: bool | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update primary IP name, auto_delete behaviour or labels."""
    body: dict[str, Any] = {}
    for k, v in {"name": name, "auto_delete": auto_delete, "labels": labels}.items():
        if v is not None:
            body[k] = v
    return await client.request("PUT", f"/primary_ips/{primary_ip_id}", json=body)


async def delete_primary_ip(client: CloudClient, *, primary_ip_id: int) -> Any:
    """Delete a primary IP. Must be unassigned first."""
    return await client.request("DELETE", f"/primary_ips/{primary_ip_id}")


async def assign_primary_ip(
    client: CloudClient,
    *,
    primary_ip_id: int,
    assignee_id: int,
    assignee_type: str = "server",
) -> Any:
    """Assign a primary IP to a server."""
    return await client.request(
        "POST", f"/primary_ips/{primary_ip_id}/actions/assign",
        json={"assignee_id": assignee_id, "assignee_type": assignee_type},
    )


async def unassign_primary_ip(client: CloudClient, *, primary_ip_id: int) -> Any:
    """Unassign a primary IP from its current server."""
    return await client.request("POST", f"/primary_ips/{primary_ip_id}/actions/unassign")


# ---------------------------------------------------------------------------
# Placement Groups
# ---------------------------------------------------------------------------

async def list_placement_groups(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    type: str | None = None,
    label_selector: str | None = None,
) -> Any:
    """List placement groups."""
    return await client.request("GET", "/placement_groups", params={
        "page": page, "per_page": per_page, "name": name,
        "type": type, "label_selector": label_selector,
    })


async def get_placement_group(client: CloudClient, *, placement_group_id: int) -> Any:
    """Get a single placement group by ID."""
    return await client.request("GET", f"/placement_groups/{placement_group_id}")


async def create_placement_group(
    client: CloudClient,
    *,
    name: str,
    type: str = "spread",
    labels: dict[str, str] | None = None,
) -> Any:
    """Create a placement group. Currently only ``type='spread'`` is supported."""
    body: dict[str, Any] = {"name": name, "type": type}
    if labels is not None:
        body["labels"] = labels
    return await client.request("POST", "/placement_groups", json=body)


async def update_placement_group(
    client: CloudClient,
    *,
    placement_group_id: int,
    name: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update a placement group's name or labels."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if labels is not None:
        body["labels"] = labels
    return await client.request("PUT", f"/placement_groups/{placement_group_id}", json=body)


async def delete_placement_group(client: CloudClient, *, placement_group_id: int) -> Any:
    """Delete a placement group. Must be empty first."""
    return await client.request("DELETE", f"/placement_groups/{placement_group_id}")


# ---------------------------------------------------------------------------
# Images, ISOs, server types, locations, datacenters, certificates
# ---------------------------------------------------------------------------

async def list_images(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    type: str | None = None,
    status: str | None = None,
    architecture: str | None = None,
    label_selector: str | None = None,
    bound_to: int | None = None,
) -> Any:
    """List images (system + snapshot + backup + app)."""
    return await client.request("GET", "/images", params={
        "page": page, "per_page": per_page, "name": name,
        "type": type, "status": status, "architecture": architecture,
        "label_selector": label_selector, "bound_to": bound_to,
    })


async def get_image(client: CloudClient, *, image_id: int) -> Any:
    """Get a single image by ID."""
    return await client.request("GET", f"/images/{image_id}")


async def update_image(
    client: CloudClient,
    *,
    image_id: int,
    description: str | None = None,
    type: str | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Update an image. Only user-created images (snapshots/backups) can be updated."""
    body: dict[str, Any] = {}
    for k, v in {"description": description, "type": type, "labels": labels}.items():
        if v is not None:
            body[k] = v
    return await client.request("PUT", f"/images/{image_id}", json=body)


async def delete_image(client: CloudClient, *, image_id: int) -> Any:
    """Delete a snapshot or backup image. System images cannot be deleted."""
    return await client.request("DELETE", f"/images/{image_id}")


async def list_isos(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    architecture: str | None = None,
) -> Any:
    """List ISO images available for servers."""
    return await client.request("GET", "/isos", params={
        "page": page, "per_page": per_page, "name": name, "architecture": architecture,
    })


async def list_server_types(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
) -> Any:
    """List available cloud server types (cx22, cpx21, ax42, etc.) and prices."""
    return await client.request("GET", "/server_types", params={
        "page": page, "per_page": per_page, "name": name,
    })


async def list_locations(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
) -> Any:
    """List datacenter locations (fsn1, nbg1, hel1, ash, hil)."""
    return await client.request("GET", "/locations", params={
        "page": page, "per_page": per_page, "name": name,
    })


async def list_datacenters(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
) -> Any:
    """List specific datacenters within locations (e.g. fsn1-dc14)."""
    return await client.request("GET", "/datacenters", params={
        "page": page, "per_page": per_page, "name": name,
    })


async def list_certificates(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    name: str | None = None,
    type: str | None = None,
    label_selector: str | None = None,
) -> Any:
    """List managed TLS certificates."""
    return await client.request("GET", "/certificates", params={
        "page": page, "per_page": per_page, "name": name,
        "type": type, "label_selector": label_selector,
    })


async def get_certificate(client: CloudClient, *, certificate_id: int) -> Any:
    """Get a single certificate by ID."""
    return await client.request("GET", f"/certificates/{certificate_id}")


async def create_certificate(
    client: CloudClient,
    *,
    name: str,
    type: str = "uploaded",
    certificate: str | None = None,
    private_key: str | None = None,
    domain_names: list[str] | None = None,
    labels: dict[str, str] | None = None,
) -> Any:
    """Upload a TLS cert (type='uploaded') or request a managed one (type='managed')."""
    body: dict[str, Any] = {"name": name, "type": type}
    for k, v in {
        "certificate": certificate, "private_key": private_key,
        "domain_names": domain_names, "labels": labels,
    }.items():
        if v is not None:
            body[k] = v
    return await client.request("POST", "/certificates", json=body)


async def delete_certificate(client: CloudClient, *, certificate_id: int) -> Any:
    """Delete a certificate."""
    return await client.request("DELETE", f"/certificates/{certificate_id}")


# ---------------------------------------------------------------------------
# Actions (general query, not per-resource)
# ---------------------------------------------------------------------------

async def list_actions(
    client: CloudClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
    sort: str | None = None,
    status: str | None = None,
    id: str | None = None,
) -> Any:
    """List recent actions across all resources."""
    return await client.request("GET", "/actions", params={
        "page": page, "per_page": per_page,
        "sort": sort, "status": status, "id": id,
    })


async def get_action(client: CloudClient, *, action_id: int) -> Any:
    """Get a single action by ID."""
    return await client.request("GET", f"/actions/{action_id}")
