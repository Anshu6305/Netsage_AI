"""Evidence normalisation and inspection."""
from __future__ import annotations

import re
from typing import Any

from app.rules.parsers import Snapshot, parse_show_output

# Characters that arrive from copy-pasting a terminal or a PDF and confuse
# regex-based parsing. Normalising them is cleanup, not alteration: no address,
# interface name or command text is changed.
_SMART = {
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", " ": " ", "﻿": "",
}


def normalise(text: str) -> str:
    """Clean up pasted evidence without altering its content.

    Strips a UTF-8 BOM, converts smart quotes and dashes back to ASCII,
    normalises line endings, and drops trailing whitespace. Nothing else — the
    output must still be the device's words.
    """
    if not text:
        return ""
    for bad, good in _SMART.items():
        text = text.replace(bad, good)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    return text.strip("\n")


def looks_like_cisco_output(text: str) -> bool:
    """Cheap sanity check used to warn before a pointless diagnosis run."""
    if not text or len(text.strip()) < 20:
        return False
    signals = (
        r"^\s*\S+\s*[#>]\s*\S",                 # a device prompt with a command
        r"show\s+(ip|vlan|interfaces?|run|access|arp|dot11|hosts)",
        r"(?:\d{1,3}\.){3}\d{1,3}",             # an IPv4 address
        r"(?:Gigabit|Fast)Ethernet|Serial\d",   # an interface name
    )
    return sum(bool(re.search(p, text, re.I | re.M)) for p in signals) >= 2


def parse(text: str, case_id: str = "ADHOC", description: str = "") -> Snapshot:
    return parse_show_output(normalise(text), snapshot_id=f"SNAP-{case_id}",
                             related_case_id=case_id, description=description)


def commands_in(text: str) -> list[str]:
    """The device commands recognised in a capture, in order."""
    return list(dict.fromkeys(parse(text).parsed_commands))


def describe(text: str) -> dict[str, Any]:
    """A short structural summary of a capture, for the evidence panel."""
    snap = parse(text)
    return {
        "lines": len(normalise(text).splitlines()),
        "characters": len(normalise(text)),
        "commands": snap.parsed_commands,
        "command_count": len(snap.parsed_commands),
        "interfaces": len(snap.interfaces),
        "hosts": len(snap.hosts),
        "vlan_databases": len(snap.vlan_db),
        "routing_tables": len(snap.routes),
        "arp_entries": len(snap.arp),
        "looks_like_cisco": looks_like_cisco_output(text),
    }


def read_upload(uploaded) -> str:
    """Decode a Streamlit UploadedFile into normalised text."""
    if uploaded is None:
        return ""
    raw = uploaded.read()
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="replace")
    return normalise(raw)
