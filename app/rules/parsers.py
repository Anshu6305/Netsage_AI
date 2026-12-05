"""
NetSage AI - Cisco `show` output parsers.

Turns raw, human-readable Cisco IOS / Packet Tracer command output into a
normalised structure (a "snapshot") that the deterministic rule checks in
`app.rules.checks` can reason about.

Design notes
------------
* Parsing is intentionally *tolerant*: real captures are messy, and a
  parser that raises on an unexpected line is useless in a lab tool. Every
  parser returns whatever it could confidently extract and silently skips
  the rest.
* Nothing is invented. If a field is absent from the output it stays
  absent from the snapshot, and the checks that need it report
  ``SKIPPED`` rather than guessing.
* Supported commands:
    show ip interface brief      show vlan brief
    show interfaces trunk        show interfaces <if> switchport
    show ip route                show arp / arp -a
    show ip dhcp pool            show ip dhcp binding
    show access-lists            show ip nat translations
    PC `show ip` / `ipconfig /all`
"""
from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field, asdict
from typing import Any


# --------------------------------------------------------------- models
@dataclass
class Interface:
    device: str = "?"
    name: str = ""
    ip: str | None = None
    mask: str | None = None
    status: str | None = None          # up / down / administratively down
    protocol: str | None = None
    role: str | None = None            # gateway | access | trunk | wan
    vlan: int | None = None
    allowed_vlans: list[int] = field(default_factory=list)
    native_vlan: int | None = None
    acl_in: str | None = None
    acl_out: str | None = None


@dataclass
class Host:
    name: str = ""
    device: str | None = None
    ip: str | None = None
    mask: str | None = None
    gateway: str | None = None
    vlan: int | None = None
    dns: str | None = None


@dataclass
class Snapshot:
    snapshot_id: str = "SNAP"
    related_case_id: str | None = None
    description: str = ""
    hosts: list[Host] = field(default_factory=list)
    interfaces: list[Interface] = field(default_factory=list)
    vlan_db: dict[str, list[int]] = field(default_factory=dict)
    routes: dict[str, list[str]] = field(default_factory=dict)
    expected_routes: dict[str, list[str]] = field(default_factory=dict)
    arp: list[dict[str, str]] = field(default_factory=list)
    parsed_commands: list[str] = field(default_factory=list)
    # The original capture, kept verbatim. Structural checks work from the
    # parsed fields above; the protocol checks in app/rules/protocol_checks.py
    # need to read literal configuration lines such as `no service dhcp`, which
    # no structural field can represent.
    raw_text: str = ""

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["hosts"] = [{k: v for k, v in h.items() if v not in (None, [], {})}
                      for h in d["hosts"]]
        d["interfaces"] = [{k: v for k, v in i.items() if v not in (None, [], {})}
                           for i in d["interfaces"]]
        return d


# ------------------------------------------------------------- helpers
IPV4 = r"(?:\d{1,3}\.){3}\d{1,3}"
_PROMPT_RE = re.compile(r"^\s*([A-Za-z0-9_\-]+)\s*[#>]\s*(.*)$")


def _is_ip(text: str) -> bool:
    try:
        ipaddress.ip_address(text)
        return True
    except ValueError:
        return False


def _norm_if(name: str) -> str:
    """Normalise an interface name so Gi0/1 == GigabitEthernet0/1."""
    expand = {
        "gi": "GigabitEthernet", "gig": "GigabitEthernet",
        "gigabitethernet": "GigabitEthernet",
        "fa": "FastEthernet", "fas": "FastEthernet",
        "fastethernet": "FastEthernet",
        "et": "Ethernet", "eth": "Ethernet", "ethernet": "Ethernet",
        "se": "Serial", "ser": "Serial", "serial": "Serial",
        "vl": "Vlan", "vlan": "Vlan",
        "lo": "Loopback", "loopback": "Loopback",
        "dot11radio": "Dot11Radio",
    }
    m = re.match(r"^([A-Za-z]+)([\d/\.:]+)$", name.strip())
    if not m:
        return name.strip()
    word, num = m.group(1).lower(), m.group(2)
    return expand.get(word, m.group(1)) + num


