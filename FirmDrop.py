#!/usr/bin/env python3
"""FirmDrop is a python based app designed to flash firmware to the CircuitMess Artemis Watch. This is an enthusiest project and not affiliated with, endorsed by, or officially supported by CircuitMess. Made by explorerT7
"""
import contextlib, hashlib, json, os, pathlib, re, subprocess, sys, tempfile, threading, time, urllib.request
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import esptool, serial
from serial.tools import list_ports

FIRMDROP_VERSION = "0.0.0"  # Set by the release tag
FIRMDROP_REPO = "explorerT7/FirmDrop" # This is where all the code for the app is fetched from
STOCK_FIRMWARE_REPO = "CircuitMess/GC_Artemis-Firmware" # This is where the original firmware for the artemis watch is fetched from
CYNTHIA_REPO = "explorerT7/Cynthia" # This is where the Cynthia firmware is fetched from
TERMS = """FIRMDROP
Terms of Service

Version: 1.0
Effective Date: December 31, 2026
Developer: explorerT7

1. Introduction

Welcome to FirmDrop, an independently developed application designed to provide firmware management functionality for compatible CircuitMess Artemis smartwatches.

FirmDrop is entirely independently developed by explorerT7. It provides functionality for installing custom firmware and restoring the original default firmware.

By downloading, installing, or using FirmDrop, you acknowledge that you have read and understood these Terms of Service.

If you do not agree to these terms, do not use the application.

2. Independence and Ownership

FirmDrop is an independent application and is not affiliated with, sponsored by, endorsed by, or officially supported by CircuitMess.

The application is entirely developed and maintained by explorerT7.

CircuitMess retains ownership of its intellectual property, including but not limited to:

• CircuitMess hardware and hardware designs.
• Original CircuitMess firmware and source code.
• CircuitMess logos and branding.
• CircuitMess trademarks and associated materials.

The Cynthia firmware that FirmDrop can install is based on CircuitMess's Artemis firmware.

Nothing in these terms grants FirmDrop or its developer ownership of CircuitMess intellectual property.

3. Default Firmware Restoration

FirmDrop provides functionality for reinstalling the original default firmware on compatible CircuitMess Artemis devices.

To accomplish this, FirmDrop retrieves the necessary original firmware source code directly from CircuitMess's publicly available source code repositories.

FirmDrop does not claim ownership of the retrieved source code.

Retrieved firmware remains subject to its original licensing terms and copyright notices.

The availability and successful retrieval of the original firmware depend on external services and repositories that are not controlled by FirmDrop or its developer.

Changes to CircuitMess repositories, network availability, or external services may affect this functionality.

4. Assumption of Risk

YOU USE FIRMDROP ENTIRELY AT YOUR OWN RISK.

Firmware installation, modification, and restoration involve potential risks to your device.

These risks may include, but are not limited to:

• Failed firmware installations.
• Device malfunction.
• Loss of existing firmware or device data.
• A smartwatch becoming temporarily or permanently unusable.
• Hardware damage resulting from improper installation or other circumstances.
• Incompatibility with certain hardware revisions.
• Loss of device functionality.

You are solely responsible for deciding whether to use FirmDrop and for any actions performed through it.

The developer is not responsible for damages, losses, or other consequences resulting from the use or inability to use FirmDrop, to the extent permitted by applicable law.

5. Warranty Disclaimer

FIRMDROP IS PROVIDED "AS IS" AND WITHOUT ANY WARRANTY OF ANY KIND.

The developer makes no guarantees regarding:

• Application reliability.
• Successful firmware installation.
• Compatibility with every device.
• Device safety.
• Availability of external firmware repositories.
• Continued functionality across future operating system updates.

The developer does not provide any warranty for devices used with FirmDrop.

IMPORTANT: USING FIRMDROP MAY VOID OR OTHERWISE AFFECT YOUR CIRCUITMESS MANUFACTURER WARRANTY.

Whether using FirmDrop affects your manufacturer warranty depends on the applicable warranty terms and circumstances.

The developer has no authority over CircuitMess warranty decisions.

Nothing in these terms excludes warranties or rights that cannot legally be excluded.

6. Updates and Source Code Availability

FirmDrop may receive updates, improvements, and bug fixes at the developer's discretion.

The developer only retains and maintains the source code for the latest version of FirmDrop.

Previous versions of the application's source code are not guaranteed to be retained, archived, or made available.

The developer has no obligation to reconstruct, recover, or provide source code for previous versions.

The developer also reserves the right to discontinue development, distribution, or support at any time.

7. External Services and Dependencies

Certain FirmDrop functionality depends on external services, including CircuitMess's publicly available repositories.

The developer does not control these external services and cannot guarantee their continued availability.

FirmDrop may become partially or entirely nonfunctional if an external service changes, becomes unavailable, or removes required resources.

Users acknowledge that interactions with external services may be subject to additional terms and conditions established by those services.

8. Intellectual Property and Redistribution

FirmDrop's original application code, interface designs, and application-specific materials are the property of explorerT7, subject to any applicable third-party licenses.

CircuitMess's original code, hardware designs, logos, trademarks, and branding remain the property of CircuitMess.

Any retrieved CircuitMess source code must be used and redistributed in accordance with its applicable license.

Users may not claim ownership of CircuitMess intellectual property or represent FirmDrop as an official CircuitMess product.

Redistribution and modification of FirmDrop itself are governed by its separately published software license, if applicable.

9. Changes to These Terms

The developer reserves the right to modify, replace, or update these Terms of Service at any time, at their sole discretion and without prior notice or individual notification to users.

Changes may be published without directly notifying existing users.

The latest published version of these Terms of Service supersedes previous versions, subject to applicable law.

It is the user's responsibility to review the current Terms of Service periodically.

Continued use of FirmDrop following publication of updated terms constitutes acceptance of those terms where legally applicable.

10. Termination of Use

Users may stop using FirmDrop at any time.

The developer reserves the right to discontinue distribution, maintenance, or support of FirmDrop without prior notice.

11. Contact and Support

For questions, concerns, or inquiries regarding FirmDrop, users may contact the developer at:

Application: FirmDrop
Developer: explorerT7
Email: csaul102736@proton.me

Providing a contact email does not create an obligation for the developer to respond.

The developer is under no obligation to reply to emails, inquiries, support requests, or other communications.

No response time or level of support is guaranteed.

12. Final Acknowledgment

By using FirmDrop, you acknowledge that:

• FirmDrop is independently developed by explorerT7.
• CircuitMess owns its original hardware, firmware, logos, and associated intellectual property.
• FirmDrop retrieves original firmware source code from CircuitMess when restoring the default firmware.
• The Cynthia firmware is based on CircuitMess's Artemis firmware.
• The application is provided without warranty.
• You use the application entirely at your own risk.
• Using FirmDrop may affect or void your manufacturer warranty.
• The developer may change these terms without individual notification, subject to applicable law.
• Only the latest version of FirmDrop's source code is retained.
• The developer has no obligation to respond to communications.

USE AT YOUR OWN RISK.

Copyright © 2026 explorerT7. All rights reserved, subject to applicable licenses."""
NVS_AT, NVS_SIZE = 0x9000, 0x6000      # Where the watch stores its settings
BACKUPS = pathlib.Path.home() / "FirmDrop Artemis Watch Cynthia Backups" # This is where the Artemis watch backups of settings live
BG, SIDE, STATUS, INK, BLUE = "#ffffff", "#2464d6", "#e3e9d3", "#000000", "#2464d6" # This is all the colors for the menus

