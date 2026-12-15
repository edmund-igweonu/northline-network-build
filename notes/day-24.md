# Day 24: Management lockdown Ticket NL-124

## Predictions
- Which device checks the source address of an incoming SSH session, and on which lines? HQ-R1 checks the source address of incoming SSH session. (Partially correct)

Result: Every device checks its own sessions and on vty lines 0 to 15. 

- If the filter is applied in the wrong direction or on the wrong lines, what does a user-VLAN host see, and what does the Acer see? This security fails and hosts get SSH access. The Acer still gets access regardless. (Partially correct) 

Result: With the filter applied in the wrong direction, the list filters outward facing sessions and unauthorized users get in. If only lines 0 to 4 is covered, the Mac for example is refused until five open sessions and then it enters on line 5. 

- Why does the 2950 need a different approach from the routers? The 2950 is Telnet only with no SSH capability. (Partially correct)

Result: Also, Telnet sends password in clear text, so limiting who can connect is the only security measure the C2950 can afford. 

- A source the filter refuses never gets a login prompt. So what will the Acer's syslog show for a refused attempt, and how will you produce a real failed-login message for requirement 4? Not answered.

Result: The routers produced "IPACCESSLOGNP" for refused attempts stored on the Acer. A failed login can only come from a source the list permits, so I used a wrong password from the Acer.


## What I built
- Configured HQ-R1 and BR-R1 to accept SSH sessions only from the Acer (10.10.99.10) and deny from any other source with NOC-MGMT ACL applied on vty line on each device.
- Configured HQ-SW1 to accept Telnet sessions only from the Acer and refuse it from every other source with NOC-MGMT ACL applied on all vty lines. 
- Confirmed logging on both routers for failed login attempts (syslog foundation already set from Day 22).
- Ensured logs for refused connections were also logged with an explicit deny rule at the end of each ACL.
- Saved the running configurations on all 3 devices with write memory.

## How I verified it
- Confirmed logs from unauthorized hosts on the network to HQ and branch (MacBook assigned 10.10.10.50).

### HQ-R1
```
NL-HQ-R1#sh access-lists NOC-MGMT
Standard IP access list NOC-MGMT
    10 permit 10.10.99.10
    20 deny   any log (1 match) (tag = Denied)
NL-HQ-R1#sh access-lists NOC-MGMT
Standard IP access list NOC-MGMT
    10 permit 10.10.99.10 (8 matches)
    20 deny   any log (7 matches) (tag = Denied)
```
### BR-R1
```
NL-BR-R1#show access-lists NOC-MGMT
Standard IP access list NOC-MGMT
    10 permit 10.10.99.10 (14 matches)
    20 deny   any log (1 match) (tag = Denied)
NL-BR-R1#show access-lists NOC-MGMT
Standard IP access list NOC-MGMT
    10 permit 10.10.99.10 (14 matches)
    20 deny   any log (3 matches) (tag = Denied)
```
### HQ-SW1
- Testing this on the Mac with the nc -vz 10.10.99.2 23 command printed "Connection refused" on all three attempts.
```
NL-HQ-SW1#sh access-lists NOC-MGMT 
Standard IP access list NOC-MGMT
    permit 10.10.99.10 (4 matches)
    deny   any log
NL-HQ-SW1#sh access-lists NOC-MGMT
Standard IP access list NOC-MGMT
    permit 10.10.99.10 (10 matches)
    deny   any log (3 matches)
```

- Verified with logs from HQ and branch with a failed pass and then correct pass for successful login.
### HQ-R1
```
2026-12-15T11:18:47.776397-03:30 10.255.0.1 209: *Feb  6 03:55:34.915 NST: %SEC_LOGIN-4-LOGIN_FAILED: Login failed [user: admin] [Source: 10.10.99.10] [localport: 22] [Reason: Login Authentication Failed] at 03:55:34 NST Wed Feb 6 2036
2026-12-15T11:19:05.541365-03:30 10.255.0.1 210: *Feb  6 03:55:52.679 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 03:55:52 NST Wed Feb 6 2036
```

