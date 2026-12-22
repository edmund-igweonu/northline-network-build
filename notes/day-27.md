# Day 27: eBGP between HQ and the ISP Ticket NL-127

## Rollback
- Rollback if BGP default is not present in HQ-R1's table within a minute of removing the static.
- Reconfigure static default route through ISP and ping ISP address.
- ip route 0.0.0.0 0.0.0.0 203.0.113.1
- Confirm by checking show ip route 0.0.0.0 and seeing "static".
- Remove BGP process and prefix lists from both routers and Lo1 from HQ-R1 once service is restored. 

## Predictions
- While the static default and the BGP default both exist, which one does HQ-R1 install, and why? With both existing on the router, HQ-R1 will choose the static route over BGP default because of lower AD value wins. (Correct)
Result:
Before removing default static route.
```
NL-HQ-R1#sh ip route 0.0.0.0
Routing entry for 0.0.0.0/0, supernet
  Known via "static", distance 1, metric 0, candidate default path
  Routing Descriptor Blocks:
  * 203.0.113.1
      Route metric is 0, traffic share count is 1
```
After 
```
NL-HQ-R1(config)#do sh ip route 0.0.0.0
Routing entry for 0.0.0.0/0, supernet
  Known via "bgp 64510", distance 20, metric 0, candidate default path
  Tag 64500, type external
  Last update from 203.0.113.1 00:00:26 ago
  Routing Descriptor Blocks:
  * 203.0.113.1, from 203.0.113.1, 00:00:26 ago
      Route metric is 0, traffic share count is 1
      AS Hops 1
      Route tag 64500
      MPLS label: none
```

- You shut only the ISP node's HQ-facing interface, and HQ-R1's Fa4 stays up. Roughly how long until HQ-R1 drops the BGP default, and what decides that time? Not sure. Guessing roughly 240 seconds, i.e, 180 seconds hold time and 60 seconds keepalive interval before HQ-R1 concludes ISP is no longer reachable. (Right timer, wrong sum)

Result: About 129 seconds. Hold time starts since the last keepalive was received. 14:30:23 UTC is 11:00:23 NST, and the drop was at 11:02:32.
```
ISP
Dec 22 14:30:23.736: %BGP-5-ADJCHANGE: neighbor 203.0.113.2 Down Interface flap
ISP(config-subif)#do sh clock
14:38:46.857 UTC Tue Dec 22 2026
```
```
HQ-R1
Dec 22 11:02:32.682 NST: %BGP-3-NOTIFICATION: sent to neighbor 203.0.113.1 4/0 (hold time expired) 0 bytes 
Dec 22 11:02:32.682 NST: %BGP-5-NBR_RESET: Neighbor 203.0.113.1 reset (BGP Notification sent)
Dec 22 11:02:32.682 NST: %BGP-5-ADJCHANGE: neighbor 203.0.113.1 Down BGP Notification sent
Dec 22 11:02:32.682 NST: %BGP_SESSION-5-ADJCHANGE: neighbor 203.0.113.1 IPv4 Unicast topology base removed from session  BGP Notification sent
NL-HQ-R1#sh clock
11:08:39.911 NST Tue Dec 22 2026
```
- From /var/log/northline/10.255.0.1.log on the Acer:
```
2026-12-22T11:02:33.765764-03:30 10.255.0.1 239: Dec 22 11:02:32.682 NST: %BGP-5-ADJCHANGE: neighbor 203.0.113.1 Down BGP Notification sent
```

- Once it drops, what happens to the default HQ gives BR-R1 through OSPF, and do branch users lose internet? The default route branch gets through OSPF will be lost but the branch users will not lose internet since they have a primary route directly to the ISP via 203.0.113.4/30 circuit. (First answer: branch users would also lose internet. Revised before testing, and the revised answer was correct.)

Result: Branch could still reach ISP via its dedicated primary path. Pings to 198.51.100.1 sourced from Vlan30 were successful and translated.
```
NL-BR-R1#ping 198.51.100.1 source 10.20.30.1
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 198.51.100.1, timeout is 2 seconds:
Packet sent with a source address of 10.20.30.1 
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 28/32/36 ms
NL-BR-R1#sh ip nat tra
NL-BR-R1#sh ip nat translations 
Pro Inside global         Inside local          Outside local         Outside global
icmp 203.0.113.6:1574     10.20.30.1:1574       198.51.100.1:1574     198.51.100.1:1574
```

