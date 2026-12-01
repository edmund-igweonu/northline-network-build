# Day 17: Protect the HQ to branch tunnel with IPsec
Ticket: NL-117

## Rollback plan:
- Disable crypto ipsec on the tunnel. That is, remove tunnel protection from Tunnel0 on both routers and set ip mtu and MSS back to 1476/1436. Must remove on both routers as removing one side only leaves the line protocol down.

## Predictions:
- With IPsec applied on HQ only, what happens to Tunnel0's line protocol on each router, and what happens to a ping from 172.16.1.1 to 172.16.1.2? Why? 
With IPsec applied on HQ only means only one side of the tunnel has the required policy to authenticate so the matching policy requirement is not met at both ends. Pings from 172.16.1.1 to 172.16.1.2 will not go through as expected. (Partially correct) Did not predict protocol state.

Result:
```
NL-HQ-R1#ping 172.16.1.2                                                    
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 172.16.1.2, timeout is 2 seconds:
UUUUU
Success rate is 0 percent (0/5)
```
```
NL-HQ-R1#show crypto isakmp sa
IPv4 Crypto ISAKMP SA
dst             src             state          conn-id status
203.0.113.6     203.0.113.2     MM_NO_STATE          0 ACTIVE
```
HQ Tunnel0 was up/down, while BR Tunnel0 was still up/up and oblivious to the policies set at HQ.
The connected 172.16.1.0/30 route disappeared so the ping followed the default route and ISP returned unreachables. 

- Once both sides are done, what IP protocol number replaces 47 in the capture, and roughly how many bytes bigger is each ping packet on the wire compared to yesterday?
GRE IP protocol number 47 will be replaced with ESP's 50 in the capture. (Partially correct) The protocol number was right but did not predict the size. 

Result:
Each ping packet was 172 bytes on the wire, from the IP total length field (0x00ac) in Wireshark. Yesterday the same 100-byte ping over plain GRE was 124 bytes (100 + 20 + 4), so ESP added 48 bytes: 24 for the ESP header (SPI 4, sequence 4, IV 16), 8 for padding, pad length and next header, and 16 for the ICV.

- Does a ping between the LANs that goes over the private WAN (VLAN 100) get encrypted today? Why or why not? As of today, the tunnel stays outside of OSPF domain so Vlan100 will not get encrypted.  

Result:
Encaps were 90 before and 90 after 5 pings to 10.20.30.1 from Vlan10. My prediction of not encrypted was right but the OSPF reasoning was not the right reasoning. Only traffic routed into Tunnel0 gets encrypted. 

## What I built:
- Configured IKEv1 with pre-shared key on NL-HQ-R1 and NL-BR-R1 and each router uses the other's ISP circuit address as the peer.
- Configured Phase 1 policy AES-256, SHA-256, pre-shared key, group 14, lifetime as 86400 secs (1 day) and Phase 2 transform set NL-TS: ESP AES-256 with SHA-256 HMAC in transport mode on both routers.
- Applied IPsec profile NL-GRE-PROTECT on Tunnel0 on both routers.
- Lowered the tunnel IP MTU and TCP MSS from yesterday's values (1476/1436) to 1400/1360. IP MTU overhead allowance for GRE header + IP header + ESP header (4 + 20 + 42) is subtracted from 1500. 42 for ESP from plaintext mtu 1458 in show crypto ipsec sa and Tunnel transport MTU 1434 bytes in show interface Tunnel0 confirmed this. 
- Subtracted further 40 for TCP MSS. IP header + TCP header (20 + 20). Rounded down further since ESP overhead is not fixed. 
- Proved encryption on ISP link on GNS3 works as intended with Wireshark captures showing GRE packets replaced with ESP one and inner 172.16.1.x is hidden (See How I Verified It). 

## How I verified it:
- Pings to and from HQ and branch addresses 172.16.1.1 and 172.16.1.2 were successful through Tunnel0.
```
NL-HQ-R1#ping 172.16.1.2
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 172.16.1.2, timeout is 2 seconds:
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 44/56/64 ms
```
```
NL-BR-R1#ping 172.16.1.1
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 172.16.1.1, timeout is 2 seconds:
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 44/57/64 ms
```

- Tunnel0 shows up/up on both HQ and branch.
NL-HQ-R1
```
Tunnel0                    172.16.1.1      YES NVRAM  up                    up      
```
NL-BR-R1
```
Tunnel0                    172.16.1.2      YES NVRAM  up                    up  
```
- Pinged across the tunnel from HQ with the df-bit set, at 1400 and 1401 with the latter failing as expected. The df-bit ensures the packet is not fragmented as the router checks Tunnel0's ip mtu before encrypting, and drops the packet since the MTU was set to 1400 on Tunnel0.
```
NL-HQ-R1#ping 172.16.1.2 df-bit size 1400
Type escape sequence to abort.
Sending 5, 1400-byte ICMP Echos to 172.16.1.2, timeout is 2 seconds:
Packet sent with the DF bit set
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 44/56/60 ms
NL-HQ-R1#ping 172.16.1.2 df-bit size 1401
Type escape sequence to abort.
Sending 5, 1401-byte ICMP Echos to 172.16.1.2, timeout is 2 seconds:
Packet sent with the DF bit set
.....
Success rate is 0 percent (0/5)
```
- Wireshark screenshot (protocol 50, and SPI 0xe850891f matching the HQ inbound SA).
![ESP packet, SPI 0xe850891f](img/day-17-esp.png)


