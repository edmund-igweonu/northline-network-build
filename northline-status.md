# Northline Systems build: status through Day 27

Last updated: December 22, 2026. Next up: Day 28 (NL-128), break-fix.

## Repo and workflow

- Repo: github.com/edmund-igweonu/northline-network-build (local clone at ~/northline-network-build on the Acer)
- Layout: notes/day-NN.md for write-ups, configs/*.txt for config captures (NL-HQ-R1, NL-BR-R1, NL-HQ-SW1, NL-ISP), screenshots/ for images linked from notes
- One feature, one ticket (NL-1XX), one commit per day. Commit message format: `NL-1XX: description`. No GitHub issues, no "Closes" line, no Claude co-author.
- Since Day 25, configs are pulled with `python3 scripts/backup_configs.py` from the repo root inside the venv (`source ~/venvs/northline/bin/activate`); it masks secrets itself. NL-ISP is not in the inventory and is still captured by hand.
- Every 7th day is a blind break-fix day, written up as an incident report.
- The 30-day plan lives in a Claude Doc: https://claude.ai/artifact/LY7RWYNqmi2jZrCcHcF1D2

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

Device login username is `admin`.

## Addressing

- HQ: 10.10.x.x. VLAN 10 users, VLAN 20 servers, VLAN 99 management (HQ-R1 mgmt 10.10.99.1, HQ-SW1 mgmt 10.10.99.2 confirmed by Eddy Dec 14, Acer 10.10.99.10)
- Branch: 10.20.x.x. VLAN 30 users, VLAN 99 management (BR-R1 10.20.99.1, BR-SW1 10.20.99.2 static, DHCP off, gateway 10.20.99.1, MAC 18:69:45:42:20:75, set and verified Dec 21), native VLAN 999 on the branch trunk
- Private WAN: VLAN 100, 172.16.0.0/30 on Fa3 of both routers (HQ .1, branch .2)
- ISP circuits: VLAN 901 ISP-HQ 203.0.113.0/30 (HQ-R1 Fa4 is .2) and VLAN 902 ISP-BR 203.0.113.4/30 (BR-R1 Fa4 is .6). Both run through the 2950 (Fa0/21, Fa0/22) and trunk to the Acer on Fa0/23. No SVIs on these VLANs.
- ISP to Acer NTP link: 192.0.2.0/30 on the ISP node's Fa0/1
- HQ public block (stand-in): 203.0.113.128/25, HQ-R1 Loopback1 is 203.0.113.129, advertised to the ISP by BGP
- BGP: HQ-R1 AS 64510, NL-ISP AS 64500, eBGP over 203.0.113.0/30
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
| 26 | NL-126 | Port mirroring: local SPAN session 1 on HQ-SW1, source Fa0/1 (HQ-R1 LAN trunk, both directions), destination Fa0/2 (description SPAN to Acer capture) to Acer USB adapter enx9c69d392e20c (unmanaged, no IP, IPv6 off). tcpdump capture showed ICMP, SNMPv3 and SSH; copies arrive untagged (encapsulation native), ingress disabled. Session survived a switch reload |
| 27 | NL-127 | eBGP between HQ-R1 (AS 64510) and NL-ISP (AS 64500). ISP sends a default (default-originate) and 198.51.100.1/32; HQ sends only 203.0.113.128/25. Prefix lists in both directions on both routers. HQ-R1's static default removed, so its default is now BGP (AD 20). Outage test (ISP Fa0/0.901 shut, HQ-R1 Fa4 still up): session dropped on hold time after about 129 s, HQ-R1 fell back to BR-R1's OSPF default, HQ pings failed, branch kept internet |

## Coming up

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
- SG105E management fixed Dec 21: its address had been lost (not 192.168.0.1, nothing in VLAN 30 or 99, no DHCP binding on BR-R1), so it was factory reset, the Day 8 VLANs rebuilt, and 10.20.99.2/24 set statically with DHCP off. Pings from BR-R1 and the Acer (TTL 62, routed through HQ) succeed. Management still answers in every VLAN (Easy Smart limitation). VLAN 1 emptied of all ports the same day (no untagged leak up the trunk); switch still reachable at 10.20.99.2. Easy Smart has no SSH, SNMP or syslog, so it is ping-monitored and backed up by hand only
- Origin of the Day 21 static route is unknown. Consider a shift-start check of static routes and interface state, and a diff against the last saved config
- Day 22 follow-ups: add NL-HQ-SW1 as a syslog sender (confirm its management address first); log rotation for /var/log/northline; routers run about 1 s behind the Acer despite NTP; Acer had a stale /etc/rsyslog.d/10-remote.conf (moved to /root/10-remote.conf.bak)
- Acer: a Docker container (172.18.0.2) pings 8.8.8.8 several times a second, and the Acer pings 10.20.50.1 and 10.10.30.1 (not Northline subnets). Probably old LibreNMS polling; ties in with the LibreNMS leak item above
- Day 23 follow-ups: Fa3 vs Vlan100 input counter gap on BR-R1 (about 8,600 octets unexplained, one ifOutOctets reading did not fit); Vlan99 +12,840 during the ping test unexplained; HQ-SW1 SNMP refusal test not done; SNMP passwords from snmpget commands remain in Acer shell history; SG105E address resolved Dec 21
- Day 24 follow-ups: both routers boot with a Feb 6 2036 date and log with it for 20+ minutes until NTP syncs (the Acer's receive timestamp is the reliable one); measure sync time after power-on. The 881s offer only SHA1 key exchange, which current macOS OpenSSH rejects by default; check for stronger SSH algorithms. Remove the unused type 7 line password on vty 0 4 of both routers (login local ignores it). TACACS+ against tac_plus on the Acer (stretch) not done. HQ-SW1 refusals show only in its counter until it becomes a syslog sender
- Day 25 follow-ups: repeat the HQ-SW1 failure test with sha256sum before and after; unexplained rewrite of all three config files at 11:07 on Dec 19 (no device change, nothing in shell history); running vs startup drift check (stretch); scheduled backups; Paramiko <5 pin is security debt tied to the 881s' SHA1-only SSH (IOS 15.x has no SHA2 key exchange; real fix is newer hardware)
- Day 26 follow-ups: NAT before/after capture by mirroring HQ-R1's ISP port (stretch, not done); real VLAN 10 host test needs another USB adapter (MacBook's adapter is now the Acer capture adapter); the capture proves the Acer still pings and SNMP-polls 10.20.50.1 and 10.10.30.1 (likely old LibreNMS); net-snmp on the Acer has no MIB names loaded (use numeric OIDs); BR-R1 advertises TCP MSS 536 to the Acer (non-connected destination) vs 1460 from HQ-R1
- Day 27 follow-ups: HQ has no working internet backup through the branch. HQ-R1 does install BR-R1's OSPF default, but BR-R1 has only Vlan30 as NAT inside (Vlan100 is not), and it is unchecked whether its NAT-INSIDE ACL permits the HQ subnets. Shorter BGP timers or BFD for faster failure detection. BGP session password (stretch, not done); scripts/backup_configs.py does not mask BGP neighbor passwords, so add a pattern before setting one. HQ-R1 rollback line if BGP is ever removed: ip route 0.0.0.0 0.0.0.0 203.0.113.1
