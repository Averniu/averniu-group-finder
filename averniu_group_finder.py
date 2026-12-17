# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes
import json
import random
import threading
import time
import urllib2

ctypes.windll.kernel32.SetConsoleTitleW(u"Averniu Group Finder")

print_lock = threading.Lock()
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AverniuGroupFinder/1.0"


def log(msg):
    with print_lock:
        print(msg)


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


def check_group(webhook_url, semaphore):
    try:
        group_id = random.randint(1000000, 1150000)
        url = "https://groups.roblox.com/v1/groups/{0}".format(group_id)
        req = urllib2.Request(url, headers={"User-Agent": USER_AGENT})

        try:
            res = urllib2.urlopen(req, timeout=15)
            body = res.read().decode("utf-8")
            res.close()
        except urllib2.HTTPError as http_err:
            if http_err.code == 429:
                log("[-] Rate limited (429) - pausing 2s...")
                time.sleep(2)
            return
        except urllib2.URLError:
            return

        data = json.loads(body)
        if "errors" in data:
            return

        if data.get("isLocked"):
            log("[-] Group Locked: {0}".format(group_id))
        elif data.get("owner") is None and data.get("publicEntryAllowed") is True:
            group_link = "https://www.roblox.com/groups/{0}".format(group_id)
            send_webhook(webhook_url, "Hit: {0}".format(group_link))
            log("[+] HIT: {0}".format(group_link))
        elif data.get("owner") is None:
            log("[-] Unowned but No Entry Allowed: {0}".format(group_id))
        else:
            log("[-] Group Already Owned: {0}".format(group_id))

    except Exception as err:
        log("[!] Error: {0}".format(err))
    finally:
        semaphore.release()


def main():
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

    try:
        max_threads = int(raw_input("[-] How many threads: ").strip())
        if max_threads < 1:
            max_threads = 1
    except ValueError:
        max_threads = 10

    semaphore = threading.Semaphore(max_threads)
    log("[*] Scanning with {0} threads... Press Ctrl+C to stop.\n".format(max_threads))

    try:
        while True:
            semaphore.acquire()
            t = threading.Thread(target=check_group, args=(webhook_url, semaphore))
            t.daemon = True
            t.start()
    except KeyboardInterrupt:
        log("\n[*] Stopped by user.")


if __name__ == "__main__":
    main()