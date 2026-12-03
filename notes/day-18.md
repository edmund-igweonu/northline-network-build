# Day 18: Make the encrypted tunnel the backup path between HQ and the branch
## Ticket NL-118

## Predictions:
- Before you set any costs, what OSPF cost will Tunnel0 get by default, and what will VLAN 100 get? Would the tunnel already lose without your change? VLAN 100 definitely gets 1 and the tunnel loses out as it is. 

Result:
Tunnel0 cost 1000 upon checking with show ip ospf int tun 0. This is the reference bandwidth (100 Mbps) divided by the tunnel's default bandwidth (100 Kbps) and my prediction of Vlan100 getting 1 was right.

- When you fail VLAN 100, how long until the branch moves traffic to the tunnel? Does your answer change depending on how you fail it (for example, shutting the SVI on one router compared with pulling the cable)? 

6 secs (3 dots in the ping captured under How I Verified it) and the duration before traffic moves to the tunnel depends on how it is failed. HQ flooded its updated LSA to the branch over the tunnel adjacency, so the branch stopped using Vlan100 without waiting for its dead timer. (Not written before test) 


- If the 203.0.113.x subnets did get into OSPF over the tunnel, what would happen to Tunnel0, and what log messages would you expect? The tunnel flaps and it will likely just log the adjacency coming on and off. (Untested)

## What I built: 
- Configured OSPF area 0 over Tunnel0 on both routers to enable adjacency across the tunnel using network statements. That is network 172.16.1.0 0.0.0.3 area 0 on both routers.  
- Ensured day-to-day traffic is routed through VLAN 100 and Tunnel0 routes only show up as an alternative. Here unequal costs prevent load sharing. 
- Explicitly configured Vlan100 with  ip ospf cost 10 and Tunnel0 with  ip ospf cost 100 in interface config mode on both routers. 
- In the event of a failure on Vlan100, traffic between HQ and branch user subnets moves to the tunnel without need for any manual change and traffic returns to Vlan100 when the link is restored. 


## How I verified it:
- Both interfaces Tunnel0 and Vlan100 show FULL adjacency state.
```
NL-HQ-R1#show ip ospf neighbor 

Neighbor ID     Pri   State           Dead Time   Address         Interface
10.255.0.2        0   FULL/  -        00:00:34    172.16.1.2      Tunnel0
10.255.0.2        0   FULL/  -        00:00:39    172.16.0.2      Vlan100
```

- Confirmed OSPF was running on Tunnel0 and cost set to 100 with show ip ospf interface tunnel 0 on both routers.
```
NL-HQ-R1#sh ip ospf interface tunnel 0
Tunnel0 is up, line protocol is up 
  Internet Address 172.16.1.1/30, Area 0, Attached via Network Statement
  Process ID 1, Router ID 10.255.0.1, Network Type POINT_TO_POINT, Cost: 100
```
```
NL-BR-R1#sh ip ospf interface tunnel 0
Tunnel0 is up, line protocol is up 
  Internet Address 172.16.1.2/30, Area 0, Attached via Network Statement
  Process ID 1, Router ID 10.255.0.2, Network Type POINT_TO_POINT, Cost: 100
```

- Verified interface Vlan100 shows cost 10 on both routers, making it the primary path. 
```
NL-BR-R1#sh ip ospf interface vlan 100 
Vlan100 is up, line protocol is up 
  Internet Address 172.16.0.2/30, Area 0, Attached via Network Statement
  Process ID 1, Router ID 10.255.0.2, Network Type POINT_TO_POINT, Cost: 10
```

### Failover test (2000-ping repeat while shutting Vlan100)

Shut down int Vlan100 on HQ router and captured the logs.

- Logs. The routers' clocks were not synced, so the gap between the HQ and branch timestamps is not a real measurement.
- HQ:
```
*Feb 28 20:52:07.264 NST: %OSPF-5-ADJCHG: Process 1, Nbr 10.255.0.2 on Vlan100 from FULL to DOWN, Neighbor Down: Interface down or detached
```
- Branch:
```
*Feb 28 20:53:18.172 NST: %OSPF-5-ADJCHG: Process 1, Nbr 10.255.0.1 on Vlan100 from FULL to DOWN, Neighbor Down: Dead timer expired
```

### Tunnel0 route takes over as shown below with a cost of 101. 
```
Gateway of last resort is 203.0.113.5 to network 0.0.0.0

      10.0.0.0/8 is variably subnetted, 9 subnets, 2 masks
O        10.10.10.0/24 [110/101] via 172.16.1.1, 00:02:29, Tunnel0
O        10.10.20.0/24 [110/101] via 172.16.1.1, 00:02:29, Tunnel0
O        10.10.99.0/24 [110/101] via 172.16.1.1, 00:02:29, Tunnel0
O        10.255.0.1/32 [110/101] via 172.16.1.1, 00:02:29, Tunnel0
```

