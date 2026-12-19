# Day 25: Config backup script (NL-125)

## Predictions
- On Day 24 the MacBook's OpenSSH refused the 881s' SHA1-only key exchange. Will Netmiko on the Acer connect to them first time? Why or why not?
My hunch is that Netmiko gets the security level after installing necessary packages to SHA1 considering the 881s are slightly outdated. (Incorrect)

Result: Netmiko's Paramiko 5.1 library for SSH did not have SHA1 key exchange compatibility, while the routers are limited to SHA1 key exchange. Each side lists the methods it supports and they pick one from the overlap. Paramiko 5 and the 881 had no overlap. The fix was to pin Paramiko below 5 to allow the script run. 
```
Incompatible ssh peer (no acceptable kex algorithm)
```

- You run the script twice with nothing changed in between. Without the fix in requirement 6, how many files would git diff show, and which lines would cause it? 
I would expect 2 files from the two routers since they are NTP clients, and ntp clock-period changes as NTP adjusts the clock, so it differs between two runs a minute apart. The other volatile lines (! Last configuration change, ! NVRAM config last updated) only change when someone changes or saves the config. The switch isn't an NTP client, so its file would stay the same. (Written after the test.) 

- If HQ-SW1 is unreachable, what will the run print, what happens to configs/NL-HQ-SW1.txt, and what exit code do you expect? I expected the run to print some form of error message about the switch specifically with the config remaining unchanged. (Written after test)

Result: I ran a test for NL-HQ-SW1 with an incorrect ip address to simulate the switch being unreachable and the script presented a "No route to host" error response.  
```
2026-12-19 10:11:24 OK    NL-HQ-R1 (10.10.99.1, cisco_ios, user admin): unchanged
2026-12-19 10:11:26 OK    NL-BR-R1 (10.20.99.1, cisco_ios, user admin): unchanged
2026-12-19 10:11:29 FAIL  NL-HQ-SW1 (10.10.99.250, cisco_ios_telnet, user admin): OSError: [Errno 113] No route to host
2026-12-19 10:11:29 Done with failures: NL-HQ-SW1
exit code: 1
```
Exit code 1 as expected. I did not check the switch file right after the test, and the unexplained 11:07 rewrite means it can't be confirmed now. Retest with sha256sum before and after.

## What I built
- Built a Python script using Claude that runs on the Acer pulling the running config from NL-HQ-R1, NL-BR-R1 and NL-HQ-SW1 in one run with the device list living in a separate inventory file. This replaces about 8 manual commands per day. 
- Tested, debugged the SSH failure and ensured no credentials were left in the script, inventory or Git history, the script gets secrets at run time, after prompt since the secrets varied by device.
- The output is written to the existing files in configs/, masking the secrets.
- The script runs through all devices and one device failing does not stop the others, making each device get a timestamped success or failure line with the reason. 
- Ensured lines that change on every run without an actual config change are removed, so a second run leaves git status clean. 


## How I verified it
- I ran the backup script in the Acer's terminal:
```
source ~/venvs/northline/bin/activate
pip show paramiko | grep Version
python3 scripts/backup_configs.py; echo "exit code: $?"
```
- Verified all three Cisco devices backed up as expected. 
```
Version: 4.0.0

2026-12-19 10:10:28 Starting backup of 3 devices
2026-12-19 10:10:30 OK    NL-HQ-R1 (10.10.99.1, cisco_ios, user admin): unchanged
2026-12-19 10:10:32 OK    NL-BR-R1 (10.20.99.1, cisco_ios, user admin): unchanged
2026-12-19 10:10:36 OK    NL-HQ-SW1 (10.10.99.2, cisco_ios_telnet, user admin): unchanged
2026-12-19 10:10:36 Done, all devices saved
exit code: 0
```

- Today's config saves differed from the last commit because the old captures used my sed masking and the script's format is different. Git status still shows the configs as modified because they differ from the last commit, not because the second run changed them. The "unchanged" lines at 10:10 above prove a clean pull.