def _cidr_to_mask(prefix: int) -> str:
    return str(ipaddress.IPv4Network(f"0.0.0.0/{prefix}").netmask)


def split_blocks(text: str) -> list[tuple[str, str, str]]:
    """Split raw output into (device, command, body) blocks by IOS prompt.

    Lines before the first prompt are returned under device '?' with an
    empty command, so nothing is lost.
    """
    blocks: list[tuple[str, list[str]]] = []
    device, command, body = "?", "", []
    out: list[tuple[str, str, str]] = []
    for line in text.splitlines():
        m = _PROMPT_RE.match(line)
        if m and m.group(2).strip():
            cmd = m.group(2).strip()
            # a prompt line whose "command" is really data (rare) is ignored
            if len(cmd) < 120:
                out.append((device, command, "\n".join(body)))
                device, command, body = m.group(1), cmd, []
                continue
        body.append(line)
    out.append((device, command, "\n".join(body)))
    return [b for b in out if b[1] or b[2].strip()]


# ------------------------------------------------------- command parsers
def parse_ip_interface_brief(device: str, body: str) -> list[Interface]:
    ifaces: list[Interface] = []
    for line in body.splitlines():
        if not line.strip() or line.lstrip().startswith("Interface"):
            continue
        m = re.match(
            r"^\s*(\S+)\s+(" + IPV4 + r"|unassigned)\s+(YES|NO)\s+(\S+)\s+(.+?)\s\s+(\S+)\s*$",
            line)
        if not m:
            m2 = re.match(
                r"^\s*(\S+)\s+(" + IPV4 + r"|unassigned)\s+(YES|NO)\s+(\S+)\s+(.+)$", line)
            if not m2:
                continue
            name, ip, _ok, _method, rest = m2.groups()
            parts = rest.rsplit(None, 1)
            status, protocol = (parts[0], parts[1]) if len(parts) == 2 else (rest, "")
        else:
            name, ip, _ok, _method, status, protocol = m.groups()
        ifaces.append(Interface(
            device=device, name=_norm_if(name),
            ip=None if ip == "unassigned" else ip,
            status=status.strip().lower(), protocol=protocol.strip().lower(),
        ))
    return ifaces


def parse_vlan_brief(device: str, body: str) -> list[int]:
    vlans: list[int] = []
    for line in body.splitlines():
        m = re.match(r"^\s*(\d{1,4})\s+(\S+)\s+(active|act/lshut|suspended)\b", line)
        if m:
            vlans.append(int(m.group(1)))
    return vlans


def parse_interfaces_trunk(device: str, body: str) -> list[Interface]:
    """Parse `show interfaces trunk` (multi-section form)."""
    ifaces: dict[str, Interface] = {}
    section = None
    for line in body.splitlines():
        low = line.lower()
        if low.strip().startswith("port") and "native vlan" in low:
            section = "mode"
            continue
        if low.strip().startswith("port") and "vlans allowed on trunk" in low:
            section = "allowed"
            continue
        if low.strip().startswith("port") and "vlans allowed and active" in low:
            section = "active"
            continue
        if low.strip().startswith("port") and "spanning tree" in low:
            section = "stp"
            continue
        if not line.strip():
            continue
        parts = line.split()
        if section == "mode" and len(parts) >= 5:
            name = _norm_if(parts[0])
            iface = ifaces.setdefault(name, Interface(device=device, name=name, role="trunk"))
            iface.status = parts[3].lower()
            if parts[4].isdigit():
                iface.native_vlan = int(parts[4])
        elif section == "allowed" and len(parts) >= 2:
            name = _norm_if(parts[0])
            iface = ifaces.setdefault(name, Interface(device=device, name=name, role="trunk"))
            iface.allowed_vlans = _expand_vlan_list(parts[1])
    return list(ifaces.values())


