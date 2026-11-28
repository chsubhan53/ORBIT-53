# -*- coding: utf-8 -*-
"""
ORBIT 53 | Wireless Control Center            (v1.0)
Developed & Owned by Hafiz Subhan Ali  |  Instagram @ch_subhan53  |  github.com/chsubhan53

Python 3.12 + PySide6 | Windows 10 | free, local, no cloud.

Safety rules built into this program:
  * Network scans run ONLY when you press Scan and ONLY on your own private LAN.
  * Android access needs the pairing code shown on YOUR phone. Nothing is bypassed.
  * No background monitoring. Pairing codes are never written to logs.
  * Existing files (modules/NetworkScanner.ps1, config/settings.json, data/, logs/, backups/)
    are never deleted or renamed. Settings are stored under the "dashboard" key of
    config/settings.json and every other key is preserved (a backup is made first).
"""
from __future__ import annotations

import collections
import concurrent.futures as cf
import csv
import html
import ipaddress
import json
import math
import os
import platform
import random
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
from datetime import datetime
from pathlib import Path

import PySide6
from PySide6.QtCore import (
    QAbstractAnimation, QEasingCurve, QObject, QPointF, QPropertyAnimation, QRectF, Qt,
    QThread, QTimer, QUrl, QVariantAnimation, Signal,
)
from PySide6.QtGui import (
    QBrush, QColor, QDesktopServices, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QButtonGroup, QCheckBox, QColorDialog, QComboBox,
    QFileDialog, QFrame, QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QGridLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QSizeGrip, QSpinBox, QSplitter, QStackedWidget, QTableWidget,
    QTableWidgetItem, QToolTip, QVBoxLayout, QWidget,
)

# =============================================================================
# Paths and constants
# =============================================================================
APP_NAME = "ORBIT 53"
APP_VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parent
CONFIG_DIR = ROOT / "config"
SETTINGS_FILE = CONFIG_DIR / "settings.json"
LOG_DIR = ROOT / "logs"
DATA_DIR = ROOT / "data"
REPORT_DIR = DATA_DIR / "reports"
BACKUP_DIR = ROOT / "backups"
PS_MODULE = ROOT / "modules" / "NetworkScanner.ps1"
LEGACY_SCRCPY_DIR = Path.home() / "Downloads" / "scrcpy-win64-v5.0.1 (1)2" / "scrcpy-win64-v5.0.1"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
INSTAGRAM_URL = "https://instagram.com/ch_subhan53"
GITHUB_URL = "https://github.com/chsubhan53"

NAV = [
    ("OVERVIEW", "◉"), ("NETWORK SCANNER", "⌕"),
    ("NETWORK SPEED TEST", "?"), ("CONNECTED DEVICES", "▦"),

    ("ANDROID CONTROL", "☏"), ("SCREEN MIRRORING", "▶"), ("DEVICE INFORMATION", "ⓘ"),
    ("ACTIVITY LOGS", "≣"), ("REPORTS", "▤"), ("SETTINGS", "⚙"), ("ABOUT ORBIT 53", "✦"),
]

THEMES = {
    "Cyber Cyan": dict(bg="#04080f", panel="#0a1422", panel2="#0e1d31", line="#15405a", text="#cfe9ff",
                       muted="#6f93b0", accent="#00e5ff", accent2="#8b6cff", good="#39ff88",
                       warn="#ffb454", bad="#ff4d6d"),
    "Matrix Green": dict(bg="#020604", panel="#06120c", panel2="#0a1d13", line="#12482e", text="#c9ffe0",
                         muted="#5f9a7c", accent="#39ff88", accent2="#00e5ff", good="#39ff88",
                         warn="#ffd166", bad="#ff4d6d"),
    "Midnight Purple": dict(bg="#06040e", panel="#0f0a1f", panel2="#16102e", line="#3a2a6b", text="#e4dcff",
                            muted="#8d80b8", accent="#a78bff", accent2="#00e5ff", good="#39ff88",
                            warn="#ffb454", bad="#ff4d6d"),
}
P: dict[str, str] = dict(THEMES["Cyber Cyan"])

DEFAULTS = {
    "theme": "Cyber Cyan", "accent": "", "start_page": "OVERVIEW", "auto_adb_on_start": True,
    "matrix": True, "collapsed": False, "scan_timeout_ms": 400, "scan_workers": 48,
    "scan_min_prefix": 22, "resolve_hostnames": True, "adb_path": "", "scrcpy_path": "",
    "log_to_file": True, "log_view_max": 2000, "bitrate": "8M", "max_size": 1280,
}

STYLE_T = """
* { font-family:'Cascadia Mono','Consolas','Segoe UI','Segoe UI Symbol'; }
QWidget#root { background:@bg@; border:1px solid @line@; }
QWidget { color:@text@; font-size:12px; }
QFrame#titlebar { background:#02050a; border-bottom:1px solid @line@; }
QLabel#logo { color:@accent@; font-size:22px; }
QLabel#tbName { color:@accent@; font-size:16px; font-weight:900; letter-spacing:3px; }
QLabel#netpill { padding:3px 10px; border:1px solid @line@; border-radius:10px; font-size:11px; }
QPushButton#winbtn { background:transparent; border:0; border-radius:0; padding:0; font-size:14px;
  min-width:44px; max-width:44px; min-height:46px; color:@muted@; }
QPushButton#winbtn:hover { background:@panel2@; color:@text@; }
QPushButton#closebtn { background:transparent; border:0; border-radius:0; padding:0; font-size:14px;
  min-width:44px; max-width:44px; min-height:46px; color:@muted@; }
QPushButton#closebtn:hover { background:@bad@; color:#fff; }
QPushButton#bell { background:transparent; border:1px solid @line@; border-radius:10px; padding:3px 10px;
  color:@muted@; font-size:11px; }
QPushButton#bell:hover { border:1px solid @accent@; color:@accent@; }
QFrame#sidebar { background:#050b14; border-right:1px solid @line@; }
QLabel#brand { font-size:22px; font-weight:900; color:@accent@; letter-spacing:3px; }
QLabel#muted { color:@muted@; font-size:11px; }
QLabel#heading { font-size:22px; font-weight:700; color:#eaf8ff; letter-spacing:2px; }
QLabel#subheading { color:@muted@; font-size:11px; letter-spacing:1px; }
QPushButton#nav { text-align:left; padding:11px 12px; border:1px solid transparent; background:transparent;
  color:#8fb4d0; border-radius:8px; }
QPushButton#nav:hover { background:@panel2@; color:#eaf8ff; }
QPushButton#nav:checked { background:@panel2@; color:@accent@; border:1px solid @line@;
  border-left:3px solid @accent@; }
QPushButton#toggle { background:transparent; border:0; color:@muted@; font-size:16px; padding:4px; }
QPushButton#toggle:hover { color:@accent@; }
QFrame#card { background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @panel2@,stop:1 @panel@);
  border:1px solid @line@; border-radius:12px; }
QFrame#panel { background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @panel2@,stop:1 @panel@);
  border:1px solid @line@; border-radius:12px; }
QLabel#cardTitle { color:@muted@; font-size:10px; letter-spacing:2px; }
QLabel#cardValue { color:@accent@; font-size:17px; font-weight:700; }
QLabel#panelTitle { color:@accent@; font-size:12px; font-weight:700; letter-spacing:2px; }
QLabel#detail { color:@text@; font-size:12px; }
QPushButton { background:@panel2@; color:@text@; border:1px solid @line@; border-radius:8px;
  padding:9px 14px; font-weight:600; }
QPushButton:hover { border:1px solid @accent@; color:@accent@; }
QPushButton:pressed { background:@line@; }
QPushButton:disabled { color:#3d5a70; border:1px solid #14293a; background:#08121d; }
QPushButton#primary { background:@line@; color:#ffffff; border:1px solid @accent@; }
QPushButton#primary:hover { background:@accent@; color:#001018; }
QPushButton#danger { color:#ff9fb0; border:1px solid #6b2a3a; background:#1a0c14; }
QPushButton#danger:hover { border:1px solid @bad@; background:#2a1019; color:#fff; }
QLineEdit, QComboBox, QSpinBox { background:#060f1a; border:1px solid @line@; border-radius:7px; padding:7px;
  color:#e5f7ff; selection-background-color:@line@; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border:1px solid @accent@; }
QLineEdit#term { background:#02060b; border:0; border-radius:0; color:@good@; padding:6px; }
QComboBox QAbstractItemView { background:#060f1a; color:#e5f7ff; selection-background-color:@line@;
  border:1px solid @line@; }
QCheckBox { spacing:8px; color:#b9d8ee; }
QCheckBox::indicator { width:15px; height:15px; border:1px solid @line@; border-radius:4px; background:#060f1a; }
QCheckBox::indicator:checked { background:@accent@; border:1px solid @accent@; }
QTableWidget { background:#07111d; alternate-background-color:#0a1a2a; gridline-color:#12283b;
  border:1px solid @line@; border-radius:8px; selection-background-color:@line@; selection-color:#ffffff; }
QHeaderView::section { background:@panel2@; color:@accent@; padding:7px; border:0; letter-spacing:1px; }
QTableWidget::item { padding:4px; }
QPlainTextEdit#console { background:#02060b; color:@good@; border:1px solid #124a35;
  border-left:3px solid @good@; border-radius:6px; padding:6px; font-size:11px; }
QProgressBar { background:#060f1a; border:1px solid @line@; border-radius:5px; color:transparent; }
QProgressBar::chunk { border-radius:4px;
  background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 @accent@,stop:1 @accent2@); }
QSplitter::handle { background:@line@; width:2px; }
QScrollBar:vertical { background:#060f1a; width:10px; margin:0; }
QScrollBar::handle:vertical { background:@line@; border-radius:5px; min-height:24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QScrollBar:horizontal { background:#060f1a; height:10px; margin:0; }
QScrollBar::handle:horizontal { background:@line@; border-radius:5px; min-width:24px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width:0; }
QToolTip { background:#060f1a; color:@accent@; border:1px solid @accent@; padding:4px; }
QMessageBox, QDialog { background:@panel@; }
"""


def build_style() -> str:
    s = STYLE_T
    for k, v in P.items():
        s = s.replace(f"@{k}@", v)
    return s


LEVEL_KEYS = {"INFO": "accent", "OK": "good", "WARN": "warn", "ERROR": "bad", "SCAN": "accent2", "CMD": "muted"}
LEVELS = ["ALL", "INFO", "OK", "WARN", "ERROR", "SCAN", "CMD"]


# =============================================================================
# Logger (file + live UI). Never records pairing codes; collapses repeats.
# =============================================================================
def sanitize(msg: str) -> str:
    return re.sub(r"(?i)(pair\w*\W+(?:code\W+)?)\d{6}\b", r"\1******", msg)


class Logger(QObject):
    entry = Signal(dict)

    def __init__(self):
        super().__init__()
        self._lock = threading.Lock()
        self.entries: collections.deque = collections.deque(maxlen=3000)
        self._last = None
        self._last_t = 0.0
        self._sup = 0
        self.file = LOG_DIR / f"dashboard-{datetime.now():%Y%m%d}.log"

    def log(self, level: str, msg: str):
        msg = sanitize(str(msg))
        now = time.time()
        pend = []
        with self._lock:
            if self._last == (level, msg) and now - self._last_t < 3:
                self._sup += 1
                self._last_t = now
                return
            if self._sup:
                pend.append(("INFO", f"previous message repeated {self._sup} more time(s)"))
                self._sup = 0
            pend.append((level, msg))
            self._last, self._last_t = (level, msg), now
        for lv, m in pend:
            self._emit(lv, m)

    def _emit(self, level: str, msg: str):
        e = {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level": level, "message": msg}
        self.entries.append(e)
        if Config.get("log_to_file"):
            try:
                LOG_DIR.mkdir(parents=True, exist_ok=True)
                with self._lock, open(self.file, "a", encoding="utf-8") as f:
                    f.write(f"{e['time']} [{level}] {msg}\n")
            except OSError:
                pass
        self.entry.emit(e)

    def info(self, t): self.log("INFO", t)
    def ok(self, t): self.log("OK", t)
    def warn(self, t): self.log("WARN", t)
    def error(self, t): self.log("ERROR", t)
    def scan(self, t): self.log("SCAN", t)
    def cmd(self, t): self.log("CMD", t)


LOG = Logger()


def excepthook(et, ev, tb):
    LOG.error("Unhandled exception: " + "".join(traceback.format_exception(et, ev, tb)).strip())


sys.excepthook = excepthook


# =============================================================================
# Config: stored in config/settings.json under the "dashboard" key only
# =============================================================================
class Config:
    data: dict = dict(DEFAULTS)

    @classmethod
    def load(cls):
        cls.data = dict(DEFAULTS)
        legacy = ROOT / "dashboard_settings.json"  # from the earlier dashboard version
        try:
            if legacy.is_file():
                old = json.loads(legacy.read_text(encoding="utf-8"))
                for k in ("adb_path", "scrcpy_path"):
                    if old.get(k):
                        cls.data[k] = old[k]
        except Exception:  # noqa: BLE001
            pass
        try:
            raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("dashboard"), dict):
                cls.data.update({k: v for k, v in raw["dashboard"].items() if k in DEFAULTS})
        except Exception:  # noqa: BLE001
            pass

    @classmethod
    def get(cls, key):
        return cls.data.get(key, DEFAULTS.get(key))

    @classmethod
    def set(cls, key, value):
        cls.data[key] = value
        cls.save()

    @classmethod
    def save(cls):
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            raw: dict = {}
            if SETTINGS_FILE.is_file():
                text = SETTINGS_FILE.read_text(encoding="utf-8-sig").strip()
                if text:
                    try:
                        raw = json.loads(text)
                    except json.JSONDecodeError:
                        raw = None  # type: ignore[assignment]
                    if not isinstance(raw, dict):
                        LOG.warn("config/settings.json is not a JSON object - left untouched, settings not saved")
                        return
                bk = BACKUP_DIR / "settings.before-dashboard.json"
                if not bk.exists():
                    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(SETTINGS_FILE, bk)
            raw["dashboard"] = dict(cls.data)
            tmp = SETTINGS_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(raw, indent=2), encoding="utf-8")
            os.replace(tmp, SETTINGS_FILE)
        except OSError as e:
            LOG.error(f"Could not save settings: {e}")


def apply_palette():
    base = dict(THEMES.get(Config.get("theme"), THEMES["Cyber Cyan"]))
    acc = Config.get("accent")
    if acc and QColor(acc).isValid():
        base["accent"] = acc
    P.clear()
    P.update(base)


# =============================================================================
# Tools discovery (adb / scrcpy)
# =============================================================================
def find_tool(name: str, saved: str) -> str | None:
    cands: list[Path] = []
    if saved:
        cands.append(Path(saved))
    cands += [LEGACY_SCRCPY_DIR / name, ROOT / "tools" / name, ROOT / name]
    home = Path.home()
    for base in (home / "Downloads", home / "Desktop", ROOT):
        try:
            cands += list(base.glob(f"*/{name}")) + list(base.glob(f"*/*/{name}"))
        except OSError:
            pass
    for c in cands:
        try:
            if c.is_file():
                return str(c)
        except OSError:
            continue
    return shutil.which(name)


class Tools:
    adb: str | None = None
    scrcpy: str | None = None

    @classmethod
    def discover(cls):
        cls.adb = find_tool("adb.exe", Config.get("adb_path"))
        cls.scrcpy = find_tool("scrcpy.exe", Config.get("scrcpy_path"))

        # Automatic fallback for the official WinGet scrcpy package.
        winget_dir = Path(
            os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))
        ) / "Microsoft" / "WinGet" / "Packages"

        if winget_dir.is_dir() and (not cls.adb or not cls.scrcpy):
            candidates = sorted(
                winget_dir.glob("Genymobile.scrcpy_*/*/scrcpy.exe"),
                reverse=True
            )
            if candidates:
                package_scrcpy = candidates[0]
                if not cls.scrcpy:
                    cls.scrcpy = str(package_scrcpy)
                if not cls.adb:
                    sibling_adb = package_scrcpy.parent / "adb.exe"
                    if sibling_adb.is_file():
                        cls.adb = str(sibling_adb)

        if not cls.adb and cls.scrcpy:
            sibling_adb = Path(cls.scrcpy).parent / "adb.exe"
            if sibling_adb.is_file():
                cls.adb = str(sibling_adb)


# =============================================================================
# System helpers
# =============================================================================
def run_cmd(args, timeout=15, env=None):
    try:
        p = subprocess.run([str(a) for a in args], capture_output=True, text=True, timeout=timeout,
                           creationflags=NO_WINDOW, encoding="utf-8", errors="replace", env=env)
        return p.stdout.strip(), p.stderr.strip(), p.returncode
    except subprocess.TimeoutExpired:
        return "", f"Timed out after {timeout}s", 124
    except FileNotFoundError:
        return "", f"Not found: {args[0]}", 127
    except Exception as e:  # noqa: BLE001
        return "", str(e), 1


