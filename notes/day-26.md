# Day 26: Port mirroring to the NOC Ticket NL-126

## Predictions 
- Once the port becomes a mirror destination, can the Acer's capture adapter still send or receive normal traffic through it? Why?
My guess is that the adapter will not be able to transmit normal traffic. The link will capture traffic from the source port solely. (Correct)
Result: This is confirmed with the show monitor output on HQ-SW1. Frames sent by Acer into Fa0/2 are dropped by the switch. 
```
          Ingress: Disabled
```

- The source port is a trunk. Will the captured frames show 802.1Q VLAN tags? Explain your reasoning. The source port should show 802.1q tags in wire capture. As it mirrors traffic from the source. (Incorrect)
Result: With Native encapsulation, the switch sends the copies untagged, the way an access port would. Every captured line showed ethertype IPv4 (0x0800) with no vlan id. 
```
    Encapsulation : Native
```

- Of the three test flows in requirement 4, which can you read in the capture (addresses, contents) and which only show as encrypted payload? No prediction before test. 
Result: The capture showed ICMP fully readable (including addresses, seq number and replies). SNMPv3 showed user, security flags and engine ID in the clear but PDU encrypted. SSH TCP handshake and banners readable, the rest is encrypted. 

HQ-R1's encrypted reply to the poll that worked.
```
10:42:42.510199 IP 10.10.99.1.161 > 10.10.99.10.39481:  F=ap U="noc-poller" [!scoped PDU]56_21_f5_b3_04_5f_f3_a5_34_27_e2_a6_88_64_1f_64_fc_2e_be_e3_8d_ba_12_45_36_21_9f_82_fd_90_b9_1c_29_a8_02_cb_91_15_4c_fd_6b_50_93_70_9a_bf_ef_ad_dc_9a_19_c0_04_15_9f_f5_fe_4a_e0_ee_9d_37_24_8f_4c_3f_b4_92_b0_15_4a_e4_9e_96_13_cc_54_41_b0_33_b4_9c_fc_bd_25_0c_af_0a_01
```
```
10:43:48.483225 b4:a9:fc:79:00:d3 > 7c:0e:ce:d0:c3:e4, ethertype IPv4 (0x0800), length 97: 10.10.99.10.58794 > 10.20.99.1.22: Flags [P.], seq 1:44, ack 1, win 64240, length 43: SSH: SSH-2.0-OpenSSH_9.6p1 Ubuntu-3ubuntu13.20
10:43:48.484406 7c:0e:ce:d0:c3:e4 > b4:a9:fc:79:00:d3, ethertype IPv4 (0x0800), length 60: 10.20.99.1.22 > 10.10.99.10.58794: Flags [.], ack 44, win 4085, length 0
10:43:48.485735 7c:0e:ce:d0:c3:e4 > b4:a9:fc:79:00:d3, ethertype IPv4 (0x0800), length 73: 10.20.99.1.22 > 10.10.99.10.58794: Flags [P.], seq 1:20, ack 44, win 4085, length 19: SSH: SSH-2.0-Cisco-1.25
```

## What I built
- Configured interface Fa0/2 on NL-HQ-SW1 to mirror traffic from interface Fa0/1 (uplink to HQ-R1). 
- Started monitor session 1 on Fa0/1 using "monitor session 1 source interface fastEthernet0/1 both".
- Configured destination port Fa0/2 using "monitor session 1 destination interface fastEthernet0/2". 
- Ensured today's configuration was saved in startup-config entering "write memory". 
- Set USB adapter enx9c69d392e20c unmanaged with no IPv4 and IPv6 off and started captures entering the command "sudo tcpdump -i enx9c69d392e20c -e -nn -w ~/captures/day26.pcap". 

## How I verified it
- I confirmed Fa0/1 on HQ-SW1 was uplink to HQ-R1 using show cdp neighbors.
```
NL-HQ-R1.northline.local
                 Fas 0/1            142        R B S I    Cisco 881GFas 0
```

- I verified Fa0/2 had monitoring status and the description was as entered using show interfaces status. 
```
Fa0/2     SPAN to Acer captu monitoring   10         a-full  a-100 10/100BaseTX
```

- Verified the appropriate source and destination ports using show monitor.
```
NL-HQ-SW1#sh monitor 
Session 1
---------
Type              : Local Session
Source Ports      :
    Both          : Fa0/1
Destination Ports : Fa0/2
    Encapsulation : Native
          Ingress: Disabled

```

- Confirmed the configurations survived a reboot using sh monitor after reloading HQ-SW1. 
```
NL-HQ-SW1#sh monitor 
Session 1
---------
Type              : Local Session
Source Ports      :
    Both          : Fa0/1
Destination Ports : Fa0/2
    Encapsulation : Native
          Ingress: Disabled
```
```
NL-HQ-SW1 uptime is 8 minutes
```

- Verified ICMP traffic on the link appears from the mirrored port. 
```
10:31:54.266366 b4:a9:fc:79:00:d3 > 7c:0e:ce:d0:c3:e4, ethertype IPv4 (0x0800), length 98: 10.10.99.10 > 10.20.99.1: ICMP echo request, id 9661, seq 1, length 64
10:31:54.267144 7c:0e:ce:d0:c3:e4 > b4:a9:fc:79:00:d3, ethertype IPv4 (0x0800), length 98: 10.20.99.1 > 10.10.99.10: ICMP echo reply, id 9661, seq 1, length 64
10:31:55.270964 b4:a9:fc:79:00:d3 > 7c:0e:ce:d0:c3:e4, ethertype IPv4 (0x0800), length 98: 10.10.99.10 > 10.20.99.1: ICMP echo request, id 9661, seq 2, length 64
10:31:55.271829 7c:0e:ce:d0:c3:e4 > b4:a9:fc:79:00:d3, ethertype IPv4 (0x0800), length 98: 10.20.99.1 > 10.10.99.10: ICMP echo reply, id 9661, seq 2, length 64
```