def _expand_vlan_list(spec: str) -> list[int]:
    vlans: list[int] = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if "-" in chunk:
            lo, _, hi = chunk.partition("-")
            if lo.isdigit() and hi.isdigit():
                vlans.extend(range(int(lo), int(hi) + 1))
        elif chunk.isdigit():
            vlans.append(int(chunk))
    return vlans


def parse_switchport(device: str, command: str, body: str) -> Interface | None:
    """Parse `show interfaces <if> switchport`."""
    name = None
    m = re.search(r"show\s+interfaces?\s+(\S+)\s+switchport", command, re.I)
    if m:
        name = _norm_if(m.group(1))
    iface = Interface(device=device, name=name or "", role="access")
    seen = False
    for line in body.splitlines():
        if line.lower().startswith("name:"):
            iface.name = _norm_if(line.split(":", 1)[1].strip())
            seen = True
        m2 = re.match(r"\s*Access Mode VLAN:\s*(\d+)\s*(?:\((.*?)\))?", line, re.I)
        if m2:
            iface.vlan = int(m2.group(1))
            note = (m2.group(2) or "").lower()
            if "inactive" in note:
                iface.status = "down"
            seen = True
        m3 = re.match(r"\s*Operational Mode:\s*(.+)$", line, re.I)
        if m3:
            mode = m3.group(1).strip().lower()
            if mode == "down":
                iface.status = "down"
            elif "trunk" in mode:
                iface.role = "trunk"
            seen = True
        m4 = re.match(r"\s*Trunking Native Mode VLAN:\s*(\d+)", line, re.I)
        if m4:
            iface.native_vlan = int(m4.group(1))
            seen = True
    return iface if seen and iface.name else None


def parse_ip_route(device: str, body: str) -> list[str]:
    routes: list[str] = []
    for line in body.splitlines():
        m = re.match(r"^\s*(?:[A-Za-z*]{1,3}\s+)?(" + IPV4 + r")/(\d{1,2})\b", line)
        if m:
            routes.append(f"{m.group(1)}/{m.group(2)}")
            continue
        m2 = re.search(r"^\s*(?:[A-Za-z*]{1,3}\s+)?(" + IPV4 + r")\s+is\s+(?:directly|subnetted|variably)",
                       line)
        if m2:
            routes.append(m2.group(1))
    return sorted(set(routes))


def parse_arp(device: str, body: str) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for line in body.splitlines():
        m = re.search(r"(" + IPV4 + r")\s+(?:[-\d]+\s+)?([0-9A-Fa-f]{2,4}[.:-][0-9A-Fa-f.:\-]{6,})",
                      line)
        if m:
            mac = m.group(2).lower().replace("-", "").replace(":", "").replace(".", "")
            entries.append({"ip": m.group(1), "mac": mac, "device": device, "raw": line.strip()})
    return entries


def parse_host_ipconfig(device: str, body: str) -> Host | None:
    """Parse a PC's `show ip` / `ipconfig /all` block."""
    host = Host(name=device if device != "?" else "HOST", device=device)
    found = False
    patterns = {
        "ip": r"(?:IP(?:v4)? Address|IP Address)\D*?(" + IPV4 + r")",
        "mask": r"Subnet Mask\D*?(" + IPV4 + r")",
        "gateway": r"(?:Default Gateway|Default-Gateway)\D*?(" + IPV4 + r")",
        "dns": r"DNS Server\D*?(" + IPV4 + r")",
    }
    for attr, pat in patterns.items():
        m = re.search(pat, body, re.I)
        if m:
            setattr(host, attr, m.group(1))
            found = True
    return host if found and host.ip else None


