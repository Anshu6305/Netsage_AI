# NetSage AI — Demo Guide (5–10 minutes)

The demo is built around **`PT-DHCP-001`**, the one case in this project backed
by a real Cisco Packet Tracer session. Twelve screenshots of that session ship
with the case, so every claim in the demo can be checked against an image.

> **Never say on camera that NetSage applied or executed a fix.** It does not,
> it cannot, and the interface says so at every step.

---

## Before you start

```bash
cd NetSage_AI
pip install -r requirements.txt
python3 scripts/rebuild_all.py          # ~5 seconds on the mock provider
streamlit run app/frontend/streamlit_app.py
```

Type your name into **Your name (reviewer)** in the sidebar. The app refuses to
record an anonymous decision — worth showing.

Leave the provider on **mock** unless you have a key in `.env`. If you do have
one, say which provider is running; the app labels it either way.

Have Packet Tracer open alongside the browser if you can. Acts 1 and 6 are much
stronger live.

---

## Act 1 — The broken lab (≈1½ min)

Open the case folder `data/real_lab_cases/PT-DHCP-001/screenshots/` or rebuild
the topology live in Packet Tracer.

**Say:** *"One 1841 router, one 2960 switch, one PC. The router is the gateway
and the DHCP server for 192.168.10.0/24."*

1. **Screenshot 01** — the topology.
2. **Screenshot 04** — `show ip dhcp pool`: TESTPOOL, 254 addresses, **0 leased**.
3. **Screenshot 05** — PC0 → Desktop → IP Configuration → DHCP:
   **"DHCP request successful."**, address 192.168.10.2.

   **Say:** *"This is the working baseline. DHCP genuinely worked."*

4. **Screenshot 06** — the fault, one line: `no service dhcp`.
5. **Screenshot 07** — the same PC panel: **"DHCP request failed."**

**Say:** *"Nothing else changed. The interface is still up. The pool is still
there. That is what makes this a good test — every obvious check still passes."*

---

## Act 2 — The evidence (≈1 min)

**Screenshot 09** is the primary evidence, both commands in one capture:

```
Router#show running-config | include dhcp
no service dhcp
ip dhcp pool TESTPOOL
Router#show ip dhcp pool

Pool TESTPOOL :
 Total addresses                : 254
 Leased addresses               : 1
 ...
```

**Say:** *"Note `Leased addresses : 1`. That is a trap — it is the stale lease
from before the fault. A junior engineer could read that as 'DHCP is working'."*

Mention that the text in `evidence/router_broken_state.txt` was transcribed from
this screenshot, and `screenshots/MANIFEST.md` records which image every block
came from.

---

## Act 3 — Rule checker, then AI (≈2 min)

In the app: **Diagnose** → the case picker already defaults to `PT-DHCP-001`.

1. Point at the green **Verified Packet Tracer capture** badge. Contrast it with
   a case like `C029`, which is badged **NOT reproducible in Packet Tracer**.

2. Click **▶ Run rule checks** *first*.

   > **Deterministic verdict:** `[critical] DHCP service appears to be globally
   > disabled on this device (`no service dhcp`).`

   **Say:** *"That is plain Python. No AI, no API key, no network. It would say
   the same thing offline."*

   Expand the findings. Exactly **one** violation. Point out what it did *not*
   flag: Fa0/1 and Vlan1 are administratively down in that same capture, and
   they are idle ports in their factory state, not the fault.

3. Click **🤖 Run AI diagnosis**. Walk through: root cause, OSI layer 7,
   confidence, the cited evidence, ✅ **evidence grounding check passed**, the
   next command, and the fix steps under *"RECOMMENDED only — NetSage AI has not
   applied, and cannot apply, anything to any device."*

4. If you are on the mock provider, read the **MOCK / TEST MODE** banner aloud.

   **Say:** *"This is a deterministic offline engine, not a language model.
   Every number it produces is labelled mock everywhere it appears."*

---

## Act 4 — The AI gets one wrong (≈2 min) · Case **C022**

The most important two minutes of the demo. Do not skip it.

1. **Diagnose** → pick `C022 · ACL · ACL applied in wrong direction`. Run it.

2. The assistant says: *"ACL 102 exists with the correct rules but has never been
   applied to the interface."* Confidence **high**. Grounding check **passed** —
   it quotes `Outgoing access list is not set`, which is a real line.

3. **Say:** *"Every automated signal says this is well-founded. It is still
   wrong — and the answer is on the line directly above the one it quoted:
   `Inbound access list is 102`. The ACL is applied. It is applied in the wrong
   direction, filtering what VLAN 30 clients send, and a client's opening SYN
   has no ACK bit so it never matches `established`. The assistant read half the
   output and stopped."*

   Point at the `(0 matches)` counter on the ACL entry too — nothing is matching
   `established`, which is the tell that no session can even start. Following
   the assistant's fix would add an outbound binding while leaving the harmful
   inbound one in place: two bindings, same outage.

