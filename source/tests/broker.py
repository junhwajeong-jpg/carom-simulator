"""Minimal MQTT 3.1.1 broker over WebSocket for tests: CONNECT, SUBSCRIBE (exact topics), PUBLISH QoS0, PINGREQ."""
import asyncio, sys, websockets
subs = {}; log = []
def varint(n):
    out = bytearray()
    while True:
        d = n % 128; n //= 128
        out.append(d | 128 if n else d)
        if not n: return bytes(out)
async def handle(ws):
    buf = b''
    try:
        async for data in ws:
            buf += data
            while len(buf) >= 2:
                n = 0; mul = 1; at = 1; done = False
                while at < len(buf) and at < 5:
                    d = buf[at]; at += 1; n += (d & 127) * mul; mul *= 128
                    if not d & 128: done = True; break
                if not done or len(buf) < at + n: break
                head, body, buf = buf[0], buf[at:at + n], buf[at + n:]
                t = head >> 4
                if t == 1: await ws.send(bytes([0x20, 2, 0, 0]))
                elif t == 8:
                    pid = body[:2]; at = 2; count = 0
                    while at + 2 <= len(body):   # every topic filter in the packet, one return code each
                        tl = (body[at] << 8) | body[at + 1]; topic = body[at + 2:at + 2 + tl].decode(); at += 2 + tl + 1; subs.setdefault(topic, set()).add(ws); count += 1
                    await ws.send(bytes([0x90, 2 + count]) + pid + b'\0' * count)
                elif t == 3:
                    tl = (body[0] << 8) | body[1]; topic = body[2:2 + tl].decode(); log.append((topic, body[2 + tl:].decode()))
                    pkt = bytes([0x30]) + varint(len(body)) + body
                    for peer in list(subs.get(topic, ())):
                        try: await peer.send(pkt[:7]); await peer.send(pkt[7:])   # split on purpose: the client must reassemble
                        except Exception: subs[topic].discard(peer)
                elif t == 12: await ws.send(bytes([0xD0, 0]))
    except Exception: pass
    finally:
        for v in subs.values(): v.discard(ws)
async def serve(port):
    async with websockets.serve(handle, '127.0.0.1', port, subprotocols=['mqtt']): await asyncio.Future()
if __name__ == '__main__': asyncio.run(serve(int(sys.argv[1])))
