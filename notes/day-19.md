# Day 19: Port security on NL-HQ-SW1 

## Ticket NL-119

## Predictions:
- You learn the first host's MAC, then unplug it and plug the spare NIC into the same port. What state is the port in afterward, what does the link look like from the spare NIC's side, and what does the violation counter read? 
The port goes into an err-disabled state and the link appears like nothing happened from the NIC's side but the port shuts down and unable to forward frames on that port. Violation counter goes up. (Partially correct)
Result: The err-disabled state was confirmed, but the counter and NIC side were not observed. 

- The learned MAC is now in the running config. If you reload the switch without saving, does the port still remember that host? Why or why not? It remains in the running-config and not the startup-config so it erases after rebooting. (Not tested).
Result: I saved with wr, so the sticky entry is in the startup config and should survive a reload.

- Before you test anything: if you put the original host back on the port while it's err-disabled, will it work? What has to happen first? 
It will not work while err-disabled. Someone has to shut down that port and then no shutdown. (Correct)
Result: This was confirmed in How I verified it section. 

## What I built:
- Configured port security on a VLAN 10 user port Fa0/3 on NL-HQ-SW1 with switchport port-security.
- Allowed MAC address to be learned and saved in the running config with switchport port-security mac-address sticky. 
- Ensured only one MAC address is learned on the port with switchport port-security maximum 1.
- Configured port violation mode shutdown on Fa0/3 so it goes into an err-disabled state when a different device is plugged in with switchport port-security violation shutdown. 

## How I verified it:
- Ensured configuration was as intended on Fa0/3 by checking the running config on that interface. IOS has maximum 1 and violation shutdown by default so they do not appear in the running config. 
```
interface FastEthernet0/3
 description Users
 switchport access vlan 10
 switchport mode access
 switchport nonegotiate
 switchport port-security
 switchport port-security mac-address sticky
 switchport port-security mac-address sticky 9c69.d392.e20c
 spanning-tree portfast
```

- Used a spare USB adapter NIC and cable plugged from the Acer to Fa0/3 on HQ-SW1 and confirmed it learned the MAC address with show mac address-table. 
```
NL-HQ-SW1#show mac address-table 
          Mac Address Table
-------------------------------------------

Vlan    Mac Address       Type        Ports
----    -----------       --------    -----
 All    0013.8049.7880    STATIC      CPU
 All    0100.0ccc.cccc    STATIC      CPU
 All    0100.0ccc.cccd    STATIC      CPU
 All    0100.0cdd.dddd    STATIC      CPU
  10    7c0e.ced0.c3e4    DYNAMIC     Fa0/1
  10    9c69.d392.e20c    STATIC      Fa0/3 
  20    7c0e.ced0.c3e4    DYNAMIC     Fa0/1
  99    7c0e.ced0.c3e4    DYNAMIC     Fa0/1
  99    b4a9.fc79.00d3    DYNAMIC     Fa0/24
 901    7c0e.ced0.c3e8    DYNAMIC     Fa0/21
 901    c001.7114.0000    DYNAMIC     Fa0/23
 902    7c0e.ced0.c3f6    DYNAMIC     Fa0/22
 902    c001.7114.0000    DYNAMIC     Fa0/23
```

- Confirmed the port-security settings on interface Fa0/3 with show port-security int f0/3. 
```
NL-HQ-SW1#show port-security int f0/3
Port Security              : Enabled
Port Status                : Secure-up
Violation Mode             : Shutdown
Aging Time                 : 0 mins
Aging Type                 : Absolute
SecureStatic Address Aging : Disabled
Maximum MAC Addresses      : 1
Total MAC Addresses        : 1
Configured MAC Addresses   : 0
Sticky MAC Addresses       : 1
Last Source Address        : 9c69.d392.e20c
Security Violation Count   : 0
```

