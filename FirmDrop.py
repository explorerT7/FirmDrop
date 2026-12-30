#!/usr/bin/env python3
"""FirmDrop: manage a CircuitMess Artemis watch over USB.
From source:  pip install pyserial==3.5 esptool==4.8.1
              python FirmDrop.py
"""
import contextlib, hashlib, json, os, pathlib, re, subprocess, sys, tempfile, threading, time, urllib.request
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import esptool, serial
from serial.tools import list_ports

VERSION = "0.0.0"  # set from the release tag by the build
APP_REPO = "explorerT7/FirmDrop"
STOCK = "CircuitMess/GC_Artemis-Firmware"
CYNTHIA = "explorerT7/Cynthia"
ACCEPTED = pathlib.Path.home() / ".firmdrop_terms_v1"
TERMS = """FirmDrop terms of use

The Artemis hardware, the Artemis firmware and the watch name belong to CircuitMess. The Cynthia app (firmware) is based on the CircuitMess Artemis firmware and comes from github.com/explorerT7/Cynthia.

FirmDrop downloads firmware from those GitHub projects. It does not author or check what they publish.

Installing firmware replaces everything on the watch, including its name and settings. An interrupted or incompatible install can leave the watch unusable until it is flashed again. Custom firmware may affect your warranty. You use FirmDrop at your own risk, without any warranty."""

NVS_AT, NVS_SIZE = 0x9000, 0x6000      # the watch's settings area
BACKUPS = pathlib.Path.home() / "FirmDrop Backups"
BG, SIDE, LCD, INK, BLUE = "#f4f5f7", "#dde1e8", "#e3e9d3", "#1d2129", "#2464d6"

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
    req = urllib.request.Request(url, headers={"User-Agent": "FirmDrop"})
    with urllib.request.urlopen(req, timeout=30) as r:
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

def newer_release():
    """Return (tag, asset) if GitHub has a newer FirmDrop.exe, else None."""
    r = json.loads(get(f"https://api.github.com/repos/{APP_REPO}/releases/latest"))
    number = lambda v: tuple(int(n) for n in re.findall(r"\d+", v))
    if number(r["tag_name"]) > number(VERSION):
        for a in r["assets"]:
            if a["name"] == "FirmDrop.exe":
                return r["tag_name"], a

def replace_exe(asset):
    """Download the new exe, verify it, and swap it in place of this one."""
    data = get(asset["browser_download_url"])
    if asset.get("digest") != "sha256:" + hashlib.sha256(data).hexdigest():
        raise RuntimeError("The update failed its integrity check. Nothing was changed.")
    exe = pathlib.Path(sys.executable)
    new, old = exe.with_suffix(".new"), exe.with_suffix(".old")
    new.write_bytes(data)
    old.unlink(missing_ok=True)
    exe.rename(old)          # Windows allows renaming a running exe
    try:
        new.rename(exe)
    except OSError:
        old.rename(exe)
        raise
    return exe

def same_layout(image):
    """True if the image keeps its settings area where backups expect it."""
    for at in range(0x8000, 0x8C00, 32):
        e = image[at:at + 32]
        if e[:4] == b"\xaa\x50\x01\x02":   # data partition of type nvs
            return (int.from_bytes(e[4:8], "little"), int.from_bytes(e[8:12], "little")) == (NVS_AT, NVS_SIZE)
    return False

def check_settings(data):
    if len(data) != NVS_SIZE:
        raise RuntimeError("That isn't a watch settings file (it must be exactly 24 KB).")

def runs_cynthia(port):
    try:
        talk(port, "@WATCH GET", "INFO")
        return True
    except Exception:
        return False

