# Expected result — PT-DHCP-001

## Expected diagnosis

DHCP service is globally disabled on the router (`no service dhcp`), so the router will not answer DHCP DISCOVER even though the pool TESTPOOL is present and correctly configured.

- **OSI layer:** Layer 7
- **Severity:** Critical
- **Concept:** DHCP service globally disabled

## Next diagnostic command

```
show ip dhcp server statistics
```

## Recommended fix

> A recommendation. NetSage AI never applies configuration; a human runs this.

Router0: configure terminal -> service dhcp -> end

## Verification

```
show running-config | include service dhcp
```

**A successful fix looks like:** The line 'no service dhcp' is gone from the running configuration, and PC0's Desktop > IP Configuration > DHCP now reports 'DHCP request successful.' with an address in 192.168.10.0/24 and gateway 192.168.10.1.
