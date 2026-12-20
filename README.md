# Northline Systems: a two-site network built and run on real Cisco gear

A 30-day build of a small enterprise network for a fictional company, Northline Systems, with a head office (HQ) and one branch. It runs on real Cisco and TP-Link hardware, with the ISP simulated in GNS3. Each day is worked as a ticket (NL-1xx) with predictions, verification and a write-up of what went wrong. Every 7th day is a blind break-fix: a fault is planted without me knowing what it is, and I work it as an incident.

**Status:** Day 25 of 30 done. Next up: port mirroring, a fourth blind break-fix on Day 28, then a NOC operations phase where I run and monitor the network instead of building it.

## What this shows

- **Troubleshooting under real conditions:** three blind incidents so far, each written up with impact, detection, root cause and fix ([Day 7](notes/day-07.md), [Day 14](notes/day-14.md), [Day 21](notes/day-21.md))
- **Change discipline:** one ticket per change, predictions before verification, config captures after every day
- **WAN design and failover:** OSPF over a private WAN, a GRE/IPsec tunnel between the ISP circuits as the backup path, and IP SLA tracking that moves the branch default route when its ISP path dies
- **Monitoring and management:** central syslog, SNMPv3 polling, and vty access locked to the NOC workstation with refusals logged ([Days 22 to 24](notes/day-22.md))
- **Automation:** a Python/Netmiko script that pulls running configs from all three Cisco devices, masks secrets and fails loudly per device ([Day 25](notes/day-25.md))
- **Working within hardware limits:** an IOS 12.1 switch with no SSH and a web-managed TP-Link at the branch, with the limitations written up rather than hidden

## Topology

```
  HQ                                                         Branch

  NL-HQ-SW1 Fa0/1 ==trunk 10,20,99==  Fa0 NL-HQ-R1 Fa3 --VLAN 100 WAN-- Fa3 NL-BR-R1 Fa0  ==trunk 30,99== port 1 NL-BR-SW1
                                          Fa4                                Fa4
                                           |                                  |
  NL-HQ-SW1 Fa0/21 (VLAN 901) -------------+                                  |
  NL-HQ-SW1 Fa0/22 (VLAN 902) ------------------------------------------------+
  NL-HQ-SW1 Fa0/23 ==trunk 901,902== Acer USB adapter -- GNS3 ISP (c2691)
  NL-HQ-SW1 Fa0/24 (VLAN 99) ------- Acer enp1s0 (NOC mgmt)
```

## Devices

| Device | Hardware | Role |
|--------|----------|------|
| NL-HQ-R1 | Cisco 881 | HQ router: inter-VLAN routing, DHCP, OSPF, HQ ISP circuit |
| NL-HQ-SW1 | Cisco Catalyst 2950 | HQ access switch, also carries both ISP VLANs to the Acer |
| NL-BR-R1 | Cisco 881 | Branch router: inter-VLAN routing, DHCP, OSPF, branch ISP circuit |
| NL-BR-SW1 | TP-Link TL-SG105E | Branch access switch (web managed) |
| ISP | Cisco c2691 (Dynamips in GNS3) | Simulated ISP for both sites |

## Addressing

| Site | VLAN | Name | Subnet | Gateway |
|------|------|------|--------|---------|
| HQ | 10 | USERS | 10.10.10.0/24 | 10.10.10.1 |
| HQ | 20 | SERVERS | 10.10.20.0/24 | 10.10.20.1 |
| HQ | 99 | MGMT | 10.10.99.0/24 | 10.10.99.1 (NL-HQ-SW1 is .2) |
| Branch | 30 | USERS | 10.20.30.0/24 | 10.20.30.1 |
| Branch | 99 | MGMT | 10.20.99.0/24 | 10.20.99.1 |
| Both | 999 | PARKING | none | Native VLAN on trunks and unused ports |

| Link | Subnet | Addresses |
|------|--------|-----------|
| HQ to branch WAN (VLAN 100) | 172.16.0.0/30 | NL-HQ-R1 .1, NL-BR-R1 .2 |
| HQ ISP circuit (VLAN 901) | 203.0.113.0/30 | ISP .1, NL-HQ-R1 .2 |
| Branch ISP circuit (VLAN 902) | 203.0.113.4/30 | ISP .5, NL-BR-R1 .6 |
| Loopbacks / OSPF router IDs | /32 | NL-HQ-R1 10.255.0.1, NL-BR-R1 10.255.0.2 |
| Simulated internet | 198.51.100.1/32 | ISP Loopback0 |