- Backed up all three Cisco devices using the python script from Day 25 successfully, and pulled lines from the running-config showing the monitoring configurations. The source line does not say "both" because both directions is the default and IOS leaves defaults out of the config. 
```
2026-12-21 11:02:50 Starting backup of 3 devices
2026-12-21 11:02:52 OK    NL-HQ-R1 (10.10.99.1, cisco_ios, user admin): unchanged
2026-12-21 11:02:55 OK    NL-BR-R1 (10.20.99.1, cisco_ios, user admin): unchanged
2026-12-21 11:02:59 OK    NL-HQ-SW1 (10.10.99.2, cisco_ios_telnet, user admin): updated
2026-12-21 11:02:59 Done, all devices saved
(northline) eddy-igweonu@eddy-igweonu-Aspire-A515-54:~/northline-network-build$ grep -i monitor configs/NL-HQ-SW1.txt
monitor session 1 source interface Fa0/1
monitor session 1 destination interface Fa0/2
```
- SSH to HQ-R1 (10:42) and BR-R1 (10:43) worked during the capture, and the 11:02 backup reached all three devices with the mirror active.

## What went wrong
- I initially entered the wrong password when triggering an SNMP capture on the link which repeated once a second from the same source port, 54741 (one failed attempt, retried five times).
```
10:41:38.380959 b4:a9:fc:79:00:d3 > 7c:0e:ce:d0:c3:e4, ethertype IPv4 (0x0800), length 192: 10.10.99.10.54741 > 10.10.99.1.161:  F=apr U="noc-poller" [!scoped PDU]ff_88_c2_09_d3_f9_82_19_c4_7e_6e_a3_68_2d_90_46_0f_4e_90_1e_ef_30_4e_71_98_a9_87_2b_67_aa_71_e3_ce_2b_ae_11_db_1d_fd_b0_7d_8c_39_20_3b_e7_de_35_4a_89_2a_2e_4d_07_16_3e_f6_4c_b4_47_57_c5
10:41:39.382338 b4:a9:fc:79:00:d3 > 7c:0e:ce:d0:c3:e4, ethertype IPv4 (0x0800), length 192: 10.10.99.10.54741 > 10.10.99.1.161:  F=apr U="noc-poller" [!scoped PDU]9b_b1_21_a6_16_e9_06_d7_82_59_c3_d8_26_d7_3d_6f_98_bd_7c_03_53_c1_59_25_ad_62_53_c3_8f_b9_c1_2a_65_81_7f_26_71_d4_69_61_d5_62_7a_10_f9_c1_13_b2_62_c5_1f_09_d5_42_b8_d7_55_1e_85_d7_20_b6
```

- The Acer could not decode the Object Identifiers by name and brought up error messages until I used the numbers. 
```
sysName.0: Unknown Object Identifier (Sub-id not found: (top) -> sysName)
sysUpTime.0: Unknown Object Identifier (Sub-id not found: (top) -> sysUpTime)
```

## Why it works
- Port mirroring copies frames from the source port Fa0/1 to the destination port Fa0/2. 
- The mirroring port is passive, source port transmits traffic normally and the switch sends a copy to Fa0/2.
- However, the destination port stops acting like a normal port and becomes solely a mirror port of whatever traffic on Fa0/1.

## Observations
- BR-R1 advertised mss 536 for SYN-ACK while HQ-R1 advertised mss 1460. IOS uses 536 by default when the other end is not on a directly connected network, so the Acer sent BR-R1 smaller segments. 
- The capture shows Acer pings and SNMP-polls 10.20.50.1 and 10.10.30.1 which are not Northline subnets, this is likely leftover from previous labs. 
```
10:31:42.451428 b4:a9:fc:79:00:d3 > 7c:0e:ce:d0:c3:e4, ethertype IPv4 (0x0800), length 98: 10.10.99.10 > 10.20.50.1: ICMP echo request, id 15493, seq 1, length 64
10:31:42.950907 b4:a9:fc:79:00:d3 > 7c:0e:ce:d0:c3:e4, ethertype IPv4 (0x0800), length 98: 10.10.99.10 > 10.20.50.1: ICMP echo request, id 15493, seq 2, length 64
10:31:48.959480 b4:a9:fc:79:00:d3 > 7c:0e:ce:d0:c3:e4, ethertype IPv4 (0x0800), length 98: 10.10.99.10 > 10.10.30.1: ICMP echo request, id 15499, seq 0, length 64
10:31:49.459724 b4:a9:fc:79:00:d3 > 7c:0e:ce:d0:c3:e4, ethertype IPv4 (0x0800), length 98: 10.10.99.10 > 10.10.30.1: ICMP echo request, id 15499, seq 1, length 64
```

## Still to test
- Real Vlan10 host when I buy another spare adapter (Used the two extra ones I have). 
- Capture NAT in action mirroring HQ-R1's ISP circuit port and pinging 203.0.113.1 on both sides and show its address before and after translation. 
