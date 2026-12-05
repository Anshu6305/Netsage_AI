# Screenshot manifest — PT-DHCP-001

All twelve images were supplied with the case in `testCase1.zip`. They are the
**original files, byte for byte** — only the filenames were changed, from the
capture-time names (`Screenshot 2026-08-25 HHMMSS.png`) to descriptive ones.
The original name of every file is recorded below so the mapping is reversible.
Nothing was edited, cropped, regenerated or added.

| # | File | Original name | Captured | What it shows |
| --- | --- | --- | --- | --- |
| 01 | `01_topology_logical_view.png` | `Screenshot 2026-08-25 155417.png` | 15:54:17 | Packet Tracer logical topology: **1841 Router0**, **2960-24TT Switch0**, **PC-PT PC0**, wired PC → Switch → Router Fa0/0 |
| 02 | `02_switch_port_status.png` | `Screenshot 2026-08-25 155536.png` | 15:55:36 | Switch0 port table — Fa0/1 **Up** on VLAN 1, all other ports Down. Confirms the physical path is good |
| 03 | `03_router_interface_config.png` | `Screenshot 2026-08-25 155622.png` | 15:56:22 | Router CLI: `interface fa0/0` → `ip address 192.168.10.1 255.255.255.0` → `no shutdown`, then `show ip interface brief` showing Fa0/0 up/up |
| 04 | `04_dhcp_pool_configured_healthy.png` | `Screenshot 2026-08-25 155808.png` | 15:58:08 | `ip dhcp pool TESTPOOL` / `network 192.168.10.0 255.255.255.0` / `default-router 192.168.10.1`, then `show ip dhcp pool` — 254 total, **0 leased** |
| 05 | `05_pc_dhcp_success_before_fault.png` | `Screenshot 2026-08-25 155908.png` | 15:59:08 | PC0 Desktop → IP Configuration → DHCP: **"DHCP request successful."** IP 192.168.10.2 / 255.255.255.0 / GW 192.168.10.1 |
| 06 | `06_fault_injection_no_service_dhcp.png` | `Screenshot 2026-08-25 155942.png` | 15:59:42 | The fault being injected: `configure terminal` → **`no service dhcp`**. Also shows a `%DHCPD-4-PING_CONFLICT` log from the earlier lease |
| 07 | `07_pc_dhcp_failed_after_fault.png` | `Screenshot 2026-08-25 160033.png` | 16:00:33 | PC0 Desktop → IP Configuration → DHCP: **"DHCP request failed."** No address assigned |
| 08 | `08_router_show_run_include_dhcp.png` | `Screenshot 2026-08-25 160137.png` | 16:01:37 | `show running-config \| include dhcp` → **`no service dhcp`** and `ip dhcp pool TESTPOOL` |
| 09 | `09_PRIMARY_EVIDENCE_broken_state.png` | `Screenshot 2026-08-25 160200.png` | 16:02:00 | **PRIMARY EVIDENCE.** Both commands in one capture: `show running-config \| include dhcp` and `show ip dhcp pool` in the broken state (254 total, 1 leased — the stale pre-fault lease) |
| 10 | `10_netsage_diagnosis_result.png` | `Screenshot 2026-08-25 160313.png` | 16:03:13 | The case run through a NetSage UI, returning **"[critical] DHCP service appears to be globally disabled."** |
| 11 | `11_netsage_live_ai_unavailable.png` | `Screenshot 2026-08-25 160348.png` | 16:03:48 | The AI Diagnosis panel reporting live AI unavailable (no `ANTHROPIC_API_KEY`) — deterministic findings only |
| 12 | `12_reference_prior_netsage_overview.png` | `Screenshot 2026-08-25 153315.png` | 15:33:15 | **Reference only, not evidence for this case.** An overview page from an earlier NetSage build (a Flask app served on `192.168.29.106:5000`) that is **not part of this repository**. Kept because it records the intended UI shape and because its figures (75.9% agreement, 7 corrections) come from the superseded hardcoded dataset. |

## Which screenshots back which claim

| Claim made by this case | Backed by |
| --- | --- |
| The topology is 1841 + 2960-24TT + PC, PC→SW→R1 Fa0/0 | 01, 02 |
| R1 Fa0/0 is 192.168.10.1/24 and up/up | 03 |
| DHCP pool TESTPOOL exists for 192.168.10.0/24 | 04, 08, 09 |
| DHCP genuinely worked before the fault | 05 (PC got 192.168.10.2) |
| The fault injected was exactly `no service dhcp` | 06 |
| The observed symptom is "DHCP request failed." | 07 |
| The router reports `no service dhcp` in its running config | 08, 09 |
| The pool is still present and correctly sized while DHCP fails | 09 |
| Expected NetSage verdict: DHCP service globally disabled | 10 |
| Live LLM diagnosis was not available at capture time | 11 |

## Screenshots 10 and 11 — read this before quoting them

They were produced by an **earlier NetSage build that is not in this
repository**. They are kept as a record of the expected verdict for this case,
not as evidence about the current application. To see the current build reach
the same verdict, run the demo in `DEMO_GUIDE.md` and take a fresh screenshot.