- Continuous ping from VLAN 30 on the branch to the VLAN 10 gateway. The 3 dots are the outage, about 6 seconds.
```
NL-BR-R1#ping 10.10.10.1 source vlan30 repeat 2000
Type escape sequence to abort.
Sending 2000, 100-byte ICMP Echos to 10.10.10.1, timeout is 2 seconds:
Packet sent with a source address of 10.20.30.1 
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
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!...!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!
Success rate is 99 percent (1128/1131), round-trip min/avg/max = 1/15/84 ms
```
- Traceroute from VLAN 30 on the branch showed a first hop of 172.16.1.1 (the tunnel).
```
NL-BR-R1#traceroute 10.10.10.1 source vlan30
Type escape sequence to abort.
Tracing the route to 10.10.10.1
VRF info: (vrf in name/id, vrf out name/id)
  1 172.16.1.1 76 msec *  52 msec
```

### Counter test (100 pings, Vlan100 still down)
Cleared the IPsec counters, sent exactly 100 pings over the tunnel, then checked again.

Before:
```
    #pkts encaps: 3, #pkts encrypt: 3, #pkts digest: 3
    #pkts decaps: 3, #pkts decrypt: 3, #pkts verify: 3
```
After:
```
NL-BR-R1#show crypto ipsec sa | include pkts
    #pkts encaps: 249, #pkts encrypt: 249, #pkts digest: 249
    #pkts decaps: 275, #pkts decrypt: 275, #pkts verify: 275
```
Counters rose by 246 encaps and 272 decaps for 100 pings, so traffic over the tunnel was being encrypted.

### SSH test (show running-config, no ping)
Cleared the counters again, then printed the running config over my SSH session with no ping running.

Before:
```
    #pkts encaps: 12, #pkts encrypt: 12, #pkts digest: 12
    #pkts decaps: 15, #pkts decrypt: 15, #pkts verify: 15
```
After:
```
    #pkts encaps: 250, #pkts encrypt: 250, #pkts digest: 250
    #pkts decaps: 280, #pkts decrypt: 280, #pkts verify: 280
```
Printing the running config alone added 238 encaps and 265 decaps, almost as much as the 100 pings. Most of the extra traffic in the counter test is my SSH session from the Acer at HQ, which also failed over to the tunnel.

### Restore
- After a no shut on Vlan100 on HQ, the adjacency came back up on that interface and traffic from the branch went through 172.16.0.1 again.
```
NL-BR-R1#traceroute 10.10.10.1 source vlan30      
Type escape sequence to abort.
Tracing the route to 10.10.10.1
VRF info: (vrf in name/id, vrf out name/id)
  1 172.16.0.1 0 msec *  0 msec
```

- HQ subnets went back to Vlan100 with cost 11 and a single next hop.
```
Gateway of last resort is 203.0.113.5 to network 0.0.0.0

      10.0.0.0/8 is variably subnetted, 9 subnets, 2 masks
O        10.10.10.0/24 [110/11] via 172.16.0.1, 01:08:31, Vlan100
O        10.10.20.0/24 [110/11] via 172.16.0.1, 01:08:31, Vlan100
O        10.10.99.0/24 [110/11] via 172.16.0.1, 01:08:31, Vlan100
O        10.255.0.1/32 [110/11] via 172.16.0.1, 01:08:31, Vlan100
```

## What went wrong:
- I initially forgot to open the Northline-ISP project and thus ISP router was not running. The GRE packets had nowhere to go. 
- I learned this while troubleshooting the neighbor adjacency not coming up on Tunnel0 and the Tunnel0 appeared as up/down (Cause not confirmed). 
- Stopped the ISP node on GNS3 to recreate this and Tunnel0 showed as up/up this time. 
- ISP router was sending out wrong time and date, so logging on downstream routers HQ and branch showed an incorrect time. 

## Why it works:
- OSPF running over Tunnel0 provides Northline with a backup route between HQ and branch when Vlan100 fails for whatever reason. 
- Under normal circumstances, the branch routing table reaches HQ subnets through 172.16.0.1 only and when Vlan100 fails, the same routes point to 172.16.1.1 taking the tunnel path. 
- IPsec still runs over the tunnel encrypting traffic across the sites. 
- Made Vlan100 and Tunnel0 interfaces with cost 10 and 100 respectively. The backup path stays more expensive even if a few extra hops get added to the primary path later.
- Failover moved my management traffic too which allows NOC to maintain access to branch when the WAN link dies. 

## Still to test:
- Fine tuning the hello and dead time to allow for faster convergence during a failure. 
- Fix NTP by pointing the ISP router to the Acer.
