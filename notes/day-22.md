# Day 22: Central syslog 

## Ticket NL-122

## Predictions
- Every line in the collector file will carry two times: one stamped by the Acer when the message arrived, and one inside the router's own message. Which is which, and what will HQ-R1's lines look like if its clock is still wrong? 

Result: The ISO timestamp is the Acer's arrival time, the NST timestamp is the router's clock, and the router runs about 1 second behind the Acer. HQ-R1's clock was correct today with NTP working as intended, no 2002 dates.


- Which path does BR-R1's syslog take to reach the Acer today? If Vlan100 went down, would logs from BR-R1 still arrive, and what source address would the Acer see? 
Syslog traffic will take the mgmt path (Vlan 99) via Vlan100 to C2950's Fa0/24 port. If Vlan100 went down, logs should still arrive from BR-R1 through Tunnel0 to HQ-R1 and then via OSPF to Vlan99 on HQ-R1's Fa0 trunk port to the C2950 and then to the Acer via NOC mgmt port (Fa0/24). Source address will be 10.255.0.2. (Correct)

Result: Confirmed correct and verified with traceroute to 10.10.99.10 sourced from branch's loopback. 
```
NL-BR-R1#traceroute 10.10.99.10 source loopback 0
Type escape sequence to abort.
Tracing the route to 10.10.99.10
VRF info: (vrf in name/id, vrf out name/id)
  1 172.16.0.1 4 msec 0 msec 4 msec
  2 10.10.99.10 8 msec 0 msec 4 msec
```

- Syslog runs over UDP. If you stop the collector for a minute, make a config change, then start the collector again, what will you find at the collector and on the router? If the collector is stopped for any reason logs sent to 10.10.99.10 will be lost as UDP protocols do not guarantee delivery. The logs lost will still be in the device's local buffer but nowhere on the collector.

Result:
The description change on BR-R1 Lo0 was logged on the router (removed after test).
```
Dec 12 21:04:20.315 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 21:04:20 NST Sat Dec 12 2026
Dec 12 21:05:22.966 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:interface Loopback0 
Dec 12 21:05:43.119 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:description syslog interface
```

Both messaged reached the Acer, but with rsyslog stopped the Acer's kernel replied ICMP port unreachable and dropped them. BR-R1 ignored the ICMP and did not resend. The two lines exist only in BR-R1's local buffer. Prediction correct.
```
21:05:23.975900 enp1s0 In  IP 10.255.0.2.49280 > 10.10.99.10.514: SYSLOG local7.notice, length: 109
21:05:23.975940 enp1s0 Out IP 10.10.99.10 > 10.255.0.2: ICMP 10.10.99.10 udp port 514 unreachable, length 145
21:05:44.128894 enp1s0 In  IP 10.255.0.2.49280 > 10.10.99.10.514: SYSLOG local7.notice, length: 117
21:05:44.128950 enp1s0 Out IP 10.10.99.10 > 10.255.0.2: ICMP 10.10.99.10 udp port 514 unreachable, length 153
```

Gap at the collector. File ends at message 74 (20:45). The 21:04 login and both 21:05 PARSER lines exist only in BR-R1's buffer.
```
2026-12-12T20:37:40.647017-03:30 10.255.0.2 72: Dec 12 20:37:39.632 NST: %SYS-6-TTY_EXPIRE_TIMER: (exec timer expired, tty 8 (10.10.99.10)), user admin
2026-12-12T20:37:40.647017-03:30 10.255.0.2 73: Dec 12 20:37:39.632 NST: %SYS-6-LOGOUT: User admin has exited tty session 8(10.10.99.10)
2026-12-12T20:45:26.869280-03:30 10.255.0.2 74: Dec 12 20:45:25.855 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 20:45:25 NST Sat Dec 12 2026
```

## What I built
- Ran a syslog collector from Acer (10.10.99.10) accepting messages from Northline Systems on UDP 514, separate from the workstation's system logs. 
- Configured HQ-R1 and BR-R1 to send logs from its own loopback interface (10.255.0.1 and 10.255.0.2 respectively) with logging source-interface loopback 0.
- Configured the Acer as the syslog server host on each of the routers with logging host 10.10.99.10.
- Allowed severity level informational and above only to the collector with logging trap 6. 
- Configured a local buffered log on HQ-R1 and BR-R1 with logging buffered 51200 6 so events are not lost when Acer is down. 
- Made each router send log lines for every command entered on each router with user name and command details in archive config mode. 
- Made each router send log line for failed and successful SSH login attempts with login on-failure log and login on-success log. 
- Saved both configurations in startup-config with write memory.