- Second back-to-back run at 11:17. git diff configs/ afterwards printed nothing.
```
2026-12-19 11:17:12 Starting backup of 3 devices
2026-12-19 11:17:15 OK    NL-HQ-R1 (10.10.99.1, cisco_ios, user admin): unchanged
2026-12-19 11:17:17 OK    NL-BR-R1 (10.20.99.1, cisco_ios, user admin): unchanged
2026-12-19 11:17:21 OK    NL-HQ-SW1 (10.10.99.2, cisco_ios_telnet, user admin): unchanged
2026-12-19 11:17:21 Done, all devices saved
exit code: 0
```

- Acer syslog shows the script's SSH logins on both routers at each run. HQ-SW1 isn't a syslog sender yet, so its Telnet logins don't appear.
```
2026-12-19T09:57:59.511635-03:30 10.255.0.1 192: *Feb  6 03:18:15.679 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 03:18:15 NST Wed Feb 6 2036
2026-12-19T10:10:30.739462-03:30 10.255.0.1 194: *Feb  6 03:30:47.207 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 03:30:47 NST Wed Feb 6 2036
2026-12-19T10:11:24.460448-03:30 10.255.0.1 196: *Feb  6 03:31:40.923 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 03:31:40 NST Wed Feb 6 2036
2026-12-19T09:58:02.020956-03:30 10.255.0.2 187: *Feb  6 03:18:16.765 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 03:18:16 NST Wed Feb 6 2036
2026-12-19T10:10:32.854275-03:30 10.255.0.2 189: *Feb  6 03:30:47.947 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 03:30:47 NST Wed Feb 6 2036
2026-12-19T10:11:26.586362-03:30 10.255.0.2 191: *Feb  6 03:31:41.678 NST: %SEC_LOGIN-5-LOGIN_SUCCESS: Login Success [user: admin] [Source: 10.10.99.10] [localport: 22] at 03:31:41 NST Wed Feb 6 2036
```
- Searched for unmasked secret, password and key lines: no matches.


## What went wrong
- I pasted `read -rs NL_PASS` together with the lines after it, so the next pasted line could have become the password. Fix: run `read -rs` on its own, or let the script prompt for each device.
- Both routers failed with "Incompatible ssh peer (no acceptable kex algorithm)". Paramiko 5.1 dropped SHA1 key exchange, which is all the 881s offer. Fix: pinned paramiko<5 in requirements.txt.
- In a new terminal, pip refused to install ("externally-managed-environment") and Python could not find netmiko. The virtual environment was not active. Fix: run `source ~/venvs/northline/bin/activate` in every new terminal.

## Why it works
- Inventory file: the device list lives in scripts/inventory.csv, so adding or changing a device means editing one line of data, not the code.
- Credentials: the password comes from an environment variable or a hidden prompt at run time. It is never written in the script, so it can't end up in Git.
- Masking: before saving, each line is checked against a list of patterns for secrets. A line like `enable secret 9 $9$...` is saved as `enable secret 9 <removed>`, so the config stays readable without exposing the hash.
- Volatile lines: some lines change on their own, like `! Last configuration change at`, `ntp clock-period` and the `Current configuration` byte count. Removing them means Git only shows a diff when the config really changed.
- Temp file: the new config is written to a .tmp file first and only then swapped in. If anything fails before that, the last good backup is left untouched.
- Failure handling: each device runs inside a try/except block. An error is caught, logged with its reason, and the loop moves on to the next device. At the end the script exits with code 1 if any device failed, so a scheduler or a person can tell the run was not clean.

## Observations
- The routers are limited to SHA1 key exchange, the script pins Paramiko below 5 to match, and real fix here is newer hardware (an ISR 1100 or anything running IOS XE). 
- BR-R1 was still logging *Feb 6 2036 at 10:11, so it hadn't synced NTP yet. The Acer's timestamp at the start of each line is the reliable one, which is the same boot-window finding as Day 24.
- At 11:07 all three files were rewritten although no device config changed. A rerun at 11:17 was unchanged. Shell history shows no command that touched configs/ between runs. Cause not found.

## Still to test
- Running config vs startup drift check. 
- Scheduling backups for all three Cisco devices.
- NL-BR-SW1 file retest with sha256sum.