def talk(port, command, want):
    """Send one Watch Link command; return the text after '@WATCH <want> '."""
    s = serial.Serial()
    s.port, s.baudrate, s.timeout, s.write_timeout = port, 115200, 0.2, 2
    s.dtr = s.rts = False            # opening must not reset the watch
    s.open()
    refused = False
    with s:
        s.reset_input_buffer()
        end = time.time() + 10
        resend, buf = 0, b""
        while time.time() < end:
            if time.time() >= resend and not refused:
                s.write(f"\n{command}\n".encode())
                resend = time.time() + 3
            buf += s.read(s.in_waiting or 1)
            *lines, buf = buf.split(b"\n")
            for raw in lines:
                line = raw.decode("utf-8", "replace").rstrip("\r")
                _, mark, reply = line.partition("@WATCH ")
                if reply.strip() == "ERR":
                    refused = True
                elif mark and reply.startswith(want + " "):
                    return reply[len(want) + 1:], refused
    raise RuntimeError("No reply. Check the cable and port, and close other serial programs. "
                       "Stock firmware does not answer FirmDrop's info commands.")

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "FirmDropUser"}) # Tells GitHub who it is
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()

def check_image(data):
    """Accept only a complete ESP32-S3 image that can be written at address 0."""
    if not (len(data) > 0x10000 and data[0] == 0xE9 and data[12] == 9
            and data[0x8000:0x8002] == b"\xaa\x50"):
        raise RuntimeError("This is not a complete (merged) Artemis firmware image. Nothing was installed.")