def parse_ip_interface_detail(device: str, command: str, body: str) -> Interface | None:
    """Parse `show ip interface <if>` for ACL bindings and address/mask."""
    m = re.search(r"show\s+ip\s+interface\s+(\S+)", command, re.I)
    if not m or m.group(1).lower() == "brief":
        return None
    iface = Interface(device=device, name=_norm_if(m.group(1)))
    seen = False
    for line in body.splitlines():
        m1 = re.search(r"Internet address is (" + IPV4 + r")/(\d{1,2})", line)
        if m1:
            iface.ip, iface.mask = m1.group(1), _cidr_to_mask(int(m1.group(2)))
            seen = True
        m2 = re.search(r"Inbound\s+access list is (.+?)\s*$", line, re.I)
        if m2:
            val = m2.group(1).strip()
            iface.acl_in = None if val.lower() in ("not set", "not set.") else val
            seen = True
        m3 = re.search(r"Outgoing\s+access list is (.+?)\s*$", line, re.I)
        if m3:
            val = m3.group(1).strip()
            iface.acl_out = None if val.lower() in ("not set", "not set.") else val
            seen = True
    return iface if seen else None


def parse_running_config_interfaces(device: str, body: str) -> list[Interface]:
    """Parse `interface X / ip address A M / shutdown` stanzas from running-config."""
    ifaces: list[Interface] = []
    cur: Interface | None = None
    for line in body.splitlines():
        m = re.match(r"^\s*interface\s+(\S+)\s*$", line, re.I)
        if m:
            if cur:
                ifaces.append(cur)
            cur = Interface(device=device, name=_norm_if(m.group(1)))
            continue
        if cur is None:
            continue
        if re.match(r"^\S", line) and not line.startswith(" "):
            ifaces.append(cur)
            cur = None
            continue
        m2 = re.match(r"\s+ip address (" + IPV4 + r") (" + IPV4 + r")", line, re.I)
        if m2:
            cur.ip, cur.mask = m2.group(1), m2.group(2)
        m3 = re.match(r"\s+encapsulation dot1q (\d+)", line, re.I)
        if m3:
            cur.vlan = int(m3.group(1))
            cur.role = "gateway"
        if re.match(r"\s+shutdown\s*$", line, re.I):
            cur.status = "administratively down"
        m4 = re.match(r"\s+ip access-group (\S+) (in|out)", line, re.I)
        if m4:
            if m4.group(2).lower() == "in":
                cur.acl_in = m4.group(1)
            else:
                cur.acl_out = m4.group(1)
    if cur:
        ifaces.append(cur)
    return ifaces


# --------------------------------------------------------- orchestration
_COMMAND_LABELS = [
    ("show ip interface brief", r"show\s+ip\s+int(?:erface)?\s+br"),
    ("show vlan brief", r"show\s+vlan\s+br"),
    ("show interfaces trunk", r"show\s+int(?:erfaces?)?\s+(?:\S+\s+)?trunk"),
    ("show interfaces switchport", r"show\s+int(?:erfaces?)?\s+\S+\s+switchport"),
    ("show ip route", r"show\s+ip\s+route"),
    ("show arp", r"(?:show\s+arp|show\s+ip\s+arp|arp\s+-a)"),
    ("show ip dhcp pool", r"show\s+ip\s+dhcp\s+pool"),
    ("show ip dhcp binding", r"show\s+ip\s+dhcp\s+binding"),
    ("show access-lists", r"show\s+access-lists?"),
    ("show ip nat translations", r"show\s+ip\s+nat\s+translations"),
    ("show ip interface", r"show\s+ip\s+interface\s+(?!brief)"),
    ("show running-config", r"show\s+run(?:ning-config)?"),
    ("show hosts", r"show\s+hosts"),
    ("show dot11 associations", r"show\s+dot11\s+associations"),
    ("nslookup", r"^nslookup\b"),
    ("ping", r"^ping\b"),
    ("host ipconfig", r"(?:show\s+ip\s*$|ipconfig)"),
]


def label_command(command: str) -> str | None:
    for label, pattern in _COMMAND_LABELS:
        if re.search(pattern, command, re.I):
            return label
    return None