def local_ip() -> str | None:
    for target in ("192.0.0.1", "8.8.8.8"):  # UDP connect sends no packet
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(1)
            s.connect((target, 80))
            ip = s.getsockname()[0]
            s.close()
            if ip and not ip.startswith("127."):
                return ip
        except OSError:
            pass
    return None


NET_PS = ("$c = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -ne $null -and "
          "$_.NetAdapter.Status -eq 'Up' } | Select-Object -First 1; "
          "if ($c) { '{0}|{1}|{2}' -f $c.IPv4DefaultGateway.NextHop, $c.IPv4Address.IPAddress, "
          "$c.IPv4Address.PrefixLength }")


def network_info() -> dict:
    info = {"ip": None, "ssid": "Unavailable", "gateway": "Unavailable", "prefix": 24, "signal": "N/A"}
    out, _, _ = run_cmd(["powershell", "-NoProfile", "-Command", NET_PS], 15)
    if out:
        parts = out.splitlines()[0].strip().split("|")
        if len(parts) == 3:
            gw, ip, pre = parts
            info["gateway"] = gw or "Unavailable"
            info["ip"] = ip or None
            info["prefix"] = int(pre) if pre.isdigit() else 24
    if not info["ip"]:
        info["ip"] = local_ip()
    out, _, _ = run_cmd(["netsh", "wlan", "show", "interfaces"])
    for line in out.splitlines():
        m = re.match(r"^\s*SSID\s*:\s*(.*)$", line)
        if m and m.group(1).strip() and info["ssid"] == "Unavailable":
            info["ssid"] = m.group(1).strip()
        m = re.match(r"^\s*Signal\s*:\s*(\d+)%", line)
        if m:
            info["signal"] = f"{m.group(1)}%"
    if info["ssid"] == "Unavailable" and info["ip"]:
        info["ssid"] = "Wired / Unknown"
    return info


def valid_endpoint(text: str) -> bool:
    m = re.fullmatch(r"(\d{1,3}(?:\.\d{1,3}){3}):(\d{2,5})", text.strip())
    if not m:
        return False
    try:
        ipaddress.IPv4Address(m.group(1))
    except ValueError:
        return False
    return 1 <= int(m.group(2)) <= 65535


def parse_devices(out: str) -> list[dict]:
    devs, started = [], False
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("List of devices"):
            started = True
            continue
        if not started or not line or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        model = ""
        for p in parts[2:]:
            if p.startswith("model:"):
                model = p[6:].replace("_", " ")
        devs.append({"serial": parts[0], "state": parts[1], "model": model})
    return devs


# ---- vendor lookup (optional local IEEE database in data\oui.txt / oui.csv) --
class OUI:
    db: dict[str, str] = {}
    loaded = False

    @classmethod
    def load(cls):
        if cls.loaded:
            return
        cls.loaded = True
        for p in (DATA_DIR / "oui.txt", DATA_DIR / "oui.csv", ROOT / "modules" / "oui.txt"):
            try:
                if not p.is_file():
                    continue
                if p.suffix.lower() == ".csv":
                    with open(p, newline="", encoding="utf-8", errors="replace") as f:
                        for row in csv.reader(f):
                            if len(row) > 2 and re.fullmatch(r"[0-9A-Fa-f]{6}", row[1].strip()):
                                cls.db[row[1].strip().upper()] = row[2].strip()
                else:
                    with open(p, encoding="utf-8", errors="replace") as f:
                        for line in f:
                            m = re.match(r"^\s*([0-9A-Fa-f]{2})-([0-9A-Fa-f]{2})-([0-9A-Fa-f]{2})\s+\(hex\)\s+(.+?)\s*$", line)
                            if m:
                                cls.db["".join(m.groups()[:3]).upper()] = m.group(4)
            except OSError:
                continue
        LOG.info(f"Vendor database: {len(cls.db)} entries" if cls.db else
                 "Vendor database not found (optional: put IEEE oui.txt/oui.csv in data\\)")

    @classmethod
    def lookup(cls, mac: str) -> str:
        if not mac or mac == "-":
            return "-"
        if is_random_mac(mac):
            return "Private (randomized MAC)"
        if not cls.db:
            return "Unknown (no vendor DB)"
        return cls.db.get(re.sub(r"[^0-9A-Fa-f]", "", mac)[:6].upper(), "Unknown")


def is_random_mac(mac: str) -> bool:
    try:
        return bool(int(mac[:2], 16) & 0x02)
    except ValueError:
        return False


VENDOR_HINTS = [("apple", "Apple device", "Medium"), ("samsung", "Samsung device", "Medium"),
                ("xiaomi", "Xiaomi device", "Medium"), ("huawei", "Huawei device", "Medium"),
                ("oppo", "Oppo device", "Medium"), ("vivo", "Vivo device", "Medium"),
                ("tp-link", "Router / Network gear", "Medium"), ("d-link", "Router / Network gear", "Medium"),
                ("netgear", "Router / Network gear", "Medium"), ("zte", "Router / Network gear", "Medium"),
                ("raspberry", "Raspberry Pi", "High"), ("espressif", "IoT device", "Medium"),
                ("intel", "PC / Laptop (NIC vendor)", "Low"), ("realtek", "PC / Laptop (NIC vendor)", "Low"),
                ("liteon", "PC / Laptop (NIC vendor)", "Low"), ("microsoft", "Windows device", "Medium")]


def classify(ttl: int | None, vendor: str, mac: str, is_gw: bool) -> tuple[str, str]:
    if is_gw:
        return "Router / Gateway", "High"
    v = vendor.lower()
    for key, typ, conf in VENDOR_HINTS:
        if key in v:
            return typ, conf
    if mac != "-" and is_random_mac(mac):
        return ("Phone / Tablet (private MAC)", "Low") if ttl and ttl <= 64 else ("Device (private MAC)", "Low")
    if ttl:
        if ttl > 128:
            return "Network gear", "Low"
        if ttl > 64:
            return "Windows PC", "Low"
        return "Android / Linux / Apple", "Low"
    return "Unknown", "Low"


# =============================================================================
# Worker threads
# =============================================================================
class NetInfoWorker(QThread):
    done = Signal(dict)

    def run(self):
        try:
            self.done.emit(network_info())
        except Exception as e:  # noqa: BLE001
            LOG.error(f"Network info failed: {e}")
            self.done.emit({"ip": None, "ssid": "Unavailable", "gateway": "Unavailable", "prefix": 24, "signal": "N/A"})




class SpeedTestWorker(QThread):
    progress = Signal(str)
    done = Signal(dict)

    DOWNLOAD_URL = "https://speed.cloudflare.com/__down?bytes=500000"
    UPLOAD_URL = "https://speed.cloudflare.com/__up"
    PING_HOST = "1.1.1.1"

    def _wifi_details(self):
        info = {"wifi_rx": "N/A", "wifi_tx": "N/A", "wifi_signal": "N/A"}
        try:
            cp = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True, text=True, errors="replace",
                timeout=5, creationflags=NO_WINDOW
            )
            output = cp.stdout or ""
            patterns = {
                "wifi_rx": r"Receive rate \(Mbps\)\s*:\s*([\d.]+)",
                "wifi_tx": r"Transmit rate \(Mbps\)\s*:\s*([\d.]+)",
                "wifi_signal": r"Signal\s*:\s*(\d+%)",
            }
            for key, pattern in patterns.items():
                match = re.search(pattern, output, re.I)
                if match:
                    info[key] = match.group(1)
        except Exception:
            pass
        return info

    def _measure_ping(self):
        cp = subprocess.run(
            ["ping", "-n", "3", "-w", "1500", self.PING_HOST],
            capture_output=True, text=True, errors="replace",
            timeout=7, creationflags=NO_WINDOW
        )
        output = (cp.stdout or "") + (cp.stderr or "")
        values = re.findall(r"time[=<]\s*(\d+)\s*ms", output, re.I)
        if not values:
            raise RuntimeError("No ICMP replies from 1.1.1.1")
        return sum(float(v) for v in values) / len(values)

    def _download_chunk(self, index):
        from urllib.parse import urlencode
        params = urlencode({
            "bytes": "65536",
            "orbit_chunk": str(index),
            "nonce": str(time.time_ns())
        })
        url = "https://speed.cloudflare.com/__down?" + params
        request = urllib.request.Request(
            url, headers={"User-Agent": "ORBIT53-Network-Test/2.0"}
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status != 200:
                raise RuntimeError("HTTP " + str(response.status))
            data = response.read()
        if not data:
            raise RuntimeError("Empty download response")
        return len(data)

    def run(self):
        result = {
            "download": None, "upload": None, "ping": None,
            "wifi_rx": "N/A", "wifi_tx": "N/A",
            "wifi_signal": "N/A", "error": ""
        }
        errors = []

        try:
            self.progress.emit("READING WI-FI INFORMATION...")
            result.update(self._wifi_details())

            self.progress.emit("MEASURING REAL ICMP PING...")
            try:
                result["ping"] = self._measure_ping()
            except Exception as exc:
                errors.append("Ping: " + str(exc))

            self.progress.emit("DOWNLOAD TEST // 4 CONNECTIONS // 2 MB...")
            try:
                request = urllib.request.Request(
                    "https://speed.cloudflare.com/__down?bytes=262144&nonce="
                    + str(time.time_ns()),
                    headers={"User-Agent": "ORBIT53-Network-Test/2.1"}
                )
                started = time.perf_counter()
                with urllib.request.urlopen(request, timeout=15) as response:
                    downloaded = len(response.read())
                elapsed = max(time.perf_counter() - started, 0.001)

                if downloaded > 0:
                    result["download"] = downloaded * 8 / elapsed / 1_000_000
                else:
                    errors.append("Download: empty response")
            except Exception as exc:
                errors.append("Download: " + str(exc))

            self.progress.emit("UPLOAD TEST // 512 KB...")
            try:
                payload = b"ORBIT53" * (128_000 // 7 + 1)
                payload = payload[:128_000]
                request = urllib.request.Request(
                    self.UPLOAD_URL,
                    data=payload,
                    headers={
                        "User-Agent": "ORBIT53-Network-Test/2.0",
                        "Content-Type": "application/octet-stream"
                    },
                    method="POST"
                )
                started = time.perf_counter()
                with urllib.request.urlopen(request, timeout=10) as response:
                    response.read(128)
                    if response.status < 200 or response.status >= 300:
                        raise RuntimeError("HTTP " + str(response.status))
                elapsed = max(time.perf_counter() - started, 0.001)
                result["upload"] = len(payload) * 8 / elapsed / 1_000_000
            except Exception as exc:
                errors.append("Upload: " + str(exc))

        except Exception as exc:
            errors.append("Test: " + str(exc))

        result["error"] = " | ".join(errors)
        self.progress.emit("TEST COMPLETE.")
        self.done.emit(result)


class SpeedHistoryGraph(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.records = []
        self.setMinimumHeight(205)
        self.setMaximumHeight(235)
        self.setMouseTracking(True)

    def set_records(self, records):
        self.records = list(records or [])[-20:]
        self.update()

    def _smooth_path(self, points):
        path = QPainterPath()
        if not points:
            return path

        path.moveTo(points[0])

        for i in range(1, len(points)):
            p0 = points[i - 1]
            p1 = points[i]
            previous = points[i - 2] if i > 1 else p0
            following = points[i + 1] if i + 1 < len(points) else p1

            c1 = QPointF(
                p0.x() + (p1.x() - previous.x()) / 6.0,
                p0.y() + (p1.y() - previous.y()) / 6.0
            )
            c2 = QPointF(
                p1.x() - (following.x() - p0.x()) / 6.0,
                p1.y() - (following.y() - p0.y()) / 6.0
            )
            path.cubicTo(c1, c2, p1)

        return path

    def mouseMoveEvent(self, event):
        rect = self.rect().adjusted(55, 28, -18, -38)

        if not rect.contains(event.position().toPoint()):
            QToolTip.hideText()
            return

        valid = []
        for record in self.records[-20:]:
            try:
                down = float(record.get("download"))
                up = float(record.get("upload"))
                if down >= 0 and up >= 0:
                    valid.append((record, down, up))
            except (TypeError, ValueError):
                continue

        if not valid:
            QToolTip.hideText()
            return

        if len(valid) == 1:
            positions = [rect.center().x()]
        else:
            positions = [
                rect.left() + rect.width() * i / (len(valid) - 1)
                for i in range(len(valid))
            ]

        mouse_x = event.position().x()
        nearest = min(
            range(len(positions)),
            key=lambda i: abs(positions[i] - mouse_x)
        )

        record, down, up = valid[nearest]
        timestamp = str(record.get("time", "Unknown"))
        timestamp = timestamp.replace("T", " ")[:16]

        ping = record.get("ping", "N/A")
        signal = record.get("wifi_signal", "N/A")

        try:
            ping_text = f"{float(ping):.2f} ms"
        except (TypeError, ValueError):
            ping_text = str(ping)

        tooltip = (
            f"TEST {nearest + 1}/{len(valid)}\\n"
            f"{timestamp}\\n"
            f"Download: {down:.2f} | Upload: {up:.2f} Mbps\\n"
            f"Ping: {ping_text} | Wi-Fi: {signal}"
        )

        QToolTip.showText(event.globalPosition().toPoint(), tooltip, self)
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        QToolTip.hideText()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor("#081522"))

        rect = self.rect().adjusted(55, 28, -18, -38)
        if rect.width() < 20 or rect.height() < 20:
            painter.end()
            return

        valid = []
        for record in self.records:
            try:
                down = float(record.get("download"))
                up = float(record.get("upload"))
                if down >= 0 and up >= 0:
                    valid.append((down, up))
            except (TypeError, ValueError):
                continue

        if not valid:
            painter.setPen(QColor("#8ba3b8"))
            painter.drawText(
                rect,
                Qt.AlignmentFlag.AlignCenter,
                "RUN SPEED TEST TO BUILD SMOOTH WAVE HISTORY"
            )
            painter.end()
            return

        maximum = max(max(pair) for pair in valid)
        maximum = max(maximum * 1.2, 1.0)

        # Chart grid and scale
        painter.setPen(QPen(QColor("#203449"), 1))
        for index in range(5):
            y = rect.top() + rect.height() * index / 4
            painter.drawLine(
                QPointF(rect.left(), y),
                QPointF(rect.right(), y)
            )

        painter.setPen(QColor("#91a9bd"))
        for index in range(5):
            value = maximum * (4 - index) / 4
            y = int(rect.top() + rect.height() * index / 4)
            painter.drawText(5, y + 5, f"{value:.1f}")

        # X positions
        if len(valid) == 1:
            x_positions = [rect.center().x()]
        else:
            x_positions = [
                rect.left() + rect.width() * i / (len(valid) - 1)
                for i in range(len(valid))
            ]

        # Cyan Download wave and purple Upload wave
        for key_index, color in (
            (0, QColor("#00e5ff")),
            (1, QColor("#b58cff"))
        ):
            points = []
            for i, pair in enumerate(valid):
                x = x_positions[i]
                y = rect.bottom() - (pair[key_index] / maximum) * rect.height()
                points.append(QPointF(x, y))

            curve = self._smooth_path(points)

            # Soft translucent area below each wave
            area = QPainterPath(curve)
            area.lineTo(points[-1].x(), rect.bottom())
            area.lineTo(points[0].x(), rect.bottom())
            area.closeSubpath()
            painter.fillPath(
                area,
                QColor(color.red(), color.green(), color.blue(), 24)
            )

            # Smooth neon curve
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(color, 2))
            painter.drawPath(curve)

            # Smaller data points
            painter.setBrush(color)
            painter.setPen(QPen(color, 1))
            for point in points:
                painter.drawEllipse(point, 2.5, 2.5)

        # Legend
        painter.setPen(QColor("#00e5ff"))
        painter.drawText(58, self.height() - 9, "DOWNLOAD")
        painter.setPen(QColor("#b58cff"))
        painter.drawText(165, self.height() - 9, "UPLOAD")
        painter.setPen(QColor("#91a9bd"))
        painter.drawText(rect.right() - 42, self.height() - 9, "Mbps")
        painter.end()


class ScanWorker(QThread):
    progress = Signal(int, int)
    done = Signal(list, str, dict)

    def __init__(self):
        super().__init__()
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            self._scan()
        except Exception as e:  # noqa: BLE001
            LOG.error(f"Scan crashed: {e}")
            self.done.emit([], f"Scan failed: {e}", {})

    def _scan(self):
        OUI.load()
        info = network_info()
        ip = info["ip"]
        if not ip:
            self.done.emit([], "No active IPv4 network found.", info)
            return
        net = ipaddress.ip_network(f"{ip}/{max(info['prefix'], int(Config.get('scan_min_prefix')))}", strict=False)
        if not net.is_private:
            LOG.error(f"Refusing to scan non-private network {net}")
            self.done.emit([], f"Refusing to scan {net}: only your own private LAN is allowed.", info)
            return
        targets = [str(h) for h in net.hosts() if str(h) != ip]
        timeout_ms = int(Config.get("scan_timeout_ms"))
        LOG.scan(f"Sweeping {net} ({len(targets)} addresses, {timeout_ms} ms timeout)")

        def ping(addr):
            if self._stop:
                return None
            out, _, _ = run_cmd(["ping", "-n", "1", "-w", str(timeout_ms), addr], max(3, timeout_ms // 1000 + 3))
            m = re.search(r"TTL=(\d+)", out, re.I)
            if not m:
                return None
            t = re.search(r"time\s*([=<])\s*(\d+)\s*ms", out, re.I)
            rtt = (0 if t.group(1) == "<" else int(t.group(2))) if t else None
            return addr, int(m.group(1)), rtt

        alive, done, total = {}, 0, len(targets)
        with cf.ThreadPoolExecutor(max_workers=int(Config.get("scan_workers"))) as pool:
            futs = [pool.submit(ping, a) for a in targets]
            for f in cf.as_completed(futs):
                done += 1
                res = f.result()
                if res:
                    alive[res[0]] = (res[1], res[2])
                if done % 4 == 0 or done == total:
                    self.progress.emit(done, total)
                if self._stop:
                    for x in futs:
                        x.cancel()
                    break

        macs: dict[str, str] = {}
        arp, _, _ = run_cmd(["arp", "-a"])
        for line in arp.splitlines():
            m = re.search(r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F]{2}(?:-[0-9a-fA-F]{2}){5})", line)
            if not m:
                continue
            a, mac = m.group(1), m.group(2).lower()
            try:
                aip = ipaddress.ip_address(a)
            except ValueError:
                continue
            if aip not in net or aip.is_multicast or aip == net.broadcast_address:
                continue
            if mac.startswith("ff-ff") or mac.startswith("01-00-5e"):
                continue
            macs[a] = mac.replace("-", ":").upper()

        gateway = info["gateway"]
        nowtxt = datetime.now().strftime("%H:%M:%S")

        def make(addr, name, status, ttl, rtt, extra=""):
            mac = macs.get(addr, "-")
            vendor = OUI.lookup(mac)
            typ, conf = classify(ttl, vendor, mac, addr == gateway)
            notes = [extra] if extra else []
            if mac != "-" and is_random_mac(mac):
                notes.append("Randomized/private MAC (common on modern phones)")
            return {"ip": addr, "name": name, "mac": mac, "vendor": vendor, "type": typ, "conf": conf,
                    "status": status, "rtt": rtt, "ttl": ttl, "info": "; ".join(notes) or "-", "seen": nowtxt}

        rows = {ip: {"ip": ip, "name": socket.gethostname(), "mac": "-", "vendor": "-", "type": "This PC",
                     "conf": "High", "status": "Local", "rtt": None, "ttl": None, "info": "This computer", "seen": nowtxt}}
        for addr, (ttl, rtt) in alive.items():
            rows[addr] = make(addr, "-", "Online", ttl, rtt)
        for addr in macs:  # replied to ARP but blocks ping
            if addr not in rows and addr != ip:
                rows[addr] = make(addr, "-", "Online (ARP)", None, None, "Answered ARP but blocks ping")
        if gateway != "Unavailable":
            if gateway in rows:
                rows[gateway].update(type="Router / Gateway", conf="High", status="Gateway")
            else:
                rows[gateway] = make(gateway, "Gateway", "Gateway", None, None)

        if Config.get("resolve_hostnames") and not self._stop:
            def resolve(a):
                # First try normal reverse DNS lookup.
                try:
                    hostname = socket.gethostbyaddr(a)[0]
                    if hostname and hostname != a:
                        return a, hostname
                except OSError:
                    pass

                # Fallback: ask Windows NetBIOS for the device name.
                try:
                    out, _, _ = run_cmd(["nbtstat", "-A", a], 5)
                    names = re.findall(
                        r"(?im)^\\s*([A-Za-z0-9][A-Za-z0-9._-]{0,14})\\s+<00>\\s+UNIQUE\\b",
                        out
                    )
                    for hostname in names:
                        if hostname.upper() not in ("WORKGROUP", "MSHOME"):
                            return a, hostname
                except Exception:
                    pass

                return a, "-"

            pool2 = cf.ThreadPoolExecutor(max_workers=16)
            futs2 = [pool2.submit(resolve, a) for a in rows if a != ip]
            finished, _ = cf.wait(futs2, timeout=10)
            for f in finished:
                try:
                    a, nm = f.result()
                    if nm != "-":
                        rows[a]["name"] = nm
                except Exception:
                    pass
            pool2.shutdown(wait=False, cancel_futures=True)

        ordered = sorted(rows.values(), key=lambda r: ipaddress.ip_address(r["ip"]))
        state = "stopped" if self._stop else "complete"
        self.done.emit(ordered, f"Scan {state} | {info['ssid']} | IP {ip} | GW {gateway} | Devices {len(ordered)}", info)


class CmdWorker(QThread):
    done = Signal(str, str, str, int)  # tag, stdout, stderr, returncode

    def __init__(self, tag, args, timeout=20):
        super().__init__()
        self.tag, self.args, self.timeout = tag, args, timeout

    def run(self):
        out, err, rc = run_cmd(self.args, self.timeout)
        self.done.emit(self.tag, out, err, rc)


class DeviceInfoWorker(QThread):
    done = Signal(str, dict)

    def __init__(self, serial: str):
        super().__init__()
        self.serial = serial

    def run(self):
        adb, s = Tools.adb, self.serial
        info: dict[str, str] = {}
        try:
            out, _, _ = run_cmd([adb, "-s", s, "shell", "getprop"], 15)
            props = dict(re.findall(r"\[([^\]]+)\]:\s*\[([^\]]*)\]", out))
            for label, key in [("Manufacturer", "ro.product.manufacturer"), ("Model", "ro.product.model"),
                               ("Device", "ro.product.device"), ("Android version", "ro.build.version.release"),
                               ("SDK level", "ro.build.version.sdk"), ("Build ID", "ro.build.id"),
                               ("CPU ABI", "ro.product.cpu.abi"), ("Security patch", "ro.build.version.security_patch")]:
                info[label] = props.get(key) or "-"
            bat, _, _ = run_cmd([adb, "-s", s, "shell", "dumpsys", "battery"], 10)
            m = re.search(r"level:\s*(\d+)", bat)
            info["Battery"] = f"{m.group(1)}%" if m else "-"
            wm, _, _ = run_cmd([adb, "-s", s, "shell", "wm", "size"], 8)
            m = re.search(r"Physical size:\s*(\S+)", wm)
            info["Screen size"] = m.group(1) if m else "-"
            ipo, _, _ = run_cmd([adb, "-s", s, "shell", "ip", "-f", "inet", "addr", "show", "wlan0"], 8)
            m = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)", ipo)
            info["Wi-Fi IP"] = m.group(1) if m else "-"
        except Exception as e:  # noqa: BLE001
            LOG.error(f"Device info failed for {s}: {e}")
        info["Serial"] = s
        self.done.emit(s, info)


class ScrcpyWorker(QThread):
    line = Signal(str)
    stopped = Signal(int)

    def __init__(self, cmd, env, cwd):
        super().__init__()
        self.cmd, self.env, self.cwd, self.proc = cmd, env, cwd, None

    def run(self):
        try:
            self.proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                         encoding="utf-8", errors="replace", creationflags=NO_WINDOW,
                                         cwd=self.cwd, env=self.env)
        except Exception as e:  # noqa: BLE001
            self.line.emit(f"Failed to start scrcpy: {e}")
            self.stopped.emit(1)
            return
        for raw in self.proc.stdout:
            raw = raw.rstrip()
            if raw:
                self.line.emit(raw)
        self.stopped.emit(self.proc.wait())

    def terminate_proc(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()

    def kill_proc(self):
        if self.proc and self.proc.poll() is None:
            self.proc.kill()


# =============================================================================
# UI building blocks
# =============================================================================
def glow(widget: QWidget, color: str | None = None, blur=24, alpha=100):
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, 0)
    c = QColor(color or P["accent"])
    c.setAlpha(alpha)
    eff.setColor(c)
    widget.setGraphicsEffect(eff)