- Verified the MAC address being tested on Fa0/3 actually belonged to the adapter NIC, checking on the Acer. 
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ ip -br link | grep -i 9c:69:d3:92:e2:0c
enx9c69d392e20c  UP             9c:69:d3:92:e2:0c <BROADCAST,MULTICAST,UP,LOWER_UP> 
```

- Triggered a violation by unplugging the ISP adapter NIC and connecting it to Fa0/3, with log messages generated as expected. The leading dot means the switch's clock isn't synchronized to anything authoritative. Also, the local time and time zone settings aren't in effect, since they were never configured on the switch. 
```
NL-HQ-SW1#
.Dec  6 13:02:18: %LINEPROTO-5-UPDOWN: Line protocol on Interface FastEthernet0/3, changed state to down
.Dec  6 13:02:19: %LINK-3-UPDOWN: Interface FastEthernet0/3, changed state to down
.Dec  6 13:02:47: %LINEPROTO-5-UPDOWN: Line protocol on Interface FastEthernet0/23, changed state to down
.Dec  6 13:02:48: %LINK-3-UPDOWN: Interface FastEthernet0/23, changed state to down
.Dec  6 13:02:52: %PM-4-ERR_DISABLE: psecure-violation error detected on Fa0/3, putting Fa0/3 in err-disable state
.Dec  6 13:02:52: %PORT_SECURITY-2-PSECURE_VIOLATION: Security violation occurred, caused by MAC address 00e0.4c45.0b08 on port FastEthernet0/3.
```

- Recovered the port from its err-disabled state with shut, no shut on Fa0/3. The violation does not clear the learned MAC, so recovery doesn't require relearning.
```
NL-HQ-SW1#show port-security address 
          Secure Mac Address Table
-------------------------------------------------------------------
Vlan    Mac Address       Type                Ports   Remaining Age
                                                         (mins)    
----    -----------       ----                -----   -------------
  10    9c69.d392.e20c    SecureSticky        Fa0/3        -
-------------------------------------------------------------------
Total Addresses in System (excluding one mac per port)     : 0
Max Addresses limit in System (excluding one mac per port) : 1024
```

- Verified Fa0/3 is back to normal, recovered and the output shows the last rogue MAC address that triggered the violation. The violating MAC starts with 00e0.4c, which is a Realtek prefix.
```
NL-HQ-SW1#sh port-security int f0/3
Port Security              : Enabled
Port Status                : Secure-up
Violation Mode             : Shutdown
Aging Time                 : 0 mins
Aging Type                 : Absolute
SecureStatic Address Aging : Disabled
Maximum MAC Addresses      : 1
Total MAC Addresses        : 1
Configured MAC Addresses   : 0
Sticky MAC Addresses       : 1
Last Source Address        : 00e0.4c45.0b08
Security Violation Count   : 0
```

- Confirmed the original host gets a DHCP lease in VLAN 10 again. 
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ nmcli -f DHCP4 device show enx9c69d392e20c
DHCP4.OPTION[1]:                        dhcp_client_identifier = 01:9c:69:d3:92:e2:0c
DHCP4.OPTION[2]:                        dhcp_lease_time = 86400
DHCP4.OPTION[3]:                        dhcp_server_identifier = 10.10.10.1
DHCP4.OPTION[4]:                        domain_name = northline.local
DHCP4.OPTION[5]:                        domain_name_servers = 1.1.1.1
```

- The DHCP binding table on NL-HQ-R1 corroborates this finding. 
```
NL-HQ-R1#show ip dhcp bind
Bindings from all pools not associated with VRF:
IP address          Client-ID/	 	    Lease expiration        Type
		    Hardware address/
		    User name
10.10.10.23         019c.69d3.92e2.0c       Mar 01 2002 08:48 PM    Automatic
```

