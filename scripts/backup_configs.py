#!/usr/bin/env python3
"""Back up the running config of every Northline device into configs/.

Run from the Acer (the only host the NOC-MGMT ACL lets in):

    python3 scripts/backup_configs.py

Credentials are read at run time, per device. For a device named
NL-HQ-R1 the script looks for NL_PASS_NL_HQ_R1 first, then NL_PASS,
and prompts for the password if neither is set. Same for:
    NL_USER    login username (default: admin)
    NL_PASS    login password
    NL_ENABLE  enable secret (only needed if the user does not land in
               privileged exec mode; leave unset otherwise)

The script only runs show commands. It never changes a device and never
runs git. Exit code is 0 if every device was saved, 1 if any failed.
"""

import csv
import getpass
import os
import re
import sys
from datetime import datetime
from pathlib import Path

from netmiko import ConnectHandler

# Folders, worked out from where this file lives, so the script works
# no matter which directory you run it from.
REPO_ROOT = Path(__file__).resolve().parent.parent
INVENTORY = REPO_ROOT / "scripts" / "inventory.csv"
CONFIG_DIR = REPO_ROOT / "configs"

# Lines that change on every run even when nobody touched the config.
# Dropping them keeps git diff quiet unless something real changed.
VOLATILE = [
    re.compile(r"^Building configuration"),
    re.compile(r"^Current configuration\s*:"),
    re.compile(r"^! Last configuration change at"),
    re.compile(r"^! NVRAM config last updated at"),
    re.compile(r"^! No configuration change since last restart"),
    re.compile(r"^ntp clock-period"),
]

# Secrets to mask. Each pattern keeps the part before the secret (group 1)
# and replaces the secret itself with <removed>.
SECRETS = [
    re.compile(r"^(enable (?:secret|password)(?: level \d+)?(?: \d+)?) \S+"),
    re.compile(r"^(username \S+ .*?(?:secret|password)(?: \d+)?) \S+"),
    re.compile(r"^(\s*password(?: \d+)?) \S+"),
    re.compile(r"^(crypto isakmp key(?: \d+)?) \S+"),
    re.compile(r"^(\s*pre-shared-key(?: local| remote)?(?: \d+)?) \S+"),
    re.compile(r"^(snmp-server community) \S+"),
    re.compile(r"^(ntp authentication-key \d+ md5) \S+"),
    re.compile(r"^(\s*ip ospf message-digest-key \d+ md5(?: \d+)?) \S+"),
    re.compile(r"^(\s*ip ospf authentication-key(?: \d+)?) \S+"),
    re.compile(r"^(tacacs-server key(?: \d+)?) \S+"),
    re.compile(r"^(\s*key \d+) \S+$"),
    re.compile(r"^(\s*key-string(?: \d+)?) \S+"),
]


def log(message):
    """Print one line with a timestamp in front."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"{stamp} {message}", flush=True)


def load_inventory():
    """Read inventory.csv into a list of dicts (name, host, device_type)."""
    with open(INVENTORY, newline="") as f:
        return [row for row in csv.DictReader(f) if row["name"].strip()]


def get_credentials(device):
    """Credentials for one device: device-specific variable, then shared one, then prompt."""
    key = device["name"].replace("-", "_")  # NL-HQ-R1 becomes NL_HQ_R1

    def setting(name, default=""):
        return os.environ.get(f"{name}_{key}") or os.environ.get(name) or default

    username = setting("NL_USER", "admin")
    password = setting("NL_PASS") or getpass.getpass(f"Password for {username} on {device['name']}: ")
    enable = setting("NL_ENABLE")
    return username, password, enable


def clean_config(raw):
    """Drop volatile lines and mask secrets. Returns the text to save."""
    kept = []
    for line in raw.splitlines():
        if any(p.match(line) for p in VOLATILE):
            continue
        for p in SECRETS:
            line = p.sub(r"\1 <removed>", line)
        kept.append(line.rstrip())
    # Trim blank lines at the start and end, finish with one newline.
    return "\n".join(kept).strip("\n") + "\n"


def backup_device(device, username, password, enable):
    """Connect, pull the running config, save it. Returns 'updated' or 'unchanged'."""
    params = {
        "device_type": device["device_type"],
        "host": device["host"],
        "username": username,
        "password": password,
        "secret": enable,
        "conn_timeout": 10,
    }
    # The with-block closes the session even if something fails inside it.
    with ConnectHandler(**params) as conn:
        if not conn.check_enable_mode():
            if not enable:
                raise RuntimeError("not in privileged exec mode and NL_ENABLE is not set")
            conn.enable()
        raw = conn.send_command("show running-config", read_timeout=60)

    if "hostname" not in raw:
        # Guard against saving an error message or a half-read config.
        raise RuntimeError("output does not look like a running config")

    text = clean_config(raw)
    target = CONFIG_DIR / f"{device['name']}.txt"
    if target.exists() and target.read_text() == text:
        return "unchanged"

    # Write to a temporary file first, then swap it in, so the old backup
    # is only replaced by a complete new one.
    tmp = target.with_suffix(".tmp")
    tmp.write_text(text)
    tmp.replace(target)
    return "updated"


def main():
    devices = load_inventory()
    CONFIG_DIR.mkdir(exist_ok=True)

    # Ask for (or look up) every device's credentials before connecting,
    # so the prompts all come first and the run is not interrupted.
    creds = {d["name"]: get_credentials(d) for d in devices}

    failed = []
    log(f"Starting backup of {len(devices)} devices")
    for device in devices:
        username, password, enable = creds[device["name"]]
        label = f"{device['name']} ({device['host']}, {device['device_type']}, user {username})"
        try:
            result = backup_device(device, username, password, enable)
            log(f"OK    {label}: {result}")
        except Exception as err:
            # One bad device must not stop the rest, so catch and carry on.
            reason = str(err).strip().splitlines()[0] if str(err).strip() else type(err).__name__
            log(f"FAIL  {label}: {type(err).__name__}: {reason}")
            failed.append(device["name"])

    if failed:
        log(f"Done with failures: {', '.join(failed)}")
        return 1
    log("Done, all devices saved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
