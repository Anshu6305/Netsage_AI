"""Show-output parsing."""
from app.rules.parsers import (parse_ip_interface_brief, parse_show_output,
                               parse_vlan_brief, _expand_vlan_list, _norm_if)


def test_normalise_interface_names():
    assert _norm_if("Gi0/1") == "GigabitEthernet0/1"
    assert _norm_if("fa0/5") == "FastEthernet0/5"
    assert _norm_if("GigabitEthernet0/0.10") == "GigabitEthernet0/0.10"


def test_expand_vlan_ranges():
    assert _expand_vlan_list("1,10,20") == [1, 10, 20]
    assert _expand_vlan_list("1-3,10") == [1, 2, 3, 10]


def test_parse_ip_interface_brief():
    body = ("Interface              IP-Address      OK? Method Status                Protocol\n"
            "GigabitEthernet0/0.10  192.168.10.1    YES manual administratively down down\n"
            "GigabitEthernet0/0.20  192.168.20.1    YES manual up                    up")
    ifaces = parse_ip_interface_brief("R1", body)
    assert len(ifaces) == 2
    assert ifaces[0].status == "administratively down"
    assert ifaces[1].ip == "192.168.20.1" and ifaces[1].status == "up"


def test_parse_vlan_brief_only_takes_real_vlans():
    body = ("VLAN Name                             Status    Ports\n"
            "---- -------------------------------- --------- ------\n"
            "1    default                          active    Fa0/1\n"
            "10   SALES                            active    Fa0/6")
    assert parse_vlan_brief("SW1", body) == [1, 10]


def test_parse_full_capture_infers_gateway_and_host_vlan():
    text = ("R1# show running-config interface gi0/0.10\n"
            "interface GigabitEthernet0/0.10\n"
            " encapsulation dot1Q 10\n"
            " ip address 192.168.10.1 255.255.255.0\n"
            "PC-A> show ip\n"
            "IP Address......................: 192.168.10.25\n"
            "Subnet Mask.....................: 255.255.255.0\n"
            "Default Gateway.................: 192.168.10.1")
    snap = parse_show_output(text)
    gw = [i for i in snap.interfaces if i.role == "gateway"]
    assert gw and gw[0].vlan == 10 and gw[0].mask == "255.255.255.0"
    assert snap.hosts[0].vlan == 10


def test_parser_tolerates_garbage():
    snap = parse_show_output("!!! not cisco output at all\n\x00\x01 ???")
    assert snap.interfaces == [] and snap.hosts == []


def test_parser_handles_empty_input():
    snap = parse_show_output("")
    assert snap.parsed_commands == []


def test_every_dataset_case_parses_at_least_one_command(cases):
    thin = []
    for c in cases:
        snap = parse_show_output(c["show_output"])
        if not snap.parsed_commands:
            thin.append(c["case_id"])
    assert not thin, f"no recognised show command in: {thin}"