def fade_in(widget: QWidget, ms=240):
    eff = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(eff)
    anim = QPropertyAnimation(eff, b"opacity", widget)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.finished.connect(lambda: QTimer.singleShot(0, lambda: widget.setGraphicsEffect(None)))
    anim.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)


def make_table(headers: list[str]) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    t.verticalHeader().setVisible(False)
    t.setShowGrid(False)
    t.setAlternatingRowColors(True)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    return t


def fill_table(t: QTableWidget, rows: list[list[str]], color_col: int | None = None, cmap: dict | None = None):
    t.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            item = QTableWidgetItem(str(val))
            if color_col is not None and c == color_col and cmap:
                item.setForeground(QColor(P[cmap.get(val, "text")]))
            t.setItem(r, c, item)


def rtt_text(rtt) -> str:
    return "-" if rtt is None else ("<1 ms" if rtt == 0 else f"{rtt} ms")


class Card(QFrame):
    def __init__(self, title: str, value: str = "—"):
        super().__init__()
        self.setObjectName("card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(3)
        t = QLabel(title.upper())
        t.setObjectName("cardTitle")
        self.value_lbl = QLabel(value)
        self.value_lbl.setObjectName("cardValue")
        lay.addWidget(t)
        lay.addWidget(self.value_lbl)
        glow(self, None, 20, 50)

    def set_value(self, text: str, color: str | None = None):
        self.value_lbl.setText(text)
        self.value_lbl.setStyleSheet(f"color:{P[color]};" if color else "")


class StatusLight(QLabel):
    def __init__(self):
        super().__init__()
        self._key, self._text, self._on = "good", "READY", True
        t = QTimer(self)
        t.timeout.connect(self._pulse)
        t.start(700)
        self._render()

    def set_state(self, text: str, key: str):
        self._text, self._key = text, key
        self._render()

    def _pulse(self):
        self._on = not self._on
        self._render()

    def _render(self):
        self.setText(f"{'●' if self._on else '○'}  {self._text}")
        self.setStyleSheet(f"color:{P.get(self._key, P['good'])};font-weight:bold;padding:6px 0;")


class InstaIcon(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(16, 16)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(P["accent"]), 1.4))
        p.drawRoundedRect(1, 1, 14, 14, 4, 4)
        p.drawEllipse(4, 4, 8, 8)
        p.setBrush(QColor(P["accent"]))
        p.drawEllipse(11, 3, 2, 2)


class MatrixBanner(QWidget):
    """Lightweight 'hacker' code rain. Only animates while visible and enabled."""
    CHARS = "01ABCDEF0123456789<>/\\|{}[]#$%&*+=?"

    def __init__(self, title: str, subtitle: str):
        super().__init__()
        self.title, self.subtitle = title, subtitle
        self.setFixedHeight(84)
        self.cols: list[dict] = []
        self.enabled = True
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)

    def set_enabled(self, on: bool):
        self.enabled = on
        if on and self.isVisible():
            self.timer.start(95)
        else:
            self.timer.stop()
        self.update()

    def showEvent(self, e):
        if self.enabled:
            self.timer.start(95)
        super().showEvent(e)

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def resizeEvent(self, e):
        n = max(1, self.width() // 13)
        self.cols = [{"y": random.uniform(-10, 6), "v": random.uniform(0.35, 0.9), "n": random.randint(5, 11)}
                     for _ in range(n)]
        super().resizeEvent(e)

    def _step(self):
        rows = self.height() // 13 + 2
        for c in self.cols:
            c["y"] += c["v"]
            if c["y"] - c["n"] > rows:
                c.update(y=random.uniform(-8, 0), v=random.uniform(0.35, 0.9), n=random.randint(5, 11))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        p.fillRect(rect, QColor("#02060b"))
        p.setPen(QPen(QColor(P["line"]), 1))
        p.drawRoundedRect(rect.adjusted(0, 0, -1, -1), 10, 10)
        if self.enabled:
            f = QFont("Cascadia Mono", 8)
            f.setStyleHint(QFont.StyleHint.Monospace)
            p.setFont(f)
            for i, c in enumerate(self.cols):
                head = int(c["y"])
                for k in range(c["n"]):
                    row = head - k
                    if row < 0 or row * 13 > self.height():
                        continue
                    col = QColor(P["good"] if k else "#ffffff")
                    col.setAlpha(max(16, 170 - k * 18))
                    p.setPen(col)
                    p.drawText(i * 13 + 2, row * 13 + 11, random.choice(self.CHARS))
        grad = QLinearGradient(0, 0, self.width() * 0.7, 0)
        grad.setColorAt(0, QColor(2, 6, 11, 245))
        grad.setColorAt(1, QColor(2, 6, 11, 0))
        p.fillRect(rect.adjusted(1, 1, -1, -1), QBrush(grad))
        tf = QFont("Cascadia Mono", 17)
        tf.setBold(True)
        p.setFont(tf)
        p.setPen(QColor(P["accent"]))
        p.drawText(20, 38, self.title)
        sf = QFont("Cascadia Mono", 9)
        p.setFont(sf)
        p.setPen(QColor(P["muted"]))
        p.drawText(20, 62, self.subtitle)


class NetMap(QWidget):
    """Real network map: router in the centre, discovered hosts on rings. No fake nodes."""

    def __init__(self):
        super().__init__()
        self.rows: list[dict] = []
        self.gateway = ""
        self.local = ""
        self.scanning = False
        self.angle = 0
        self.nodes: list[tuple[QPointF, str]] = []
        self.setMinimumHeight(250)
        self.setMouseTracking(True)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)

    def set_data(self, rows, gateway, local):
        self.rows, self.gateway, self.local = rows, gateway, local
        self.update()

    def set_scanning(self, on: bool):
        self.scanning = on
        if on and self.isVisible():
            self.timer.start(60)
        else:
            self.timer.stop()
        self.update()

    def showEvent(self, e):
        if self.scanning:
            self.timer.start(60)
        super().showEvent(e)

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def _step(self):
        self.angle = (self.angle + 7) % 360
        self.update()

    def mouseMoveEvent(self, e):
        pos = e.position()
        for pt, tip in self.nodes:
            if (pt - pos).manhattanLength() < 14:
                QToolTip.showText(e.globalPosition().toPoint(), tip, self)
                return
        QToolTip.hideText()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#03080f"))
        p.setPen(QPen(QColor(P["line"]), 1))
        p.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 10, 10)
        cx, cy = w / 2, h / 2
        rmax = min(w, h) * 0.42
        for k in (0.35, 0.68, 1.0):
            p.setPen(QPen(QColor(P["line"]), 1, Qt.PenStyle.DotLine))
            p.drawEllipse(QPointF(cx, cy), rmax * k, rmax * k)
        if self.scanning:
            g = QRadialGradient(QPointF(cx, cy), rmax)
            c1 = QColor(P["accent"])
            c1.setAlpha(70)
            g.setColorAt(0, c1)
            g.setColorAt(1, QColor(0, 0, 0, 0))
            p.setBrush(QBrush(g))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPie(QRectF(cx - rmax, cy - rmax, rmax * 2, rmax * 2), int(-self.angle * 16), -40 * 16)
        self.nodes = []
        hosts = [r for r in self.rows if r["ip"] != self.gateway]
        if not self.rows:
            p.setPen(QColor(P["muted"]))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       "SCANNING…" if self.scanning else "NO SCAN DATA — press SCAN NETWORK")
            return
        n = len(hosts)
        inner = hosts[: max(1, n // 2)] if n > 10 else hosts
        outer = hosts[len(inner):] if n > 10 else []
        for ring, radius in ((inner, rmax * 0.62), (outer, rmax * 0.98)):
            for i, r in enumerate(ring):
                a = 2 * math.pi * i / max(1, len(ring)) - math.pi / 2
                pt = QPointF(cx + radius * math.cos(a), cy + radius * math.sin(a))
                key = "accent" if r["status"] == "Local" else "good"
                col = QColor(P[key])
                lc = QColor(col)
                lc.setAlpha(60)
                p.setPen(QPen(lc, 1))
                p.drawLine(QPointF(cx, cy), pt)
                p.setBrush(col)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(pt, 5.5, 5.5)
                p.setPen(QColor(P["muted"]))
                p.setFont(QFont("Cascadia Mono", 7))
                p.drawText(QPointF(pt.x() + 8, pt.y() + 3), "." + r["ip"].split(".")[-1])
                self.nodes.append((pt, f"{r['ip']}  {r['name']}\n{r['type']} ({r['conf']})\n{r['status']}  {rtt_text(r['rtt'])}"))
        gw_col = QColor(P["accent2"])
        halo = QColor(gw_col)
        halo.setAlpha(60)
        p.setBrush(halo)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), 17, 17)
        p.setBrush(gw_col)
        p.drawEllipse(QPointF(cx, cy), 9, 9)
        p.setPen(QColor(P["text"]))
        p.setFont(QFont("Cascadia Mono", 8, QFont.Weight.Bold))
        p.drawText(QPointF(cx + 14, cy - 12), "ROUTER " + (self.gateway if self.gateway and self.gateway != "Unavailable" else ""))
        self.nodes.append((QPointF(cx, cy), f"Router / gateway {self.gateway}"))


