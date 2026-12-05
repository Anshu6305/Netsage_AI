# Data provenance and the Packet Tracer question

## The short version

The dataset has **33 cases in three honest tiers**:

| Tier | Cases | What it means |
| --- | --- | --- |
| 🟢 `verified_packet_tracer` | **1** | Built and broken in a real Cisco Packet Tracer session. Twelve screenshots of that session are included. |
| 🔵 `reproducible_lab_scenario` | **27** | Authored for this project, but Packet Tracer supports the topology and the fault, so a reviewer can rebuild the lab and confirm the evidence independently. |
| ⚪ `synthetic_evaluation` | **5** | Authored, and **not** reproducible in Packet Tracer. Each case says why. |

**There are no `.pkt` files in this repository, and none can be generated.**

Every case carries its tier in the `provenance` column of `data/cases.csv`, and
a test fails the build if a case claims the verified tier without a real-lab
folder and screenshots behind it.

---

## The verified case: PT-DHCP-001

Supplied as `testCase1.zip`: a `commands.txt` lab script and twelve screenshots
of a real Packet Tracer session run on **2026-08-25**.

**Topology.** Cisco 1841 router (Fa0/0 = 192.168.10.1/24) → Cisco 2960-24TT
switch → PC-PT, copper straight-through. The router is both gateway and DHCP
server for 192.168.10.0/24, pool `TESTPOOL`.

**What the session shows, in order:**

| Stage | Screenshot | Evidence |
| --- | --- | --- |
| Working baseline | 04, 05 | Pool has 254 addresses, 0 leased. PC0 gets 192.168.10.2 — *"DHCP request successful."* |
| Fault injected | 06 | `no service dhcp` — one line, nothing else changed |
| Symptom | 07 | PC0: *"DHCP request failed."* |
| Evidence captured | 08, 09 | `show running-config \| include dhcp` → `no service dhcp` and `ip dhcp pool TESTPOOL`; `show ip dhcp pool` still lists the pool |

**How it lives in this repository:**

```
data/real_lab_cases/PT-DHCP-001/
├── commands.txt                          the original lab script, unmodified
├── metadata.json                         machine-readable record
├── README.md                             the eight-section write-up
├── lab_spec.md                           reproducible specification
├── evidence/
│   ├── router_broken_state.txt           the capture NetSage diagnoses
│   ├── router_healthy_baseline.txt       the pre-fault control
│   └── switch_port_status.txt            supporting Layer 1/2 evidence
└── screenshots/
    ├── 01_…  through  12_…               all 12 originals, byte-identical
    └── MANIFEST.md                       original filename, timestamp, role
```

### What is honest about this case, and what to watch

- ✅ The screenshots are the **supplied originals, byte for byte**. Only the
  filenames changed, and `MANIFEST.md` records every original name so the
  rename is reversible.
- ⚠️ **The command output was transcribed from those screenshots**, not exported
  from the device. The images are included precisely so every line can be
  checked against them.
- ⚠️ **Screenshots 10 and 11 came from an earlier NetSage build that is not in
  this repository** — a Flask app served on `192.168.29.106:5000`. They record
  the expected verdict for this case, not the behaviour of the current
  application. The manifest says so on its face.
- ⚠️ **No `.pkt` file was supplied**, and none can be generated (see below).

### The trap in this case

`show ip dhcp pool` in the broken state reports `Leased addresses : 1`. That is
the stale lease PC0 obtained *before* the fault. It is not evidence that DHCP is
still serving, and a diagnosis that treats it as such is wrong. The pipeline
does not fall for it — but it is exactly the kind of thing that makes this a
better test than an authored case.

### The control

The pre-fault capture is kept as `evidence/router_healthy_baseline.txt` and the
rule checker produces **zero** violations on it. A real before/after pair from
one session is the strongest evidence in this project that the finding on the
broken capture is real and not a parser artefact.

---

## Why no `.pkt` files exist

A `.pkt` is a proprietary, encrypted Cisco Packet Tracer save file. It can only
be produced by Packet Tracer itself, which is a GUI application with no
scripting interface for building topologies from outside. Nothing in this
project's toolchain can write one.

Fabricating a file with that extension would be worse than having none — it
would look like evidence while being unopenable. So the limitation is documented
instead, and a test asserts that no `.pkt` file appears and that the metadata
says plainly that none can be generated.

## What the cases give you instead

`data/reproducible_labs/<case_id>/` holds a specification for **every** case, in
one eight-section format:

```
README.md            topology · initial config · fault · symptom ·
                     evidence commands · expected diagnosis · fix · verification
topology.md          devices, interfaces, addressing, reconstructed config
fault_injection.md   exactly what to break, and how
show_commands.txt    the commands that collect the evidence
evidence.txt         the capture this case diagnoses
expected_result.md   expected diagnosis, fix and verification
```

The initial-configuration section is **reconstructed** from the topology note,
and every generated file says so. Only PT-DHCP-001 has a captured configuration
to quote.

## Why five cases are marked `synthetic_evaluation`

These are not reproducible in Packet Tracer, and pretending otherwise would be
the same failure as claiming a synthetic case is real:

| Case | Why not reproducible |
| --- | --- |
| `C015` | Evidence is styled as `show hosts` from an IOS DNS server. Packet Tracer's Server-PT holds DNS records in a GUI panel and emits no equivalent CLI output. |
| `C027` | Depends on how IOS shadows a second static NAT entry reusing an outside address/port pair. Packet Tracer does not model that contention. |
| `C029` | Autonomous-AP IOS evidence (`dot11` SSID stanzas, `show dot11 associations`). Packet Tracer's AP-PT is GUI-configured and produces no such output. |
| `C030` | Same as C029 — `guest-mode` under an SSID stanza. |
| `C031` | Per-SSID VLAN binding under `interface Dot11Radio0` is an autonomous-AP feature; AP-PT does not support multiple SSID-to-VLAN mappings. |

The underlying faults are all real and technically coherent. Only the evidence
format is not something Packet Tracer can produce.

## How to add another verified case

1. Build and break the lab in Packet Tracer. Screenshot the working state, the
   fault injection, the symptom and the `show` output.
2. Create `data/real_lab_cases/<CASE-ID>/` with `metadata.json` (copy
   PT-DHCP-001's as a template), `evidence/`, `screenshots/` and a `MANIFEST.md`
   mapping each image to its original filename and role.
3. Run `python3 scripts/rebuild_all.py`.

`data/real_case_loader.py` turns the folder into a dataset row automatically, and
the case then flows through exactly the same pipeline as every other — same
parser, same rule checks, same prompt, same review workflow. Nothing about a
real case is special-cased downstream. If it needed to be, the pipeline would
not really be diagnosing it.

## How to upgrade an authored case to verified

Same process: build the topology from its lab spec, inject the fault it names,
capture the real output, and move it into `data/real_lab_cases/`. Until you do,
the case keeps its honest tier.

## What "reproducible" does and does not buy you

It does not weaken the *pipeline* evidence: the parsers really parse this text,
the rule checker really derives its findings from it, and the AI really
diagnoses from it. Those parts are exercised identically either way.

It does mean 32 of the 33 cases cannot demonstrate robustness against the
messiness of real captures — line-wrapping quirks, mixed IOS versions, truncated
output, terminal noise. That is a genuine limitation, listed in
`docs/LIMITATIONS.md`. Capturing more real sessions is the single
highest-value improvement available to this project.