class Progress:
    """Receives esptool's printed output and reports the percentage."""
    def __init__(self, report):
        self.report, self.log = report, ""
    def write(self, text):
        self.log = (self.log + text)[-800:]
        for pct in re.findall(r"\((\d+) ?%\)", text):
            self.report(int(pct))
    def flush(self):
        pass
    def isatty(self):
        return False

def newer_release(): # This section checks for new versions and installs them
    r = json.loads(get(f"https://api.github.com/repos/{FIRMDROP_REPO}/releases/latest"))
    number = lambda v: tuple(int(n) for n in re.findall(r"\d+", v))
    if number(r["tag_name"]) > number(FIRMDROP_VERSION):
        for a in r["assets"]:
            if a["name"] == "FirmDrop.exe":
                return r["tag_name"], a, r.get("body")

def replace_exe(asset):
    """This downloads the new .exe and replaces the old one then verifies it"""
    data = get(asset["browser_download_url"])
    if asset.get("digest") != "sha256:" + hashlib.sha256(data).hexdigest():
        raise RuntimeError("The update failed its integrity check. Nothing was changed.")
    exe = pathlib.Path(sys.executable)
    new, old = exe.with_suffix(".new"), exe.with_suffix(".old")
    new.write_bytes(data)
    old.unlink(missing_ok=True)
    exe.rename(old)          # Windows does not allow replacing an .exe but it lets you rename it
    try:
        new.rename(exe)
    except OSError:
        old.rename(exe)
        raise
    return exe

def same_layout(image):
    """Checks if the settings partition is the same in the new update."""
    for at in range(0x8000, 0x8C00, 32):
        e = image[at:at + 32]
        if e[:4] == b"\xaa\x50\x01\x02":   # data partition of type nvs
            return (int.from_bytes(e[4:8], "little"), int.from_bytes(e[8:12], "little")) == (NVS_AT, NVS_SIZE)
    return False

def check_settings(data):
    if len(data) != NVS_SIZE:
        raise RuntimeError("This is either not a watch settings file or it is corrupted, it should be 24KB, it is not.")

def runs_cynthia(port):
    try:
        talk(port, "@WATCH GET", "INFO")
        return True
    except Exception:
        return False

def newer_firmware(current):
    """Checks for a new Cynthia version and lets the user see the release notes."""
    r = json.loads(get(f"https://api.github.com/repos/{CYNTHIA_REPO}/releases/latest"))
    def number(v):
        parts = [int(n) for n in re.findall(r"\d+", v)]
        return parts + [0] * (4 - len(parts))
    if any(a["name"].lower().endswith(".bin") for a in r["assets"]) and number(r["tag_name"]) > number(current):
        return r["tag_name"], r.get("body")

def terms_box(parent, on_scroll=None, content=TERMS):
    frame = tk.Frame(parent)
    text = tk.Text(frame, wrap="word", padx=10, pady=8, relief="flat", height=20)
    bar = ttk.Scrollbar(frame, command=text.yview)
    bar.pack(side="right", fill="y")
    text.pack(side="left", fill="both", expand=True)
    def moved(first, last):
        bar.set(first, last)
        if on_scroll:
            on_scroll(float(last))
    frame.text = text
    text.config(yscrollcommand=moved)
    text.insert("1.0", content)
    text.config(state="disabled")
    return frame