## How I verified it
- Verified the severity level, buffer configuration, syslogs were sent to Acer (10.10.99.10) with show logging on both routers. 
### HQ-R1
```
NL-HQ-R1#show logging 
Syslog logging: enabled (0 messages dropped, 4 messages rate-limited, 0 flushes, 0 overruns, xml disabled, filtering disabled)

    Buffer logging:  level informational, 5 messages logged, xml disabled,
                    filtering disabled

No active filter modules.

    Trap logging: level informational, 63 message lines logged
        Logging to 10.10.99.10  (udp port 514, audit disabled,
              link up),
              8 message lines logged, 
              0 message lines rate-limited, 
              0 message lines dropped-by-MD, 
              xml disabled, sequence number disabled
              filtering disabled
        Logging Source-Interface:       VRF Name:
        Loopback0                       

Log Buffer (51200 bytes):

Dec 12 19:38:31.008 NST: %SYS-5-LOG_CONFIG_CHANGE: Buffer logging: level informational, xml disabled, filtering disabled, size (51200)
Dec 12 19:41:30.095 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:notify syslog 
Dec 12 19:42:01.132 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:notify syslog contenttype plaintext 
Dec 12 19:42:06.736 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:hidekeys 
Dec 12 19:48:42.722 NST: %SYS-5-CONFIG_I: Configured from console by admin on vty0 (10.10.99.10)
```
### BR-R1
```
NL-BR-R1#show logging 
Syslog logging: enabled (0 messages dropped, 2 messages rate-limited, 0 flushes, 0 overruns, xml disabled, filtering disabled)

    Buffer logging:  level informational, 5 messages logged, xml disabled,
                    filtering disabled

No active filter modules.

    Trap logging: level informational, 57 message lines logged
        Logging to 10.10.99.10  (udp port 514, audit disabled,
              link up),
              6 message lines logged, 
              0 message lines rate-limited, 
              0 message lines dropped-by-MD, 
              xml disabled, sequence number disabled
              filtering disabled
        Logging Source-Interface:       VRF Name:
        Loopback0                       

Log Buffer (51200 bytes):

Dec 12 19:45:08.326 NST: %SYS-5-LOG_CONFIG_CHANGE: Buffer logging: level informational, xml disabled, filtering disabled, size (51200)
Dec 12 19:46:29.645 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:notify syslog 
Dec 12 19:46:42.798 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:notify syslog contenttype plaintext 
Dec 12 19:46:47.454 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:hidekeys 
Dec 12 19:47:03.027 NST: %SYS-5-CONFIG_I: Configured from console by admin on vty0 (10.10.99.10)
```

- Verified logs were being sent as intended to the Acer in path /var/log/northline/10.255.0.x.log.
```
eddy-igweonu@eddy-igweonu-Aspire-A515-54:~$ ls /var/log/northline/
10.10.99.1.log  10.255.0.1.log  10.255.0.2.log
```
```
==> /var/log/northline/10.255.0.1.log <==
2026-12-12T19:33:52.094138-03:30 10.255.0.1 57: Dec 12 19:33:46.017 NST: %SYS-5-CONFIG_I: Configured from console by admin on vty0 (10.10.99.10)
2026-12-12T19:33:53.094131-03:30 10.255.0.1 58: Dec 12 19:33:52.018 NST: %SYS-6-LOGGINGHOST_STARTSTOP: Logging to host 10.10.99.10 port 514 started - reconnection
2026-12-12T19:38:32.086503-03:30 10.255.0.1 59: Dec 12 19:38:31.008 NST: %SYS-5-LOG_CONFIG_CHANGE: Buffer logging: level informational, xml disabled, filtering disabled, size (51200)
2026-12-12T19:41:31.177083-03:30 10.255.0.1 60: Dec 12 19:41:30.095 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:notify syslog 
2026-12-12T19:42:02.215174-03:30 10.255.0.1 61: Dec 12 19:42:01.132 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:notify syslog contenttype plaintext 
2026-12-12T19:42:07.819489-03:30 10.255.0.1 62: Dec 12 19:42:06.736 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:hidekeys 

==> /var/log/northline/10.255.0.2.log <==
2026-12-12T19:44:16.002576-03:30 10.255.0.2 52: Dec 12 19:44:14.983 NST: %SYS-6-LOGGINGHOST_STARTSTOP: Logging to host 10.10.99.10 port 514 started - CLI initiated
2026-12-12T19:45:09.345052-03:30 10.255.0.2 53: Dec 12 19:45:08.326 NST: %SYS-5-LOG_CONFIG_CHANGE: Buffer logging: level informational, xml disabled, filtering disabled, size (51200)
2026-12-12T19:46:30.665060-03:30 10.255.0.2 54: Dec 12 19:46:29.645 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:notify syslog 
2026-12-12T19:46:43.817615-03:30 10.255.0.2 55: Dec 12 19:46:42.798 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:notify syslog contenttype plaintext 
2026-12-12T19:46:48.473907-03:30 10.255.0.2 56: Dec 12 19:46:47.454 NST: %PARSER-5-CFGLOG_LOGGEDCMD: User:admin  logged command:hidekeys 
2026-12-12T19:47:04.055975-03:30 10.255.0.2 57: Dec 12 19:47:03.027 NST: %SYS-5-CONFIG_I: Configured from console by admin on vty0 (10.10.99.10)

==> /var/log/northline/10.255.0.1.log <==
2026-12-12T19:48:43.806950-03:30 10.255.0.1 63: Dec 12 19:48:42.722 NST: %SYS-5-CONFIG_I: Configured from console by admin on vty0 (10.10.99.10)
```

