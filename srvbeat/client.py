# MIT License

# Copyright (c) 2023-2026 Openbitlab Team

# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.

# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import os
import shutil
import socket
import time
from threading import Thread

PROTO = 2

REPLY_OK = b"ok"
REPLY_AUTH = b"ae"


def collectMetrics():
    """Collect basic system metrics, stdlib only"""
    m = {}

    # Root filesystem usage, percent used
    try:
        du = shutil.disk_usage("/")
        m["disk"] = int(du.used * 100 / du.total)
    except OSError:
        pass

    # 1-minute load average
    try:
        m["load"] = round(os.getloadavg()[0], 2)
    except (OSError, AttributeError):
        pass

    # Memory usage, percent used (Linux /proc/meminfo)
    try:
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, _, v = line.partition(":")
                info[k] = int(v.strip().split()[0])  # value is in kB
        total = info["MemTotal"]
        avail = info.get("MemAvailable", info.get("MemFree", 0))
        m["mem"] = int((total - avail) * 100 / total)
    except (OSError, KeyError, ValueError, IndexError):
        pass

    # Uptime in hours (Linux /proc/uptime)
    try:
        with open("/proc/uptime") as f:
            m["uptime"] = int(float(f.read().split()[0]) / 3600)
    except (OSError, ValueError, IndexError):
        pass

    return m


def sendBeat(host, port, name, pairs, token=""):
    # TODO: move to message.encode
    if "|" in token:
        raise ValueError("the token cannot contain '|'")

    ps = []
    for x in pairs:
        if isinstance(pairs[x], list):
            ps.append("%s:%s" % (x, ",".join(list(map(lambda x: str(x), pairs[x])))))
        else:
            ps.append("%s:%s" % (x, str(pairs[x])))

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((host, port))
        st = "SB|%d|%s|%s|%s|gb" % (PROTO, token, name, "|".join(ps))
        s.sendall(bytes(st, "ascii"))
        data = s.recv(1024)
        s.close()
    return data


def sendBeatPeriodically(host, port, name, delay, token=""):
    def dff():
        while True:
            sendBeat(host, port, name, collectMetrics(), token)
            time.sleep(delay)

    t = Thread(target=dff, args=())
    t.start()
    return t


def standaloneClient():
    import sys

    if len(sys.argv) < 5:
        print("usage: srvbeat-client name host port token")
        return

    NAME = sys.argv[1]
    HOST = sys.argv[2]
    PORT = int(sys.argv[3])
    TOKEN = sys.argv[4]

    data = sendBeat(HOST, PORT, NAME, collectMetrics(), TOKEN)

    if data != REPLY_OK:
        print(f"Beat not accepted by {HOST}:{PORT}: {data!r}")
        sys.exit(1)


def testClient():
    import sys

    HOST = "127.0.0.1"

    if len(sys.argv) < 3:
        print("usage: srvbeat-testclient port token")
        return

    PORT = int(sys.argv[1])
    TOKEN = sys.argv[2]

    data = sendBeat(
        HOST,
        PORT,
        "bitcoin-node",
        {"CPU": 50, "RAM": 55, "DISK": [23, 54, 86]},
        TOKEN,
    )

    print(f"Received {data!r}")
