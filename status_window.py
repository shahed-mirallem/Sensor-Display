import tkinter as tk
import threading
from datetime import datetime

STATE_COLORS = {
    "IDLE":    "#4f6ef7",
    "OPENING": "#f59e0b",
    "SHOWING": "#10b981",
    "CLOSING": "#ef4444",
    "PLAYING": "#f59e0b",
}


class StatusWindow:
    def __init__(self):
        self._root   = None
        self._ready  = threading.Event()
        self._labels = {}
        self._log    = None

    def start(self, x=0, y=0, width=1366, height=768):
        t = threading.Thread(target=self._run, args=(x, y, width, height), daemon=True)
        t.start()
        self._ready.wait(timeout=5)

    def _run(self, x, y, w, h):
        self._root = tk.Tk()
        self._root.title("Sensor Display — Operator Status")
        self._root.geometry(f"{w}x{h}+{x}+{y}")
        self._root.configure(bg="#0f1117")
        self._root.resizable(True, True)
        self._build(w, h)
        self._ready.set()
        self._root.mainloop()

    def _build(self, w, h):
        root = self._root

        tk.Label(root, text="SENSOR DISPLAY  ·  OPERATOR STATUS",
                 bg="#0f1117", fg="#334155",
                 font=("Segoe UI", 9, "bold")).pack(pady=(18, 0))

        # State indicator
        tk.Label(root, text="STATE", bg="#0f1117", fg="#475569",
                 font=("Segoe UI", 8)).pack(pady=(16, 2))

        state_lbl = tk.Label(root, text="IDLE",
                             bg=STATE_COLORS["IDLE"], fg="white",
                             font=("Segoe UI", 52, "bold"),
                             width=10, pady=22)
        state_lbl.pack(fill="x", padx=40)
        self._labels["state"] = state_lbl

        # Sensor info card
        card = tk.Frame(root, bg="#161b27", padx=24, pady=18)
        card.pack(fill="x", padx=40, pady=16)

        conn_lbl = tk.Label(card, text="●  Disconnected",
                            bg="#161b27", fg="#ef4444",
                            font=("Segoe UI", 13))
        conn_lbl.pack(anchor="w")

        sig_lbl = tk.Label(card, text="Signal:  0",
                           bg="#161b27", fg="#64748b",
                           font=("Segoe UI", 13))
        sig_lbl.pack(anchor="w", pady=(8, 0))

        self._labels["conn"]   = conn_lbl
        self._labels["signal"] = sig_lbl

        # Event log
        tk.Label(root, text="EVENTS", bg="#0f1117", fg="#475569",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=40)

        log_frame = tk.Frame(root, bg="#161b27")
        log_frame.pack(fill="both", expand=True, padx=40, pady=(4, 30))

        sb = tk.Scrollbar(log_frame)
        sb.pack(side="right", fill="y")

        self._log = tk.Text(log_frame,
                            bg="#161b27", fg="#475569",
                            font=("Cascadia Code", 10),
                            yscrollcommand=sb.set,
                            state="disabled", bd=0,
                            relief="flat", wrap="word")
        self._log.pack(fill="both", expand=True, padx=10, pady=8)
        sb.config(command=self._log.yview)

        self._log.tag_config("state",   foreground="#f8fafc")
        self._log.tag_config("sensor",  foreground="#7dd3fc")
        self._log.tag_config("warn",    foreground="#f59e0b")

    # ── Public API (thread-safe) ──────────────────────────────────────────────

    def update(self, state, signal, connected):
        if self._root:
            self._root.after(0, self._do_update, state, signal, connected)

    def log_event(self, message, tag=""):
        if self._root:
            self._root.after(0, self._do_log, message, tag)

    # ── Internal (tkinter thread) ─────────────────────────────────────────────

    def _do_update(self, state, signal, connected):
        color = STATE_COLORS.get(state, "#475569")
        self._labels["state"].config(text=state, bg=color)
        if connected:
            self._labels["conn"].config(text="●  Connected", fg="#10b981")
        else:
            self._labels["conn"].config(text="●  Disconnected", fg="#ef4444")
        sig_color = "#10b981" if signal == 1 else "#64748b"
        self._labels["signal"].config(text=f"Signal:  {signal}", fg=sig_color)

    def _do_log(self, message, tag):
        ts = datetime.now().strftime("%H:%M:%S")
        self._log.config(state="normal")
        self._log.insert("end", f"[{ts}]  {message}\n", tag or ())
        self._log.see("end")
        if int(self._log.index("end-1c").split(".")[0]) > 300:
            self._log.delete("1.0", "50.0")
        self._log.config(state="disabled")
