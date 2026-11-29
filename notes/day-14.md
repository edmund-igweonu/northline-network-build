# Day 14: Break-fix, branch internet down due to floating default route
Ticket: NL-114

## Summary:
- Branch unable to reach the internet due to rogue default route configured with AD of 250 causing ISP bound traffic to be sent through Vlan100.

## Impact: 
- Branch unable to reach internet. 
- Still able to communicate with HQ and access HQ servers.
- HQ connectivity to internet unchanged. 
- Down for at least 2 hrs 47 mins (from first report).

## Timeline:
8:40 ticket came in
11:00 start of shift 
11:07 check NL-BR-R1 interfaces confirming they are still up/up 
11:08 check ospf neighbor adj still FULL 
11:10 confirmed pings to ISP loopback 198.51.100.1 unsuccessful from BR-R1
11:11 confirmed pings to ISP loopback 198.51.100.1 successful from HQ-R1
11:11 traceroute to 198.51.100.1 showed first hop via HQ-R1
11:13 confirmed pings to NL-HQ-R1 from NL-BR-R1 successful
11:19 check default route on BR-R1 to see gateway of last resort via Vlan100 and not via point to point on Fa4
11:20 checked sh run | incl 0.0.0.0  to see the default route has incorrect AD of 250 forcing IOS to choose OSPF route advertised by HQ-R1 of 110
11:22 removed faulty default route with no ip route 0.0.0.0 0.0.0.0 203.0.113.5 250 name ISP-DEFAULT and replaced route with ip route 0.0.0.0 0.0.0.0 203.0.113.5 in global config mode 
11:27 confirmed ping to ISP loopback 198.51.100.1 successful 

## Detection:
- User report via NL-114 at 08:40, no monitoring alert, no logs. 

## Root cause:
```
ip route 0.0.0.0 0.0.0.0 203.0.113.5 250 name ISP-DEFAULT
```

- Caused outbound traffic to be routed via route injected into OSPF (via Vlan 100) by HQ-R1 with lower AD of 110 vs the default route of 250 (A static route normally has AD of 1, but the 250 made it a floating static that loses to OSPF).
```
Gateway of last resort is 172.16.0.1 to network 0.0.0.0

O*E2  0.0.0.0/0 [110/1] via 172.16.0.1, 00:24:39, Vlan100
      10.0.0.0/8 is variably subnetted, 9 subnets, 2 masks
```

- Vlan100 is a WAN between both HQ and branch. 
- NAT on HQ-R1 only translates traffic coming in on an ip nat inside interface (Only Vlans 10, 20).
- Branch user traffic is on Vlan30 (10.20.30.0/24) and NAT-INSIDE ACL on HQ-R1 only permits 10.10.10.0/24 and 10.10.20.0/24.
- Hence traffic from branch left with private addresses (10.20.30.x or 172.16.0.2) to ISP but ISP has no route back to that private space and replies never get back. 

## Fix:
- Replaced "ip route 0.0.0.0 0.0.0.0 203.0.113.5 250 name ISP-DEFAULT" route with "ip route 0.0.0.0 0.0.0.0 203.0.113.5" in global config mode. 
- That put the default route back on next hop 203.0.113.5 out Fa4.
- Logging and description changes from the same overnight change were kept and saved.

## Verification:
- Before fix
```
NL-BR-R1#ping 198.51.100.1
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 198.51.100.1, timeout is 2 seconds:
.....
Success rate is 0 percent (0/5)
```
```
NL-BR-R1#traceroute 198.51.100.1
Type escape sequence to abort.
Tracing the route to 198.51.100.1
VRF info: (vrf in name/id, vrf out name/id)
  1 172.16.0.1 8 msec 0 msec 0 msec
  2  *  *  * 
  3  *  *  * 
  4  *  *  * 
  5  *  *  * 
```

- After fix
- No branch host available on NL-BR-SW1, so I tested with a ping sourced from Vlan30 (10.20.30.1) instead.
```
NL-BR-R1#ping 198.51.100.1 source vlan30
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 198.51.100.1, timeout is 2 seconds:
Packet sent with a source address of 10.20.30.1 
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 28/31/32 ms
```
```
Gateway of last resort is 203.0.113.5 to network 0.0.0.0

S*    0.0.0.0/0 [1/0] via 203.0.113.5
      10.0.0.0/8 is variably subnetted, 9 subnets, 2 masks
```

## Prevention:
- IP SLA on NL-BR-R1 probing ISP address periodically and sending a monitoring alert.
- Week 4 config backups plus git diff would have flagged the changed route line.