## What I built
- Configured HQ-R1 (AS 64510) and NL-ISP (AS 64500) to form an eBGP session over the 203.0.113.0/30 circuit.
- Configured NL-ISP to advertise only a default route (default-originate) and its Loopback0, 198.51.100.1/32 (network statement), to HQ-R1.
- Created Loopback1 (203.0.113.129/25) on HQ-R1 to stand in for Northline's public address block, and advertised 203.0.113.128/25 with a network statement.
- Applied prefix lists on HQ-R1 in both directions: ISP-OUT permits only the public block, and ISP-IN permits only the default route and 198.51.100.1/32.
- Applied matching prefix lists on NL-ISP as a second check: NL-HQ-OUT and NL-HQ-IN.
- Removed the static default route on HQ-R1 once the BGP session was up and the BGP default had been learned.

## How I verified it
- Verified the bgp prefixes and summary on NL-ISP and NL-HQ-R1 using show ip bgp summary on both routers. 
```
ISP#sh ip bgp summary 
BGP router identifier 198.51.100.1, local AS number 64500
BGP table version is 7, main routing table version 7
2 network entries using 240 bytes of memory
2 path entries using 104 bytes of memory
3/2 BGP path/bestpath attribute entries using 372 bytes of memory
1 BGP AS-PATH entries using 24 bytes of memory
0 BGP route-map cache entries using 0 bytes of memory
0 BGP filter-list cache entries using 0 bytes of memory
Bitfield cache entries: current 1 (at peak 2) using 32 bytes of memory
BGP using 772 total bytes of memory
BGP activity 4/2 prefixes, 4/2 paths, scan interval 60 secs

Neighbor        V    AS MsgRcvd MsgSent   TblVer  InQ OutQ Up/Down  State/PfxRcd
203.0.113.2     4 64510     145     140        7    0    0 00:27:34        1
```
```
NL-HQ-R1#sh ip bgp summary 
BGP router identifier 10.255.0.1, local AS number 64510
BGP table version is 12, main routing table version 12
3 network entries using 432 bytes of memory
3 path entries using 264 bytes of memory
2/2 BGP path/bestpath attribute entries using 320 bytes of memory
1 BGP AS-PATH entries using 24 bytes of memory
0 BGP route-map cache entries using 0 bytes of memory
0 BGP filter-list cache entries using 0 bytes of memory
BGP using 1040 total bytes of memory
BGP activity 7/4 prefixes, 7/4 paths, scan interval 60 secs

Neighbor        V           AS MsgRcvd MsgSent   TblVer  InQ OutQ Up/Down  State/PfxRcd
203.0.113.1     4        64500      32      34       12    0    0 00:26:46        2
```

- Verified BGP routing tables on ISP and HQ-R1 using show ip bgp.
```
ISP#sh ip bgp
BGP table version is 7, local router ID is 198.51.100.1
Status codes: s suppressed, d damped, h history, * valid, > best, i - internal,
              r RIB-failure, S Stale
Origin codes: i - IGP, e - EGP, ? - incomplete

   Network          Next Hop            Metric LocPrf Weight Path
*> 198.51.100.1/32  0.0.0.0                  0         32768 i
*> 203.0.113.128/25 203.0.113.2              0             0 64510 i
```
```
NL-HQ-R1#sh ip bgp
BGP table version is 12, local router ID is 10.255.0.1
Status codes: s suppressed, d damped, h history, * valid, > best, i - internal, 
              r RIB-failure, S Stale, m multipath, b backup-path, f RT-Filter, 
              x best-external, a additional-path, c RIB-compressed, 
              t secondary path, 
Origin codes: i - IGP, e - EGP, ? - incomplete
RPKI validation codes: V valid, I invalid, N Not found

     Network          Next Hop            Metric LocPrf Weight Path
 *>   0.0.0.0          203.0.113.1              0             0 64500 i
 *>   198.51.100.1/32  203.0.113.1              0             0 64500 i
 *>   203.0.113.128/25 0.0.0.0                  0         32768 i
```

