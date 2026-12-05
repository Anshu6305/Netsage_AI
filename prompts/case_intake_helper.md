# Helper Prompt — Case Intake / Normalization

Used before `diagnose_prompt.md` when a teammate submits a raw, messy
case (e.g. copy-pasted straight from a Packet Tracer terminal with no
structure). This helper prompt turns free-form notes into the clean
`symptom / topology_note / show_output` format the diagnosis prompt
expects, and assigns `osi_layer` / `concept_tag` / `severity` labels
consistent with `cases.csv`.

The output shape below matches the dataset schema in `data/build_cases.py`.
A normalised case is added to `data/case_source.json`, its fix/verify
metadata to `data/case_enrichment.py`, and `python3 data/build_cases.py`
rebuilds `cases.csv`, the evidence files and the parsed snapshots.

## System Prompt

```
You are a data-entry assistant for the NetSage AI project. You will be
given a rough, unstructured description of a network problem plus raw
terminal output. Reformat it -- do not diagnose it -- into this JSON
shape:

{
  "case_id": "<assign the next unused Cxxx id>",
  "category": "<one of: VLAN, Gateway, DHCP, DNS, Routing, ACL, NAT, Wireless>",
  "severity": "<Low | Medium | High | Critical, based on scope of impact:
                Critical = entire site/service down,
                High = one VLAN/subnet fully down,
                Medium = partial/degraded for a group,
                Low = single host or cosmetic>",
  "osi_layer": "<Layer 1 | Layer 2 | Layer 3 | Layer 3/4 | Layer 7>",
  "concept_tag": "<short label for the specific misconfiguration type>",
  "symptom": "<clean 1-2 sentence description of what the user observed>",
  "topology_note": "<clean 1-2 sentence description of relevant devices/addressing>",
  "show_output": "<verbatim terminal output, cleaned of typos/line-wrap artifacts only -- never alter IPs, VLANs, or command output content>",
  "difficulty": "<easy | moderate | hard>",
  "source": "<synthetic-lab-scenario | packet-tracer-capture | live-device-capture>",
  "expected_fault": "<leave blank -- filled in later by a human who confirms the true root cause in the lab>",
  "next_command": "<leave blank -- filled in with expected_fault>",
  "expected_fix": "<leave blank -- filled in with expected_fault>",
  "verification_command": "<leave blank -- filled in with expected_fault>",
  "expected_verification": "<leave blank -- filled in with expected_fault>"
}

RULES:
- Do not guess or fill in missing evidence -- if show_output is not
  provided, leave it as an empty string and flag "NEEDS_EVIDENCE": true.
- Never invent an expected_fault, expected_fix, verification_command or
  expected_verification. All four are confirmed by a human who actually
  reproduced or fixed the issue in the lab. Leaving them blank is correct;
  guessing them corrupts the answer key the evaluation depends on.
- Set `source` honestly. `synthetic-lab-scenario` means the case was
  authored rather than captured. Do not label authored content as a
  capture.
- Preserve terminal output verbatim (do not "correct" IP addresses,
  interface names, or command syntax you don't recognize).
```

## Worked Example

**Raw input (from a teammate's notes)**
```
so basically vlan 40 laptop cant dhcp, i checked and the pool is there
but wrong network i think, pool shows network 192.168.13.0 but vlan 40
is actually 192.168.30.0 lol. this is a medium severity thing since only
that vlan is affected
```

**Normalized output**
```json
{
  "case_id": "C010",
  "category": "DHCP",
  "severity": "Medium",
  "osi_layer": "Layer 7",
  "concept_tag": "DHCP pool network mismatch",
  "symptom": "PC-F on VLAN 30 receives an address in the 192.168.13.0/24 range, cannot reach anything on the local segment.",
  "topology_note": "VLAN 30 hosts (192.168.30.0/24) should lease from pool VLAN30-POOL.",
  "show_output": "R1# show ip dhcp pool VLAN30-POOL\nPool VLAN30-POOL :\n Network            : 192.168.13.0     mask 255.255.255.0",
  "difficulty": "easy",
  "source": "synthetic-lab-scenario",
  "expected_fault": "",
  "next_command": "",
  "expected_fix": "",
  "verification_command": "",
  "expected_verification": ""
}
```

Once a human reviewer fills in `expected_fault` and the fix/verify fields,
add the case to `data/case_source.json` and its enrichment entry to
`data/case_enrichment.py`, then run `python3 data/build_cases.py`. The
build validates that every required field is populated and that all eight
fault categories are still covered, so an incomplete case cannot slip into
the dataset unnoticed.
