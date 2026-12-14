# Day 23: SNMP polling from the Acer (NL-123)

## Predictions

- Which SNMP version and security level gives you authentication, and which one also gives you encryption? What do you expect the 2950 to support? No prediction.

Result: SNMP v1, v2c offer clear-text community string. However, only SNMPv3 give authentication and encryption. The C2950 supports auth and noauth (did not include priv like the 881's). I used auth for this lab and SHA hash (MD5 and SHA were offered). IOS 12.1 non-k9 supports SNMPv3 authentication (MD5/SHA) but not privacy, because encryption ships only in k9 images.

- You read the input octets counter on HQ-R1's Vlan99 interface, send 100 pings of 1000 bytes from the Acer, and read it again. Roughly how much should it go up, and why won't it match exactly?

Result: Tested on BR-R1 instead. This changed the interface the measured bytes arrived on and sending 100 pings of 1000 bytes from the Acer was expected to increase the input octets counter on Vlan99 interface by about 104,200 octets, that is 100 * 1042 if it ran on HQ-R1. However, Vlan99 went up by only 12,840 and the data indicated the pings arrived on Fa3 and Vlan100 on BR-R1 (WAN between sites), changing by 127,335 and 117,305 respectively. See more in the "How I verified it" section below.

- A host outside VLAN 99 sends an SNMP query that your ACL blocks. What does that host's tool show: an error reply, or a timeout? Why?

Result: After running a test sending a query sourced from 10.10.10.200 on the 10.10.10.0/24 network, the request timed out against the host on 10.10.99.1. The ACL matches on source address only. 
```
Timeout: No Response from 10.10.99.1.
```

## What I built

- Configured HQ-R1, BR-R1 and HQ-SW1 to answer SNMP read-only queries from the Acer by allowing its Mgmt ip address (10.10.99.10) in the SNMP-ACER ACL on the 881 routers and ACL 1 on the C2950 (the switch only accepted numbered ACL for snmp-server commands).
- Included system and interfaces views from the MIB tree to allow NOC relevant stats from global config mode.
- Configured SNMPv3 with authentication on the routers and switch. SNMPv3 was enabled with authPriv with SHA/AES on both 881s, authNoPriv with SHA on the 2950 (non-K9 do not ship with encryption).
- Ran tests pulling system uptime, interface table and interface counters from all three devices with snmpget and snmpwalk using Ubuntu's snmp package.

## How I verified it
- Confirmed SNMP-ACER ACL on both routers permitted only the management address, 10.10.99.10. 
```
ip access-list standard SNMP-ACER
 permit 10.10.99.10
 deny   any
```

- Ensured nothing else had ACL 1 on HQ-SW1 then configured it. Verified reading through the running config, and ACL 1 is referenced only by the snmp-server group line.
```
NL-HQ-SW1#sh run

access-list 1 permit 10.10.99.10
access-list 1 deny   any
```

- Checked the SNMP view on all three Cisco devices ensuring both system and interfaces were included with show run | include snmp-server view (same on all three). 
```
snmp-server view NL-SNMP system included
snmp-server view NL-SNMP interfaces included
```

- Verified SNMP group and ensured no write view on all three Cisco devices.
### HQ-R1
```
NL-HQ-R1#sh snmp group 
groupname: HQ                               security model:v3 priv 
contextname: <no context specified>         storage-type: nonvolatile
readview : NL-SNMP                          writeview: <no writeview specified>        
notifyview: <no notifyview specified>       
row status: active	access-list: SNMP-ACER
```
### BR-R1
```
groupname: BRANCH                           security model:v3 priv 
contextname: <no context specified>         storage-type: nonvolatile
readview : NL-SNMP                          writeview: <no writeview specified>        
notifyview: <no notifyview specified>       
row status: active	access-list: SNMP-ACER
```
### HQ-SW1
```
NL-HQ-SW1#sh snmp group 
groupname: NOC-SW                       security model:v3 auth 
readview :NL-SNMP                  	writeview: <no writeview specified> 
notifyview: <no notifyview specified>
row status: active	access-list: 1
```

- Verified the SNMP user on all three devices.
### HQ-R1
```
NL-HQ-R1#show snmp user     

User name: noc-poller
Engine ID: 8000000903007C0ECED0C3E4
storage-type: nonvolatile	 active
Authentication Protocol: SHA
Privacy Protocol: AES128
Group-name: HQ
```
### BR-R1
```
NL-BR-R1#sh snmp user

User name: noc-poller
Engine ID: 8000000903007C0ECED0C3F2
storage-type: nonvolatile	 active
Authentication Protocol: SHA
Privacy Protocol: AES128
Group-name: BRANCH
```
### HQ-SW1
```
NL-HQ-SW1#sh snmp user

User name: noc-poller
Engine ID: 800000090300001380497881
storage-type: nonvolatile
Rowstatus: active
Authentication Protocol: SHA
Group-name: NOC-SW
```

- Ran SNMP GET queries for uptime on the Cisco devices from the Acer and corroborated the result with show version on each.
### HQ-R1
```
NL-HQ-R1 uptime is 49 minutes
System returned to ROM by power-on
System image file is "flash:c880data-universalk9-mz.157-3.M9.bin"
Last reload type: Normal Reload
Last reload reason: power-on
```
```
iso.3.6.1.2.1.1.3.0 = Timeticks: (293585) 0:48:55.85
```
### BR-R1
```
NL-BR-R1 uptime is 1 hour, 4 minutes
System returned to ROM by power-on
System image file is "flash:c880data-universalk9-mz.157-3.M9.bin"
Last reload type: Normal Reload
Last reload reason: power-on
```
```
iso.3.6.1.2.1.1.3.0 = Timeticks: (381875) 1:03:38.75
```
### HQ-SW1
```
NL-HQ-SW1 uptime is 1 hour, 25 minutes
System returned to ROM by power-on
System image file is "flash:/c2950-i6q4l2-mz.121-22.EA2.bin"
```
```
iso.3.6.1.2.1.1.3.0 = Timeticks: (510055) 1:25:00.55
```

- Sent pings from the Acer pinging 10.20.99.1 (BR-R1) using the default source address. 
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ ping -c 100 -s 1000 10.20.99.1
```

### Interface counter test on BR-R1 (ifInOctets, 100 pings of 1000 bytes from the Acer to 10.20.99.1)

| ifIndex | Interface | Before | After | Increase | Expected from pings |
|---|---|---|---|---|---|
| 4 | FastEthernet3 | 462065 | 589400 | 127,335 | 104,200 (100 x 1042) |
| 15 | Vlan100 | 211614 | 328919 | 117,305 | 102,800 (100 x 1028) |
| 14 | Vlan99 | 340581 | 353421 | 12,840 | 0 (pings did not arrive on VLAN 99) |

- Per-ping size: 1000 bytes of data + 8 ICMP header + 20 IP header = 1028 bytes at layer 3, plus 14 bytes of Ethernet header = 1042 at the port.
- Turns out Fa3 was about 23,100 octets above what I expected and Vlan100 about 14,500 above. This is likely due to background traffic (OSPF hellos, ARP, syslog) over the couple mins between reads (did not note exact timeframe here). Reason for Vlan99 increase yet to be identified. 
- There is about 10 KB difference between Fa3 and Vlan100. This is likely because Fa3 counts the Ethernet header on each frame (100 * 14 = 1400 octets) and any other frames on that port. Meanwhile, the SVI counts only what is routed to it. About 8,600 octets are left unaccounted for, and I expect this to indicate other frames on the Fa3 port that never reach Vlan100 interface. 

- SNMP Walk test of ipAddrTable returns nothing because it is outside the scope of NL-SNMP on HQ-R1.
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ snmpwalk  -v3 -l authPriv -u noc-poller -a SHA -A 'authpass' -x AES -X 'privpass' 10.10.99.1 1.3.6.1.2.1.4.20
iso.3.6.1.2.1.4.20 = No more variables left in this MIB View (It is past the end of the MIB tree)

```
- While SNMP Walk test of ifDescr worked on the same router.
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ snmpwalk  -v3 -l authPriv -u noc-poller -a SHA -A 'authpass' -x AES -X 'privpass' 10.10.99.1 1.3.6.1.2.1.2.2.1.2
iso.3.6.1.2.1.2.2.1.2.1 = STRING: "FastEthernet0"
iso.3.6.1.2.1.2.2.1.2.2 = STRING: "FastEthernet1"
iso.3.6.1.2.1.2.2.1.2.3 = STRING: "FastEthernet2"
iso.3.6.1.2.1.2.2.1.2.4 = STRING: "FastEthernet3"
iso.3.6.1.2.1.2.2.1.2.5 = STRING: "FastEthernet4"
iso.3.6.1.2.1.2.2.1.2.6 = STRING: "Null0"
iso.3.6.1.2.1.2.2.1.2.7 = STRING: "Vlan1"
iso.3.6.1.2.1.2.2.1.2.8 = STRING: "Cellular0"
iso.3.6.1.2.1.2.2.1.2.9 = STRING: "Loopback0"
iso.3.6.1.2.1.2.2.1.2.11 = STRING: "Tunnel0"
iso.3.6.1.2.1.2.2.1.2.12 = STRING: "NVI0"
iso.3.6.1.2.1.2.2.1.2.13 = STRING: "Vlan10"
iso.3.6.1.2.1.2.2.1.2.14 = STRING: "Vlan20"
iso.3.6.1.2.1.2.2.1.2.15 = STRING: "Vlan99"
iso.3.6.1.2.1.2.2.1.2.16 = STRING: "Vlan100"
```

- Ran a test on the Acer sourced from an address in Vlan10 not on the ACL (10.10.10.200) and confirmed it was denied as expected.
# HQ-R1. 
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ snmpget -v3 -l authPriv -u noc-poller -a SHA -A 'authpass' -x AES -X 'privpass' -t 3 -r 1 --clientaddr=10.10.10.200 10.10.99.1 1.3.6.1.2.1.1.3.0
Timeout: No Response from 10.10.99.1.
```

- The deny line has 2 matches correlating the command I sent -r 1, i.e., the original request plus one retry, so two packets reached the ACL but got dropped. HQ-SW1 was not tested. 

- Before
```
Standard IP access list SNMP-ACER
    10 permit 10.10.99.10 (35 matches)
    20 deny   any (2 matches)
```
- After
```
Standard IP access list SNMP-ACER
    10 permit 10.10.99.10 (35 matches)
    20 deny   any (4 matches)
```

# Then on BR-R1. 
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ snmpget -v3 -l authPriv -u noc-poller -a SHA -A 'authpass' -x AES -X 'privpass' -t 3 -r 1 --clientaddr=10.10.10.200 10.20.99.1 1.3.6.1.2.1.1.3.0
```
- Before 
```
Standard IP access list SNMP-ACER
    10 permit 10.10.99.10 (84 matches)
    20 deny   any (2 matches)
```
- After
```
Standard IP access list SNMP-ACER
    10 permit 10.10.99.10 (84 matches)
    20 deny   any (4 matches)
```

## What went wrong
- I typed the OID branch name in capitals (SYSTEM) and the router replied "%Bad OID". OID names are case sensitive, so the lowercase system and interfaces were accepted. (Before that I'd tried the command with no OID at all and got the same error, because it needs a name or OID after the view name.)
- Initially attempted to create a password but including 'encrypted' in the command means the password is already hashed. IOS returned "error in auth password" and did not accept my command until I removed it. 
- I mistyped the OID (1.3.6.1.2.1.2.1.10) when running a query from the Acer and it returned "No Such Instance" which proved nothing. 

## Why it works
- An ACL created on the devices permitting only the address of the SNMP manager.
- The group is configured with the desired security level and view, and the user holds the key to authenticate the session between the the SNMP agent and manager. 
- Denied packets are dropped silently on the devices' end so you only see a timeout. 

## Still to test
- Output gap between Fa3 and Vlan100.
- Vlan99 octets increase still unexplained. 
- Refusal test from a non-VLAN-99 source against HQ-SW1.
- SG105E management ip address to be sorted out. 