def accept_terms(app, content=TERMS, title="FirmDrop Terms of Service"):
    """Shows the terms of service. Accept only works if the user scrolls through the full terms of service."""
    win = tk.Toplevel(app)
    win.title(title)
    win.geometry("640x520")
    answer = tk.BooleanVar(value=False)
    done = tk.BooleanVar(value=False)
    def choose(value):
        answer.set(value)
        done.set(True)
    row = tk.Frame(win, pady=8)
    row.pack(side="bottom")
    accept = ttk.Button(row, text="Accept", state="disabled", command=lambda: choose(True))
    accept.pack(side="left", padx=6)
    ttk.Button(row, text="Decline", command=lambda: choose(False)).pack(side="left", padx=6)
    hint = tk.Label(win, text="Read through Terms of Service to unlock the Accept Button")
    hint.pack(side="bottom")
    def scrolled(last):
        if last >= 0.999 and text.winfo_ismapped() and text.winfo_height() > 1:
            accept.config(state="normal")
            hint.config(text="")
    box = terms_box(win, scrolled, content)
    text = box.text
    box.pack(fill="both", expand=True)
    win.protocol("WM_DELETE_WINDOW", lambda: choose(False))
    win.wait_visibility()
    win.grab_set()
    text.focus_set()
    win.after(300, lambda: scrolled(text.yview()[1]))   # If the text is short it disables scrolling
    app.wait_variable(done)
    win.destroy()
    return answer.get()

def update_box(app, title, message, notes, action):
    """Alerts user of any update and has a release notes button"""
    win = tk.Toplevel(app)
    win.title(title)
    choice = tk.BooleanVar(value=False)
    tk.Label(win, text=message, wraplength=440, padx=20, pady=16).pack()
    text = tk.Text(win, wrap="word", width=68, height=18, padx=10, pady=8)
    text.insert("1.0", notes or "No release notes were published for this version.")
    text.config(state="disabled")
    row = tk.Frame(win, pady=10)
    row.pack(side="bottom")
    def read():
        text.pack(fill="both", expand=True, padx=12)
        read_button.config(state="disabled")
    def accept():
        choice.set(True)
        win.destroy()
    read_button = ttk.Button(row, text="Read release notes", command=read)
    read_button.pack(side="left", padx=6)
    ttk.Button(row, text=action, command=accept).pack(side="left", padx=6)
    ttk.Button(row, text="Later", command=win.destroy).pack(side="left", padx=6)
    win.transient(app)
    win.wait_visibility()
    win.grab_set()
    app.wait_window(win)
    return choice.get()

