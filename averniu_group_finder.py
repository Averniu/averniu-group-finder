# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes
import json
import os
import random
import threading
import time
import urllib2

print_lock = threading.Lock()
stats_lock = threading.Lock()
checked_count = 0
hits_count = 0
cooldown_until = 0.0

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
BATCH_SIZE = 100
MIN_ID = 10000000
MAX_ID = 35000000


def update_title():
    title = u"Averniu Group Finder | Checked: {0} | Hits: {1}".format(checked_count, hits_count)
    ctypes.windll.kernel32.SetConsoleTitleW(title)


def log(msg):
    with print_lock:
        print(msg)


def load_proxies(filepath):
    if not os.path.isfile(filepath):
        return []
    proxies = []
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if not line.startswith("http://") and not line.startswith("https://"):
                line = "http://" + line
            proxies.append(line)
    return proxies


def send_webhook(webhook_url, message):
    payload = json.dumps({"content": message}).encode("utf-8")
    req = urllib2.Request(
        webhook_url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    resp = urllib2.urlopen(req, timeout=15)
    resp.close()


def fetch_json(url, proxies):
    req = urllib2.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })
    if proxies:
        proxy_url = random.choice(proxies)
        handler = urllib2.ProxyHandler({"http": proxy_url, "https": proxy_url})
        opener = urllib2.build_opener(handler)
        res = opener.open(req, timeout=10)
    else:
        res = urllib2.urlopen(req, timeout=15)

    body = res.read().decode("utf-8")
    res.close()
    return json.loads(body)


def verify_and_alert(group_id, group_name, webhook_url, proxies):
    global hits_count, cooldown_until
    v1_url = "https://groups.roblox.com/v1/groups/{0}".format(group_id)

    if not proxies:
        now = time.time()
        if now < cooldown_until:
            time.sleep(cooldown_until - now)
        time.sleep(0.6)

    try:
        details = fetch_json(v1_url, proxies)
    except urllib2.HTTPError as http_err:
        if http_err.code == 429:
            if not proxies:
                cooldown_until = time.time() + 15.0
                log("[-] Rate limited on v1 check (429) - pausing 15s...")
        else:
            log("[-] HTTP {0} verifying group {1}".format(http_err.code, group_id))
        return
    except Exception:
        return

    if details.get("isLocked"):
        log("[-] Group Locked: {0}".format(group_id))
    elif details.get("owner") is None and details.get("publicEntryAllowed") is True:
        with stats_lock:
            hits_count += 1
            update_title()
        group_link = "https://www.roblox.com/groups/{0}".format(group_id)
        safe_name = group_name.encode("ascii", "ignore") if group_name else "Unknown"
        send_webhook(webhook_url, "Hit: {0} ({1})".format(group_link, safe_name))
        log("[+] HIT: {0} ({1})".format(group_link, safe_name))
    else:
        log("[-] Unowned but No Entry Allowed: {0}".format(group_id))


def check_batch(webhook_url, proxies, semaphore):
    global checked_count, cooldown_until
    try:
        now = time.time()
        if not proxies and now < cooldown_until:
            time.sleep(cooldown_until - now)

        ids = [str(random.randint(MIN_ID, MAX_ID)) for _ in range(BATCH_SIZE)]
        batch_url = "https://groups.roblox.com/v2/groups?groupIds={0}".format(",".join(ids))

        try:
            payload = fetch_json(batch_url, proxies)
        except urllib2.HTTPError as http_err:
            if http_err.code == 429:
                if not proxies:
                    cooldown_until = time.time() + 15.0
                    log("[-] Rate limited on batch (429) - pausing 15s...")
            else:
                log("[-] HTTP {0} from Roblox batch API".format(http_err.code))
                time.sleep(2)
            return
        except Exception as net_err:
            if not proxies:
                log("[-] Network error: {0}".format(net_err))
                time.sleep(2)
            return

        groups = payload.get("data", [])
        if not groups:
            log("[-] Empty response from API")
            return

        with stats_lock:
            checked_count += len(groups)
            total = checked_count
            update_title()

        log("[*] Checked {0} groups... (last batch: {1} valid)".format(total, len(groups)))

        for grp in groups:
            if grp.get("owner") is None:
                gid = grp.get("id")
                gname = grp.get("name", "")
                if gid:
                    verify_and_alert(gid, gname, webhook_url, proxies)

    except Exception as err:
        log("[!] Error: {0}".format(err))
    finally:
        semaphore.release()


def main():
    update_title()
    print(r"""
____ _  _ ____ ____ _  _ _ _  _    ____ ____ ____ _  _ ___  
|__| |  | |___ |__/ |\ | | |  |    | __ |__/ |  | |  | |__] 
|  |  \/  |___ |  \ | \| | |__|    |__] |  \ |__| |__| |    
                                                            
____ _ _  _ ___  ____ ____ 
|___ | |\ | |  \ |___ |__/ 
|    | | \| |__/ |___ |  \ 
""")

    webhook_url = raw_input("[-] Enter your webhook url: ").strip()
    if not webhook_url.startswith("http"):
        print("[!] Invalid webhook URL.")
        return

    proxy_path = raw_input("[-] Path to proxies.txt (leave blank for proxyless): ").strip().strip('"')
    proxies = load_proxies(proxy_path) if proxy_path else []
    if proxy_path and not proxies:
        print("[!] File not found or empty - running proxyless.")
    elif proxies:
        print("[*] Loaded {0} proxies.".format(len(proxies)))

    try:
        max_threads = int(raw_input("[-] How many threads (1-2 recommended proxyless): ").strip())
        if max_threads < 1:
            max_threads = 1
    except ValueError:
        max_threads = 1

    semaphore = threading.Semaphore(max_threads)
    log("[*] Scanning 100 groups per request with {0} threads... Press Ctrl+C to stop.\n".format(max_threads))

    try:
        while True:
            semaphore.acquire()
            t = threading.Thread(target=check_batch, args=(webhook_url, proxies, semaphore))
            t.daemon = True
            t.start()
            if not proxies:
                time.sleep(1.0)
    except KeyboardInterrupt:
        log("\n[*] Stopped by user.")


if __name__ == "__main__":
    main()