- Confirmed pings from ISP to Loopback1 on HQ-R1 were successful.
```
ISP#ping 203.0.113.129 

Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 203.0.113.129, timeout is 2 seconds:
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 4/25/32 ms
```

- Before removing the default static route on HQ-R1, the BGP default was learned from ISP but IOS still preferred the static route with lowest AD.
```
NL-HQ-R1#sh ip bgp
BGP table version is 4, local router ID is 10.255.0.1
Status codes: s suppressed, d damped, h history, * valid, > best, i - internal, 
              r RIB-failure, S Stale, m multipath, b backup-path, f RT-Filter, 
              x best-external, a additional-path, c RIB-compressed, 
              t secondary path, 
Origin codes: i - IGP, e - EGP, ? - incomplete
RPKI validation codes: V valid, I invalid, N Not found

     Network          Next Hop            Metric LocPrf Weight Path
 r>   0.0.0.0          203.0.113.1              0             0 64500 i
 *>   198.51.100.1/32  203.0.113.1              0             0 64500 i
 *>   203.0.113.128/25 0.0.0.0                  0         32768 i
```
```
NL-HQ-R1#sh ip route 0.0.0.0
Routing entry for 0.0.0.0/0, supernet
  Known via "static", distance 1, metric 0, candidate default path
  Routing Descriptor Blocks:
  * 203.0.113.1
      Route metric is 0, traffic share count is 1
NL-HQ-R1#
```

- After removing the default static route, the BGP route was installed in routing table. 
```
NL-HQ-R1(config)#no ip route 0.0.0.0 0.0.0.0 203.0.113.1
NL-HQ-R1(config)#do sh ip bgp
BGP table version is 4, local router ID is 10.255.0.1
Status codes: s suppressed, d damped, h history, * valid, > best, i - internal, 
              r RIB-failure, S Stale, m multipath, b backup-path, f RT-Filter, 
              x best-external, a additional-path, c RIB-compressed, 
              t secondary path, 
Origin codes: i - IGP, e - EGP, ? - incomplete
RPKI validation codes: V valid, I invalid, N Not found

     Network          Next Hop            Metric LocPrf Weight Path
 *>   0.0.0.0          203.0.113.1              0             0 64500 i
 *>   198.51.100.1/32  203.0.113.1              0             0 64500 i
 *>   203.0.113.128/25 0.0.0.0                  0         32768 i
NL-HQ-R1(config)#do sh ip route 0.0.0.0
Routing entry for 0.0.0.0/0, supernet
  Known via "bgp 64510", distance 20, metric 0, candidate default path
  Tag 64500, type external
  Last update from 203.0.113.1 00:00:26 ago
  Routing Descriptor Blocks:
  * 203.0.113.1, from 203.0.113.1, 00:00:26 ago
      Route metric is 0, traffic share count is 1
      AS Hops 1
      Route tag 64500
      MPLS label: none
```

- Verified the inside local addresses were translated to the public facing inside global ip address on HQ-R1.
```
NL-HQ-R1#ping 198.51.100.1 source 10.10.10.1
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 198.51.100.1, timeout is 2 seconds:
Packet sent with a source address of 10.10.10.1 
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 20/28/32 ms
NL-HQ-R1#sh ip nat trans
Pro Inside global         Inside local          Outside local         Outside global
icmp 203.0.113.2:0        10.10.10.1:0          198.51.100.1:0        198.51.100.1:0
NL-HQ-R1#
```

- Tested failover with ISP's Fa0/0.901 subint down, the OSPF default route via Vlan100 injected by BR-R1 took over. 
```
NL-HQ-R1#sh ip bgp          
BGP table version is 6, local router ID is 10.255.0.1
Status codes: s suppressed, d damped, h history, * valid, > best, i - internal, 
              r RIB-failure, S Stale, m multipath, b backup-path, f RT-Filter, 
              x best-external, a additional-path, c RIB-compressed, 
              t secondary path, 
Origin codes: i - IGP, e - EGP, ? - incomplete
RPKI validation codes: V valid, I invalid, N Not found

     Network          Next Hop            Metric LocPrf Weight Path
 *>   203.0.113.128/25 0.0.0.0                  0         32768 i
NL-HQ-R1#sh ip route 0.0.0.0
Routing entry for 0.0.0.0/0, supernet
  Known via "ospf 1", distance 110, metric 1, candidate default path
  Tag 1, type extern 2, forward metric 10
  Last update from 172.16.0.2 on Vlan100, 00:00:36 ago
  Routing Descriptor Blocks:
  * 172.16.0.2, from 10.255.0.2, 00:00:36 ago, via Vlan100
      Route metric is 1, traffic share count is 1
      Route tag 1
```

