# Day 21: Break-fix incident report (NL-121)

## Summary 
Route to NL-BR-R1 (10.20.99.1) was via statically configured 203.0.113.1 (origin unknown) which caused traffic to be routed via the ISP interface and not Vlan100 or Tunnel0. Vlan100 and Tunnel0 OSPF routes were beaten by the lower AD of the static route (Although before 10:14 am, Vlan100 was down, so only Tunnel0 route could have competed). 

## Impact
HQ could not reach 10.20.99.0/24 and SSH to BR-R1 (10.20.99.1) timed out. Branch users reported no issues and network appeared normal from their POV. 

## Timeline

- 09:55 am : Power devices on.
- 10:00 am : Shift start 
- 10:03 am : Pings to NL-BR-R1 attempted and fails. 
- 10:05 am : Hypothesis here is one of the links between HQ and Branch must be down. Possibly WAN port or Vlan100. 
- 10:08 am : Confirmed Fa3 up/up. Rules out link/line issues. 
- 10:10 am : Confirmed Vlan100 admin down 
- 10:14 am : Restored Vlan100 with no shut on the interface config mode
- 10:15 am : Saved to startup config. 
- 10:15 am : SSH to branch still unsuccessful.
- 10:16 am : Route to 10.20.99.0/24 was via static route and not OSPF. Routing table on HQ-R1 shows route to 10.20.99.0/24 via 203.0.113.1 (should be via Vlan100 or Tunnel0)
- 10:30 am : Traceroute -n 10.20.99.1 shows one hop 10.10.99.1 and times out. 
- 10:33 am : Running config shows a route to 10.20.99.0/24 via 203.0.113.1 (specific route with AD 1 always beats OSPF)
- 10:36 am : Deleted rogue static route with no ip route 10.20.99.0 255.255.255.0 203.0.113.1 in global config 
- 10:37 am : Saved to startup config. 
- 10:40 am : SSH to branch successful. 
- 10:42 am : Pings from Acer to 10.20.99.1 successful.

## Detection
NL-BR-R1 would not respond during morning check. Pings to 10.20.99.1 failed. SSH to BR-R1 was unsuccessful.  

## Root cause 
A static route to 10.20.99.0/24 via 203.0.113.1 was in the running config. This caused traffic from HQ to branch to be routed via 203.0.113.1 as a static route of AD 1 beats OSPF AD of 110 for routes with the same prefix length.

## Fix 
I restored int vlan 100 on HQ-R1 with no shut and saved it. After this, pings to BR-R1 10.20.99.1 still failed. Then I eliminated the rogue static route to 10.20.99.0/24 via 203.0.113.1 and saved it which restored reachability. 

## Verification
Before the fix:
- I tried to ping BR-R1.
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ ping 10.20.99.1
PING 10.20.99.1 (10.20.99.1) 56(84) bytes of data.
^C
--- 10.20.99.1 ping statistics ---
10 packets transmitted, 0 received, 100% packet loss, time 9199ms
```

- Traceroute to BR-R1 from Acer host fails after one hop. 
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ traceroute -n 10.20.99.1
traceroute to 10.20.99.1 (10.20.99.1), 30 hops max, 60 byte packets
 1  10.10.99.1  3.174 ms  3.647 ms  4.178 ms
 2  * * *
 3  * * *
 4  * * *
 5  * * *
 6  * * *
 7  *^C
```

- HQ-R1 sends it out through the ISP and dies as there is no route to that subnet on ISP node. 

- No route to Branch Mgmt from ISP. 
```
ISP#show ip route 10.20.99.1
% Network not in table
```

- SSH to BR-R1 unsuccessful. 
```
ssh: connect to host 10.20.99.1 port 22: Connection timed out
```

After the fix: 
- Pings to BR-R1 from Acer were successful. 
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ ping 10.20.99.1
PING 10.20.99.1 (10.20.99.1) 56(84) bytes of data.
64 bytes from 10.20.99.1: icmp_seq=1 ttl=254 time=0.847 ms
64 bytes from 10.20.99.1: icmp_seq=2 ttl=254 time=1.06 ms
64 bytes from 10.20.99.1: icmp_seq=3 ttl=254 time=1.21 ms
^C
--- 10.20.99.1 ping statistics ---
4 packets transmitted, 3 received, 25% packet loss, time 3004ms
rtt min/avg/max/mdev = 0.847/1.038/1.212/0.149 ms
```
3 out of 4 replies. The fourth packet was in flight as I hit Ctrl-C explaining the loss.

- Traceroute showing new path to BR-R1.
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ traceroute -n 10.20.99.1
traceroute to 10.20.99.1 (10.20.99.1), 30 hops max, 60 byte packets
 1  10.10.99.1  0.867 ms  1.150 ms  1.490 ms
 2  172.16.0.2  2.227 ms * *
```

- show ip route now includes route to 10.20.99.0/24 via Vlan100 OSPF
```
O        10.20.99.0/24 [110/11] via 172.16.0.2, 00:33:24, Vlan100
```
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ ssh admin@10.20.99.1
(admin@10.20.99.1) Password: 
 Authorized access only. Northline Systems. 
NL-BR-R1#
```

## Prevention
- A python script to save running config before and after every shift, showing the difference against the last saved config. 
- A static-route check in the shift checklist.
- An alert on interface state. 

## Other issues found
- Vlan100 was shutdown. (Fixed) Likely from Day 20's Vlan100 restoration not being saved.
- ip nat inside not on interface Vlan100 and 10.20.0.0/16 subnet not included in NAT-INSIDE access lists for HQ-R1. My guess is that I forgot to hit write memory after making those changes on Day 20 for branch failover via HQ. The config lines were lost as it was not saved before power-off. 
- Show version command ran about 12:28 pm NST.
```
NL-HQ-R1 uptime is 2 hours, 33 minutes
```
 
Fixed by re-adding the subnet to NAT-INSIDE and making Vlan100 ip nat inside. Prevention is to always remember to run write memory after every change. 
- Before fix:
```
!
ip access-list standard NAT-INSIDE
 permit 10.10.10.0 0.0.0.255
 permit 10.10.20.0 0.0.0.255
!
```
```
!
interface Vlan100
 description WAN 
 ip address 172.16.0.1 255.255.255.252
 ip ospf network point-to-point
 ip ospf cost 10
!
```

- After fix:
```
!
ip access-list standard NAT-INSIDE
 permit 10.10.10.0 0.0.0.255
 permit 10.10.20.0 0.0.0.255
 permit 10.20.0.0 0.0.255.255
!
```
```
!
interface Vlan100
 description WAN 
 ip address 172.16.0.1 255.255.255.252
 ip nat inside
 ip virtual-reassembly in
 ip ospf network point-to-point
 ip ospf cost 10
!
```
ip virtual-reassembly in was added automatically by IOS when I enabled ip nat inside.
