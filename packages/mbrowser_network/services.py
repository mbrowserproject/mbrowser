"""Real-time network metrics and report generation."""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import platform
import socket
import subprocess
import time
from typing import Any

import psutil

LOGGER = logging.getLogger("mbrowser.network")

def _iso_now():
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")

def _jalali_readable(value):
    # Keep a readable local timestamp without adding a mandatory Jalali dependency.
    return value.strftime("%Y-%m-%d %H:%M:%S %Z")

def _interface_metrics():
    addresses = psutil.net_if_addrs()
    stats = psutil.net_if_stats()
    result = []
    for name in sorted(addresses):
        info = stats.get(name)
        item = {"name": name, "status": "UP" if info and info.isup else "DOWN",
                "ipv4": [], "mac": None, "mtu": info.mtu if info else None,
                "speed_mbps": info.speed if info and info.speed >= 0 else None}
        for addr in addresses[name]:
            family = str(addr.family)
            if family.endswith("AF_INET"):
                item["ipv4"].append(addr.address)
            elif family.endswith("AF_LINK") or family.endswith("AF_PACKET"):
                item["mac"] = addr.address
        result.append(item)
    return result

def _traffic_snapshot():
    before = psutil.net_io_counters()
    time.sleep(0.15)
    after = psutil.net_io_counters()
    return {"upload_bytes_per_second": round((after.bytes_sent-before.bytes_sent)/.15, 2),
            "download_bytes_per_second": round((after.bytes_recv-before.bytes_recv)/.15, 2),
            "total_bytes_sent": after.bytes_sent, "total_bytes_received": after.bytes_recv,
            "packet_drops_in": getattr(after, "dropin", None),
            "packet_drops_out": getattr(after, "dropout", None),
            "errors_in": getattr(after, "errin", None), "errors_out": getattr(after, "errout", None)}

def _socket_tests():
    tests=[]
    for host, port in (("8.8.8.8", 53), ("1.1.1.1", 443)):
        started=time.perf_counter(); ok=False; error=None
        try:
            with socket.create_connection((host, port), timeout=2): ok=True
        except OSError: error="connection failed"
        tests.append({"host":host,"port":port,"connected":ok,
                      "latency_ms":round((time.perf_counter()-started)*1000,2),"error":error})
    return tests

def ping_test(host="8.8.8.8", timeout=2):
    command=["ping", "-n" if os.name == "nt" else "-c", "1", "-w" if os.name == "nt" else "-W", str(timeout), host]
    started=time.perf_counter()
    try:
        completed=subprocess.run(command, capture_output=True, text=True, timeout=timeout+2, check=False)
        return {"host":host,"reachable":completed.returncode==0,
                "latency_ms":round((time.perf_counter()-started)*1000,2)}
    except (OSError, subprocess.SubprocessError):
        return {"host":host,"reachable":False,"latency_ms":None}

def generate_network_report(user_id, username, role):
    now=dt.datetime.now().astimezone()
    report={"timestamp":{"iso":now.isoformat(timespec="seconds"),"readable":_jalali_readable(now)},
            "requesting_user":{"id":user_id,"username":username,"role":role},
            "host":{"hostname":socket.gethostname(),"os":platform.system(),
                    "os_release":platform.release(),"platform":platform.platform()},
            "interfaces":_interface_metrics(), "traffic":_traffic_snapshot(),
            "active_socket_tests":_socket_tests()}
    return json.dumps(report, ensure_ascii=False, indent=2)
