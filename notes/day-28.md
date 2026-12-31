# Day 28: Break-fix incident report (NL-128)

## Summary
Internet went down at HQ and the branch at the same time, but the two sites had separate causes. The branch's ISP port on HQ-SW1 (Fa0/22) was in VLAN 999 instead of 902, so BR-R1 couldn't reach its ISP next hop. HQ-R1 was no longer getting a default route from the ISP over BGP. I moved Fa0/22 back to VLAN 902, escalated the missing default to the ISP, and both sites came back on their own primary paths.

## Impact
- HQ (10:49 am to 12:23 pm, about 1 hr 34 mins): users could load the ISP test page (198.51.100.1) and nothing else on the internet.
- Branch (10:49 am to 12:05 pm, about 1 hr 16 mins): no internet at all, including the test page.
- The branch could still reach the HQ servers over Vlan100.
- Tunnel0 was down, so there was no backup path between the sites.

## Timeline
All times are NST. The 10:49 entries come from syslog on the Acer, and I read them later.

- 10:49:07 am : BR-R1 IP SLA probe to 198.51.100.1 fails and track 1 goes down.
- 10:49:21 am : ISP closes the BGP session with HQ-R1. It comes back within seconds, but without the default route.
- 10:49:34 am : OSPF neighbor over Tunnel0 goes down on BR-R1 (dead timer expired).
- 10:49:39 am : Tunnel0 line protocol goes down on HQ-R1.
- 10:50 am : Checked HQ-R1. Tunnel0 is up/down, and the only OSPF neighbor left is over Vlan100.
- 10:52 am : HQ-R1 has no default route.
- 11:00 am : Found the BGP "Peer closed the session" line in syslog. I first read this as BGP still being down.
- 11:02 am : Found the Tunnel0 line in syslog. My first guess was a problem on the HQ circuit (203.0.113.0/30).
- 11:04 am : Found the track 1 line, which explains why BR-R1 lost its own default route.
- 11:17 am : HQ-R1 still has a BGP route to 198.51.100.1 that is 27 minutes old, so the session is up and only the default is missing.
- By 11:33 am : Traceroute to 198.51.100.1 works from HQ-R1 and fails at the first hop from BR-R1. That moved my suspicion to the branch circuit (203.0.113.4/30).
- 11:40 am : Found Fa0/22 on HQ-SW1 in VLAN 999 instead of 902. BR-R1 can't ping its next hop, 203.0.113.5.
- 11:55 am : Escalated the missing default route to the ISP.
- 12:00 pm : ISP confirms the session is Established, that they only send us 198.51.100.1/32, and that the default was removed in a change on their side this morning.
- 12:02 pm : Moved Fa0/22 back to VLAN 902.
- 12:05 pm : BR-R1 can ping 203.0.113.5 again.
- 12:06 pm : BR-R1 can ping 198.51.100.1 again. HQ-R1 now has a default through the branch over Vlan100, but HQ still has no internet.
- 12:10 pm : Gave the ISP the go-ahead. The first attempt on NL-ISP used default-information originate, which did nothing.
- 12:23 pm : Default restored on NL-ISP with default-originate on the HQ neighbor. HQ-R1 installs it and HQ has internet again.
- 12:31 pm : NL-ISP config saved.
- 12:34 pm : Ran the backup script. HQ-SW1 and BR-R1 are unchanged from before the fault.
- By 12:57 pm : Added the missing NAT config on BR-R1 so the branch can be HQ's internet backup (see Other issues found).

## Predictions
- The HQ circuit (203.0.113.0/30) is affected because Tunnel0 is down. (Incorrect)
Result: HQ could still reach the ISP over that circuit. The tunnel needs both sites' circuits, and the branch one was broken.

- The fault is on the branch circuit (203.0.113.4/30). (Correct)
Result: Fa0/22 was in the wrong VLAN.

- The branch can't reach the ISP test page because its default via HQ is down. (Incorrect)
Result: BR-R1 has its own static route to 198.51.100.1 out Fa4, so it had a route the whole time. The traffic left Fa4 and died at HQ-SW1.

- HQ can still ping 198.51.100.1 because it has a BGP route to it. (Correct)
Result: The /32 stayed in the routing table while the default was gone.

- With only the branch fixed, HQ gets a default route and internet via Vlan100. (Partly correct)
Result: HQ-R1 did install a default through BR-R1, but pings to 203.0.113.5 failed until the BGP default was back. I didn't save the output of the failed ping. See Root cause for the reason.

## Detection
User reports through NL-128. The Acer had logged the SLA, BGP and tunnel events at 10:49, but nothing raised an alert.

## Root cause
There were two faults.

**Branch: wrong VLAN on HQ-SW1 Fa0/22**

Fa0/22 is the branch's ISP circuit and belongs in VLAN 902. It was in VLAN 999. The trunk to the ISP (Fa0/23) only allows VLANs 901 and 902, so BR-R1's traffic never left the switch. Fa4 stayed up/up the whole time because the cable and the switch port were fine, which is why the lights looked normal.

**HQ: missing default route from the ISP**

