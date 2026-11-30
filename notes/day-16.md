# Day 16: GRE tunnel between HQ and branch over the ISP
Ticket: NL-116

## Predictions:
- After you configure NL-HQ-R1's side only, before NL-BR-R1 has any tunnel config, what will Tunnel0 on HQ show for status and line protocol? Why? (Correct)
up/up because the tunnel only checks that its source interface is up and that a route to the destination exists.

Result: 
up/up as predicted. Furthermore keepalives are not set so the tunnel is not aware of the status of the link in the far end. 

- In your capture on the ISP link, what source and destination IPs will the outer header show? Will NAT overload change them? Why or why not? (Partially correct)
The source and destination IPs will be the 203.0.113.2 and 203.0.113.6 respectively for HQ-R1 and NAT overload will not affect it because that LAN traffic is routed over Vlan100.

Result:
NAT overload only translates traffic that arrives on a NAT inside interface and matches the NAT-INSIDE ACL.
The GRE packets are created by the router itself so neither condition is met for NAT translation. 

- If you traceroute from NL-HQ-R1 to 172.16.1.2, how many hops will it show? Will the ISP appear in it? 
It will show a single hop to NL-BR-R1 tunnel interface for Tunnel0 172.16.1.2. The ISP will not appear. (Correct)

## What I built:
- Built a GRE tunnel between NL-HQ-R1 and NL-BR-R1 with each using its ISP circuit address as source and the other router's ISP circuit address as the destination.
- Addressed Tunnel0 as 172.16.1.1 on NL-HQ-R1 and 172.16.1.2 on NL-BR-R1, with a description.
- Configured both routers' tunnel interface with IP MTU and TCP MSS of 1476 and 1436 respectively. The IP MTU made headroom for 20-byte IP header plus 4-byte GRE header. While the TCP MSS made room for 20-byte IP header plus the 20-byte TCP header. 
- MTU is set to the GRE-only minimum today on purpose, expecting to lower it when I configure IPsec.

## How I verified it:
- Pinged across the tunnel in both directions, sourced from each tunnel address.
```
NL-BR-R1#ping 172.16.1.1 source 172.16.1.2
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 172.16.1.1, timeout is 2 seconds:
Packet sent with a source address of 172.16.1.2 
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 52/61/72 ms
```
```
NL-HQ-R1#ping 172.16.1.2 source 172.16.1.1
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 172.16.1.2, timeout is 2 seconds:
Packet sent with a source address of 172.16.1.1 
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 48/57/68 ms
```

- Confirmed Tunnel0 shows up as a directly connected /30. The branch LAN routes still go through OSPF over Vlan100, so only traffic aimed at 172.16.1.0/30 uses the tunnel. 
```
Gateway of last resort is 203.0.113.1 to network 0.0.0.0

S*    0.0.0.0/0 [1/0] via 203.0.113.1
      10.0.0.0/8 is variably subnetted, 10 subnets, 2 masks
C        10.10.10.0/24 is directly connected, Vlan10
L        10.10.10.1/32 is directly connected, Vlan10
C        10.10.20.0/24 is directly connected, Vlan20
L        10.10.20.1/32 is directly connected, Vlan20
C        10.10.99.0/24 is directly connected, Vlan99
L        10.10.99.1/32 is directly connected, Vlan99
O        10.20.30.0/24 [110/2] via 172.16.0.2, 00:51:43, Vlan100
O        10.20.99.0/24 [110/2] via 172.16.0.2, 00:51:43, Vlan100
C        10.255.0.1/32 is directly connected, Loopback0
O        10.255.0.2/32 [110/2] via 172.16.0.2, 01:23:30, Vlan100
      172.16.0.0/16 is variably subnetted, 4 subnets, 2 masks
C        172.16.0.0/30 is directly connected, Vlan100
L        172.16.0.1/32 is directly connected, Vlan100
C        172.16.1.0/30 is directly connected, Tunnel0
L        172.16.1.1/32 is directly connected, Tunnel0
      203.0.113.0/24 is variably subnetted, 2 subnets, 2 masks
C        203.0.113.0/30 is directly connected, FastEthernet4
L        203.0.113.2/32 is directly connected, FastEthernet4
```

