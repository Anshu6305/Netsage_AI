# PT-DHCP-001 — DHCP service globally disabled

**Provenance: `verified_packet_tracer`** — the only case in this dataset with
that tier. Everything here came from a real Cisco Packet Tracer session run on
**2026-08-25**, evidenced by twelve screenshots of that session.

Every other case in `data/cases.csv` is an authored lab scenario. See
`docs/PACKET_TRACER.md` for the full provenance policy.

---

## 1. Topology

```
        +-------------------+
        |  Router0          |   Cisco 1841
        |  Fa0/0            |   192.168.10.1 / 255.255.255.0  (up/up)
        +---------+---------+
                  |  copper straight-through
        +---------+---------+
        |  Switch0          |   Cisco 2960-24TT
        |  Fa0/1  (VLAN 1)  |   link Up
        +---------+---------+
                  |  copper straight-through
        +---------+---------+
        |  PC0              |   PC-PT, addressing via DHCP
        |  FastEthernet0    |
        +-------------------+
```

Router0 is both the default gateway and the DHCP server for 192.168.10.0/24.
There is no separate DHCP server and no relay, so nothing depends on
`ip helper-address`.

Evidence: screenshots **01** (topology) and **02** (switch port table).

## 2. Initial configuration — the working state

```
enable
configure terminal

interface fastethernet 0/0
 ip address 192.168.10.1 255.255.255.0
 no shutdown
exit

ip dhcp pool TESTPOOL
 network 192.168.10.0 255.255.255.0
 default-router 192.168.10.1
exit

end
```

Verified working before anything was broken:

- `show ip interface brief` → Fa0/0 `192.168.10.1  YES manual  up  up` (screenshot 03)
- `show ip dhcp pool` → TESTPOOL, 254 total addresses, **0 leased** (screenshot 04)
- PC0 → Desktop → IP Configuration → DHCP → **"DHCP request successful."**,
  address **192.168.10.2**, mask 255.255.255.0, gateway 192.168.10.1 (screenshot 05)

That baseline capture is saved as `evidence/router_healthy_baseline.txt`.

## 3. Fault injected

```
enable
configure terminal
 no service dhcp
end
```

One command. Nothing else was changed — the interface stays up, the pool stays
configured and correctly sized. Evidence: screenshot **06**.

`no service dhcp` disables the IOS DHCP server and relay processes globally.
The pool remains in the configuration and still appears in `show ip dhcp pool`,
which is exactly what makes this fault a good test: the obvious check
("is there a pool?") passes, and the fault is one line above it.

## 4. Symptom observed

PC0 → Desktop → IP Configuration → DHCP:

```
DHCP request failed.
```

No IPv4 address, no mask, gateway 0.0.0.0. Evidence: screenshot **07**.

## 5. Commands used to collect evidence

```
show ip interface brief
show running-config | include dhcp
show ip dhcp pool
```

Captured in screenshots **08** and **09**, transcribed verbatim into
`evidence/router_broken_state.txt`:

```
Router#show running-config | include dhcp
no service dhcp
ip dhcp pool TESTPOOL
Router#show ip dhcp pool

Pool TESTPOOL :
 Utilization mark (high/low)    : 100 / 0
 Subnet size (first/next)       : 0 / 0
 Total addresses                : 254
 Leased addresses               : 1
 Excluded addresses             : 0
 Pending event                  : none

 1 subnet is currently in the pool
 Current index        IP address range                    Leased/Excluded/Total
 192.168.10.1         192.168.10.1     - 192.168.10.254    1     / 0     / 254
```

> **`Leased addresses : 1` is a red herring.** That is the stale lease PC0
> obtained *before* the fault. It does not mean DHCP is still serving.

## 6. Expected diagnosis

> DHCP service is globally disabled on the router (`no service dhcp`), so the
> router silently ignores DHCP DISCOVER broadcasts even though pool TESTPOOL is
> present and correctly configured for 192.168.10.0/24.

- **OSI layer:** Layer 7 (the DHCP application service on the router)
- **Severity:** Critical — every client on the segment loses addressing
- **Deterministic rule finding:** `dhcp_service_disabled` → `FAIL` / `CRITICAL`
- **Next command:** `show ip dhcp server statistics`

The deterministic rule checker reaches this verdict on its own, with no AI
involved, by reading the literal `no service dhcp` line. An earlier NetSage
build returned exactly `[critical] DHCP service appears to be globally
disabled.` for this input (screenshot **10**).

## 7. Fix — a recommendation, not an action

NetSage AI does not and cannot apply this. A human runs it on the device:

```
enable
configure terminal
 service dhcp
end
```

Note what the fix is *not*: the pool needs no change, the interface needs no
change, and no client-side change is required.

## 8. Verification

```
show running-config | include service dhcp
```

Expected: the `no service dhcp` line is gone. Then, on PC0, Desktop → IP
Configuration → DHCP should report **"DHCP request successful."** with an
address in 192.168.10.0/24 and gateway 192.168.10.1 — matching the baseline in
screenshot 05.

Record the outcome in the app's **Verification** page, which distinguishes
`RECOMMENDED` from `EXECUTED` from `VERIFIED`.

---

## Files in this folder

| Path | What it is |
| --- | --- |
| `commands.txt` | The original lab instructions supplied with the case, unmodified |
| `metadata.json` | Machine-readable case record; consumed by `data/build_cases.py` |
| `lab_spec.md` | The reproducible-lab specification in the standard eight-section format |
| `evidence/router_broken_state.txt` | The capture NetSage diagnoses (post-fault) |
| `evidence/router_healthy_baseline.txt` | The pre-fault control capture |
| `evidence/switch_port_status.txt` | Supporting Layer 1/2 evidence |
| `screenshots/` | All twelve original images, renamed descriptively |
| `screenshots/MANIFEST.md` | Original filename, timestamp and role of each image |

## Running this case

In the app (**Diagnose** page → pick `PT-DHCP-001` → **Run rule checks** →
**Run AI diagnosis**), or from the command line:

```bash
python3 scripts/run_diagnosis.py --cases PT-DHCP-001
python3 -m pytest tests/test_real_packet_tracer_case.py -v
```

## Honest limitations of this case

- ⚠️ **No `.pkt` file.** None was supplied, and Packet Tracer's save format
  cannot be written from outside the application. Section 1–3 above rebuild the
  topology by hand in a few minutes.
- ⚠️ **The command output is transcribed from screenshots**, not exported from
  the device. The screenshots are included so every line can be checked against
  the original image.
- ⚠️ **Screenshots 10 and 11 show an earlier NetSage build** that is not in this
  repository. They record the expected verdict, not the current app's behaviour.