- The vty check only looks at the source explaining why it reads "denied 0 10.10.10.50 -> 0.0.0.0" and 1 packet then 4 packets due to rate limiting.
```
2026-12-15T10:57:39.669329-03:30 10.255.0.1 203: *Feb  6 03:34:26.927 NST: %SEC-6-IPACCESSLOGNP: list NOC-MGMT denied 0 10.10.10.50 -> 0.0.0.0, 1 packet  [Denied]
2026-12-15T10:59:42.028620-03:30 10.255.0.1 204: *Feb  6 03:36:29.279 NST: %SYS-5-CONFIG_I: Configured from console by admin on vty0 (10.10.99.10)
2026-12-15T11:03:38.878293-03:30 10.255.0.1 205: *Feb  6 03:40:26.115 NST: %SEC-6-IPACCESSLOGNP: list NOC-MGMT denied 0 10.10.10.50 -> 0.0.0.0, 4 packets  [Denied]
```

### BR-R1
```
2026-12-15T12:03:59.828598-03:30 10.255.0.2 213: Dec 15 12:03:58.776 NST: %SEC_LOGIN-4-LOGIN_FAILED: Login failed [user: admin] [Source: 10.10.99.10] [localport: 22] [Reason: Login Authentication Failed] at 12:03:58 NST Tue Dec 15 2026
2026-12-15T12:04:02.812666-03:30 10.255.0.2 214: Dec 15 12:04:01.761 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 12:04:01 NST Tue Dec 15 2026
2026-12-15T12:07:36.399372-03:30 10.255.0.2 215: Dec 15 12:07:35.351 NST: %SEC-6-IPACCESSLOGNP: list NOC-MGMT denied 0 10.10.10.50 -> 0.0.0.0, 2 packets  [Denied]
```

- Verified ACL were applied to the relevant vty lines on all devices with sh run | section vty. 
### HQ-R1 
```
NL-HQ-R1#sh run | section include vty
line vty 0 4
 access-class NOC-MGMT in
 password 7 <redacted>
 login local
 transport input ssh
line vty 5 15
 access-class NOC-MGMT in
 login local
 transport input ssh
```
### BR-R1
```
NL-BR-R1#sh run | section include vty
line vty 0 4
 access-class NOC-MGMT in
 password 7 <redacted>
 login local
 transport input ssh
line vty 5 15
 access-class NOC-MGMT in
 login local
 transport input ssh
```
### HQ-SW1
```
line vty 0 4
 access-class NOC-MGMT in
 login local
 transport input telnet
line vty 5 15
 access-class NOC-MGMT in
 login local
 transport input telnet
```
- Tested config pulls with ssh admin@10.10.99.1 "show running-config" > configs/NL-HQ-R1.txt and ssh admin@10.20.99.1 "show running-config" > configs/NL-BR-R1.txt on both routers and telnet 10.10.99.2 | tee configs/NL-HQ-SW1.txt on the switch successfully.

- Gained console access on all 3 devices successfully. 

## What went wrong
- The Mac showed a SHA1 key exchange error when I initially tried to SSH into the routers. 
- I could not see the logs for failed login attempts on BR-R1 initially, but I still had tail -f session open for HQ-R1 logs so nothing showed up. Fixed by referencing the right 10.255.0.x.log on the Acer. 

## Why it works
- An ACL on each device permits only the workstation ip address 10.10.99.10 and explicitly denies all others. 
- The ACL is applied on all vty lines with access-class NOC-MGMT in on the devices. 
- Access-class on vty lines is used instead of interface ACL as it covers every address on the device without touching user traffic. 
- This grants SSH/Telnet access to the Acer and refuses anything else. 

## Observations
- Both routers booted up with a 2036 date and logs with it until NTP syncs. The HQ-R1 lines show it because I tested HQ-R1 first. BR-R1 had synced by the time I tested it.
- The Acer's timestamp on the left of each line is the reliable one. 
- This was after full synchronization on HQ-R1. 
```
2026-12-15T13:17:22.187514-03:30 10.255.0.1 226: Dec 15 13:17:21.115 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 13:17:21 NST Tue Dec 15 2026
```

## Still to test
- How long after a power-on both routers take to sync. 
- Stretch testing TACACS+ against tac_plus on the Acer, with local fallback if server is down. 
- Stronger SSH key exchange on the 881s. 
- Remove unused vty 0 4 line password. 