class HistLineEdit(QLineEdit):
    def __init__(self):
        super().__init__()
        self.hist: list[str] = []
        self.idx = 0

    def push(self, t: str):
        self.hist.append(t)
        self.idx = len(self.hist)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Up and self.hist:
            self.idx = max(0, self.idx - 1)
            self.setText(self.hist[self.idx])
            return
        if e.key() == Qt.Key.Key_Down and self.hist:
            self.idx = min(len(self.hist), self.idx + 1)
            self.setText(self.hist[self.idx] if self.idx < len(self.hist) else "")
            return
        super().keyPressEvent(e)


def format_entry(e: dict) -> str:
    c = P[LEVEL_KEYS.get(e["level"], "accent")]
    body = html.escape(e["message"]).replace("\n", "<br>")
    return (f'<span style="color:{P["muted"]}">{e["time"][11:]}</span> '
            f'<span style="color:{c}">[{html.escape(e["level"])}]</span> '
            f'<span style="color:#b8f5d0">{body}</span>')


class Terminal(QFrame):
    command = Signal(str)

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.view = QPlainTextEdit()
        self.view.setObjectName("console")
        self.view.setReadOnly(True)
        lay.addWidget(self.view, 1)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.prompt = QLabel(" orbit53@local:~$ ")
        self.prompt.setStyleSheet(f"background:#02060b;color:{P['accent']};padding:6px 0 6px 6px;")
        self.input = HistLineEdit()
        self.input.setObjectName("term")
        self.input.setPlaceholderText("type 'help'")
        self.input.returnPressed.connect(self._submit)
        row.addWidget(self.prompt)
        row.addWidget(self.input, 1)
        lay.addLayout(row)

    def set_max(self, n: int):
        self.view.setMaximumBlockCount(n)

    def say(self, html_line: str):
        self.view.appendHtml(html_line)

    def say_plain(self, text: str, key="good"):
        self.view.appendHtml(f'<span style="color:{P[key]}">{html.escape(text)}</span>')

    def _submit(self):
        t = self.input.text().strip()
        if not t:
            return
        self.input.push(t)
        self.input.clear()
        self.view.appendHtml(f'<span style="color:{P["accent"]}">orbit53@local:~$</span> '
                             f'<span style="color:#ffffff">{html.escape(t)}</span>')
        self.command.emit(t)


class TitleBar(QFrame):
    def __init__(self, win: QMainWindow):
        super().__init__()
        self.win = win
        self.setObjectName("titlebar")
        self.setFixedHeight(46)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 0, 0)
        lay.setSpacing(12)
        logo = QLabel("◉")
        logo.setObjectName("logo")
        glow(logo, None, 20, 160)
        name = QLabel("ORBIT 53")
        name.setObjectName("tbName")
        tag = QLabel("WIRELESS CONTROL CENTER")
        tag.setObjectName("muted")
        self.net_lbl = QLabel("● CHECKING")
        self.net_lbl.setObjectName("netpill")
        self.clock = QLabel()
        self.clock.setObjectName("muted")
        self.bell = QPushButton("◔ 0")
        self.bell.setObjectName("bell")
        self.bell.setToolTip("Warnings/errors since last viewed — click to open Activity Logs")
        self.bell.setCursor(Qt.CursorShape.PointingHandCursor)
        for w in (logo, name, tag):
            lay.addWidget(w)
        lay.addSpacing(14)
        lay.addWidget(self.net_lbl)
        lay.addStretch()
        lay.addWidget(self.clock)
        lay.addWidget(self.bell)
        lay.addSpacing(6)
        for txt, obj, fn in (("—", "winbtn", win.showMinimized), ("▢", "winbtn", self.toggle_max),
                             ("✕", "closebtn", win.close)):
            b = QPushButton(txt)
            b.setObjectName(obj)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(fn)
            lay.addWidget(b)
        t = QTimer(self)
        t.timeout.connect(self._tick)
        t.start(1000)
        self._tick()

    def _tick(self):
        self.clock.setText(datetime.now().strftime("%a %d %b %Y  %H:%M:%S"))

    def toggle_max(self):
        self.win.showNormal() if self.win.isMaximized() else self.win.showMaximized()

    def set_network(self, text: str, key: str):
        c = P[key]
        self.net_lbl.setText(f"● {text}")
        self.net_lbl.setStyleSheet(f"color:{c};border:1px solid {c};")

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and not self.win.isMaximized():
            h = self.win.windowHandle()
            if h:
                h.startSystemMove()
        super().mousePressEvent(e)

    def mouseDoubleClickEvent(self, e):
        self.toggle_max()


