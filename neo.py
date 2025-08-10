#!/usr/bin/env python3
import platform
import psutil
import socket
import subprocess
import requests
import shutil
import time
from datetime import datetime
from colorama import Fore, Style, init
import distro  # pip install distro

init(autoreset=True)

# ─── DISTRO LOGOS ─────────────────────────────────────────────
DISTRO_LOGOS = {
    "ubuntu": r"""
         _       _       
        | |     | |      
        | |_   _| |_ ___ 
        | | | | | __/ _ \
        | | |_| | ||  __/
        |_|\__,_|\__\___|
    """,
    "debian": r"""
        _____ 
       /  __ \
      |  /    |
      |  \___-
       \____  \
       /     \ |
      |     _/ |
       \______/ 
    """,
    "rocky": r"""
         ____             _       
        |  _ \ ___   ___ | |_ ___ 
        | |_) / _ \ / _ \| __/ _ \
        |  _ < (_) | (_) | ||  __/
        |_| \_\___/ \___/ \__\___|
    """,
    "default": r"""
       .--.
      |o_o |
      |:_/ |
     //   \ \
    (|     | )
   /'\_   _/`\
   \___)=(___/
    """
}

def get_distro_logo():
    try:
        name = distro.id().lower()
        return DISTRO_LOGOS.get(name, DISTRO_LOGOS["default"])
    except Exception:
        return DISTRO_LOGOS["default"]

LOGO = get_distro_logo()

LOGO_COLORS = [Fore.RED, Fore.MAGENTA, Fore.YELLOW, Fore.GREEN, Fore.CYAN, Fore.BLUE]
INFO_PREFIX = Fore.WHITE + Style.DIM + "  » "

# ─── UTILITIES ───────────────────────────────────────────────
def get_size(bytes, suffix="B"):
    factor = 1024.0
    for unit in ["", "K", "M", "G", "T"]:
        if bytes < factor:
            return f"{bytes:.2f}{unit}{suffix}"
        bytes /= factor
    return f"{bytes:.2f}P{suffix}"

def detect_virtualization():
    try:
        result = subprocess.run(["systemd-detect-virt", "--vm"], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip().upper()
        result2 = subprocess.run(["systemd-detect-virt", "--container"], capture_output=True, text=True)
        if result2.returncode == 0 and result2.stdout.strip():
            return result2.stdout.strip().upper()
    except Exception:
        pass
    try:
        with open("/proc/1/cgroup", "r") as f:
            cg = f.read().lower()
            if "docker" in cg or "kubepods" in cg:
                return "DOCKER/CONTAINER"
    except Exception:
        pass
    try:
        with open("/proc/cpuinfo", "r") as f:
            cpuinfo = f.read().lower()
            if "kvm" in cpuinfo:
                return "KVM"
            if "qemu" in cpuinfo:
                return "QEMU"
            if "hypervisor" in cpuinfo or "microsoft" in cpuinfo:
                return "HYPERVISOR"
    except Exception:
        pass
    try:
        if "microsoft" in platform.uname().release.lower() or "microsoft" in platform.uname().version.lower():
            return "WSL"
    except Exception:
        pass
    return "BARE METAL" if not is_container() else "CONTAINER"

def is_container():
    try:
        with open("/proc/1/cgroup") as f:
            return "docker" in f.read().lower() or "kubepods" in f.read().lower()
    except:
        return False

def get_gpu_info():
    try:
        out = subprocess.run(["lspci", "-nnk"], capture_output=True, text=True, timeout=1)
        lines = [l for l in out.stdout.splitlines() if ("vga" in l.lower() or "3d" in l.lower())]
        return lines[0].strip() if lines else "Unknown"
    except Exception:
        return "Unknown"

def get_battery_info():
    try:
        bat = psutil.sensors_battery()
        if not bat:
            return "No Battery"
        state = "Charging" if bat.power_plugged else "Discharging"
        return f"{bat.percent:.0f}% ({state})"
    except Exception:
        return "No Battery"

def get_ping(host="8.8.8.8", port=53, timeout=2):
    try:
        start = time.time()
        sock = socket.create_connection((host, port), timeout=timeout)
        sock.close()
        end = time.time()
        return f"{(end - start) * 1000:.2f} ms"
    except Exception:
        return "Failed"

def get_private_ips():
    addrs = []
    try:
        if_addrs = psutil.net_if_addrs()
        for iface, addr_list in if_addrs.items():
            for addr in addr_list:
                if addr.family == socket.AF_INET and not addr.address.startswith("127."):
                    addrs.append(f"{iface}:{addr.address}")
    except Exception:
        pass
    return addrs or ["Unknown"]

def get_public_ip():
    try:
        return requests.get("https://api.ipify.org", timeout=2).text.strip()
    except Exception:
        return "Unavailable"

# ─── INFO GATHER ─────────────────────────────────────────────
def gather_info():
    uname = platform.uname()
    svmem = psutil.virtual_memory()
    disk = shutil.disk_usage("/")
    hostname = uname.node
    arch = platform.machine()
    uptime = datetime.now() - datetime.fromtimestamp(psutil.boot_time())
    private_ips = ", ".join(get_private_ips())
    public_ip = get_public_ip()

    info = {
        "OS": f"{uname.system} {uname.release}",
        "Kernel": f"{uname.version.split()[0]}",
        "Architecture": arch,
        "Hostname": hostname,
        "Uptime": str(uptime).split(".")[0],
        "Virtualization": detect_virtualization(),
        "CPU Model": uname.processor or platform.processor() or "Unknown",
        "GPU Model": get_gpu_info(),
        "RAM Usage": f"{get_size(svmem.used)} / {get_size(svmem.total)}",
        "Disk Usage": f"{get_size(disk.used)} / {get_size(disk.total)}",
        "Private IP(s)": private_ips,
        "Public IP": public_ip,
        "Ping (8.8.8.8)": get_ping(),
    }
    return info

# ─── OUTPUT ──────────────────────────────────────────────────
def print_logo_and_info(logo, info):
    logo_lines = [line.rstrip() for line in logo.strip("\n").splitlines()]
    info_items = list(info.items())
    formatted_info = []
    for k, v in info_items:
        formatted_info.append(f"{INFO_PREFIX}{Fore.CYAN}{k:14}{Style.NORMAL}: {Fore.YELLOW}{v}")
    height = max(len(logo_lines), len(formatted_info))
    logo_lines += [""] * (height - len(logo_lines))
    formatted_info += [""] * (height - len(formatted_info))
    for idx in range(height):
        color = LOGO_COLORS[idx % len(LOGO_COLORS)]
        left = logo_lines[idx]
        right = formatted_info[idx]
        print(f"{color}{left:20}  {right}")

# ─── MAIN ────────────────────────────────────────────────────
def main():
    info = gather_info()
    print_logo_and_info(LOGO, info)

if __name__ == "__main__":
    main()