- Empty gre filter screenshot. 
![Empty gre display filter](img/day-17-gre-filter.png)

- Verified QM_IDLE state on both HQ and branch routers with show crypto isakmp sa (Identical on both routers: the table lists the initiator (HQ) as src, and both routers' local conn-id counters reached 2003 after the same sequence of SAs). 
```
NL-HQ-R1#show crypto isakmp sa
IPv4 Crypto ISAKMP SA
dst             src             state          conn-id status
203.0.113.6     203.0.113.2     QM_IDLE           2003 ACTIVE

IPv6 Crypto ISAKMP SA
```
```
NL-BR-R1#show crypto isakmp sa
IPv4 Crypto ISAKMP SA
dst             src             state          conn-id status
203.0.113.6     203.0.113.2     QM_IDLE           2003 ACTIVE

IPv6 Crypto ISAKMP SA
```

- Showed encaps/decaps, transform and Transport mode with show crypto ipsec sa on both routers (captured at different moments). 
```
NL-HQ-R1#show crypto ipsec sa

interface: Tunnel0
    Crypto map tag: Tunnel0-head-0, local addr 203.0.113.2

   protected vrf: (none)
   local  ident (addr/mask/prot/port): (203.0.113.2/255.255.255.255/47/0)
   remote ident (addr/mask/prot/port): (203.0.113.6/255.255.255.255/47/0)
   current_peer 203.0.113.6 port 500
     PERMIT, flags={origin_is_acl,}
    #pkts encaps: 90, #pkts encrypt: 90, #pkts digest: 90
    #pkts decaps: 90, #pkts decrypt: 90, #pkts verify: 90
    #pkts compressed: 0, #pkts decompressed: 0
    #pkts not compressed: 0, #pkts compr. failed: 0
    #pkts not decompressed: 0, #pkts decompress failed: 0
    #send errors 0, #recv errors 0

     local crypto endpt.: 203.0.113.2, remote crypto endpt.: 203.0.113.6
     plaintext mtu 1458, path mtu 1500, ip mtu 1500, ip mtu idb FastEthernet4
     current outbound spi: 0x8A7DA554(2323490132)
     PFS (Y/N): N, DH group: none

     inbound esp sas:
      spi: 0xAFFE440A(2952676362)
        transform: esp-256-aes esp-sha256-hmac ,
        in use settings ={Transport, }
        conn id: 7, flow_id: Onboard VPN:7, sibling_flags 80004000, crypto map: Tunnel0-head-0
        sa timing: remaining key lifetime (k/sec): (4227627/2326)
        IV size: 16 bytes
        replay detection support: Y
        Status: ACTIVE(ACTIVE)
```
```
NL-BR-R1#show crypto ipsec sa

interface: Tunnel0
    Crypto map tag: Tunnel0-head-0, local addr 203.0.113.6

   protected vrf: (none)
   local  ident (addr/mask/prot/port): (203.0.113.6/255.255.255.255/47/0)
   remote ident (addr/mask/prot/port): (203.0.113.2/255.255.255.255/47/0)
   current_peer 203.0.113.2 port 500
     PERMIT, flags={origin_is_acl,}
    #pkts encaps: 100, #pkts encrypt: 100, #pkts digest: 100
    #pkts decaps: 100, #pkts decrypt: 100, #pkts verify: 100
    #pkts compressed: 0, #pkts decompressed: 0
    #pkts not compressed: 0, #pkts compr. failed: 0
    #pkts not decompressed: 0, #pkts decompress failed: 0
    #send errors 0, #recv errors 0

     local crypto endpt.: 203.0.113.6, remote crypto endpt.: 203.0.113.2
     plaintext mtu 1458, path mtu 1500, ip mtu 1500, ip mtu idb FastEthernet4
     current outbound spi: 0xAFFE440A(2952676362)
     PFS (Y/N): N, DH group: none

     inbound esp sas:
      spi: 0x8A7DA554(2323490132)
        transform: esp-256-aes esp-sha256-hmac ,
        in use settings ={Transport, }
        conn id: 7, flow_id: Onboard VPN:7, sibling_flags 80000000, crypto map: Tunnel0-head-0
        sa timing: remaining key lifetime (k/sec): (4247715/2313)
        IV size: 16 bytes
        replay detection support: Y
        Status: ACTIVE(ACTIVE)
```

- Verified MTU 1400 on both routers with show ip int tunnel0 | incl MTU.
```
NL-HQ-R1#show ip int tun0 | incl MTU
  MTU is 1400 bytes
```
```
NL-BR-R1#show ip int tun0 | incl MTU
  MTU is 1400 bytes
```

## What went wrong:
- The profile referenced a transform set that did not exist yet.
- The transform set was first built as AES-128 by mistake because the key size was skipped. 
- The ISAKMP key was missing on HQ and then added with a /30 mask. 
- The profile was named differently on the branch initially. 
- Duplicate ISAKMP SAs appeared after both routers started IKE at once. 

## Why it works:
- NL-HQ-R1 and NL-BR-R1 authenticate each other with a pre-shared key and build a secure management channel defined by matching policies. 
- The traffic is then encrypted by the IPsec SAs defined by a transform set. 
- Since GRE already adds an outer IP header, transport mode avoids adding another one.
- Tunnel protection binds the profile to Tunnel0 interface and matches GRE automatically. 


## Still to test:
- Tunnel as backup path (Day 18).
