# Day 20: Branch ISP failover with IP SLA tracking 

## Ticket NL-120

## Predictions:

- The IPsec tunnel is built between the two ISP addresses. When the branch ISP fails, what happens to the tunnel and to the OSPF neighbor over it, and which path does branch traffic to HQ take? When ISP fails, the tunnel goes down with it and the OSPF neighbor down too. Branch traffic to HQ will take Vlan100 path. (Correct)

Result: Tunnel0 neighbor went down 28 secs after the track (dead timer), Vlan100 stayed FULL. 

- Picture requirement 5 missing: the probe just pings 198.51.100.1 and follows the routing table. Walk through what happens about 10 seconds after the failover, and then again a bit after that.  

Result: The static default is removed and the branch uses the OSPF default via HQ. The probe now reaches 198.51.100.1 through HQ and succeeds, the track goes Up and the static returns. Since the probe goes out Fa4 again, it fails which then repeats causing it to flap. (Written after test).

- When the ISP comes back and the static default returns, what happens to a branch user's existing session that was being NATed at HQ? Does it carry on, break, or move? (Not tested).

## What I built:
- Configured NL-BR-R1 to check ISP reachability using ip sla 1 with icmp-echo destination ISP loopback address 198.51.100.1 sourced from the Fa4 WAN port. 
- Made BR-R1 static default route to the ISP to rely on the check by configuring ip route 0.0.0.0 0.0.0.0 203.0.113.5 track 1. 
- Made HQ-R1 NAT branch traffic (10.20.0.0/16) out its own ISP circuit while failing over by adding that subnet to the permitted list in the NAT-INSIDE ACL with Vlan100 added to ip nat inside. 
- Ensured the probe only tests branch ISP and not through HQ by creating a separate untracked static host route to 198.51.100.1/32 via 203.0.113.5 and longest match beats OSPF default. 


## How I verified it:
- Confirmed ip sla probe was running OK and pointed to ISP loopback 198.51.100.1 with show ip sla summary and show ip sla statistics. 
```
NL-BR-R1(config)#do sh ip sla sum
IPSLAs Latest Operation Summary
Codes: * active, ^ inactive, ~ pending

ID           Type        Destination       Stats       Return      Last
                                           (ms)        Code        Run 
-----------------------------------------------------------------------
*1           icmp-echo   198.51.100.1      RTT=36      OK          0 seconds ago
```
```
NL-BR-R1(config)#do sh ip sla stat
IPSLAs Latest Operation Statistics

IPSLA operation id: 1
	Latest RTT: 24 milliseconds
Latest operation start time: 07:31:41 NST Wed Dec 9 2026
Latest operation return code: OK
Number of successes: 27
Number of failures: 0
Operation time to live: Forever
```

- Verified track reachability was State Up with show track brief.
```
NL-BR-R1#sh track br 
Track Type        Instance                   Parameter        State Last Change
1     ip sla      1                          reachability     Up    00:00:37
```

- Verified the default static route on BR-R1 was tied to the track with show run | include ip route.
```
NL-BR-R1#show run | include ip route
ip route 0.0.0.0 0.0.0.0 203.0.113.5 track 1
ip route 198.51.100.1 255.255.255.255 203.0.113.5
```

- I ran a test pinging the ISP node's address on the HQ circuit (203.0.113.1) sourced from Vlan30 on BR-R1 and then shutting down the ISP node's branch-facing subinterface (int f0/0.902) to produce a failover. 
The track state went from UP to DOWN and the OSPF adjacency changed from FULL to DOWN on Tunnel0, while Vlan100 remained FULL. 

```
NL-BR-R1#ping 203.0.113.1 source Vlan30 repeat 10000 timeout 1
Type escape sequence to abort.
Sending 10000, 100-byte ICMP Echos to 203.0.113.1, timeout is 1 seconds:
Packet sent with a source address of 10.20.30.1 
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!..........!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
.Dec  9 08:16:10.358 NST: %TRACK-6-STATE: 1 ip sla 1 reachability Up -> Down!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
.Dec  9 08:16:38.508 NST: %OSPF-5-ADJCHG: Process 1, Nbr 10.255.0.1 on Tunnel0 from FULL to DOWN, Neighbor Down: Dead timer expired!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!
Success rate is 99 percent (1254/1264), round-trip min/avg/max = 16/30/72 ms
NL-BR-R1#
```

- Confirmed Fa4 on BR-R1 was still Up/Up with show ip interface brief during the outage.
```
FastEthernet4              203.0.113.6     YES NVRAM  up                    up      
```

- Confirmed the default route on BR-R1 while failing over was via Vlan100.
```
Gateway of last resort is 172.16.0.1 to network 0.0.0.0

O*E2  0.0.0.0/0 [110/1] via 172.16.0.1, 00:01:05, Vlan100
      10.0.0.0/8 is variably subnetted, 9 subnets, 2 masks
O        10.10.10.0/24 [110/11] via 172.16.0.1, 00:24:17, Vlan100
O        10.10.20.0/24 [110/11] via 172.16.0.1, 00:24:17, Vlan100
O        10.10.99.0/24 [110/11] via 172.16.0.1, 00:24:17, Vlan100
C        10.20.30.0/24 is directly connected, Vlan30
L        10.20.30.1/32 is directly connected, Vlan30
C        10.20.99.0/24 is directly connected, Vlan99
L        10.20.99.1/32 is directly connected, Vlan99
O        10.255.0.1/32 [110/11] via 172.16.0.1, 00:24:17, Vlan100
C        10.255.0.2/32 is directly connected, Loopback0
      172.16.0.0/16 is variably subnetted, 4 subnets, 2 masks
C        172.16.0.0/30 is directly connected, Vlan100
L        172.16.0.2/32 is directly connected, Vlan100
C        172.16.1.0/30 is directly connected, Tunnel0
L        172.16.1.2/32 is directly connected, Tunnel0
      198.51.100.0/32 is subnetted, 1 subnets
S        198.51.100.1 [1/0] via 203.0.113.5
      203.0.113.0/24 is variably subnetted, 2 subnets, 2 masks
C        203.0.113.4/30 is directly connected, FastEthernet4
L        203.0.113.6/32 is directly connected, FastEthernet4
```

