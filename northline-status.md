# Northline Systems build: status through Day 25

Last updated: December 19, 2026. Next up: Day 26 (NL-126).

## Repo and workflow

- Repo: github.com/edmund-igweonu/northline-network-build (local clone at ~/northline-network-build on the Acer)
- Layout: notes/day-NN.md for write-ups, configs/*.txt for config captures (NL-HQ-R1, NL-BR-R1, NL-HQ-SW1, NL-ISP), screenshots/ for images linked from notes
- One feature, one ticket (NL-1XX), one commit per day. Commit message format: `NL-1XX: description`.
- Since Day 25, configs are pulled with `python3 scripts/backup_configs.py` from the repo root inside the venv (`source ~/venvs/northline/bin/activate`); it masks secrets itself. NL-ISP is not in the inventory and is still captured by hand.
- Every 7th day is a blind break-fix day, written up as an incident report.

## Gear

| Device | Hardware | Role |
|---|---|---|
| NL-HQ-R1 | Cisco 881 | HQ router, loopback 10.255.0.1 |
| NL-BR-R1 | Cisco 881 | Branch router, loopback 10.255.0.2 |
| NL-HQ-SW1 | Catalyst 2950 (IOS 12.1, no k9) | HQ switch, Telnet only |
| NL-BR-SW1 | TP-Link SG105E | Branch switch, limited management |
| NL-ISP | c2691 in GNS3 on the Acer | Simulated ISP, loopback 198.51.100.1 |
| Acer | Ubuntu laptop | NOC workstation and GNS3 host (enp1s0 plus two USB adapters) |
| MacBook | | Spare test host only |

## Addressing

- HQ: 10.10.x.x. VLAN 10 users, VLAN 20 servers, VLAN 99 management (HQ-R1 mgmt 10.10.99.1, HQ-SW1 mgmt 10.10.99.2, Acer 10.10.99.10)
- Branch: 10.20.x.x. VLAN 30 users, VLAN 99 management (BR-R1 10.20.99.1, BR-SW1 10.20.99.2), native VLAN 999 on the branch trunk
- Private WAN: VLAN 100, 172.16.0.0/30 on Fa3 of both routers (HQ .1, branch .2)
- ISP circuits: VLAN 901 ISP-HQ 203.0.113.0/30 (HQ-R1 Fa4 is .2) and VLAN 902 ISP-BR 203.0.113.4/30 (BR-R1 Fa4 is .6). Both run through the 2950 (Fa0/21, Fa0/22) and trunk to the Acer on Fa0/23. No SVIs on these VLANs.
- GRE/IPsec tunnel: 172.16.1.0/30 between the routers' ISP addresses

## Days completed

| Day | Ticket | Topic |
|---|---|---|
| 1 | NL-101 | Wipe and backup |
| 2 | NL-102 | Base config |
| 3 | NL-103 | SSH |
| 4 | NL-104 | VLANs |
| 5 | NL-105 | Trunk and inter-VLAN routing |
| 6 | NL-106 | DHCP (clock near the 2036 rollover broke leases; fixed with clock set in UTC) |
| 7 | NL-107 | Break-fix |
| 8 | NL-108 | Branch switch (SG105E) setup, platform limitations written up |
| 9 | NL-109 | Branch trunk, SVIs for VLANs 30 and 99, USERS DHCP pool |
| 10 | NL-110 | Private WAN link, loopbacks, static routes |
| 11 | NL-111 | Replaced statics with OSPF area 0 (passive LAN SVIs, point-to-point WAN) |
| 12 | NL-112 | ISP circuits through ISP VLANs on the 2950, c2691 ISP node in GNS3 |
| 13 | NL-113 | Default routes, NAT overload on both routers, conditional OSPF default; fixed HQ-SW1 access-mode ports |
| 14 | NL-114 | Break-fix: floating static default on BR-R1 lost to the OSPF default, and HQ-R1 NAT didn't cover Vlan100 |
| 15 | NL-115 | NTP from the ISP (stratum 3), NST/NDT time zones, local log timestamps |
| 16 | NL-116 | GRE tunnel between the sites (IP MTU 1476, MSS 1436) |
| 17 | NL-117 | IPsec on the tunnel plus MTU/MSS reduction |
| 18 | NL-118 | OSPF over the GRE/IPsec tunnel as a backup path |
| 19 | NL-119 | Port security on the 2950 Fa0/3 |
| 20 | NL-120 | IP SLA branch failover on BR-R1 (probe to 198.51.100.1 from Fa4, tracked default via 203.0.113.5, untracked /32 host route keeps the probe on Fa4, test target 203.0.113.1) |
| 21 | NL-121 | Break-fix: stale static route on HQ-R1 to 10.20.99.0/24 via 203.0.113.1 (AD 1) beat the OSPF route, so HQ traffic to branch management went to the ISP |
| 22 | NL-122 | Central syslog: rsyslog on the Acer (UDP 514, per-sender files in /var/log/northline/), both routers log to 10.10.99.10 from Loopback0 at informational, 51200-byte local buffer, config change logging (archive log config, hidekeys), SSH login success/failure logging |
| 23 | NL-123 | SNMPv3 read-only polling from the Acer: view NL-SNMP (system, interfaces), group, user noc-poller (SHA); routers authPriv with AES128 and ACL SNMP-ACER, HQ-SW1 authNoPriv only (no priv on the non-k9 12.1 image, numbered ACL 1 only) |
| 24 | NL-124 | Management lockdown: standard ACL NOC-MGMT (permit Acer 10.10.99.10, deny any log) as access-class in on vty 0-15 on HQ-R1, BR-R1 (SSH) and HQ-SW1 (Telnet; the 2950 accepted a named standard list here). Refusals counted on all three and logged to the Acer from the routers (IPACCESSLOGNP); failed login tested with a wrong password from the Acer. TACACS+ deferred |
| 25 | NL-125 | Config backup script: Python/Netmiko on the Acer (scripts/backup_configs.py, scripts/inventory.csv, requirements.txt). Pulls running config from HQ-R1, BR-R1 (SSH) and HQ-SW1 (Telnet) into configs/, masks secrets, drops volatile lines, per-device failure handling, exit 1 on any failure, never commits. Paramiko pinned below 5 because the 881s only offer SHA1 key exchange. Run inside the venv (source ~/venvs/northline/bin/activate) |

## Coming up

- Day 26: Port mirroring (may need a second USB Ethernet adapter on the Acer)
- After Day 30: NOC operations phase, running and monitoring the network instead of building it

## Open items and known issues

- NTP fix done (Dec 12): the ISP node now syncs from the Acer instead of acting as its own master clock
- Day 15 follow-ups: BR-R1 reload test with sync timing, plus log lines from NL-HQ-R1 and NL-HQ-SW1
- LibreNMS finding: the Acer (10.10.99.10) leaks traffic to old lab addresses through HQ-R1's default route without NAT. Candidate for a later ticket.
- CDP duplex mismatch on HQ-SW1 Fa0/23 toward the ISP (ISP Fa0/0 at half duplex)
- The SG105E's management plane isn't isolated by VLAN (it leased an address in VLAN 30 on Day 9)
- Fate-sharing compromise: the branch's internet path runs through the HQ switch, because of the ISP VLAN design
- The Day 14 entry in the plan doc still describes an OSPF fault and needs updating
- All lab gear moves to Calgary in January 2027
- Day 19 follow-ups: HQ-SW1 time zone, log timestamps and NTP client (with the NTP fix); retest the violation counter; reload test for sticky MAC; park unused HQ-SW1 ports in a parking VLAN and decide the port security rollout policy
- Clock: HQ-R1 DHCP lease expiry showed Mar 01 2002 on Dec 6. Both routers showed correct NST time on Day 22 after the NTP fix
- Day 20 follow-ups: tune failover timing, test from a real VLAN 30 host, TCP session test for NAT behaviour on recovery
- IOS 15.7 on the 881 keeps a tracked and an untracked default as two separate routes; check running config for duplicate statics
- HQ-R1 Vlan100 has been found admin down twice (Day 20 and Day 21), cause unknown
- Day 21: HQ-R1 Vlan100 was missing ip nat inside and the NAT ACL did not list 10.20.0.0/16. Unconfirmed whether this was already the case before Day 21. Compare against the last config capture
- Day 21: 10.20.99.2 is not actually configured on the SG105E. Find the switch's real management address and record it, then correct the addressing section
- Origin of the Day 21 static route is unknown. Consider a shift-start check of static routes and interface state, and a diff against the last saved config
- Day 22 follow-ups: add NL-HQ-SW1 as a syslog sender (confirm its management address first); log rotation for /var/log/northline; routers run about 1 s behind the Acer despite NTP; Acer had a stale /etc/rsyslog.d/10-remote.conf (moved to /root/10-remote.conf.bak)
- Acer: a Docker container (172.18.0.2) pings 8.8.8.8 several times a second, and the Acer pings 10.20.50.1 and 10.10.30.1 (not Northline subnets). Probably old LibreNMS polling; ties in with the LibreNMS leak item above
- Day 23 follow-ups: Fa3 vs Vlan100 input counter gap on BR-R1 (about 8,600 octets unexplained, one ifOutOctets reading did not fit); Vlan99 +12,840 during the ping test unexplained; HQ-SW1 SNMP refusal test not done; SG105E real management address still unfound
- Day 24 follow-ups: both routers boot with a Feb 6 2036 date and log with it for 20+ minutes until NTP syncs (the Acer's receive timestamp is the reliable one); measure sync time after power-on. The 881s offer only SHA1 key exchange, which current macOS OpenSSH rejects by default; check for stronger SSH algorithms. Remove the unused type 7 line password on vty 0 4 of both routers (login local ignores it). TACACS+ against tac_plus on the Acer (stretch) not done. HQ-SW1 refusals show only in its counter until it becomes a syslog sender
- Day 25 follow-ups: repeat the HQ-SW1 failure test with sha256sum before and after; unexplained rewrite of all three config files at 11:07 on Dec 19 (no device change, nothing in shell history); running vs startup drift check (stretch); scheduled backups; Paramiko <5 pin is security debt tied to the 881s' SHA1-only SSH (IOS 15.x has no SHA2 key exchange; real fix is newer hardware)