# =============================================================================
# Main window
# =============================================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ORBIT 53 | Wireless Control Center")
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.resize(1360, 840)
        self.setMinimumSize(1060, 680)

        self.workers: set[QThread] = set()
        self.pending: set[str] = set()
        self.net: dict = {}
        self.scan_rows: list[dict] = []
        self.known: dict[str, dict] = {}
        self.devices: list[dict] = []
        self.dev_info: dict[str, dict] = {}
        self.scan_worker: ScanWorker | None = None
        self.scrcpy_worker: ScrcpyWorker | None = None
        self.speed_worker: SpeedTestWorker | None = None
        self.mirror_serial = ""
        self.mirror_started = ""
        self.notif = 0
        self.scan_progress_bars: list[QProgressBar] = []
        self.scan_buttons: list[QPushButton] = []
        self.stop_buttons: list[QPushButton] = []
        self.scan_labels: list[QLabel] = []

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.titlebar = TitleBar(self)
        v.addWidget(self.titlebar)
        body = QHBoxLayout()
        body.setSpacing(0)
        self.sidebar = self._build_sidebar()
        body.addWidget(self.sidebar)
        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        v.addLayout(body, 1)
        v.addWidget(self._build_footer())

        self.pages: dict[str, QWidget] = {}
        builders = [self._page_overview, self._page_scanner, self._page_speedtest, self._page_devices, self._page_android,
                    self._page_mirror, self._page_info, self._page_logs, self._page_reports,
                    self._page_settings, self._page_about]
        for (name, _), fn in zip(NAV, builders):
            page = fn()
            self.pages[name] = page
            self.stack.addWidget(page)

        self.titlebar.bell.clicked.connect(self._open_logs_from_bell)
        for e in LOG.entries:  # entries created before the UI existed
            self._append_log_view(e)
        LOG.entry.connect(self.on_log)
        self.term.command.connect(self.on_command)
        self.apply_sidebar(animate=False)
        self.show_page(Config.get("start_page") if Config.get("start_page") in self.pages else "OVERVIEW")

        self._boot()

    # ---- boot ----------------------------------------------------------------
    def _boot(self):
        t = self.term
        t.say_plain("ORBIT 53 // WIRELESS CONTROL CENTER  v" + APP_VERSION, "accent")
        t.say_plain(f"[ OK ] python {platform.python_version()}  PySide6 {PySide6.__version__}  {platform.system()} {platform.release()}")
        t.say_plain("[ OK ] manual mode - no background monitoring")
        t.say_plain("[ OK ] scans limited to your private LAN")
        t.say_plain("type 'help' for commands", "muted")
        LOG.ok("ORBIT 53 started")
        LOG.info(f"ADB: {Tools.adb or 'NOT FOUND'}")
        LOG.info(f"scrcpy: {Tools.scrcpy or 'NOT FOUND'}")
        LOG.info(f"NetworkScanner.ps1: {PS_MODULE if PS_MODULE.is_file() else 'not found (optional)'}")
        self.refresh_tool_labels()
        self.refresh_network()
        if Config.get("auto_adb_on_start"):
            self.refresh_adb()

    # ---- shell ---------------------------------------------------------------
    def _build_sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(250)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(10, 14, 10, 12)
        lay.setSpacing(4)
        top = QHBoxLayout()
        self.brand = QLabel("ORBIT 53")
        self.brand.setObjectName("brand")
        glow(self.brand, None, 26, 130)
        self.toggle_btn = QPushButton("☰")
        self.toggle_btn.setObjectName("toggle")
        self.toggle_btn.setToolTip("Collapse / expand sidebar")
        self.toggle_btn.clicked.connect(self.toggle_sidebar)
        top.addWidget(self.brand, 1)
        top.addWidget(self.toggle_btn)
        lay.addLayout(top)
        lay.addSpacing(12)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons: dict[str, QPushButton] = {}
        for name, icon in NAV:
            b = QPushButton()
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setToolTip(name.title())
            b.clicked.connect(lambda _=False, n=name: self.show_page(n))
            self.nav_group.addButton(b)
            self.nav_buttons[name] = b
            lay.addWidget(b)
        lay.addStretch()
        self.status_light = StatusLight()
        lay.addWidget(self.status_light)
        self.mode_lbl = QLabel("LOCAL MODE\nMANUAL ACTIONS ONLY")
        self.mode_lbl.setObjectName("muted")
        lay.addWidget(self.mode_lbl)
        return side

    def toggle_sidebar(self):
        Config.set("collapsed", not Config.get("collapsed"))
        self.apply_sidebar(animate=True)

    def apply_sidebar(self, animate=True):
        collapsed = bool(Config.get("collapsed"))
        for name, icon in NAV:
            self.nav_buttons[name].setText(icon if collapsed else f"{icon}  {name}")
        self.brand.setText("O53" if collapsed else "ORBIT 53")
        self.mode_lbl.setVisible(not collapsed)
        target = 64 if collapsed else 250
        if animate and self.sidebar.width() != target:
            anim = QVariantAnimation(self)
            anim.setDuration(200)
            anim.setStartValue(self.sidebar.width())
            anim.setEndValue(target)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.valueChanged.connect(lambda v: self.sidebar.setFixedWidth(int(v)))
            anim.finished.connect(lambda: self.sidebar.setFixedWidth(target))
            anim.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
        else:
            self.sidebar.setFixedWidth(target)

    def _build_footer(self) -> QFrame:
        f = QFrame()
        f.setStyleSheet(f"background:#02050a;border-top:1px solid {P['line']};")
        row = QHBoxLayout(f)
        row.setContentsMargins(16, 5, 4, 5)
        self.foot_status = QLabel("Ready")
        self.foot_status.setObjectName("muted")
        row.addWidget(self.foot_status, 1)
        txt = QLabel("Developed & Owned by Hafiz Subhan Ali")
        txt.setObjectName("muted")
        row.addWidget(txt)
        row.addWidget(InstaIcon())
        ig = QLabel("@ch_subhan53")
        ig.setStyleSheet(f"color:{P['accent']};font-size:11px;")
        gh = QLabel("github.com/chsubhan53")
        gh.setStyleSheet(f"color:{P['accent']};font-size:11px;")
        row.addWidget(ig)
        row.addWidget(QLabel("·"))
        row.addWidget(gh)
        row.addWidget(QSizeGrip(f))
        return f

    def _shell(self, title: str, subtitle: str):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(24, 18, 24, 10)
        lay.setSpacing(12)
        h = QLabel(f"// {title}")
        h.setObjectName("heading")
        s = QLabel(subtitle.upper())
        s.setObjectName("subheading")
        lay.addWidget(h)
        lay.addWidget(s)
        return page, lay

    def _panel(self, title: str):
        f = QFrame()
        f.setObjectName("panel")
        lay = QVBoxLayout(f)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(9)
        t = QLabel(f"> {title.upper()}")
        t.setObjectName("panelTitle")
        lay.addWidget(t)
        return f, lay

    def _scan_controls(self, with_export=True) -> QHBoxLayout:
        row = QHBoxLayout()
        b = QPushButton("⟳  SCAN NETWORK")
        b.setObjectName("primary")
        b.clicked.connect(self.start_scan)
        self.scan_buttons.append(b)
        glow(b, None, 18, 110)
        stop = QPushButton("■  STOP SCAN")
        stop.setObjectName("danger")
        stop.setEnabled(False)
        stop.clicked.connect(self.stop_scan)
        self.stop_buttons.append(stop)
        row.addWidget(b)
        row.addWidget(stop)
        return row

    def _progress(self) -> QProgressBar:
        p = QProgressBar()
        p.setRange(0, 100)
        p.setTextVisible(False)
        p.setFixedHeight(9)
        self.scan_progress_bars.append(p)
        return p

    # ---- pages ---------------------------------------------------------------
    def _page_overview(self):
        page, lay = self._shell("OVERVIEW", "live status of your local network and Android devices")
        self.banner = MatrixBanner("> ORBIT 53 // COMMAND CENTER", "local · manual · authorized only · no cloud")
        self.banner.set_enabled(bool(Config.get("matrix")))
        lay.addWidget(self.banner)

        grid = QGridLayout()
        grid.setSpacing(10)
        titles = ["Network", "Wi-Fi SSID", "Laptop IP", "Gateway IP", "Wi-Fi Signal",
                  "Devices Found", "Devices Online", "Android Devices", "ADB Status", "Mirroring"]
        self.cards = {t: Card(t) for t in titles}
        for i, t in enumerate(titles):
            grid.addWidget(self.cards[t], i // 5, i % 5)
        lay.addLayout(grid)

        act = QHBoxLayout()
        for text, fn, obj in [("⟳  SCAN NETWORK", self.start_scan, "primary"),
                              ("☏  DISCOVER ANDROID", self.discover_android, ""),
                              ("⇄  CONNECT ANDROID", self.goto_connect, ""),
                              ("▶  START MIRRORING", self.quick_mirror, ""),
                              ("▤  OPEN REPORTS", lambda: self.show_page("REPORTS"), "")]:
            b = QPushButton(text)
            if obj:
                b.setObjectName(obj)
            b.clicked.connect(fn)
            if text.startswith("⟳"):
                self.scan_buttons.append(b)
            act.addWidget(b)
        lay.addLayout(act)
        lay.addWidget(self._progress())


        split = QHBoxLayout()
        split.setSpacing(12)
        self.netmap = NetMap()
        self.term = Terminal()
        self.term.set_max(int(Config.get("log_view_max")))
        split.addWidget(self.netmap, 3)
        split.addWidget(self.term, 2)
        lay.addLayout(split, 1)
        return page

    def _page_speedtest(self):
        page, lay = self._shell("NETWORK SPEED TEST", "manual internet speed and Wi-Fi link diagnostics")
        # ORBIT 53 futuristic manual network speed test
        speed_panel, speed_lay = self._panel("NETWORK PERFORMANCE // MANUAL TEST")

        self.speed_test_button = QPushButton("▶   TEST NETWORK SPEED")
        self.speed_test_button.setObjectName("speedTestButton")
        self.speed_test_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.speed_test_button.setMinimumHeight(54)
        self.speed_test_button.setStyleSheet(
            "QPushButton#speedTestButton {"
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            "stop:0 #07334a, stop:0.55 #10254a, stop:1 #25204e);"
            "color:#eaffff; border:1px solid #00e5ff;"
            "border-radius:10px; padding:12px 20px;"
            "font-size:14px; font-weight:900; letter-spacing:2px;}"
            "QPushButton#speedTestButton:hover {"
            "background:#00bcd4; color:#001018; border:1px solid #8b6cff;}"
            "QPushButton#speedTestButton:disabled {"
            "color:#6f93b0; background:#0a1422; border:1px solid #15405a;}"
        )
        self.speed_test_button.clicked.connect(self.start_speed_test)
        glow(self.speed_test_button, None, 24, 140)
        speed_lay.addWidget(self.speed_test_button)

        self.speed_status = QLabel("SYSTEM READY  //  PRESS BUTTON TO BEGIN")
        self.speed_status.setObjectName("muted")
        self.speed_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        speed_lay.addWidget(self.speed_status)

        speed_grid = QGridLayout()
        speed_grid.setSpacing(8)
        self.speed_value_labels = {}

        speed_items = [
            ("DOWNLOAD", "download"),
            ("UPLOAD", "upload"),
            ("PING / LATENCY", "ping"),
            ("WI-FI RECEIVE LINK", "wifi_rx"),
            ("WI-FI TRANSMIT LINK", "wifi_tx"),
            ("WI-FI SIGNAL", "wifi_signal"),
        ]

        for index, (caption, key) in enumerate(speed_items):
            tile = QFrame()
            tile.setObjectName("card")
            tile.setMinimumHeight(66)
            tile_lay = QVBoxLayout(tile)
            tile_lay.setContentsMargins(10, 7, 10, 7)
            tile_lay.setSpacing(4)

            name = QLabel(caption)
            name.setObjectName("muted")
            name.setAlignment(Qt.AlignmentFlag.AlignCenter)

            value = QLabel("--")
            value.setAlignment(Qt.AlignmentFlag.AlignCenter)
            value.setStyleSheet(
                "color:#00e5ff; font-size:17px; font-weight:900;"
            )

            tile_lay.addWidget(name)
            tile_lay.addWidget(value)
            speed_grid.addWidget(tile, index // 3, index % 3)
            self.speed_value_labels[key] = value

        speed_lay.addLayout(speed_grid)

        speed_note = QLabel(
            "INTERNET SPEED = ISP TEST  |  WI-FI LINK = LAPTOP-ROUTER CONNECTION"
        )
        speed_note.setObjectName("muted")
        speed_note.setWordWrap(True)
        speed_note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        speed_lay.addWidget(speed_note)

        lay.addWidget(speed_panel)

        history_panel = QFrame()
        history_panel.setObjectName("card")
        history_lay = QVBoxLayout(history_panel)
        history_lay.setContentsMargins(14, 12, 14, 12)
        history_lay.setSpacing(9)

        history_title = QLabel("SPEED TEST HISTORY")
        history_title.setObjectName("sectionTitle")
        history_lay.addWidget(history_title)

        self.speed_history_graph = SpeedHistoryGraph()
        history_lay.addWidget(self.speed_history_graph)

        self.speed_history_table = QTableWidget(0, 5)
        self.speed_history_table.setHorizontalHeaderLabels(
            ["TIME", "DOWNLOAD", "UPLOAD", "PING", "WI-FI"]
        )
        self.speed_history_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.speed_history_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.speed_history_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.speed_history_table.verticalHeader().setVisible(False)
        self.speed_history_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.speed_history_table.setMaximumHeight(245)
        history_lay.addWidget(self.speed_history_table)

        history_actions = QHBoxLayout()
        self.speed_history_status = QLabel("LOCAL HISTORY // READY")
        self.speed_history_status.setObjectName("muted")

        export_history_btn = QPushButton("EXPORT HISTORY CSV")
        export_history_btn.clicked.connect(self.export_speed_history)

        history_actions.addWidget(self.speed_history_status)
        history_actions.addStretch()
        history_actions.addWidget(export_history_btn)
        history_lay.addLayout(history_actions)

        lay.addWidget(history_panel)
        self._refresh_speed_history()
        lay.addStretch()
        return page


    def _speed_history_path(self):
        return DATA_DIR / "speed-test-history.json"

    def _load_speed_history(self):
        path = self._speed_history_path()
        try:
            if not path.is_file():
                return []
            with path.open("r", encoding="utf-8") as file:
                records = json.load(file)

            if not isinstance(records, list):
                return []

            # Keep only the newest 100 records.
            if len(records) > 100:
                records = records[-100:]
                temp_path = path.with_suffix(".json.tmp")
                try:
                    with temp_path.open("w", encoding="utf-8") as file:
                        json.dump(records, file, ensure_ascii=False, separators=(",", ":"))
                    temp_path.replace(path)
                except Exception as exc:
                    LOG.warn("Could not compact speed history: " + str(exc))
                    try:
                        temp_path.unlink(missing_ok=True)
                    except Exception:
                        pass

            return records

        except Exception as exc:
            LOG.warn("Could not read speed history: " + str(exc))
            return []

    def _save_speed_history(self, result):
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            records = self._load_speed_history()

            record = {
                "time": datetime.now().astimezone().isoformat(timespec="seconds"),
                "download": result.get("download"),
                "upload": result.get("upload"),
                "ping": result.get("ping"),
                "wifi_rx": result.get("wifi_rx", "N/A"),
                "wifi_tx": result.get("wifi_tx", "N/A"),
                "wifi_signal": result.get("wifi_signal", "N/A"),
                "error": str(result.get("error", ""))[:180],
            }

            records.append(record)
            records = records[-100:]

            path = self._speed_history_path()
            temp_path = path.with_suffix(".json.tmp")
            with temp_path.open("w", encoding="utf-8") as file:
                json.dump(records, file, ensure_ascii=False, indent=2)
            temp_path.replace(path)

            self._refresh_speed_history()
            if hasattr(self, "speed_history_status"):
                self.speed_history_status.setText(
                    f"LOCAL HISTORY // {len(records)} TESTS SAVED"
                )
        except Exception as exc:
            LOG.warn("Could not save speed history: " + str(exc))
            if hasattr(self, "speed_history_status"):
                self.speed_history_status.setText("HISTORY SAVE ERROR")

    def _refresh_speed_history(self):
        if not hasattr(self, "speed_history_table"):
            return

        records = self._load_speed_history()
        self.speed_history_graph.set_records(records)

        latest = list(reversed(records[-10:]))
        table = self.speed_history_table
        table.setRowCount(len(latest))

        def display(value, suffix=""):
            if value is None or value == "" or value == "N/A":
                return "N/A"
            try:
                return f"{float(value):.2f}{suffix}"
            except (TypeError, ValueError):
                return str(value)

        for row, record in enumerate(latest):
            timestamp = str(record.get("time", ""))
            if "T" in timestamp:
                timestamp = timestamp.replace("T", " ")[:19]

            values = [
                timestamp,
                display(record.get("download"), " Mbps"),
                display(record.get("upload"), " Mbps"),
                display(record.get("ping"), " ms"),
                str(record.get("wifi_signal", "N/A")),
            ]

            for column, value in enumerate(values):
                table.setItem(row, column, QTableWidgetItem(value))

        if hasattr(self, "speed_history_status"):
            self.speed_history_status.setText(
                f"LOCAL HISTORY // {len(records)} TESTS SAVED"
            )

    def export_speed_history(self):
        records = self._load_speed_history()
        if not records:
            QMessageBox.information(
                self, "Speed Test History", "There is no speed test history to export yet."
            )
            return

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export Speed Test History",
            str(DATA_DIR / "speed-test-history.csv"),
            "CSV Files (*.csv)"
        )
        if not filename:
            return

        fields = [
            "time", "download", "upload", "ping",
            "wifi_rx", "wifi_tx", "wifi_signal", "error"
        ]

        try:
            with open(filename, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.DictWriter(file, fieldnames=fields)
                writer.writeheader()
                writer.writerows(records)

            QMessageBox.information(
                self, "Export Complete", f"History exported successfully:\n{filename}"
            )
        except Exception as exc:
            QMessageBox.warning(
                self, "Export Failed", "Could not export history:\n" + str(exc)
            )

    def _page_scanner(self):
        page, lay = self._shell("NETWORK SCANNER", "ping sweep + ARP of your own private subnet")
        row = self._scan_controls()
        refresh = QPushButton("↻  REFRESH")
        refresh.clicked.connect(self.refresh_results)
        csvb = QPushButton("⇩  CSV")
        csvb.clicked.connect(lambda: self.export_scan("csv"))
        jsb = QPushButton("⇩  JSON")
        jsb.clicked.connect(lambda: self.export_scan("json"))
        ps = QPushButton("▷  RUN NetworkScanner.ps1")
        ps.setEnabled(PS_MODULE.is_file())
        ps.setToolTip("Runs your existing PowerShell module unchanged and logs its output.")
        ps.clicked.connect(self.run_ps_module)
        for b in (refresh, csvb, jsb, ps):
            row.addWidget(b)
        row.addStretch()
        lay.addLayout(row)
        st = QLabel("Ready. Nothing runs until you press SCAN NETWORK.")
        st.setObjectName("muted")
        self.scan_labels.append(st)
        lay.addWidget(st)
        lay.addWidget(self._progress())
        split = QSplitter(Qt.Orientation.Horizontal)
        self.scan_table = make_table(["IP ADDRESS", "DEVICE NAME", "MAC", "VENDOR", "TYPE", "CONF", "STATUS", "RTT"])
        self.scan_table.currentCellChanged.connect(lambda r, *_: self.show_details(r))
        split.addWidget(self.scan_table)
        dp, dl = self._panel("device details")
        self.detail_lbl = QLabel("Select a device in the table.")
        self.detail_lbl.setObjectName("detail")
        self.detail_lbl.setTextFormat(Qt.TextFormat.RichText)
        self.detail_lbl.setWordWrap(True)
        self.detail_lbl.setAlignment(Qt.AlignmentFlag.AlignTop)
        dl.addWidget(self.detail_lbl, 1)
        dp.setMinimumWidth(260)
        split.addWidget(dp)
        split.setStretchFactor(0, 4)
        split.setStretchFactor(1, 1)
        lay.addWidget(split, 1)
        return page

    def _page_devices(self):
        page, lay = self._shell("CONNECTED DEVICES", "devices seen during this session (online / offline)")
        row = QHBoxLayout()
        self.dev_filter = QLineEdit()
        self.dev_filter.setPlaceholderText("Filter by IP, name, MAC, vendor…")
        self.dev_filter.textChanged.connect(self.render_known)
        self.chk_online = QCheckBox("Online only")
        self.chk_online.toggled.connect(self.render_known)
        pb = QPushButton("◎  PING SELECTED")
        pb.clicked.connect(self.ping_selected)
        cp = QPushButton("⧉  COPY IP")
        cp.clicked.connect(self.copy_selected_ip)
        row.addWidget(self.dev_filter, 1)
        row.addWidget(self.chk_online)
        row.addWidget(pb)
        row.addWidget(cp)
        lay.addLayout(row)
        self.known_table = make_table(["IP", "HOSTNAME", "MAC", "VENDOR", "TYPE", "STATUS", "LAST SEEN"])
        lay.addWidget(self.known_table, 1)
        self.known_lbl = QLabel("No devices yet. Run a scan first.")
        self.known_lbl.setObjectName("muted")
        lay.addWidget(self.known_lbl)
        return page

    def _page_android(self):
        page, lay = self._shell("ANDROID CONTROL", "wireless debugging — your own authorized phone only")
        g = QLabel("Phone: Settings → Developer options → Wireless debugging → \"Pair device with pairing code\". "
                   "Enter the IP:PORT and the 6-digit code shown on the phone.")
        g.setObjectName("muted")
        g.setWordWrap(True)
        lay.addWidget(g)
        tr = QHBoxLayout()
        self.adb_path_lbl = QLabel()
        self.adb_path_lbl.setObjectName("muted")
        bb = QPushButton("Locate adb.exe…")
        bb.clicked.connect(lambda: self.browse_tool("adb"))
        tr.addWidget(self.adb_path_lbl, 1)
        tr.addWidget(bb)
        lay.addLayout(tr)

        pp, pl = self._panel("1 · pair (pairing code from the phone)")
        r = QHBoxLayout()
        self.pair_input = QLineEdit()
        self.pair_input.setPlaceholderText("Pairing IP:PORT  e.g. 192.168.1.20:37215")
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("6-digit code")
        self.code_input.setMaxLength(6)
        self.code_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.code_input.setFixedWidth(130)
        pb = QPushButton("PAIR")
        pb.setObjectName("primary")
        pb.clicked.connect(self.do_pair)
        r.addWidget(self.pair_input, 1)
        r.addWidget(self.code_input)
        r.addWidget(pb)
        pl.addLayout(r)
        lay.addWidget(pp)

        cp, cl = self._panel("2 · connect")
        r = QHBoxLayout()
        self.connect_input = QLineEdit()
        self.connect_input.setPlaceholderText("Connection IP:PORT (from the Wireless debugging main screen)")
        cb = QPushButton("CONNECT")
        cb.setObjectName("primary")
        cb.clicked.connect(self.do_connect)
        db = QPushButton("DISCONNECT")
        db.setObjectName("danger")
        db.clicked.connect(self.do_disconnect)
        mb = QPushButton("AUTO-DISCOVER")
        mb.setToolTip("Asks adb for phones advertising wireless debugging on your LAN (mDNS).")
        mb.clicked.connect(self.discover_android)
        for w, s in ((self.connect_input, 1), (cb, 0), (db, 0), (mb, 0)):
            r.addWidget(w, s)
        cl.addLayout(r)
        lay.addWidget(cp)

        dp, dl = self._panel("3 · devices")
        self.android_table = make_table(["SERIAL / ADDRESS", "MODEL", "ANDROID", "IP", "STATE"])
        self.android_table.itemDoubleClicked.connect(self.android_dbl)
        dl.addWidget(self.android_table, 1)
        r = QHBoxLayout()
        rb = QPushButton("↻  REFRESH")
        rb.clicked.connect(self.refresh_adb)
        kb = QPushButton("RESTART ADB SERVER")
        kb.clicked.connect(self.restart_adb)
        h = QLabel("Double-click a ready device to mirror it.")
        h.setObjectName("muted")
        r.addWidget(rb)
        r.addWidget(kb)
        r.addWidget(h, 1)
        dl.addLayout(r)
        lay.addWidget(dp, 1)
        return page

    def _page_mirror(self):
        page, lay = self._shell("SCREEN MIRRORING", "discover, pair and mirror your authorized Android devices")


        tr = QHBoxLayout()
        self.scrcpy_path_lbl = QLabel()
        self.scrcpy_path_lbl.setObjectName("muted")
        bb = QPushButton("Locate scrcpy.exe…")
        bb.clicked.connect(lambda: self.browse_tool("scrcpy"))
        tr.addWidget(self.scrcpy_path_lbl, 1)
        tr.addWidget(bb)
        lay.addLayout(tr)

        p, pl = self._panel("session")
        r = QHBoxLayout()
        self.mirror_combo = QComboBox()
        self.mirror_combo.setEditable(True)
        self.mirror_combo.lineEdit().setPlaceholderText("Device serial / IP:PORT")
        r.addWidget(QLabel("DEVICE"))
        r.addWidget(self.mirror_combo, 1)
        pl.addLayout(r)
        r = QHBoxLayout()
        self.size_combo = QComboBox()
        for label, val in [("Original", 0), ("1920 px", 1920), ("1600 px", 1600), ("1280 px", 1280),
                           ("1024 px", 1024), ("800 px", 800)]:
            self.size_combo.addItem(label, val)
        idx = self.size_combo.findData(int(Config.get("max_size")))
        self.size_combo.setCurrentIndex(idx if idx >= 0 else 3)
        self.bitrate_combo = QComboBox()
        self.bitrate_combo.addItems(["2M", "4M", "8M", "12M", "16M", "24M"])
        self.bitrate_combo.setCurrentText(str(Config.get("bitrate")))
        self.audio_output_combo = QComboBox()
        self.audio_output_combo.addItem("Laptop Audio", "laptop")
        self.audio_output_combo.addItem("Mobile Audio", "mobile")
        self.audio_output_combo.currentIndexChanged.connect(self.on_audio_output_changed)
        self.chk_awake = QCheckBox("Keep screen awake")
        self.chk_off = QCheckBox("Turn phone screen off")
        for w in (QLabel("RESOLUTION"), self.size_combo, QLabel("BITRATE"), self.bitrate_combo,
                  QLabel("AUDIO OUTPUT"), self.audio_output_combo, self.chk_awake, self.chk_off):
            r.addWidget(w)
        r.addStretch()
        pl.addLayout(r)
        r = QHBoxLayout()
        self.btn_launch = QPushButton("▶  START MIRRORING")
        self.btn_launch.setObjectName("primary")
        self.btn_launch.clicked.connect(self.launch_scrcpy)
        glow(self.btn_launch, None, 18, 110)
        self.btn_stop_mirror = QPushButton("■  STOP")
        self.btn_stop_mirror.setObjectName("danger")
        self.btn_stop_mirror.setEnabled(False)
        self.btn_stop_mirror.clicked.connect(self.stop_scrcpy)
        r.addWidget(self.btn_launch)
        r.addWidget(self.btn_stop_mirror)
        r.addStretch()
        pl.addLayout(r)
        lay.addWidget(p)

        sp, sl = self._panel("process status")
        self.mirror_status = QLabel("STOPPED")
        self.mirror_status.setObjectName("detail")
        self.mirror_status.setTextFormat(Qt.TextFormat.RichText)
        sl.addWidget(self.mirror_status)
        lay.addWidget(sp)
        self.mirror_log = QPlainTextEdit()
        self.mirror_log.setObjectName("console")
        self.mirror_log.setReadOnly(True)
        self.mirror_log.setMaximumBlockCount(500)
        lay.addWidget(self.mirror_log, 1)
        self._set_mirror_status()
        return page

    def _page_info(self):
        page, lay = self._shell("DEVICE INFORMATION", "read-only details from an authorized Android device")
        r = QHBoxLayout()
        self.info_combo = QComboBox()
        self.info_combo.currentTextChanged.connect(lambda s: self.show_info(s) if s in self.dev_info else None)
        rb = QPushButton("↻  READ DEVICE INFO")
        rb.setObjectName("primary")
        rb.clicked.connect(self.read_selected_info)
        r.addWidget(QLabel("DEVICE"))
        r.addWidget(self.info_combo, 1)
        r.addWidget(rb)
        lay.addLayout(r)
        self.info_table = make_table(["PROPERTY", "VALUE"])
        lay.addWidget(self.info_table, 1)
        n = QLabel("Only standard read-only queries (getprop, battery, screen size, Wi-Fi IP) are used.")
        n.setObjectName("muted")
        lay.addWidget(n)
        return page

    def _page_logs(self):
        page, lay = self._shell("ACTIVITY LOGS", "searchable activity & diagnostics (pairing codes are never logged)")
        r = QHBoxLayout()
        self.log_search = QLineEdit()
        self.log_search.setPlaceholderText("Search logs…")
        self.log_search.textChanged.connect(self.render_logs)
        self.log_level = QComboBox()
        self.log_level.addItems(LEVELS)
        self.log_level.currentTextChanged.connect(self.render_logs)
        clear = QPushButton("CLEAR VIEW")
        clear.clicked.connect(lambda: self.log_view.clear())
        exp = QPushButton("⇩  EXPORT")
        exp.clicked.connect(self.export_logs)
        op = QPushButton("OPEN FOLDER")
        op.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(LOG_DIR))))
        for w, s in ((self.log_search, 1), (self.log_level, 0), (clear, 0), (exp, 0), (op, 0)):
            r.addWidget(w, s)
        lay.addLayout(r)
        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("console")
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(int(Config.get("log_view_max")))
        lay.addWidget(self.log_view, 1)
        self.log_count = QLabel()
        self.log_count.setObjectName("muted")
        lay.addWidget(self.log_count)
        return page

    def _page_reports(self):
        page, lay = self._shell("REPORTS", "export real data from this session (CSV / JSON)")
        p, pl = self._panel("generate")
        r = QHBoxLayout()
        for text, fn in [("FULL REPORT · JSON", lambda: self.make_report("full-json")),
                         ("SCAN · CSV", lambda: self.export_scan("csv")),
                         ("SCAN · JSON", lambda: self.export_scan("json")),
                         ("KNOWN DEVICES · CSV", lambda: self.make_report("known-csv")),
                         ("ANDROID · JSON", lambda: self.make_report("android-json"))]:
            b = QPushButton(text)
            b.clicked.connect(fn)
            r.addWidget(b)
        r.addStretch()
        pl.addLayout(r)
        lay.addWidget(p)
        lp, ll = self._panel("saved reports  (data\\reports)")
        self.report_table = make_table(["FILE", "SIZE", "MODIFIED"])
        self.report_table.itemDoubleClicked.connect(self.open_report)
        ll.addWidget(self.report_table, 1)
        r = QHBoxLayout()
        rf = QPushButton("↻  REFRESH LIST")
        rf.clicked.connect(self.refresh_reports)
        of = QPushButton("OPEN FOLDER")
        of.clicked.connect(lambda: (REPORT_DIR.mkdir(parents=True, exist_ok=True),
                                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(REPORT_DIR)))))
        h = QLabel("Double-click a file to open it.")
        h.setObjectName("muted")
        r.addWidget(rf)
        r.addWidget(of)
        r.addWidget(h, 1)
        ll.addLayout(r)
        lay.addWidget(lp, 1)
        self.refresh_reports()
        return page

    def _page_settings(self):
        page, lay = self._shell("SETTINGS", "saved to config\\settings.json under the \"dashboard\" key")
        row = QHBoxLayout()
        row.setSpacing(12)
        left, right = QVBoxLayout(), QVBoxLayout()

        ap, al = self._panel("appearance")
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(list(THEMES))
        self.theme_combo.setCurrentText(Config.get("theme"))
        self.theme_combo.currentTextChanged.connect(self.set_theme)
        ab = QPushButton("Pick accent colour…")
        ab.clicked.connect(self.pick_accent)
        ar = QPushButton("Reset accent")
        ar.clicked.connect(lambda: (Config.set("accent", ""), self.reapply_theme()))
        self.chk_matrix = QCheckBox("Matrix code-rain banner (Overview)")
        self.chk_matrix.setChecked(bool(Config.get("matrix")))
        self.chk_matrix.toggled.connect(lambda v: (Config.set("matrix", v), self.banner.set_enabled(v)))
        r = QHBoxLayout()
        r.addWidget(QLabel("THEME"))
        r.addWidget(self.theme_combo, 1)
        al.addLayout(r)
        r = QHBoxLayout()
        r.addWidget(ab)
        r.addWidget(ar)
        al.addLayout(r)
        al.addWidget(self.chk_matrix)
        left.addWidget(ap)

        sp, sl = self._panel("startup")
        self.start_combo = QComboBox()
        self.start_combo.addItems([n for n, _ in NAV])
        self.start_combo.setCurrentText(Config.get("start_page"))
        self.start_combo.currentTextChanged.connect(lambda v: Config.set("start_page", v))
        self.chk_auto_adb = QCheckBox("Refresh ADB device list once at startup")
        self.chk_auto_adb.setChecked(bool(Config.get("auto_adb_on_start")))
        self.chk_auto_adb.toggled.connect(lambda v: Config.set("auto_adb_on_start", v))
        r = QHBoxLayout()
        r.addWidget(QLabel("START PAGE"))
        r.addWidget(self.start_combo, 1)
        sl.addLayout(r)
        sl.addWidget(self.chk_auto_adb)
        left.addWidget(sp)

        np_, nl = self._panel("network scan")
        self.sp_timeout = self._spin(150, 3000, int(Config.get("scan_timeout_ms")), "scan_timeout_ms", 50)
        self.sp_workers = self._spin(8, 128, int(Config.get("scan_workers")), "scan_workers", 8)
        self.sp_prefix = self._spin(20, 24, int(Config.get("scan_min_prefix")), "scan_min_prefix", 1)
        self.chk_resolve = QCheckBox("Resolve hostnames (slower)")
        self.chk_resolve.setChecked(bool(Config.get("resolve_hostnames")))
        self.chk_resolve.toggled.connect(lambda v: Config.set("resolve_hostnames", v))
        for lbl, w in (("PING TIMEOUT (ms)", self.sp_timeout), ("PARALLEL WORKERS", self.sp_workers),
                       ("WIDEST SUBNET (/N)", self.sp_prefix)):
            r = QHBoxLayout()
            r.addWidget(QLabel(lbl))
            r.addWidget(w)
            nl.addLayout(r)
        nl.addWidget(self.chk_resolve)
        left.addWidget(np_)
        left.addStretch()

        tp, tl = self._panel("executables")
        self.adb_edit, self.scrcpy_edit = QLineEdit(), QLineEdit()
        for edit, key, name in ((self.adb_edit, "adb", "adb.exe"), (self.scrcpy_edit, "scrcpy", "scrcpy.exe")):
            edit.setReadOnly(True)
            r = QHBoxLayout()
            r.addWidget(QLabel(name.upper()))
            r.addWidget(edit, 1)
            b = QPushButton("Browse")
            b.clicked.connect(lambda _=False, k=key: self.browse_tool(k))
            t = QPushButton("Test")
            t.clicked.connect(lambda _=False, k=key: self.test_tool(k))
            c = QPushButton("Auto")
            c.setToolTip("Forget the saved path and auto-detect")
            c.clicked.connect(lambda _=False, k=key: self.clear_tool(k))
            for w in (b, t, c):
                r.addWidget(w)
            tl.addLayout(r)
        right.addWidget(tp)

        lp, ll = self._panel("logs")
        self.chk_logfile = QCheckBox("Write log files to logs\\")
        self.chk_logfile.setChecked(bool(Config.get("log_to_file")))
        self.chk_logfile.toggled.connect(lambda v: Config.set("log_to_file", v))
        self.sp_logmax = self._spin(500, 5000, int(Config.get("log_view_max")), "log_view_max", 500)
        self.sp_logmax.editingFinished.connect(self._apply_log_max)
        r = QHBoxLayout()
        r.addWidget(QLabel("LINES KEPT IN VIEW"))
        r.addWidget(self.sp_logmax)
        ll.addWidget(self.chk_logfile)
        ll.addLayout(r)
        n = QLabel("Existing log files are never deleted by ORBIT 53.")
        n.setObjectName("muted")
        ll.addWidget(n)
        right.addWidget(lp)

        ip, il = self._panel("application info")
        self.info_lbl = QLabel()
        self.info_lbl.setObjectName("detail")
        self.info_lbl.setWordWrap(True)
        self.info_lbl.setTextFormat(Qt.TextFormat.RichText)
        il.addWidget(self.info_lbl)
        right.addWidget(ip)
        right.addStretch()
        row.addLayout(left, 1)
        row.addLayout(right, 1)
        lay.addLayout(row, 1)
        self.refresh_tool_labels()
        return page

    def _spin(self, lo, hi, val, key, step):
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setSingleStep(step)
        s.setValue(val)
        s.valueChanged.connect(lambda v: Config.set(key, v))
        return s

    def _apply_log_max(self):
        n = int(Config.get("log_view_max"))
        self.log_view.setMaximumBlockCount(n)
        self.term.set_max(n)

    def _page_about(self):
        page, lay = self._shell("ABOUT ORBIT 53", "product information")
        p, pl = self._panel("orbit 53")
        lbl = QLabel(
            f"<div style='font-size:28px;color:{P['accent']};font-weight:900;letter-spacing:4px'>ORBIT 53</div>"
            f"<div style='color:{P['muted']};letter-spacing:2px'>WIRELESS CONTROL CENTER · v{APP_VERSION}</div><br>"
            f"<div style='font-size:14px'>Developed &amp; Owned by <b>Hafiz Subhan Ali</b></div><br>"
            f"Instagram: <a style='color:{P['accent']}' href='{INSTAGRAM_URL}'>@ch_subhan53</a><br>"
            f"GitHub: <a style='color:{P['accent']}' href='{GITHUB_URL}'>github.com/chsubhan53</a><br><br>"
            f"<span style='color:{P['muted']}'>Product type: Wireless Control Center<br>"
            f"Runs 100% locally on Windows. No cloud, no subscriptions.<br>"
            f"Scans only your own private LAN. Android access only with your phone's pairing authorization.</span>")
        lbl.setTextFormat(Qt.TextFormat.RichText)
        lbl.setOpenExternalLinks(False)
        lbl.linkActivated.connect(lambda u: QDesktopServices.openUrl(QUrl(u)))
        lbl.setWordWrap(True)
        pl.addWidget(lbl)
        env = QLabel(f"Python {platform.python_version()} · PySide6 {PySide6.__version__} · "
                     f"{platform.system()} {platform.release()}<br>Project folder: {ROOT}")
        env.setObjectName("muted")
        env.setTextFormat(Qt.TextFormat.RichText)
        env.setWordWrap(True)
        pl.addWidget(env)
        lay.addWidget(p)
        lay.addStretch()
        return page

    # ---- generic helpers -------------------------------------------------------
    def show_page(self, name: str):
        self.nav_buttons[name].setChecked(True)
        self.stack.setCurrentWidget(self.pages[name])
        fade_in(self.pages[name])
        if name == "ACTIVITY LOGS":
            self.notif = 0
            self.titlebar.bell.setText("◔ 0")
            self.render_logs()
        elif name == "REPORTS":
            self.refresh_reports()
        elif name == "DEVICE INFORMATION":
            self.populate_info_combo()

    def _open_logs_from_bell(self):
        self.show_page("ACTIVITY LOGS")

    def set_state(self, text: str, key: str):
        self.status_light.set_state(text, key)
        self.foot_status.setText(text.title())

    def flash_state(self, text: str, key: str, ms=3500):
        self.set_state(text, key)
        QTimer.singleShot(ms, self._reset_state)

    def _reset_state(self):
        if (self.scan_worker and self.scan_worker.isRunning()) or \
           (self.scrcpy_worker and self.scrcpy_worker.isRunning()):
            return
        self.set_state("READY", "good")

    def _track(self, w: QThread):
        self.workers.add(w)
        w.finished.connect(lambda w=w: self.workers.discard(w))
        w.start()

    def run_task(self, tag: str, args: list, timeout=20) -> bool:
        if tag in self.pending:
            return False  # prevents duplicate refreshes
        self.pending.add(tag)
        w = CmdWorker(tag, args, timeout)
        w.done.connect(self._task_finished)
        self._track(w)
        return True

    def _task_finished(self, tag, out, err, rc):
        self.pending.discard(tag)
        self.on_cmd_done(tag, out, err, rc)

    def on_log(self, e: dict):
        self._append_log_view(e)
        if e["level"] in ("WARN", "ERROR") and self.stack.currentWidget() is not self.pages.get("ACTIVITY LOGS"):
            self.notif += 1
            self.titlebar.bell.setText(f"◔ {self.notif}")

    def _append_log_view(self, e: dict):
        line = format_entry(e)
        if hasattr(self, "term"):
            self.term.say(line)
        if hasattr(self, "log_view") and self._log_match(e):
            self.log_view.appendHtml(line)

    def _log_match(self, e: dict) -> bool:
        lv = self.log_level.currentText() if hasattr(self, "log_level") else "ALL"
        if lv != "ALL" and e["level"] != lv:
            return False
        q = self.log_search.text().strip().lower() if hasattr(self, "log_search") else ""
        return not q or q in e["message"].lower() or q in e["level"].lower()

    def render_logs(self, *_):
        self.log_view.clear()
        shown = 0
        for e in list(LOG.entries):
            if self._log_match(e):
                self.log_view.appendHtml(format_entry(e))
                shown += 1
        self.log_count.setText(f"{shown} of {len(LOG.entries)} entries shown · file: {LOG.file.name}")

    def export_logs(self):
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        path, flt = QFileDialog.getSaveFileName(self, "Export logs", str(LOG_DIR / f"orbit53-log-export-{ts}.txt"),
                                                "Text (*.txt);;JSON (*.json)")
        if not path:
            return
        rows = [e for e in LOG.entries if self._log_match(e)]
        try:
            if path.lower().endswith(".json"):
                Path(path).write_text(json.dumps(rows, indent=2), encoding="utf-8")
            else:
                Path(path).write_text("\n".join(f"{e['time']} [{e['level']}] {e['message']}" for e in rows) + "\n",
                                      encoding="utf-8")
            LOG.ok(f"Logs exported: {path}")
        except OSError as e:
            LOG.error(f"Log export failed: {e}")

    # ---- tools ---------------------------------------------------------------
    def refresh_tool_labels(self):
        if hasattr(self, "adb_path_lbl"):
            self.adb_path_lbl.setText(f"ADB: {Tools.adb or 'not found — click Locate adb.exe'}")
            self.scrcpy_path_lbl.setText(f"scrcpy: {Tools.scrcpy or 'not found — click Locate scrcpy.exe'}")
        if hasattr(self, "adb_edit"):
            self.adb_edit.setText(Tools.adb or "not found")
            self.scrcpy_edit.setText(Tools.scrcpy or "not found")
        if hasattr(self, "info_lbl"):
            self.info_lbl.setText(
                f"ORBIT 53 v{APP_VERSION}<br>Project: {ROOT}<br>Config: {SETTINGS_FILE}<br>"
                f"Logs: {LOG_DIR}<br>Data: {DATA_DIR}<br>"
                f"NetworkScanner.ps1: {'found' if PS_MODULE.is_file() else 'not found'}<br>"
                f"Vendor DB: {'loaded' if OUI.db else 'optional - place IEEE oui.txt/oui.csv in data\\'}")

    def browse_tool(self, which: str):
        exe = "adb.exe" if which == "adb" else "scrcpy.exe"
        path, _ = QFileDialog.getOpenFileName(self, f"Locate {exe}", str(Path.home() / "Downloads"), "Executable (*.exe)")
        if not path:
            return
        Config.set(f"{which}_path", path)
        Tools.discover()
        self.refresh_tool_labels()
        LOG.ok(f"{exe} set to {path}")
        if which == "adb":
            self.refresh_adb()

    def clear_tool(self, which: str):
        Config.set(f"{which}_path", "")
        Tools.discover()
        self.refresh_tool_labels()
        LOG.info(f"{which} path cleared (auto-detect)")

    def test_tool(self, which: str):
        exe = Tools.adb if which == "adb" else Tools.scrcpy
        if not exe:
            QMessageBox.warning(self, "Test", f"{which} was not found.")
            return
        arg = "version" if which == "adb" else "--version"
        self.run_task(f"test|{which}", [exe, arg], 10)

    # ---- network ---------------------------------------------------------------
    def start_speed_test(self):
        if self.speed_worker and self.speed_worker.isRunning():
            return

        self.speed_test_button.setEnabled(False)
        self.speed_test_button.setText("◌   NETWORK TEST RUNNING...")
        self.speed_status.setText("INITIALIZING NETWORK TEST...")
        for label in self.speed_value_labels.values():
            label.setText("--")

        LOG.info("Manual network speed test started")
        self.set_state("TESTING", "warn")

        self.speed_worker = SpeedTestWorker()
        self.speed_worker.progress.connect(self.on_speed_test_progress)
        self.speed_worker.done.connect(self.on_speed_test_done)
        self._track(self.speed_worker)

    def on_speed_test_progress(self, message):
        self.speed_status.setText(message)

    def on_speed_test_done(self, result):
        self.speed_test_button.setEnabled(True)
        self.speed_test_button.setText("▶   TEST NETWORK SPEED")

        def show_speed(value, suffix):
            return f"{value:.2f} {suffix}" if isinstance(value, (int, float)) else "N/A"

        self.speed_value_labels["download"].setText(
            show_speed(result.get("download"), "Mbps")
        )
        self.speed_value_labels["upload"].setText(
            show_speed(result.get("upload"), "Mbps")
        )
        self.speed_value_labels["ping"].setText(
            show_speed(result.get("ping"), "ms")
        )
        self.speed_value_labels["wifi_rx"].setText(
            str(result.get("wifi_rx", "N/A")) + " Mbps"
            if result.get("wifi_rx") != "N/A" else "N/A"
        )
        self.speed_value_labels["wifi_tx"].setText(
            str(result.get("wifi_tx", "N/A")) + " Mbps"
            if result.get("wifi_tx") != "N/A" else "N/A"
        )
        self.speed_value_labels["wifi_signal"].setText(
            str(result.get("wifi_signal", "N/A"))
        )

        if result.get("error"):
            self.speed_status.setText("TEST ERROR // " + str(result["error"])[:140])
            LOG.warn("Speed test completed with errors: " + result["error"])
        else:
            self.speed_status.setText("TEST COMPLETE  //  RESULTS UPDATED")
            LOG.ok("Manual network speed test completed")

        self._save_speed_history(result)
        self.speed_worker = None
        self.flash_state("READY", "good")

    def refresh_network(self):
        if "net" in self.pending:
            return
        self.pending.add("net")
        w = NetInfoWorker()
        w.done.connect(self.apply_net_info)
        self._track(w)

    def apply_net_info(self, info: dict):
        self.pending.discard("net")
        self.net = info
        self.refresh_cards()
        LOG.info(f"Network: {info.get('ssid')} | IP {info.get('ip')} | GW {info.get('gateway')} | signal {info.get('signal')}")

    def refresh_cards(self):
        i = self.net or {}
        c = self.cards
        up = bool(i.get("ip"))
        self.titlebar.set_network(("CONNECTED · " + str(i.get("ssid"))) if up else "NO NETWORK", "good" if up else "bad")
        c["Network"].set_value("CONNECTED" if up else "NO NETWORK", "good" if up else "bad")
        c["Wi-Fi SSID"].set_value(i.get("ssid") or "—")
        c["Laptop IP"].set_value(i.get("ip") or "—")
        c["Gateway IP"].set_value(i.get("gateway") or "—")
        c["Wi-Fi Signal"].set_value(i.get("signal") or "N/A")
        total = len(self.scan_rows)
        online = sum(1 for r in self.scan_rows if r["status"] != "Offline")
        c["Devices Found"].set_value(str(total) if self.scan_rows else "no scan yet")
        c["Devices Online"].set_value(str(online) if self.scan_rows else "no scan yet")
        ready = [d for d in self.devices if d["state"] == "device"]
        c["Android Devices"].set_value(str(len(ready)))
        if not Tools.adb:
            c["ADB Status"].set_value("NOT FOUND", "bad")
        else:
            c["ADB Status"].set_value("READY" if ready else "NO DEVICE", "good" if ready else "warn")
        running = bool(self.scrcpy_worker and self.scrcpy_worker.isRunning())
        c["Mirroring"].set_value("ACTIVE" if running else "STOPPED", "good" if running else None)

    def start_scan(self):
        if self.scan_worker and self.scan_worker.isRunning():
            LOG.warn("A scan is already running")
            return
        self.set_state("SCANNING", "warn")
        for b in self.scan_buttons:
            b.setEnabled(False)
        for b in self.stop_buttons:
            b.setEnabled(True)
        for p in self.scan_progress_bars:
            p.setValue(0)
        for lbl in self.scan_labels:
            lbl.setText("Scanning local subnet… please wait.")
        self.netmap.set_scanning(True)
        LOG.scan("Scan started (manual)")
        self.scan_worker = ScanWorker()
        self.scan_worker.progress.connect(self.on_scan_progress)
        self.scan_worker.done.connect(self.on_scan_done)
        self.scan_worker.start()

    def stop_scan(self):
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.stop()
            LOG.warn("Stopping scan…")

    def on_scan_progress(self, done: int, total: int):
        v = int(done * 100 / max(total, 1))
        for p in self.scan_progress_bars:
            p.setValue(v)

    def on_scan_done(self, rows: list, message: str, info: dict):
        for b in self.scan_buttons:
            b.setEnabled(True)
        for b in self.stop_buttons:
            b.setEnabled(False)
        self.netmap.set_scanning(False)
        for lbl in self.scan_labels:
            lbl.setText(message)
        if not rows:
            LOG.error(message)
            self.flash_state("SCAN ERROR", "bad")
            return
        self.scan_rows = rows
        if info:
            self.net = info
        seen_keys = set()
        for r in rows:
            key = r["mac"] if r["mac"] != "-" else r["ip"]
            seen_keys.add(key)
            old = self.known.get(key)
            r["first"] = old["first"] if old else r["seen"]
            self.known[key] = dict(r)
        for key, v in self.known.items():
            if key not in seen_keys:
                v["status"] = "Offline"
        for p in self.scan_progress_bars:
            p.setValue(100)
        self.render_scan_table()
        self.render_known()
        gw = self.net.get("gateway", "")
        self.netmap.set_data(rows, gw, self.net.get("ip", ""))
        self.refresh_cards()
        LOG.ok(message)
        self.flash_state("SCAN DONE", "good", 2500)

    def render_scan_table(self):
        rows = [[r["ip"], r["name"], r["mac"], r["vendor"], r["type"], r["conf"], r["status"], rtt_text(r["rtt"])]
                for r in self.scan_rows]
        cmap = {"Local": "accent", "Gateway": "accent2", "Online": "good", "Online (ARP)": "good", "Offline": "bad"}
        fill_table(self.scan_table, rows, 6, cmap)

    def refresh_results(self):
        self.render_scan_table()
        self.render_known()
        self.refresh_network()
        self.refresh_cards()
        LOG.info("Results view refreshed (no new scan was started)")

    def show_details(self, row: int):
        if row < 0 or row >= len(self.scan_rows):
            return
        r = self.scan_rows[row]
        items = [("IP address", r["ip"]), ("Device name / hostname", r["name"]), ("MAC address", r["mac"]),
                 ("Vendor", r["vendor"]), ("Device type", f"{r['type']}  (confidence: {r['conf']})"),
                 ("Status", r["status"]), ("Response time", rtt_text(r["rtt"])),
                 ("TTL", str(r["ttl"]) if r["ttl"] else "-"), ("Additional info", r["info"])]
        body = "".join(f"<tr><td style='color:{P['muted']};padding:3px 10px 3px 0'>{html.escape(k)}</td>"
                       f"<td>{html.escape(str(v))}</td></tr>" for k, v in items)
        self.detail_lbl.setText(f"<table>{body}</table>"
                                f"<p style='color:{P['muted']}'>Type is an estimate from vendor / TTL / MAC type, not a guarantee.</p>")

    def render_known(self, *_):
        q = self.dev_filter.text().strip().lower()
        only = self.chk_online.isChecked()
        rows = []
        for v in self.known.values():
            if only and v["status"] == "Offline":
                continue
            hay = " ".join(str(v.get(k, "")) for k in ("ip", "name", "mac", "vendor", "type")).lower()
            if q and q not in hay:
                continue
            rows.append([v["ip"], v["name"], v["mac"], v["vendor"], v["type"], v["status"], v["seen"]])
        cmap = {"Local": "accent", "Gateway": "accent2", "Online": "good", "Online (ARP)": "good", "Offline": "bad"}
        fill_table(self.known_table, rows, 5, cmap)
        self.known_lbl.setText(f"{len(rows)} device(s) shown · {len(self.known)} seen this session" if self.known
                               else "No devices yet. Run a scan first.")

    def _selected_known_ip(self) -> str | None:
        r = self.known_table.currentRow()
        if r < 0:
            return None
        it = self.known_table.item(r, 0)
        return it.text() if it else None

    def ping_selected(self):
        ip = self._selected_known_ip()
        if not ip:
            QMessageBox.information(self, "Ping", "Select a device first.")
            return
        if not self._local_only(ip):
            return
        self.run_task(f"ping|{ip}", ["ping", "-n", "2", "-w", "800", ip], 8)

    def copy_selected_ip(self):
        ip = self._selected_known_ip()
        if ip:
            QApplication.clipboard().setText(ip)
            LOG.info(f"Copied {ip}")

    def run_ps_module(self):
        if not PS_MODULE.is_file():
            LOG.warn("modules\\NetworkScanner.ps1 not found")
            return
        LOG.cmd(f"Running {PS_MODULE.name} (unchanged, as-is)")
        self.set_state("RUNNING PS1", "warn")
        if not self.run_task("ps1", ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(PS_MODULE)], 180):
            LOG.warn("NetworkScanner.ps1 is already running")

    # ---- exports / reports -------------------------------------------------------
    def _save(self, name: str, writer) -> Path | None:
        try:
            REPORT_DIR.mkdir(parents=True, exist_ok=True)
            path = REPORT_DIR / f"{name}-{datetime.now():%Y%m%d-%H%M%S}"
            return writer(path)
        except OSError as e:
            LOG.error(f"Export failed: {e}")
            QMessageBox.warning(self, "Export", f"Could not export:\n{e}")
            return None

    def export_scan(self, fmt: str):
        if not self.scan_rows:
            QMessageBox.information(self, "Export", "Run a network scan first.")
            return
        keys = ["ip", "name", "mac", "vendor", "type", "conf", "status", "rtt", "ttl", "info", "seen"]

        def writer(_base: Path):
            p = REPORT_DIR / f"orbit53-scan-{datetime.now():%Y%m%d-%H%M%S}.{fmt}"
            if fmt == "csv":
                with open(p, "w", newline="", encoding="utf-8-sig") as f:
                    w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
                    w.writeheader()
                    w.writerows(self.scan_rows)
            else:
                p.write_text(json.dumps({"generated": datetime.now().isoformat(timespec="seconds"),
                                         "network": self.net, "devices": self.scan_rows}, indent=2), encoding="utf-8")
            return p

        p = self._save("scan", writer)
        if p:
            LOG.ok(f"Scan exported: {p}")
            self.refresh_reports()

    def make_report(self, kind: str):
        def writer(base: Path):
            ts = f"{datetime.now():%Y%m%d-%H%M%S}"
            if kind == "full-json":
                p = REPORT_DIR / f"orbit53-report-{ts}.json"
                data = {"generated": datetime.now().isoformat(timespec="seconds"), "app": f"ORBIT 53 v{APP_VERSION}",
                        "computer": socket.gethostname(), "network": self.net, "scan_results": self.scan_rows,
                        "known_devices": list(self.known.values()), "android_devices": self.devices,
                        "android_info": self.dev_info,
                        "tools": {"adb": Tools.adb, "scrcpy": Tools.scrcpy}}
                p.write_text(json.dumps(data, indent=2), encoding="utf-8")
            elif kind == "known-csv":
                p = REPORT_DIR / f"orbit53-known-devices-{ts}.csv"
                keys = ["ip", "name", "mac", "vendor", "type", "conf", "status", "seen", "first"]
                with open(p, "w", newline="", encoding="utf-8-sig") as f:
                    w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
                    w.writeheader()
                    w.writerows(self.known.values())
            else:
                p = REPORT_DIR / f"orbit53-android-{ts}.json"
                p.write_text(json.dumps({"devices": self.devices, "info": self.dev_info}, indent=2), encoding="utf-8")
            return p

        if kind == "known-csv" and not self.known:
            QMessageBox.information(self, "Report", "No devices yet. Run a scan first.")
            return
        if kind == "android-json" and not self.devices:
            QMessageBox.information(self, "Report", "No Android devices yet. Refresh ADB first.")
            return
        p = self._save("report", writer)
        if p:
            LOG.ok(f"Report saved: {p}")
            self.refresh_reports()

    def refresh_reports(self):
        rows = []
        try:
            files = sorted(REPORT_DIR.glob("*"), key=lambda f: f.stat().st_mtime, reverse=True) if REPORT_DIR.is_dir() else []
            for f in files[:200]:
                st = f.stat()
                rows.append([f.name, f"{st.st_size / 1024:.1f} KB", datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")])
        except OSError:
            pass
        fill_table(self.report_table, rows)

    def open_report(self, item):
        name = self.report_table.item(item.row(), 0).text()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(REPORT_DIR / name)))

    # ---- settings actions ----------------------------------------------------------
    def set_theme(self, name: str):
        Config.set("theme", name)
        self.reapply_theme()

    def pick_accent(self):
        c = QColorDialog.getColor(QColor(P["accent"]), self, "Accent colour")
        if c.isValid():
            Config.set("accent", c.name())
            self.reapply_theme()

    def reapply_theme(self):
        apply_palette()
        QApplication.instance().setStyleSheet(build_style())
        self.refresh_cards()
        self.term.prompt.setStyleSheet(f"background:#02060b;color:{P['accent']};padding:6px 0 6px 6px;")
        self.set_state("READY", "good")
        self.update()
        LOG.info(f"Theme: {Config.get('theme')}" + (f", accent {Config.get('accent')}" if Config.get("accent") else ""))

    # ---- ADB -------------------------------------------------------------------------
    def _need_adb(self) -> bool:
        if Tools.adb:
            return True
        LOG.error("adb.exe not found — use Locate adb.exe")
        self.flash_state("ADB MISSING", "bad")
        QMessageBox.warning(self, "ADB", "adb.exe was not found. Click 'Locate adb.exe' on the Android Control page.")
        return False

    def refresh_adb(self):
        if not Tools.adb:
            self.adb_updated([])
            return
        self.run_task("devices", [Tools.adb, "devices", "-l"], 15)

    def discover_android(self):
        if not self._need_adb():
            return
        LOG.cmd("adb mdns services")
        self.run_task("mdns", [Tools.adb, "mdns", "services"], 10)
        self.refresh_adb()

    def goto_connect(self):
        self.show_page("ANDROID CONTROL")
        self.connect_input.setFocus()

    def restart_adb(self):
        if self._need_adb():
            LOG.warn("Restarting ADB server…")
            self.set_state("ADB RESTART", "warn")
            self.run_task("restart", [Tools.adb, "kill-server"], 10)

    def _local_only(self, addr: str) -> bool:
        try:
            ok = ipaddress.ip_address(addr.split(":")[0]).is_private
        except ValueError:
            ok = False
        if not ok:
            QMessageBox.warning(self, "Blocked", "ORBIT 53 only works with devices on your local network (private IP ranges).")
            LOG.warn(f"Blocked non-local address: {addr}")
        return ok

    def do_pair(self):
        addr, code = self.pair_input.text().strip(), self.code_input.text().strip()
        if not valid_endpoint(addr):
            QMessageBox.warning(self, "Pairing", "Enter the pairing IP:PORT shown on the phone.")
            return
        if not re.fullmatch(r"\d{6}", code):
            QMessageBox.warning(self, "Pairing", "Enter the 6-digit pairing code shown on the phone.")
            return
        if not self._local_only(addr) or not self._need_adb():
            return
        LOG.info(f"Pairing with {addr}…")
        LOG.cmd(f"adb pair {addr} ******")  # code is never logged
        self.set_state("PAIRING", "warn")
        self.run_task("pair", [Tools.adb, "pair", addr, code], 30)
        self.code_input.clear()

    def do_connect(self):
        addr = self.connect_input.text().strip()
        if not valid_endpoint(addr):
            QMessageBox.warning(self, "Connect", "Enter the IP:PORT from the Wireless debugging screen.")
            return
        if not self._local_only(addr) or not self._need_adb():
            return
        LOG.info(f"Connecting to {addr}…")
        LOG.cmd(f"adb connect {addr}")
        self.set_state("CONNECTING", "warn")
        self.run_task("connect", [Tools.adb, "connect", addr], 20)

    def do_disconnect(self):
        if not self._need_adb():
            return
        addr = self.connect_input.text().strip()
        LOG.cmd("adb disconnect" + (f" {addr}" if valid_endpoint(addr) else ""))
        self.run_task("disconnect", [Tools.adb, "disconnect"] + ([addr] if valid_endpoint(addr) else []), 10)

    def adb_updated(self, devices: list):
        self.devices = devices
        ready = [d for d in devices if d["state"] == "device"]
        self.adb_updated_rows_only()
        cur = self.mirror_combo.currentText()
        self.mirror_combo.clear()
        self.mirror_combo.addItems([d["serial"] for d in ready])
        if cur and not ready:
            self.mirror_combo.setEditText(cur)
        self.populate_info_combo()
        self.refresh_cards()
        LOG.info(f"ADB: {len(ready)} ready / {len(devices)} total")
        for d in ready:  # read details once per device
            if d["serial"] not in self.dev_info and f"info|{d['serial']}" not in self.pending:
                self._start_info(d["serial"])

    def _start_info(self, serial: str):
        if not Tools.adb:
            return
        self.pending.add(f"info|{serial}")
        w = DeviceInfoWorker(serial)
        w.done.connect(self.on_device_info)
        self._track(w)

    def on_device_info(self, serial: str, info: dict):
        self.pending.discard(f"info|{serial}")
        self.dev_info[serial] = info
        self.adb_updated_rows_only()
        if self.info_combo.currentText() == serial:
            self.show_info(serial)
        LOG.ok(f"Device info read: {info.get('Manufacturer', '-')} {info.get('Model', '-')}")

    def adb_updated_rows_only(self):
        rows = []
        for d in self.devices:
            inf = self.dev_info.get(d["serial"], {})
            ip = inf.get("Wi-Fi IP") or (d["serial"].split(":")[0] if re.match(r"\d+\.\d+\.\d+\.\d+:", d["serial"]) else "-")
            rows.append([d["serial"], inf.get("Model") if inf.get("Model", "-") != "-" else (d["model"] or "-"),
                         inf.get("Android version", "-"), ip, d["state"]])
        fill_table(self.android_table, rows, 4, {"device": "good", "unauthorized": "warn", "offline": "bad"})
        if hasattr(self, "mirror_devices_table"):
            fill_table(self.mirror_devices_table, rows, 4,
                       {"device": "good", "unauthorized": "warn", "offline": "bad"})

    def android_dbl(self, item):
        row = item.row()
        if row < len(self.devices):
            d = self.devices[row]
            if d["state"] != "device":
                QMessageBox.warning(self, "Device", f"State is '{d['state']}'. Authorize it on the phone first.")
                return
            self.mirror_combo.setEditText(d["serial"])
            self.show_page("SCREEN MIRRORING")

    def populate_info_combo(self):
        cur = self.info_combo.currentText()
        self.info_combo.clear()
        self.info_combo.addItems([d["serial"] for d in self.devices if d["state"] == "device"])
        if cur:
            i = self.info_combo.findText(cur)
            if i >= 0:
                self.info_combo.setCurrentIndex(i)
        if self.info_combo.currentText() in self.dev_info:
            self.show_info(self.info_combo.currentText())

    def read_selected_info(self):
        s = self.info_combo.currentText()
        if not s:
            QMessageBox.information(self, "Device info", "No ready Android device. Pair and connect first.")
            return
        if not self._need_adb():
            return
        self.dev_info.pop(s, None)
        if f"info|{s}" not in self.pending:
            self._start_info(s)

    def show_info(self, serial: str):
        info = self.dev_info.get(serial, {})
        fill_table(self.info_table, [[k, v] for k, v in info.items()])

    def on_cmd_done(self, tag: str, out: str, err: str, rc: int):
        text = (out or err or "").strip()
        low = text.lower()
        if tag == "devices":
            if rc != 0:
                LOG.error(f"adb devices failed: {text}")
                self.flash_state("ADB ERROR", "bad")
                self.adb_updated([])
            else:
                self.adb_updated(parse_devices(out))
        elif tag == "pair":
            if "successfully paired" in low:
                LOG.ok("Paired successfully")
                self.flash_state("PAIRED", "good")
                endpoint = self.mirror_connect_combo.currentText().strip() if hasattr(self, "mirror_connect_combo") else ""
                if endpoint and valid_endpoint(endpoint) and self._local_only(endpoint):
                    self.connect_input.setText(endpoint)
                    QTimer.singleShot(300, self.do_connect)
                else:
                    QMessageBox.information(self, "ADB Pairing",
                        "Paired successfully. Run AUTO-DISCOVER or select the connection IP:PORT, then press CONNECT.")
            else:
                LOG.error(f"Pairing failed: {text or 'no output'}")
                self.flash_state("PAIR FAILED", "bad")
                QMessageBox.warning(self, "ADB Pairing", f"Pairing failed.\n\n{text}\n\nCheck IP:PORT and the code (they expire quickly).")
        elif tag == "connect":
            if "connected to" in low and "cannot" not in low and "failed" not in low:
                LOG.ok(text)
                self.flash_state("CONNECTED", "good")
                self.refresh_adb()
            else:
                LOG.error(f"Connect failed: {text or 'no output'}")
                self.flash_state("CONNECT FAILED", "bad")
                QMessageBox.warning(self, "ADB Connection", f"Could not connect.\n\n{text}")
        elif tag == "disconnect":
            LOG.info(text or "Disconnect done")
            self.dev_info.clear()
            self.refresh_adb()
            self.flash_state("DISCONNECTED", "warn", 2000)
        elif tag == "restart":
            LOG.ok("ADB server stopped; it restarts automatically on the next command")
            self.refresh_adb()
            self.flash_state("ADB RESTARTED", "good", 2500)
        elif tag == "mdns":
            found = 0
            if hasattr(self, "mirror_pair_combo"):
                self.mirror_pair_combo.clear()
                self.mirror_connect_combo.clear()
            for m in re.finditer(r"_adb-tls-(pairing|connect)\._tcp\.?\s+(\d+\.\d+\.\d+\.\d+:\d+)", text):
                found += 1
                kind, ep = m.groups()
                LOG.ok(f"Discovered {kind} service: {ep}")
                (self.pair_input if kind == "pairing" else self.connect_input).setText(ep)
                if hasattr(self, "mirror_pair_combo"):
                    target = self.mirror_pair_combo if kind == "pairing" else self.mirror_connect_combo
                    if target.findText(ep) < 0:
                        target.addItem(ep)
            if not found:
                LOG.warn("No wireless-debugging services found. Open the Wireless debugging screen on the phone.")
        elif tag == "ps1":
            for ln in (text.splitlines()[:80] if text else ["(no output)"]):
                LOG.info(f"NetworkScanner.ps1: {ln}")
            (LOG.ok if rc == 0 else LOG.error)(f"NetworkScanner.ps1 finished (exit code {rc})")
            self.flash_state("PS1 DONE" if rc == 0 else "PS1 ERROR", "good" if rc == 0 else "bad")
        elif tag.startswith("ping|"):
            ip = tag.split("|", 1)[1]
            m = re.search(r"Average\s*=\s*(\d+)ms", text, re.I) or re.search(r"time[=<](\d+)\s*ms", text, re.I)
            if "ttl=" in low:
                LOG.ok(f"{ip} replied" + (f" ({m.group(1)} ms)" if m else ""))
            else:
                LOG.warn(f"{ip} did not reply")
        elif tag.startswith("test|"):
            which = tag.split("|", 1)[1]
            (LOG.ok if rc == 0 else LOG.error)(f"{which} test: {(text.splitlines() or ['no output'])[0]}")

    # ---- scrcpy ---------------------------------------------------------------------------
    def quick_mirror(self):
        self.show_page("SCREEN MIRRORING")
        self.launch_scrcpy()

    def mirror_pair_selected(self):
        addr = self.mirror_pair_combo.currentText().strip()
        code = self.mirror_code_input.text().strip()
        if not valid_endpoint(addr):
            QMessageBox.warning(self, "Pairing", "Select a discovered pairing IP:PORT first.")
            return
        if not re.fullmatch(r"\\d{6}", code):
            QMessageBox.warning(self, "Pairing", "Enter the 6-digit code shown on your phone.")
            return
        self.pair_input.setText(addr)
        self.code_input.setText(code)
        self.mirror_code_input.clear()
        self.do_pair()

    def mirror_connect_selected(self):
        addr = self.mirror_connect_combo.currentText().strip()
        if not valid_endpoint(addr):
            QMessageBox.warning(self, "Connect", "Select a discovered connection IP:PORT first.")
            return
        self.connect_input.setText(addr)
        self.do_connect()

    def launch_scrcpy(self):
        if self.scrcpy_worker and self.scrcpy_worker.isRunning():
            LOG.warn("scrcpy is already running")
            return
        if not Tools.scrcpy:
            QMessageBox.critical(self, "scrcpy", "scrcpy.exe not found. Click 'Locate scrcpy.exe'.")
            LOG.error("scrcpy.exe not found")
            return
        serial = self.mirror_combo.currentText().strip()
        if not serial:
            ready = [d for d in self.devices if d["state"] == "device"]
            serial = ready[0]["serial"] if ready else ""
        if not serial:
            QMessageBox.warning(self, "scrcpy", "Pair/connect an authorized Android device first.")
            return
        known = next((d for d in self.devices if d["serial"] == serial), None)
        if known and known["state"] != "device":
            QMessageBox.warning(self, "scrcpy", f"Device is '{known['state']}'. Authorize it on the phone first.")
            return
        if not known:
            LOG.warn(f"{serial} is not in the ADB list yet — trying anyway")
        bitrate = self.bitrate_combo.currentText()
        size = self.size_combo.currentData()
        Config.set("bitrate", bitrate)
        Config.set("max_size", int(size or 0))
        cmd = [Tools.scrcpy, "-s", serial, "--window-title", f"ORBIT 53 | {serial}", "-b", bitrate]
        if self.audio_output_combo.currentData() == "mobile":
            cmd.append("--no-audio")
        if size:
            cmd += ["-m", str(size)]
        if self.chk_awake.isChecked():
            cmd.append("--stay-awake")
        if self.chk_off.isChecked():
            cmd.append("--turn-screen-off")
        env = os.environ.copy()
        if Tools.adb:
            env["ADB"] = Tools.adb
        LOG.cmd("scrcpy " + " ".join(cmd[1:]))
        self.mirror_log.clear()
        self.mirror_serial, self.mirror_started = serial, datetime.now().strftime("%H:%M:%S")
        self.scrcpy_worker = ScrcpyWorker(cmd, env, str(Path(Tools.scrcpy).parent))
        self.scrcpy_worker.line.connect(self._scrcpy_line)
        self.scrcpy_worker.stopped.connect(self.on_scrcpy_stopped)
        self.scrcpy_worker.start()
        self.btn_launch.setEnabled(False)
        self.btn_stop_mirror.setEnabled(True)
        self.set_state("MIRRORING", "accent")
        QTimer.singleShot(500, self._set_mirror_status)
        self.refresh_cards()

    def _scrcpy_line(self, s: str):
        self.mirror_log.appendPlainText(s)
        LOG.info(f"scrcpy: {s}")

    def _set_mirror_status(self):
        w = self.scrcpy_worker
        if w and w.isRunning():
            pid = w.proc.pid if w.proc else "-"
            self.mirror_status.setText(
                f"<span style='color:{P['good']}'>● RUNNING</span> · device {html.escape(self.mirror_serial)} · "
                f"PID {pid} · started {self.mirror_started}")
        else:
            self.mirror_status.setText(f"<span style='color:{P['muted']}'>○ STOPPED</span>")

    def on_audio_output_changed(self, *_):
        worker = self.scrcpy_worker
        if not worker or not worker.isRunning():
            return
        if getattr(self, "_audio_switch_pending", False):
            return

        self._audio_switch_pending = True
        LOG.info("Audio output changed. Restarting scrcpy automatically...")
        self.set_state("SWITCHING AUDIO", "accent")
        self.btn_stop_mirror.setEnabled(False)
        worker.terminate_proc()

    def stop_scrcpy(self):
        if self.scrcpy_worker and self.scrcpy_worker.isRunning():
            LOG.warn("Stopping scrcpy…")
            self.scrcpy_worker.terminate_proc()

    def on_scrcpy_stopped(self, rc: int):
        (LOG.ok if rc == 0 else LOG.warn)(f"scrcpy exited (code {rc})")

        if getattr(self, "_audio_switch_pending", False):
            self._audio_switch_pending = False
            self.btn_launch.setEnabled(False)
            self.btn_stop_mirror.setEnabled(False)
            self.set_state("SWITCHING AUDIO", "accent")
            QTimer.singleShot(500, self.launch_scrcpy)
            return

        self.btn_launch.setEnabled(True)
        self.btn_stop_mirror.setEnabled(False)
        QTimer.singleShot(100, self._set_mirror_status)
        QTimer.singleShot(150, self.refresh_cards)
        self.flash_state("MIRROR ENDED" if rc else "READY", "warn" if rc else "good", 2500)

    # ---- terminal commands -----------------------------------------------------------------
    def on_command(self, text: str):
        parts = text.split()
        cmd, args = parts[0].lower(), parts[1:]
        t = self.term
        if cmd == "help":
            for ln in ["help                 show this list", "status               network / adb / mirror summary",
                       "scan | stop          start or stop a LAN scan", "devices | discover   refresh ADB / find phones",
                       "connect <ip:port>    connect a paired phone", "disconnect          disconnect ADB wireless",
                       "mirror | unmirror    start / stop scrcpy", "export              save full JSON report",
                       "theme <name>         " + " | ".join(t_.split()[0].lower() for t_ in THEMES),
                       "clear                clear this terminal", "logs | about         open those pages"]:
                t.say_plain(ln, "accent")
        elif cmd == "status":
            ready = [d for d in self.devices if d["state"] == "device"]
            t.say_plain(f"network : {self.net.get('ssid', '?')}  ip {self.net.get('ip')}  gw {self.net.get('gateway')}")
            t.say_plain(f"hosts   : {len(self.scan_rows)} from last scan")
            t.say_plain(f"adb     : {Tools.adb or 'NOT FOUND'}  ({len(ready)} ready)")
            t.say_plain(f"mirror  : {'running' if self.scrcpy_worker and self.scrcpy_worker.isRunning() else 'stopped'}")
        elif cmd == "scan":
            self.start_scan()
        elif cmd == "stop":
            self.stop_scan()
        elif cmd == "devices":
            self.refresh_adb()
        elif cmd == "discover":
            self.discover_android()
        elif cmd == "connect":
            if args:
                self.connect_input.setText(args[0])
                self.do_connect()
            else:
                t.say_plain("usage: connect <ip:port>", "warn")
        elif cmd == "disconnect":
            self.do_disconnect()
        elif cmd == "mirror":
            self.launch_scrcpy()
        elif cmd == "unmirror":
            self.stop_scrcpy()
        elif cmd == "export":
            self.make_report("full-json")
        elif cmd == "theme":
            match = [n for n in THEMES if args and n.lower().startswith(" ".join(args).lower())]
            if match:
                self.theme_combo.setCurrentText(match[0])
            else:
                t.say_plain("themes: " + ", ".join(THEMES), "warn")
        elif cmd == "clear":
            t.view.clear()
        elif cmd == "logs":
            self.show_page("ACTIVITY LOGS")
        elif cmd == "about":
            self.show_page("ABOUT ORBIT 53")
        else:
            t.say_plain(f"unknown command: {cmd}  (try 'help')", "warn")

    # ---- shutdown ----------------------------------------------------------------------------
    def closeEvent(self, event):
        try:
            if self.scan_worker and self.scan_worker.isRunning():
                self.scan_worker.stop()
                self.scan_worker.wait(4000)
            if self.scrcpy_worker and self.scrcpy_worker.isRunning():
                self.scrcpy_worker.terminate_proc()
                if not self.scrcpy_worker.wait(2500):
                    self.scrcpy_worker.kill_proc()
                    self.scrcpy_worker.wait(1500)
            for w in list(self.workers):
                w.wait(3000)
            LOG.info("ORBIT 53 closed")
        finally:
            super().closeEvent(event)


def main():
    Config.load()
    apply_palette()
    Tools.discover()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(build_style())
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