DHCP pools on each router exclude .1 to .20 for gateways and static devices. OSPF runs in area 0 between the two routers over VLAN 100, with the LAN SVIs, loopbacks and Fa4 passive.

## Design notes

- Fate-sharing: the branch's ISP circuit physically runs through NL-HQ-SW1 at HQ, so if that switch fails both sites lose internet at the same time. A real branch would have its own local circuit. I accepted this as a lab compromise to save cables and Acer NICs.
- Management and the ISP trunk use separate links on the Acer (VLAN 99 on Fa0/24, ISP VLANs on Fa0/23 to the USB adapter), so changes to the ISP trunk can't cut off my management session.
- The TL-SG105E's management page answers from every port regardless of VLAN membership (Days 8 and 9). It's mitigated with a strong password for now.

## Daily notes

| Day | Ticket | Topic |
|-----|--------|-------|
| [1](notes/day-01.md) | NL-101 | Wipe gear and create repo |
| [2](notes/day-02.md) | NL-102 | Base config and passwords on all Cisco devices |
| [3](notes/day-03.md) | NL-103 | SSH only with local admin |
| [4](notes/day-04.md) | NL-104 | HQ VLANs and access ports on NL-HQ-SW1 |
| [5](notes/day-05.md) | NL-105 | Trunk to NL-HQ-R1 and inter-VLAN routing |
| [6](notes/day-06.md) | NL-106 | DHCP for HQ users and servers |
| [7](notes/day-07.md) | NL-107 | **Incident:** VLAN 10 DHCP pool exhausted by an unauthorized exclusion |
| [8](notes/day-08.md) | NL-108 | Branch VLANs and tagged uplink on NL-BR-SW1 |
| [9](notes/day-09.md) | NL-109 | Branch trunk, SVIs and DHCP on NL-BR-R1 |
| [10](notes/day-10.md) | NL-110 | Private WAN link and static routes |
| [11](notes/day-11.md) | NL-111 | Replace static routes with OSPF area 0 |
| [12](notes/day-12.md) | NL-112 | ISP circuits in GNS3 via VLANs 901 and 902 |
| [13](notes/day-13.md) | NL-113 | Default routes, NAT overload and a conditional OSPF default |
| [14](notes/day-14.md) | NL-114 | **Incident:** floating static default lost to the OSPF default, and a NAT gap on HQ-R1 |
| [15](notes/day-15.md) | NL-115 | NTP from the ISP, time zones and log timestamps |
| [16](notes/day-16.md) | NL-116 | GRE tunnel between the sites (IP MTU and TCP MSS tuning) |
| [17](notes/day-17.md) | NL-117 | IPsec on the GRE tunnel |
| [18](notes/day-18.md) | NL-118 | OSPF over the tunnel as a backup path |
| [19](notes/day-19.md) | NL-119 | Port security on NL-HQ-SW1 |
| [20](notes/day-20.md) | NL-120 | IP SLA branch failover on NL-BR-R1 |
| [21](notes/day-21.md) | NL-121 | **Incident:** stale static route sent HQ traffic for branch management to the ISP |
| [22](notes/day-22.md) | NL-122 | Central syslog to the NOC workstation |
| [23](notes/day-23.md) | NL-123 | SNMPv3 read-only polling from the NOC workstation |
| [24](notes/day-24.md) | NL-124 | Management lockdown: vty access limited to the NOC workstation |
| [25](notes/day-25.md) | NL-125 | Config backup script (Python and Netmiko) |

## Configs

Running configs are in [configs/](configs/), with passwords and secrets removed. Since Day 25 they are pulled by [scripts/backup_configs.py](scripts/backup_configs.py) using the device list in [scripts/inventory.csv](scripts/inventory.csv); the ISP node is still captured by hand. NL-BR-SW1.cfg is the TP-Link binary backup and can only be read by restoring it to the switch. Its VLAN and PVID tables are written out in the [Day 8 notes](notes/day-08.md).

## Earlier work

This build replaces my [hybrid-physical-virtual-lab](https://github.com/edmund-igweonu/hybrid-physical-virtual-lab), about two dozen topic labs on the same hardware, including an MPLS carrier and a NOC monitoring stack.