- Pings to 198.51.100.1 sourced from Vlan10 on HQ-R1 fails, confirmed Fa4 was up/up. 
```
NL-HQ-R1#ping 198.51.100.1 source 10.10.10.1
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 198.51.100.1, timeout is 2 seconds:
Packet sent with a source address of 10.10.10.1 
.....
Success rate is 0 percent (0/5)

FastEthernet4              203.0.113.2     YES NVRAM  up                    up          
```

- With Fa0/0.901 subint down on ISP node, BR-R1 also lost the default route via HQ-R1.
```
NL-BR-R1#sh ip ospf database external 

            OSPF Router with ID (10.255.0.2) (Process ID 1)

		Type-5 AS External Link States

  LS age: 624
  Options: (No TOS-capability, DC, Upward)
  LS Type: AS External Link
  Link State ID: 0.0.0.0 (External Network Number )
  Advertising Router: 10.255.0.2
  LS Seq Number: 80000004
  Checksum: 0xCED4
  Length: 36
  Network Mask: /0
	Metric Type: 2 (Larger than any link state path)
	MTID: 0 
	Metric: 1 
	Forward Address: 0.0.0.0
	External Route Tag: 1
```

- After restoring the BGP session by reinstating Fa0/0.901 on ISP, HQ-R1's default returned to BGP. 
```
NL-HQ-R1#sh ip route 0.0.0.0
Routing entry for 0.0.0.0/0, supernet
  Known via "bgp 64510", distance 20, metric 0, candidate default path
  Tag 64500, type external
  Last update from 203.0.113.1 00:45:35 ago
  Routing Descriptor Blocks:
  * 203.0.113.1, from 203.0.113.1, 00:45:35 ago
      Route metric is 0, traffic share count is 1
      AS Hops 1
      Route tag 64500
      MPLS label: none
```

- BR-R1 OSPF neighbor adjacency on interfaces Tunnel0 and Vlan100 were back FULL.
```
NL-BR-R1#sh ip ospf nei

Neighbor ID     Pri   State           Dead Time   Address         Interface
10.255.0.1        0   FULL/  -        00:00:36    172.16.1.1      Tunnel0
10.255.0.1        0   FULL/  -        00:00:33    172.16.0.1      Vlan100
```

## What went wrong
- I initially used a 192.0.2.0/24 for HQ-R1's Lo1 but 192.0.2.1/30 was already assigned on ISP as NTP circuit with the Acer.
- Configured BGP on ISP and HQ-R1 with session up and prefix lists attached but BGP table was empty. Fixed this with the relevant network statements on each router, plus default-originate on the ISP for the default route.. 

## Why it works
- HQ-R1 expects a keepalive about every 60 seconds and resets a 180 second hold timer each time one arrives. When the ISP went down, the keepalives stopped and the timer ran out, so HQ-R1 dropped the session and the BGP default. The last keepalive had arrived about 51 seconds before the shut, which is why it took 129 seconds.
- Static default routes fail silently and HQ-R1 keeps forwarding traffic to a dead end. It stays installed while its exit interface is up, and it never checks whether the next hop answers. 

## Observations
- BR-R1's default route to ISP was injected into HQ-R1's routing table via Vlan100 OSPF, however, pings to the ISP's loopback failed and there was no NAT activity on the branch router. This is likely due to BR-R1 only having Vlan30 as part of ip nat inside and thus HQ's Vlan100 traffic could not be translated. Furthermore, ISP has no route back to 10.10.10.1 so the ping fails. 

## Still to test
- Configure Vlan100 as ip nat inside on BR-R1.
- Allow HQ-R1's subnets in BR-R1's NAT-INSIDE ACL.
- Shorter BGP timers to allow for quicker detection.