4. **Human Review** tab. Expand the known-correct answer; the automated triage
   verdict reads INCORRECT. Note that triage is a keyword comparison, stored
   separately, never counted as human review.

5. Choose **Rejected** and submit with the reason box empty. The app refuses:
   *"A 'Rejected' decision must record why the AI diagnosis was wrong."*

6. Write the reason, e.g.
   > *ACL 102 is applied `out` on Gi0/0.30 rather than `in`, so it filters return
   > traffic instead of traffic entering the interface. The AI's fix would add a
   > second binding and change nothing.*

7. Record it. Show the decision history: append-only, attributable, reasoned.

---

## Act 5 — Human review at scale (≈1 min)

**Human Review → Review queue.**

**Say:** *"Ten diagnoses in this run needed correction. Each one is staged with a
written analysis of what went wrong — but staged is not reviewed. The tier is
`assistant-review`, and no human figure in this project counts it."*

Open one, read the analysis, tick the box, **Confirm as my decision**. Show that
it moves to `human` and leaves the queue.

**Say:** *"Now it counts. That distinction is the whole point of the
requirement."*

---

## Act 6 — Fix and verification (≈1½ min)

**Verification** page. Point at the three states across the top: **RECOMMENDED**,
**EXECUTED**, **VERIFIED**.

**Say:** *"NetSage only ever sets the first. The other two record what a person
did."*

Select `PT-DHCP-001`:

1. **Recommended fix** — `service dhcp` on Router0.
2. **Verification command** — `show running-config | include service dhcp`.
3. Now go to Packet Tracer and actually run it:
   ```
   enable
   configure terminal
    service dhcp
   end
   ```
4. On PC0 → Desktop → IP Configuration → DHCP: **"DHCP request successful."**
   Screenshot this — it is your proof.
5. Back in the app, set the fix state to **VERIFIED** and describe what you
   observed. Submit with the box empty first to show it is refused.

---

## Act 7 — Analytics and honesty (≈1 min)

**Analytics** page:

- Provenance breakdown: **1** verified, 27 reproducible, 5 synthetic.
- **AI first-pass agreement**, with the caption explaining it is agreement with
  the answer key, not with a human.
- **Human review outcome**, counted only from named humans.
- Rule-checker findings, and **control false positives: 0**.

Then open `dashboard/NetSage_AI_Dashboard.xlsx` → the **Notes** sheet.

**Say:** *"The earlier version of this workbook said 'AI vs Human Agreement'.
That was the wrong name for the metric — it compared the AI against the answer
key, not against a person. It now says AI First-Pass Agreement, and Human Review
Outcome is a separate number."*

Close on `docs/PACKET_TRACER.md`:

**Say:** *"One case here is a real capture. The other 32 were written, and each
one says which of the two it is. There are no `.pkt` files, because Packet
Tracer's format can't be written from outside the application — so we documented
that instead of faking it."*

---

## About the existing demo video

`demo/NetSage_AI_Demo.mp4` was recorded against an **earlier build** and does not
show this frontend. Do not present it as a demonstration of the current
application. This guide is written so the recording can be redone in one take;
delete or replace the old file before submitting.

## Run sheet

| # | Beat | Case | Time | What it proves |
| --- | --- | --- | --- | --- |
| 1 | Broken lab | PT-DHCP-001 | 1½ min | Real fault, real evidence, working baseline |
| 2 | Evidence | PT-DHCP-001 | 1 min | Transcribed from screenshots, traps and all |
| 3 | Rules then AI | PT-DHCP-001 | 2 min | Deterministic layer works alone; AI adds explanation |
| 4 | AI is wrong | C022 | 2 min | Confident, grounded, wrong — human catches it |
| 5 | Review queue | — | 1 min | Staged ≠ reviewed |
| 6 | Fix and verify | PT-DHCP-001 | 1½ min | RECOMMENDED / EXECUTED / VERIFIED are separate |
| 7 | Analytics | — | 1 min | Honest metrics, corrected terminology |

**Total: ~10 minutes.** For a 5-minute cut, run acts 1, 3, 4 and 6.

## Backup cases

- **C001** — VLAN not created. Rule checker and AI both nail it; two findings.
- **C012** — the synthetic twin of PT-DHCP-001 (`no service dhcp`). Useful for
  showing the same check firing on an authored case.
- **C007** — duplicate gateway IP, detected from ARP evidence.
- **C011** — the assistant *abstains*: "insufficient evidence", confidence low.
  Honest abstention is worth showing.
- **C023** — ACL ordering. The assistant proposes adding a permit that would sit
  below a blanket deny and change nothing. Another good human-catch.

## If something goes wrong live

- **Streamlit won't start** — `pip install -r requirements.txt`, then check you
  are running `streamlit run app/frontend/streamlit_app.py` from the project root.
- **A page errors** — every page runs standalone; reload it. The rule checker
  never depends on the AI stage.
- **No API key** — expected. Stay on the mock provider and say so; the app
  labels it, and the deterministic verdict is unaffected.