The ISP removed the default it was sending to HQ-R1. The BGP session was up and 198.51.100.1/32 was still coming in, so the test page worked and everything else had no route.

**Why the backup paths didn't help**

- Branch: when track 1 goes down, BR-R1 should fall back to the OSPF default from HQ-R1. HQ-R1 only advertises a default into OSPF when it has one itself, and it had just lost it.
- HQ: once the branch was fixed, HQ-R1 learned a default from BR-R1 over Vlan100. That still didn't give HQ internet, because BR-R1 wasn't translating HQ traffic. Vlan100 wasn't ip nat inside on BR-R1 and its NAT-INSIDE ACL only permitted 10.20.30.0/24. The ISP has no route back to HQ's private addresses. I saw the same thing on Day 27.

## Fix
- Branch: put Fa0/22 on HQ-SW1 back in VLAN 902 and saved it.
- HQ: the ISP restored the default towards HQ-R1 with neighbor 203.0.113.2 default-originate and saved it. The first attempt, default-information originate, didn't work because in BGP it needs a default route that already exists on the router, and NL-ISP doesn't have one.

## Verification
Before the fix:
- HQ-R1 had no default route, but it still had the BGP route to the test page.
```
Gateway of last resort is not set

B        198.51.100.1 [20/0] via 203.0.113.1, 00:27:44
```

- The default was missing from HQ-R1's BGP table.
```
     Network          Next Hop            Metric LocPrf Weight Path
 *>   198.51.100.1/32  203.0.113.1              0             0 64500 i
 *>   203.0.113.128/25 0.0.0.0                  0         32768 i
```

- On Day 27 the same table also had this line.
```
 *>   0.0.0.0          203.0.113.1              0             0 64500 i
```

- BR-R1 couldn't reach its own ISP next hop, and its port on HQ-SW1 was in VLAN 999.
```
NL-BR-R1#ping 203.0.113.5
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 203.0.113.5, timeout is 2 seconds:
.....
Success rate is 0 percent (0/5)
```
```
Fa0/22    ISP-BR             connected    999        a-full  a-100 10/100BaseTX
```

After the branch fix:
- Fa0/22 is back in VLAN 902 and BR-R1 reaches the test page.
```
Fa0/22    ISP-BR             connected    902        a-full  a-100 10/100BaseTX
```
```
NL-BR-R1#ping 198.51.100.1
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 198.51.100.1, timeout is 2 seconds:
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 12/27/32 ms
```

- The SLA probe recovered, and BR-R1 is back on its own default out of Fa4.
```
*1           icmp-echo   198.51.100.1      RTT=8       OK          1 second ago
```
```
S*    0.0.0.0/0 [1/0] via 203.0.113.5
```

- HQ-R1 only had the default from the branch at this point.
```
O*E2  0.0.0.0/0 [110/1] via 172.16.0.2, 00:04:01, Vlan100
```

After the ISP fix:
- HQ-R1 has its BGP default back. It replaced the OSPF one because eBGP's AD of 20 beats OSPF's 110.
```
B*    0.0.0.0/0 [20/0] via 203.0.113.1, 00:00:43
```

- HQ users (VLAN 10) have internet.
```
NL-HQ-R1#ping 203.0.113.5 source vlan 10
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 203.0.113.5, timeout is 2 seconds:
Packet sent with a source address of 10.10.10.1
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 28/31/36 ms
```

- Branch users (VLAN 30) have internet.
```
NL-BR-R1#ping 203.0.113.1 source vlan 30
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 203.0.113.1, timeout is 2 seconds:
Packet sent with a source address of 10.20.30.1
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 20/27/32 ms
```

- Tunnel0 is up/up and both OSPF neighbors are FULL.
```
Tunnel0                    172.16.1.2      YES NVRAM  up                    up
```
```
Neighbor ID     Pri   State           Dead Time   Address         Interface
10.255.0.1        0   FULL/  -        00:00:38    172.16.1.1      Tunnel0
10.255.0.1        0   FULL/  -        00:00:35    172.16.0.1      Vlan100
```

- The backup script shows HQ-SW1 unchanged from the last backup, so nothing was left behind on the switch. The NL-ISP config also matches the Day 27 capture.
```
2026-12-31 12:34:09 OK    NL-HQ-SW1 (10.10.99.2, cisco_ios_telnet, user admin): unchanged
```

## Prevention
- Alert on the syslog lines that were already on the Acer (track 1 down, BGP session closed, Tunnel0 down). They showed the problem at 10:49.
- Run the backup script and git diff at the start of every shift. The VLAN change on Fa0/22 would have shown up as one changed line.
- Add a default route check on HQ-R1 to the shift checklist. The BGP session was up, so checking only the session would have missed this.
- Send HQ-SW1's logs to the Acer. The switch isn't a syslog sender yet.

## Other issues found
- HQ had no working internet backup through the branch, open since Day 27. After both sites were back up, I made Vlan100 ip nat inside on BR-R1 and added HQ's 10.10.0.0 subnets to its NAT-INSIDE ACL. (Configured, failover not tested yet)
- The HQ-R1 config capture changed in this commit, but only in how secrets are masked. The router config is the same.