- Confirmed Tunnel0 was up/up on both routers and MTU set to 1476 (trimmed).
```
NL-HQ-R1#sh int tun 0 
Tunnel0 is up, line protocol is up 
  Hardware is Tunnel
  Description: NL-HQ-TUNNEL
  Internet address is 172.16.1.1/30
  MTU 17916 bytes, BW 100 Kbit/sec, DLY 50000 usec, 
  Encapsulation TUNNEL, loopback not set
  Keepalive not set
  Tunnel linestate evaluation up
  Tunnel source 203.0.113.2 (FastEthernet4), destination 203.0.113.6
  Tunnel protocol/transport GRE/IP
  Tunnel transport MTU 1476 bytes
```
```
NL-BR-R1#sh int tun 0
Tunnel0 is up, line protocol is up 
  Hardware is Tunnel
  Description: NL-BR-TUNNEL
  Internet address is 172.16.1.2/30
  MTU 17916 bytes, BW 100 Kbit/sec, DLY 50000 usec, 
  Encapsulation TUNNEL, loopback not set
  Keepalive not set
  Tunnel linestate evaluation up
  Tunnel source 203.0.113.6 (FastEthernet4), destination 203.0.113.2
  Tunnel protocol/transport GRE/IP
  Tunnel transport MTU 1476 bytes
```
Transport MTU 1476 is calculated by IOS from Fa4's 1500 minus 24, which matches the ip mtu I set.
```
interface Tunnel0
 description NL-HQ-TUNNEL
 ip address 172.16.1.1 255.255.255.252
 ip mtu 1476
 ip tcp adjust-mss 1436
 tunnel source FastEthernet4
 tunnel destination 203.0.113.6
```
```
interface Tunnel0
 description NL-BR-TUNNEL
 ip address 172.16.1.2 255.255.255.252
 ip mtu 1476
 ip tcp adjust-mss 1436
 tunnel source FastEthernet4
 tunnel destination 203.0.113.2
```

- Traceroute to the WAN address (172.16.0.2) and tunnel address (172.16.1.2).
```
NL-HQ-R1#traceroute 172.16.0.2
Type escape sequence to abort.
Tracing the route to 172.16.0.2
VRF info: (vrf in name/id, vrf out name/id)
  1 172.16.0.2 0 msec *  0 msec
NL-HQ-R1#traceroute 172.16.1.2
Type escape sequence to abort.
Tracing the route to 172.16.1.2
VRF info: (vrf in name/id, vrf out name/id)
  1 172.16.1.2 52 msec *  44 msec
```
Both show one hop, but 0 ms vs 44 to 52 ms shows they take different paths. The tunnel goes out to the ISP and back.

- Captured on the ISP link while pinging across the tunnel. Outer header 203.0.113.2 to 203.0.113.6 (protocol 47, GRE), inner header 172.16.1.1 to 172.16.1.2. Each ping shows up twice, once on VLAN 901 and once on VLAN 902, because the capture is on the ISP's trunk.

![GRE capture on the ISP link](../screenshots/day-16-gre-capture.png)

## What went wrong:
- First configured the MSS to 1460, which is what a normal 1500-byte link already uses, so it did nothing on the tunnel. Changed it to 1436 (1476 minus 40).

## Why it works:
- GRE wraps an outer IP header over the inner packet using protocol 47, the ISP routes on the outer header and is oblivious to the inner packet.
- A second routing lookup is done by the router for the tunnel destination, and the default route handles this. That's why the tunnel destination must never be reachable through the tunnel itself.
- The ISP doesn't show up in the traceroute because it never touches the inner packet's TTL.
- Wireshark's packet list shows the inner addresses, which is why it looks like 172.16.1.x is crossing the ISP.

## Still to test:
- Turn on GRE keepalives on both ends. Then shut the tunnel on NL-BR-R1 and watch what HQ's Tunnel0 does.
- LibreNMS on the Acer (10.10.99.10) was still polling old lab addresses, and that traffic left NL-HQ-R1 toward the ISP through the default route without NAT.