def parse_show_output(text: str, snapshot_id: str = "SNAP",
                      related_case_id: str | None = None,
                      description: str = "") -> Snapshot:
    """Parse a full multi-command `show` capture into a Snapshot."""
    snap = Snapshot(snapshot_id=snapshot_id, related_case_id=related_case_id,
                    description=description, raw_text=text or "")
    if not text:
        return snap

    for device, command, body in split_blocks(text):
        label = label_command(command) if command else None
        if label:
            snap.parsed_commands.append(f"{device}: {command}")

        if label == "show ip interface brief":
            _merge_interfaces(snap, parse_ip_interface_brief(device, body))
        elif label == "show vlan brief":
            vlans = parse_vlan_brief(device, body)
            if vlans:
                snap.vlan_db.setdefault(device, [])
                snap.vlan_db[device] = sorted(set(snap.vlan_db[device]) | set(vlans))
        elif label == "show interfaces trunk":
            _merge_interfaces(snap, parse_interfaces_trunk(device, body))
        elif label == "show interfaces switchport":
            iface = parse_switchport(device, command, body)
            if iface:
                _merge_interfaces(snap, [iface])
        elif label == "show ip route":
            routes = parse_ip_route(device, body)
            if routes:
                snap.routes.setdefault(device, [])
                snap.routes[device] = sorted(set(snap.routes[device]) | set(routes))
        elif label == "show arp":
            snap.arp.extend(parse_arp(device, body))
        elif label == "show ip interface":
            iface = parse_ip_interface_detail(device, command, body)
            if iface:
                _merge_interfaces(snap, [iface])
        elif label == "show running-config":
            _merge_interfaces(snap, parse_running_config_interfaces(device, body))
        elif label == "host ipconfig":
            host = parse_host_ipconfig(device, body)
            if host:
                snap.hosts.append(host)

    _infer_roles(snap)
    return snap


def _merge_interfaces(snap: Snapshot, new: list[Interface]) -> None:
    index = {(i.device, i.name): i for i in snap.interfaces}
    for iface in new:
        key = (iface.device, iface.name)
        if key in index:
            existing = index[key]
            for f in ("ip", "mask", "status", "protocol", "vlan",
                      "native_vlan", "acl_in", "acl_out", "role"):
                val = getattr(iface, f)
                if val not in (None, ""):
                    setattr(existing, f, val)
            if iface.allowed_vlans:
                existing.allowed_vlans = iface.allowed_vlans
        else:
            snap.interfaces.append(iface)
            index[key] = iface


def _infer_roles(snap: Snapshot) -> None:
    """Mark router subinterfaces / SVIs carrying an IP as gateway interfaces."""
    for iface in snap.interfaces:
        if iface.role:
            continue
        if iface.ip and ("." in iface.name.split("/")[-1] or iface.name.startswith("Vlan")):
            iface.role = "gateway"
        elif iface.ip:
            iface.role = "routed"
    # derive a subinterface's VLAN from its dot1q tag in the name (Gi0/0.10)
    for iface in snap.interfaces:
        if iface.vlan is None and iface.role == "gateway":
            m = re.search(r"\.(\d+)$", iface.name)
            if m:
                iface.vlan = int(m.group(1))
            elif iface.name.startswith("Vlan"):
                m2 = re.search(r"Vlan(\d+)", iface.name)
                if m2:
                    iface.vlan = int(m2.group(1))
    # give hosts a VLAN when their subnet matches a gateway interface's subnet
    for host in snap.hosts:
        if host.vlan is not None or not host.ip:
            continue
        for iface in snap.interfaces:
            if iface.role == "gateway" and iface.ip and iface.mask and iface.vlan:
                try:
                    net = ipaddress.ip_network(f"{iface.ip}/{iface.mask}", strict=False)
                    if ipaddress.ip_address(host.ip) in net:
                        host.vlan = iface.vlan
                        break
                except ValueError:
                    continue