- Pings to VLAN 10 gateway were successful. 
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ ping -c 4 -I enx9c69d392e20c 10.10.10.1 
PING 10.10.10.1 (10.10.10.1) from 10.10.10.23 enx9c69d392e20c: 56(84) bytes of data.
64 bytes from 10.10.10.1: icmp_seq=1 ttl=255 time=1.97 ms
64 bytes from 10.10.10.1: icmp_seq=2 ttl=255 time=9.99 ms
64 bytes from 10.10.10.1: icmp_seq=3 ttl=255 time=2.89 ms
64 bytes from 10.10.10.1: icmp_seq=4 ttl=255 time=2.24 ms

--- 10.10.10.1 ping statistics ---
4 packets transmitted, 4 received, 0% packet loss, time 3003ms
rtt min/avg/max/mdev = 1.965/4.270/9.987/3.317 ms
```

## What went wrong:
- Initial attempt at triggering a violation fell flat because the USB adapter MAC address was stuck to Fa0/3 and switching from the Acer to the MacBook made no difference from HQ-SW1's point of view. 

- Brief ISP outage when I borrowed the USB adapter on that link to test the violation. Fa0/23 went down at 13:02:48 and Tunnel0 between HQ-R1 and BR-R1 went from up/up to up/down. 

- It came back up at 13:04:17 and I confirmed Tunnel0 with show ip int br on HQ-R1 and pings across the tunnel from HQ-R1 to BR-R1 were successful. 
```
Tunnel0                    172.16.1.1      YES NVRAM  up                    up      
```
```
NL-HQ-R1#ping 172.16.1.2
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 172.16.1.2, timeout is 2 seconds:
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 48/57/68 ms
```

## Why it works:
- The switchport dynamically learns a MAC address after a device is plugged into it.
- This entry is configured sticky so it is entered as STATIC in the MAC address table. It is a secure address bound to the port and saved in the config, so it doesn't age out or move.
```
NL-HQ-SW1#show mac address-table 
          Mac Address Table
-------------------------------------------

Vlan    Mac Address       Type        Ports
----    -----------       --------    -----
 All    0013.8049.7880    STATIC      CPU
 All    0100.0ccc.cccc    STATIC      CPU
 All    0100.0ccc.cccd    STATIC      CPU
 All    0100.0cdd.dddd    STATIC      CPU
  10    7c0e.ced0.c3e4    DYNAMIC     Fa0/1
  10    9c69.d392.e20c    STATIC      Fa0/3 
  20    7c0e.ced0.c3e4    DYNAMIC     Fa0/1
  99    7c0e.ced0.c3e4    DYNAMIC     Fa0/1
  99    b4a9.fc79.00d3    DYNAMIC     Fa0/24
 901    7c0e.ced0.c3e8    DYNAMIC     Fa0/21
 901    c001.7114.0000    DYNAMIC     Fa0/23
 902    7c0e.ced0.c3f6    DYNAMIC     Fa0/22
 902    c001.7114.0000    DYNAMIC     Fa0/23
```

- When a different device is connected to that port, a shutdown violation is triggered, the port enters an err-disabled state and a log message is generated. 

## Runbook:
1. Symptom. A user reports no network. The switch logs the ERR_DISABLE and PSECURE_VIOLATION lines, which name the port and the MAC. 
2. Check. Confirm the port is err-disabled. Compare the last source MAC with the authorized sticky MAC.
3. Identify. Use the vendor prefix of the MAC, ask the user, and look at the desk.
4. Fix. Remove the unauthorized device first, then bounce the port. 
5. Verify. The port shows Secure-up, the sticky entry is still the authorized MAC, and the host gets a lease and can ping its gateway.
6. Exception. If the "rogue" device is a legitimate replacement PC, the old sticky entry has to be removed and the new one learned and saved. That's a change, not a routine recovery.


## Still to test:
- Counter retest from prediction 1. 
- Reload test from prediction 2.
- Switch log timestamps are still UTC with no time zone. They'll be configured with the NTP fix.
- NTP configuration with the ISP pointing at the Acer for persistent accurate time downstream to the switch. 