- Verified HQ-R1 was translating inside addresses from the branch subnet with show ip nat translations.
```
NL-HQ-R1(config)#do sh ip nat trans
Pro Inside global         Inside local          Outside local         Outside global
icmp 203.0.113.2:410      10.20.30.1:410        203.0.113.1:410       203.0.113.1:410
```

- Checked the number of successes and failures with show ip sla statistics. 
```
NL-BR-R1#sh ip sla statistics 
IPSLAs Latest Operation Statistics

IPSLA operation id: 1
	Latest RTT: NoConnection/Busy/Timeout
Latest operation start time: 08:19:01 NST Wed Dec 9 2026
Latest operation return code: Timeout
Number of successes: 392
Number of failures: 102
Operation time to live: Forever
```

- Confirmed track 1 was Down while the ISP subinterface f0/0.902 was shut. 
```
NL-BR-R1#sh track 1
Track 1
  IP SLA 1 reachability
  Reachability is Down
    4 changes, last change 00:03:19
  Latest operation return code: Timeout
  Tracked by:
    Static IP Routing 0
```

- There were 10 lost pings, about 10 seconds downtime during the failover. The recovery had 0 losses while the tunnel adjacency was FULL at 08:23:53, 2 seconds before the track came Up. Traffic stayed on Vlan100 until the track came Up, so the switch was seamless. 

- I sent the same pings as I reinstated the node's subinterface. 
```
NL-BR-R1#ping 203.0.113.1 source Vlan30 repeat 10000 timeout 1
Type escape sequence to abort.
Sending 10000, 100-byte ICMP Echos to 203.0.113.1, timeout is 1 seconds:
Packet sent with a source address of 10.20.30.1 
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
.Dec  9 08:23:53.965 NST: %OSPF-5-ADJCHG: Process 1, Nbr 10.255.0.1 on Tunnel0 from LOADING to FULL, Loading Done!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!
.Dec  9 08:23:55.737 NST: %TRACK-6-STATE: 1 ip sla 1 reachability Down -> Up!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
Success rate is 100 percent (1461/1461), round-trip min/avg/max = 12/30/76 ms
```

- Confirmed the defualt static route returned to the routing table on BR-R1. 
```
Gateway of last resort is 203.0.113.5 to network 0.0.0.0
S*    0.0.0.0/0 [1/0] via 203.0.113.5
      10.0.0.0/8 is variably subnetted, 9 subnets, 2 masks
```

- Confirmed BR-R1 NATs branch traffic again (203.0.113.6). 
```
NL-BR-R1#sh ip nat translations 
Pro Inside global         Inside local          Outside local         Outside global
icmp 203.0.113.6:529      10.20.30.1:529        203.0.113.1:529       203.0.113.1:529
```

- Verified the ip sla configuration with show ip sla config. 
```
NL-BR-R1#sh ip sla configuration 
IP SLAs Infrastructure Engine-III
Entry number: 1
Owner: 
Tag: 
Operation timeout (milliseconds): 5000
Type of operation to perform: icmp-echo
Target address/Source interface: 198.51.100.1/FastEthernet4
Type Of Service parameter: 0x0
Request size (ARR data portion): 28
Data pattern: 0xABCDABCD
Verify data: No
Vrf Name: 
Schedule:
   Operation frequency (seconds): 5  (not considered if randomly scheduled)
   Next Scheduled Start Time: Start Time already passed
   Group Scheduled : FALSE
   Randomly Scheduled : FALSE
   Life (seconds): Forever
   Entry Ageout (seconds): never
   Recurring (Starting Everyday): FALSE
   Status of entry (SNMP RowStatus): Active
Threshold (milliseconds): 5000
Distribution Statistics:
   Number of statistic hours kept: 2
   Number of statistic distribution buckets kept: 1
   Statistic distribution interval (milliseconds): 20
Enhanced History:
History Statistics:
   Number of history Lives kept: 0
   Number of history Buckets kept: 15
   History Filter Type: None
```

## What went wrong:
- HQ-R1 Vlan100 was found shut, so all OSPF was on the tunnel initially. (Cause unknown).
- The first failure test failed because of leftover untracked default in the routing table. (I initially thought entering a tracked default route replaced the first one but they both remained).

## Why it works:
- An ICMP probe runs every 5 seconds to 198.51.100.1 on BR-R1's Fa4 interface to confirm reachability (timing out at 5000 msecs to ensure the link is actually down). 
- The probe can fail up to 5 secs after the ISP dies and waits up to 5 more for the timeout.
- Track 1 watches the reachability of ip sla 1. 
- Upon probe failure, track 1 goes Down and the tracked default is removed allowing OSPF default (AD 110) to take over. 
- While the ISP is up, the static wins at AD 1. The /32 keeps the probe on Fa4, so it keeps failing during an outage and the default does not flap back. 


## Still to test:
- Tune failover time. 
- Test failover from a real VLAN 30 host. 
- Rerun prediction 3 with a single TCP session.