class FirmDrop(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FirmDrop")
        self.geometry("820x600")
        self.minsize(720, 540)
        self.configure(bg=BG)
        self.busy, self.releases, self.pending = False, {}, None
        self.port = tk.StringVar()
        self.status = tk.StringVar(value="Plug in your watch, choose its port, then press Sync.")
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
        lcd = tk.Frame(top, bg=LCD, padx=16, pady=4, highlightthickness=1, highlightbackground="#9aa385")
        lcd.pack(side="right", fill="x", expand=True, padx=(16, 0))
        self.title_lbl = tk.Label(lcd, text="FirmDrop", bg=LCD, fg=INK, font=("Helvetica", 16, "bold"))
        self.title_lbl.pack()
        tk.Label(lcd, textvariable=self.status, bg=LCD, fg=INK, wraplength=420).pack()
        self.progress = ttk.Progressbar(lcd, maximum=100)
        self.progress.pack(fill="x", pady=2)

        side = tk.Frame(self, bg=SIDE, width=150)
        side.pack(side="left", fill="y")
        self.body = tk.Frame(self, bg=BG, padx=22, pady=16)
        self.body.pack(side="left", fill="both", expand=True)
        self.pages, self.tabs = {}, {}
        for name in ("Summary", "Software", "Terms"):
            self.pages[name] = tk.Frame(self.body, bg=BG)
            self.tabs[name] = tk.Button(side, text=name, anchor="w", relief="flat", width=14,
                                        padx=12, command=lambda n=name: self.show(n))
            self.tabs[name].pack(fill="x", pady=1)

        p = self.pages["Summary"]
        self.fields = {}
        for i, label in enumerate(("Watch name", "Firmware version", "Battery", "Storage")):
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
        ttk.Button(row, text="Download Watch Settings", command=self.download_settings).pack(side="left")
        ttk.Button(row, text="Upload Watch Settings", command=self.upload_settings).pack(side="left", padx=6)

        p = self.pages["Software"]
        bar = tk.Frame(p, bg=BG)
        bar.pack(fill="x")
        ttk.Button(bar, text="Restore stock firmware", command=lambda: self.load(STOCK)).pack(side="left")
        ttk.Button(bar, text="Show Cynthia versions", command=lambda: self.load(CYNTHIA)).pack(side="left", padx=6)
        ttk.Button(bar, text="Install from file", command=self.from_file).pack(side="right")
        self.source = tk.Label(p, text="Choose a firmware above to see its versions.", bg=BG, anchor="w")
        self.source.pack(fill="x", pady=(14, 4))
        self.version = ttk.Combobox(p, state="readonly")
        self.version.pack(fill="x")
        self.version.bind("<<ComboboxSelected>>", lambda e: self.notes_for())
        ttk.Button(p, text="Install selected version", command=self.install).pack(side="bottom", anchor="e", pady=(8, 0))
        self.notes = tk.Text(p, wrap="word", height=10, relief="flat", padx=10, pady=8, state="disabled")
        self.notes.pack(fill="both", expand=True, pady=8)

        tk.Message(self.pages["Terms"], text=TERMS, width=560, bg=BG).pack(anchor="nw")
        self.show("Summary")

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
            self.status.set(f"FirmDrop {VERSION}")
            if not found:
                if asked:
                    messagebox.showinfo("FirmDrop", f"No update found. You have version {VERSION}.")
            elif messagebox.askyesno("Update FirmDrop", f"Version {found[0]} is available. Install it and restart?"):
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
            messagebox.showinfo("FirmDrop", "No port selected. Connect the watch by USB and press Rescan.")
        return self.port.get()

    def sync(self):
        port = self.need_port()
        if port:
            self.run("Reading your watch",
                     lambda: json.loads(talk(port, "@WATCH STATUS", "STATUS")[0]), self.display)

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
        label = "Stock firmware" if repo == STOCK else "Cynthia"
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
            self.releases = releases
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
        asset = self.releases[self.version.get()][1]
        def fetch():
            data = get(asset["browser_download_url"])
            if len(data) != asset["size"]:
                raise RuntimeError("The download was incomplete. Try again.")
            return data
        self.flash(asset["name"], fetch)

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
    if not ACCEPTED.exists():
        if not messagebox.askokcancel("Terms of use", TERMS + "\n\nPress OK to accept."):
            sys.exit()
        ACCEPTED.touch()
    app.after(800, app.check_update, False)
    app.mainloop()
