# Day 15: NTP and log timestamps
Ticket: NL-115

## Predictions:
What stratum will NL-HQ-R1 report once it's synced, and what stratum will NL-HQ-SW1 report? HQ-R1 and BR-R1 will be stratum 4 after synchronization. NL-HQ-SW1 will be stratum 5. (Correct)

How long after configuring it do you expect a router to show as synchronized? Is it instant, a few seconds, or minutes? Why? A few minutes for the synchronization to calibrate. NTP collects several samples from a server, filters them and then selects a source.
Result: Not measured. I didn't time how long each device took to show as synchronized.

If you reload NL-BR-R1 after this, will show clock be correct the moment it boots, or will it be wrong for a while? As long as I open the GNS3 project with the node started, it will be wrong for a while before adjusting.
Result: Not tested yet (see Still to test). My reasoning was off. After a reload the 881's clock starts wrong whether or not the ISP node is running, and stays wrong until NTP syncs again. The ISP node being up only decides whether it can sync.


## What I built:
- Made the GNS3 ISP node the authoritative time source for Northline Systems, setting its clock to current UTC time and serving at NTP stratum 3.
- Configured all three Northline Cisco devices to show local time and switch automatically for daylight saving.
- Configured NL-HQ-R1 and NL-BR-R1 to sync from the ISP over their circuits (203.0.113.1 and 203.0.113.5 respectively). 
- NL-HQ-SW1 is served NTP time by NL-HQ-R1 over the mgmt VLAN 99 (10.10.99.1).
- Configured log and debug timestamps on all three Cisco devices to show local date and time, with milliseconds and the time zone name. 

## How I verified it
- Verified with sh ntp status on all three Northline devices.
NL-HQ-R1
```
NL-HQ-R1#sh ntp status 
Clock is synchronized, stratum 4, reference is 203.0.113.1    
nominal freq is 250.0000 Hz, actual freq is 249.9871 Hz, precision is 2**19
ntp uptime is 124600 (1/100 of seconds), resolution is 4016
reference time is EEB74283.7621554F (21:02:03.461 NST Sun Nov 29 2026)
clock offset is 53.2609 msec, root delay is 18.25 msec
root dispersion is 88.28 msec, peer dispersion is 4.10 msec
loopfilter state is 'CTRL' (Normal Controlled Loop), drift is 0.000051535 s/s
system poll interval is 128, last update was 299 sec ago.
```
NL-BR-R1 
```
NL-BR-R1#sh ntp status       
Clock is synchronized, stratum 4, reference is 203.0.113.5    
nominal freq is 250.0000 Hz, actual freq is 249.9874 Hz, precision is 2**19
ntp uptime is 270700 (1/100 of seconds), resolution is 4016
reference time is EEB7411A.66FE5517 (20:56:02.402 NST Sun Nov 29 2026)
clock offset is -11.3671 msec, root delay is 5.43 msec
root dispersion is 28.69 msec, peer dispersion is 2.99 msec
loopfilter state is 'CTRL' (Normal Controlled Loop), drift is 0.000050435 s/s
system poll interval is 64, last update was 263 sec ago.
```
NL-HQ-SW1
```
NL-HQ-SW1#sh ntp status 
Clock is synchronized, stratum 5, reference is 10.10.99.1
nominal freq is 250.0000 Hz, actual freq is 250.0000 Hz, precision is 2**24
reference time is EEB743BC.5DAFDEB3 (21:07:16.365 NST Sun Nov 29 2026)
clock offset is 1.5499 msec, root delay is 20.72 msec
root dispersion is 90.62 msec, peer dispersion is 0.61 msec
```

- Verified NTP associations on both routers marked the ISP as selected peer and the switch synchronizes to 10.10.99.1, one stratum below the routers.
```
NL-HQ-R1#sh ntp associations 

  address         ref clock       st   when   poll reach  delay  offset   disp
*~203.0.113.1     127.127.7.1      3     66    128   377 15.137  53.260  4.632
 * sys.peer, # selected, + candidate, - outlyer, x falseticker, ~ configured
```
```
NL-BR-R1#sh ntp associations 

  address         ref clock       st   when   poll reach  delay  offset   disp
*~203.0.113.5     127.127.7.1      3    127    128   377  2.545   0.401  2.431
 * sys.peer, # selected, + candidate, - outlyer, x falseticker, ~ configured
```
```
NL-HQ-SW1#sh ntp associations 

      address         ref clock     st  when  poll reach  delay  offset    disp
*~10.10.99.1       203.0.113.1       4    51    64   17     2.5    1.55     0.6
 * master (synced), # master (unsynced), + selected, - candidate, ~ configured
```

- Confirmed the three Northline devices were set to NST with show clock detail.
```
NL-HQ-R1#sh clock detail 
21:14:17.923 NST Sun Nov 29 2026
Time source is NTP
```
```
NL-BR-R1#sh clock detail 
21:14:49.328 NST Sun Nov 29 2026
Time source is NTP
```
```
NL-HQ-SW1#sh clock detail 
21:15:06.368 NST Sun Nov 29 2026
Time source is NTP
```
- Confirmed the time zone and daylight saving rule in the running config (same two lines on all three devices, NL-HQ-R1 shown).
```
clock timezone NST -3 30
clock summer-time NDT recurring
```
- Tested by shut Fa1 on NL-BR-R1.
```
Nov 29 21:49:10.186 NST: %LINK-5-CHANGED: Interface FastEthernet1, changed state to administratively down
```
- Only captured a log line from NL-BR-R1. Log lines from NL-HQ-R1 and NL-HQ-SW1 still to add (see Still to test).

## What went wrong:

- Initially configured the ISP router to local time instead of UTC. 
- First noticed after running sh clock command on NL-BR-R1 to see it was off by exactly my UTC offset (3h 30 mins).
- Fixed by configuring the NTP master ISP node to current UTC time with clock set command.
- NTP passed the wrong time without complaint because the client trusts its server to be correct. A master with a hand-set clock is only as right as whoever sets it. Real networks give clients several (three or more) upstream sources, so one bad clock gets outvoted. With only two, NTP can see they disagree but can't tell which one is wrong. 
- Bouncing Fa4 cut BR-R1 off from its only NTP server, so log timestamps showed a leading dot (clock was synced before but NTP has since lost sync; a clock that was never synced shows an asterisk instead). Used the unused Fa1 for the log test instead.

## Why it works:
- NTP is a UDP protocol that synchronizes multiple network devices to a single UTC standard.
- NTP clients poll servers over UDP 123, with each reply carrying timestamps, which are used to work out delay and offset.
- The ISP is stratum 3 because I configured it as master at stratum 3, using its own hand-set clock as the reference (127.127.7.1). From there stratum counts hops, so the routers are 4 and the switch is 5.
- NTP always carries UTC, the time zone only changes the display. 
- Makes logging across multiple switches, routers and other network devices accurate. 

## Still to test:
- Reload NL-BR-R1, check show clock at boot and time how long it takes to sync.
- Capture a log line with local timestamps from NL-HQ-R1 and NL-HQ-SW1.

## Limitations:
- The SG105E (NL-BR-SW1) does not have NTP. Its web UI has no NTP settings. 