- Verified successful and failed SSH logins were sent as intended. 
```
2026-12-12T19:54:42.903965-03:30 10.255.0.1 68: Dec 12 19:54:41.772 NST: %SEC_LOGIN-4-LOGIN_FAILED: Login failed [user: admin] [Source: 10.10.99.10] [localport: 22] [Reason: Login Authentication Failed] at 19:54:41 NST Sat Dec 12 2026
2026-12-12T19:54:52.700902-03:30 10.255.0.1 69: Dec 12 19:54:51.568 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 19:54:51 NST Sat Dec 12 2026
```
```
2026-12-12T20:27:38.613380-03:30 10.255.0.2 70: Dec 12 20:27:37.597 NST: %SEC_LOGIN-4-LOGIN_FAILED: Login failed [user: admin] [Source: 10.10.99.10] [localport: 22] [Reason: Login Authentication Failed] at 20:27:37 NST Sat Dec 12 2026
2026-12-12T20:27:40.157444-03:30 10.255.0.2 71: Dec 12 20:27:39.141 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 20:27:39 NST Sat Dec 12 2026
```

- Packet capture on Acer using tcpdump listening for syslog messages.
```
19:31:20.549165 enp1s0 In  IP 10.10.99.1.56258 > 10.10.99.10.514: SYSLOG local7.info, length: 124
19:33:52.094084 enp1s0 In  IP 10.255.0.1.56215 > 10.10.99.10.514: SYSLOG local7.notice, length: 105
19:33:53.094072 enp1s0 In  IP 10.255.0.1.56215 > 10.10.99.10.514: SYSLOG local7.info, length: 123
19:38:32.086433 enp1s0 In  IP 10.255.0.1.56215 > 10.10.99.10.514: SYSLOG local7.notice, length: 143
19:41:31.177034 enp1s0 In  IP 10.255.0.1.56215 > 10.10.99.10.514: SYSLOG local7.notice, length: 103
19:42:02.215118 enp1s0 In  IP 10.255.0.1.56215 > 10.10.99.10.514: SYSLOG local7.notice, length: 125
19:42:07.819446 enp1s0 In  IP 10.255.0.1.56215 > 10.10.99.10.514: SYSLOG local7.notice, length: 98
19:44:16.002523 enp1s0 In  IP 10.255.0.2.49280 > 10.10.99.10.514: SYSLOG local7.info, length: 124
19:45:09.344987 enp1s0 In  IP 10.255.0.2.49280 > 10.10.99.10.514: SYSLOG local7.notice, length: 143
19:46:30.664987 enp1s0 In  IP 10.255.0.2.49280 > 10.10.99.10.514: SYSLOG local7.notice, length: 103
```

## What went wrong
- The first syslog message from HQ-R1 was misfiled after changing the source interface mid config (sent from 10.10.99.1 before the source interface was set, so it landed in 10.10.99.1.log).
- rsyslog on the Acer warned that imudp was already loaded. A forgotten /etc/rsyslog.d/10-remote.conf from Nov 11 was also listening on UDP 514 (moved it to /root/10-remote.conf.bak).
- HQ-R1 had buffer logging disabled, so before today it kept no local log history (turned that on today).

## Why it works
- A loopback source was chosen on HQ-R1 and BR-R1 to keep a consistent sender across multiple different paths to Mgmt Vlan99. 
- Bound the UDP input to its own ruleset keeping Northline logs out of /var/log/syslog on the Acer. 
- Logs are sent to the workstation from each router but syslog runs over UDP which does not guarantee delivery as it makes a best effort attempt and just sends it. 


## Still to test
- Config NL-HQ-SW1 syslog to Acer collector.

## Still to check
- Something on Acer at 172.18.0.2 pings 8.8.8.8 5 times a second over Wi-Fi. Likely Docker container from past labs involving LibreNMS.
- Also, pings to 10.20.50.1 and 10.10.30.1, likely same LibreNMS leftover.