class FirmDrop(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FirmDrop")
        self.geometry("820x600")
        self.minsize(720, 540)
        self.configure(bg=BG)
        self.busy, self.releases, self.pending = False, {}, None
        self.checked = False   # firmware update check done for this watch
        self.port = tk.StringVar()
        self.status = tk.StringVar(value="Plug in your watch, choose its port (generally COM8), then press Sync.")
        self.build()
        self.scan()

    def build(self):
        top = tk.Frame(self, bg=SIDE, padx=12, pady=10)
        top.pack(fill="x")
        self.ports = ttk.Combobox(top, textvariable=self.port, width=18, state="readonly")
        self.ports.pack(side="left")
        ttk.Button(top, text="Rescan", command=self.scan).pack(side="left", padx=4)
        ttk.Button(top, text="Sync", command=self.sync).pack(side="left")
        ttk.Button(top, text="Check for updates", command=lambda: self.check_update(True)).pack(side="left", padx=4)
        lcd = tk.Frame(top, bg=STATUS, padx=16, pady=4, highlightthickness=1, highlightbackground="#9aa385")
        lcd.pack(side="right", fill="x", expand=True, padx=(16, 0))
        self.title_lbl = tk.Label(lcd, text="FirmDrop", bg=STATUS, fg=INK, font=("Helvetica", 16, "bold"))
        self.title_lbl.pack()
        tk.Label(lcd, textvariable=self.status, bg=STATUS, fg=INK, wraplength=420).pack()
        self.progress = ttk.Progressbar(lcd, maximum=100)
        self.progress.pack(fill="x", pady=2)

        side = tk.Frame(self, bg=SIDE, width=150)
        side.pack(side="left", fill="y")
        self.body = tk.Frame(self, bg=BG, padx=22, pady=16)
        self.body.pack(side="left", fill="both", expand=True)
        self.pages, self.tabs = {}, {}
        for name in ("Home", "Software", "Terms"):
            self.pages[name] = tk.Frame(self.body, bg=BG)
            self.tabs[name] = tk.Button(side, text=name, anchor="w", relief="flat", width=14,
                                        padx=12, command=lambda n=name: self.show(n))
            self.tabs[name].pack(fill="x", pady=1)

        p = self.pages["Home"]
        self.fields = {}
        for i, label in enumerate(("Watch name", "Firmware version", "Battery status", "Storage status")):
            tk.Label(p, text=label, bg=BG, fg="#59606d").grid(row=i, column=0, sticky="w", pady=6)
            self.fields[label] = tk.Label(p, text="Unknown", bg=BG, fg=INK, font=("Helvetica", 13))
            self.fields[label].grid(row=i, column=1, sticky="w", padx=20)
        self.capacity = tk.Canvas(p, height=26, bg="white", highlightthickness=1, highlightbackground="#aab")
        self.capacity.grid(row=4, column=0, columnspan=2, sticky="ew", pady=12)
        tk.Label(p, text="New name", bg=BG).grid(row=5, column=0, sticky="w")
        row = tk.Frame(p, bg=BG)
        row.grid(row=5, column=1, sticky="w", padx=20)
        self.name = ttk.Entry(row, width=24)
        self.name.pack(side="left")
        ttk.Button(row, text="Rename", command=self.rename).pack(side="left", padx=6)

        row = tk.Frame(p, bg=BG)
        row.grid(row=6, column=0, columnspan=2, sticky="w", pady=(18, 0))
        ttk.Button(row, text="Save/Backup Watch Settings", command=self.download_settings).pack(side="left")
        ttk.Button(row, text="Restore Watch Settings from backup", command=self.upload_settings).pack(side="left", padx=6)

        p = self.pages["Software"]
        bar = tk.Frame(p, bg=BG)
        bar.pack(fill="x")
        ttk.Button(bar, text="Restore stock firmware", command=lambda: self.load(STOCK_FIRMWARE_REPO)).pack(side="left")
        ttk.Button(bar, text="Show Cynthia versions", command=lambda: self.load(CYNTHIA_REPO)).pack(side="left", padx=6)
        ttk.Button(bar, text="Install from file", command=self.from_file).pack(side="right")
        self.source = tk.Label(p, text="Choose a firmware above to see its versions.", bg=BG, anchor="w")
        self.source.pack(fill="x", pady=(14, 4))
        self.version = ttk.Combobox(p, state="readonly")
        self.version.pack(fill="x")
        self.version.bind("<<ComboboxSelected>>", lambda e: self.notes_for())
        ttk.Button(p, text="Install selected version", command=self.install).pack(side="bottom", anchor="e", pady=(8, 0))
        self.notes = tk.Text(p, wrap="word", height=10, relief="flat", padx=10, pady=8, state="disabled")
        self.notes.pack(fill="both", expand=True, pady=8)

        terms_box(self.pages["Terms"]).pack(fill="both", expand=True)
        self.show("Home")

    def check_update(self, asked):
        if not getattr(sys, "frozen", False):
            if asked:
                messagebox.showinfo("FirmDrop", "Updates apply to the .exe version only.")
            return
        def work():
            try:
                return newer_release()
            except Exception:
                if asked:
                    raise RuntimeError("Couldn't check for updates. Check your internet connection, "
                                       "and that a release has been published.")
        def done(found):
            self.status.set(f"FirmDrop {FIRMDROP_VERSION}")
            if not found:
                if asked:
                    messagebox.showinfo("FirmDrop", f"No update found. You have version {FIRMDROP_VERSION}.")
            elif update_box(self, "Update FirmDrop", f"FirmDrop {found[0]} is available. You have {FIRMDROP_VERSION}.",
                            found[2], "Update and restart"):
                self.run("Downloading update", lambda: replace_exe(found[1]), self.restart)
        self.run("Checking for updates", work, done)

    def restart(self, exe):
        subprocess.Popen([str(exe)], env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})
        self.destroy()

    def show(self, name):
        for n, page in self.pages.items():
            page.pack_forget()
            self.tabs[n].config(bg=BLUE if n == name else SIDE, fg="white" if n == name else INK)
        self.pages[name].pack(fill="both", expand=True)

    def set_notes(self, text):
        self.notes.config(state="normal")
        self.notes.delete("1.0", "end")
        self.notes.insert("1.0", text)
        self.notes.config(state="disabled")

    def run(self, message, work, done):
        """Run slow work off the UI thread, one job at a time."""
        if self.busy:
            return self.status.set("Please wait for the current task to finish.")
        self.busy = True
        self.status.set(message)
        def finish(fn, arg):
            self.busy = False
            fn(arg)
        def fail(e):
            self.status.set("That didn't work.")
            messagebox.showerror("FirmDrop", str(e))
        def job():
            try:
                result = work()
                self.after(0, finish, done, result)
            except Exception as e:
                self.after(0, finish, fail, e)
        threading.Thread(target=job, daemon=True).start()

    def scan(self):
        found = sorted(list_ports.comports(), key=lambda p: p.vid != 0x303A)  # Espressif first
        self.ports["values"] = [p.device for p in found]
        self.port.set(found[0].device if found else "")

    def need_port(self):
        if not self.port.get():
            messagebox.showinfo("FirmDrop", "No port selected. Connect to device via USB and press Rescan.")
        return self.port.get()

    def sync(self, quiet=False):
        port = self.port.get() if quiet else self.need_port()
        if not port:
            return
        def work():
            try:
                return json.loads(talk(port, "@WATCH STATUS", "STATUS")[0])
            except Exception:
                if not quiet:
                    raise
        def done(data):
            if data:
                self.display(data)
            else:
                self.status.set("Plug in your watch, choose its port (generally COM8), then press Sync.")
        self.run("Reading your watch", work, done)

    def auto_connect(self):
        """Once, at startup: read the watch if an Espressif USB port is present."""
        if self.busy:
            return self.after(1000, self.auto_connect)
        if not self.checked and any(p.vid == 0x303A and p.device == self.port.get()
                                    for p in list_ports.comports()):
            self.sync(quiet=True)

    def check_firmware(self, current):
        def work():
            try:
                return newer_firmware(current)
            except Exception:
                return None      # offline or nothing released yet
        def done(found):
            self.status.set("Synced.")
            if found and update_box(
                    self, "Firmware update",
                    f"Cynthia {found[0]} is available. Your watch has {current}.",
                    found[1], "Go to install"):
                self.show("Software")
                self.load(CYNTHIA_REPO)
        self.run("Checking for new firmware", work, done)

    def display(self, d):
        bat, st = d.get("battery"), d.get("storage") or {}
        if not bat:
            battery = "Unknown"
        elif bat.get("state") in ("charging", "full"):
            battery = "Fully charged" if bat["state"] == "full" else "Charging"
        else:
            battery = "Unknown" if bat.get("percent") is None else f"{bat['percent']}%"
        total, used = st.get("files_total"), st.get("files_used")
        self.capacity.delete("all")
        if total and used is not None:
            storage = f"{used // 1024} KB used, {(total - used) // 1024} KB free of {total // 1024} KB"
            self.capacity.update_idletasks()
            self.capacity.create_rectangle(0, 0, self.capacity.winfo_width() * used / total, 30, fill=BLUE, width=0)
        else:
            storage = "Unknown"
        for key, value in zip(self.fields, (d.get("name"), d.get("fw"), battery, storage)):
            self.fields[key].config(text=value or "Unknown")
        self.title_lbl.config(text=d.get("name") or "Artemis Watch")
        self.status.set("Synced.")
        if not self.checked and d.get("fw"):
            self.checked = True
            self.check_firmware(d["fw"])

    def rename(self):
        new = self.name.get().strip(" ")
        if not re.fullmatch(r"[ -~]{1,20}", new) or new.startswith("@WATCH"):
            return messagebox.showerror("FirmDrop", "Use 1 to 20 plain keyboard characters, not starting with @WATCH.")
        port = self.need_port()
        if not port:
            return
        def done(result):
            reply, refused = result
            actual = reply.partition(" ")[2]
            self.fields["Watch name"].config(text=actual)
            self.title_lbl.config(text=actual)
            self.status.set("Renamed. Restart the watch to update its Bluetooth name."
                            if actual == new and not refused else "The watch refused that name.")
        self.run("Renaming", lambda: talk(port, f"@WATCH SET {new}", "INFO"), done)

    def load(self, repo):
        label = "Stock firmware" if repo == STOCK_FIRMWARE_REPO else "Cynthia"
        def work():
            data = json.loads(get(f"https://api.github.com/repos/{repo}/releases?per_page=100"))
            out = {}
            for r in data:
                bins = [a for a in r["assets"] if a["name"].lower().endswith(".bin")]
                if bins and not r["draft"]:
                    title = f"{r['tag_name']}  {r.get('name') or ''}" + ("  (pre-release)" if r["prerelease"] else "")
                    out[title] = (r, max(bins, key=lambda a: a["size"]))
            return out
        def done(releases):
            self.releases, self.repo = releases, repo
            self.version["values"] = list(releases)
            self.source.config(text=f"{label}, from github.com/{repo}")
            if releases:
                self.version.current(0)
                self.notes_for()
                self.status.set("Choose a version and read its notes.")
            else:
                self.version.set("")
                self.set_notes(f"{label} has no installable releases yet. New ones will appear here.\n\n"
                               "If you have a merged .bin file, use Install from file.")
                self.status.set("No releases found.")
        self.releases = {}
        self.version.set("")
        self.set_notes("")
        self.run("Checking GitHub", work, done)

    def notes_for(self):
        r = self.releases[self.version.get()][0]
        self.set_notes(r.get("body") or "No release notes were published for this version.")

    def install(self):
        if self.version.get() not in self.releases:
            return messagebox.showinfo("FirmDrop", "Choose a version first.")
        release, asset = self.releases[self.version.get()]
        def fetch():
            data = get(asset["browser_download_url"])
            if len(data) != asset["size"]:
                raise RuntimeError("The download was incomplete. Try again.")
            return data
        if self.repo != CYNTHIA_REPO:
            return self.flash(asset["name"], fetch)
        terms = next((a for a in release["assets"]
                      if a["name"].lower() == "terms_of_service.md"), None)
        if not terms:
            return messagebox.showerror(
                "FirmDrop", "This Cynthia release has no TERMS_OF_SERVICE.md, so it can't be installed.")
        def agreed(content):
            self.status.set("Read the Cynthia terms to continue.")
            if accept_terms(self, content, f"Cynthia {release['tag_name']} Terms of Service"):
                self.flash(asset["name"], fetch)
            else:
                self.status.set("Terms declined. Nothing was installed.")
        self.run("Getting the Cynthia terms",
                 lambda: get(terms["browser_download_url"]).decode("utf-8-sig"), agreed)

    def from_file(self):
        path = filedialog.askopenfilename(filetypes=[("Firmware", "*.bin")])
        if path:
            self.flash(os.path.basename(path), lambda: pathlib.Path(path).read_bytes())

    def esptool(self, port, *args):
        out = Progress(lambda n: self.after(0, self.progress.config, {"value": n}))
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                esptool.main(["--chip", "esp32s3", "--port", port, "--baud", "921600", *args])
        except (Exception, SystemExit) as e:
            raise RuntimeError(f"The watch operation failed. Reconnect it and try again.\n\n{e}\n{out.log}")

    def read_settings(self, port, path):
        with tempfile.TemporaryDirectory() as tmp:
            temp = os.path.join(tmp, "settings.bin")
            self.esptool(port, "read_flash", hex(NVS_AT), hex(NVS_SIZE), temp)
            data = pathlib.Path(temp).read_bytes()
        check_settings(data)
        pathlib.Path(path).write_bytes(data)

    def download_settings(self):
        port = self.need_port()
        if not port or self.busy:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".bin", initialfile=time.strftime("watch-settings-%Y-%m-%d.bin"),
            filetypes=[("Watch settings", "*.bin")])
        if path:
            self.run("Downloading settings", lambda: self.read_settings(port, path),
                     lambda _: self.status.set("Settings saved. Keep the file private."))

    def upload_settings(self):
        port = self.need_port()
        if not port or self.busy:
            return
        path = filedialog.askopenfilename(filetypes=[("Watch settings", "*.bin")])
        if not path or not messagebox.askyesno(
                "Upload settings", "Replace all settings on the watch with this file?"):
            return
        def work():
            check_settings(pathlib.Path(path).read_bytes())
            self.esptool(port, "write_flash", hex(NVS_AT), path)
        self.run("Uploading settings. Do not unplug the watch.", work,
                 lambda _: self.status.set("Settings uploaded. The watch is restarting."))

    def flash(self, name, fetch):
        port = self.need_port()
        if not port or self.busy or not messagebox.askyesno(
                "Install firmware", f"Install {name} on the watch at {port}?\n\nWhen updating from one Cynthia "
                "version to another, settings are kept. Otherwise they are erased. Leave the watch's "
                "Settings screen first, and keep the cable connected until it finishes."):
            return
        def work():
            data = fetch()
            check_image(data)
            updating = b"@WATCH " in data            # only Cynthia contains this
            keep = self.pending if updating else None  # from an install that failed
            if not keep:
                cynthia_now = updating and runs_cynthia(port)
                BACKUPS.mkdir(exist_ok=True)
                backup = BACKUPS / time.strftime("watch-settings-%Y-%m-%d-%H%M%S.bin")
                self.read_settings(port, backup)       # if this fails, nothing is installed
                keep = backup if cynthia_now else None
            else:
                backup = keep
            if keep and same_layout(data):
                # put the saved settings inside the image, so one write restores them
                data = data[:NVS_AT] + keep.read_bytes() + data[NVS_AT + NVS_SIZE:]
                result = "Installed, and your settings were kept."
            else:
                keep = None
                result = f"Installed without your old settings. Backup: {backup}"
            with tempfile.TemporaryDirectory() as tmp:
                image = os.path.join(tmp, "firmware.bin")
                pathlib.Path(image).write_bytes(data)
                try:
                    self.esptool(port, "write_flash", "0x0", image)
                except Exception:
                    self.pending = keep
                    raise
            self.pending = None
            return result
        def done(result):
            self.progress["value"] = 100
            self.checked = False
            for f in self.fields.values():
                f.config(text="Unknown")
            self.capacity.delete("all")
            self.title_lbl.config(text="FirmDrop")
            self.status.set(result)
        self.progress["value"] = 0
        self.run("Installing. Do not unplug the watch.", work, done)

    def close(self):
        if self.busy and not messagebox.askyesno("FirmDrop", "A task is still running. Quit anyway?"):
            return
        self.destroy()

if __name__ == "__main__":
    if "--selftest" in sys.argv:   # used by the build to prove the exe starts
        app = FirmDrop()
        app.update()
        app.destroy()
        sys.exit(0)
    if getattr(sys, "frozen", False):
        with contextlib.suppress(OSError):
            pathlib.Path(sys.executable).with_suffix(".old").unlink()
    app = FirmDrop()
    app.protocol("WM_DELETE_WINDOW", app.close)
    app.withdraw()                # nothing else is usable until the terms are accepted
    if not accept_terms(app):
        app.destroy()
        sys.exit()
    app.deiconify()
    app.after(800, app.check_update, False)
    app.after(2500, app.auto_connect)
    app.mainloop()
