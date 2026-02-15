#!/usr/bin/env python3

import asyncio
import json
import os
import random
import time

from meshcore import MeshCore, EventType

# Set these to connect to your client radio.
ADDRESS = os.getenv("ADDR")
PIN = int(os.getenv("PIN"), 10)

PUBLIC = 0

class Error(Exception):
    pass

logf = open("log.txt", "a")

def log(s):
    logf.write(s + "\n")
    logf.flush()
    print(s)

async def cmd(f, *args, **kw):
    result = await f(*args, **kw)
    if result.type == EventType.ERROR:
        raise Error(result.payload)
    return result.payload

async def get_gps(mc):
    r = await cmd(mc.commands.get_self_telemetry)
    # {'pubkey_pre': '75ba5657bd74', 'lpp': [{'channel': 1, 'type': 'voltage', 'value': 4.16}, {'channel': 1, 'type': 'gps', 'value': {'latitude': 21.3255, 'longitude': -158.0837, 'altitude': 62.4}}]}
    if 'lpp' in r:
        for lpp in r.get('lpp'):
            if lpp['type'] == 'gps':
                return lpp['value']

async def ping(mc, path, timeout=5):
    tag = random.randint(1, 0xFFFFFFFF)
    await cmd(mc.commands.send_trace, tag=tag, path=path)
    event = await mc.wait_for_event(EventType.TRACE_DATA, attribute_filters={"tag": tag}, timeout=timeout)
    if not event:
        return None
    r = event.payload
    return r

async def ping_contact(mc, contact):
    if contact['type'] != 2:
        return
    name = contact['adv_name']
    path = contact['public_key'][0:2]
    now = time.time()
    res = await ping(mc, path)

    gps = await get_gps(mc)
    snrs = None
    if res is not None:
        snrs = [el['snr'] for el in res['path']]

    dat = {
        "time": now,
        "contact": contact,
        "snrs": snrs,
        "gps": gps,
    }
    log(f"json {json.dumps(dat)}")
    log(f"{time.ctime(now)}: {gps} ping {name}: {snrs}")

    if snrs:
        await mc.commands.send_chan_msg(PUBLIC, f"{time.ctime(now)}: {gps} ping {name}: {snrs}")

POLL_TIME = 60.0

async def monitor_contacts(mc, dt=POLL_TIME):
    log("start monitoring contacts")
    while True:
        r = await cmd(mc.commands.get_contacts)
        for contact in r.values():
            await ping_contact(mc, contact)
        log("")
        await asyncio.sleep(dt)
    log("done monitoring contacts")

async def on_msg(event):
    msg = event.payload
    log(f"Channel {msg['channel_idx']}: {msg['text']}")

async def main():
    # connect to device and monitor messages while running...
    mc = await MeshCore.create_ble(ADDRESS, pin=PIN)
    await mc.start_auto_message_fetching()
    mc.subscribe(EventType.CHANNEL_MSG_RECV, on_msg)
    try:
        await monitor_contacts(mc)
    finally:
        await mc.stop_auto_message_fetching()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log("\nExited cleanly")
    except Exception as e:
        log(f"Error: {e}")
