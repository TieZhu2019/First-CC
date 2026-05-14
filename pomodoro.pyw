import tkinter as tk
import math
import winsound
import threading
import os

BG        = "#1a1a2e"
SURFACE   = "#16213e"
ACCENT    = "#e94560"
FG        = "#e0e0e0"
FG_DIM    = "#888"
WORK_SEC  = 25 * 60
BREAK_SEC = 5 * 60

class Pomodoro(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Pomodoro")
        self.resizable(False, False)
        self.configure(bg=BG)

        # window icon — use built-in 'star' bitmap as fallback
        try: self.iconbitmap(default="")
        except: pass
        self.geometry("300x380")
        self.attributes("-topmost", True)

        # state
        self.mode = "work"
        self.remaining = WORK_SEC
        self.total = WORK_SEC
        self.running = False
        self.sessions = 0
        self._job = None

        self._build_ui()
        self._draw_ring(1.0)
        self._update_labels()

    # ------------------------------------------------------------------
    def _build_ui(self):
        # tab bar
        bar = tk.Frame(self, bg=SURFACE)
        bar.pack(pady=(20, 12))
        self.btn_work = tk.Button(bar, text="Work", font=("", 11),
                                  bg=ACCENT, fg="#fff", relief="flat",
                                  padx=14, pady=4, bd=0,
                                  activebackground=ACCENT, activeforeground="#fff",
                                  command=lambda: self.switch("work"))
        self.btn_work.pack(side="left", padx=2)
        self.btn_break = tk.Button(bar, text="Break", font=("", 11),
                                   bg=SURFACE, fg=FG_DIM, relief="flat",
                                   padx=14, pady=4, bd=0,
                                   activebackground=ACCENT, activeforeground="#fff",
                                   command=lambda: self.switch("break"))
        self.btn_break.pack(side="left", padx=2)

        # canvas ring
        self.canvas = tk.Canvas(self, width=240, height=240,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(pady=(4, 0))

        # time + status label (overlaid conceptually, placed below canvas here)
        self.lbl_time = tk.Label(self, text="25:00", font=("", 48, "bold"),
                                 bg=BG, fg="#fff")
        self.lbl_time.place(relx=0.5, y=172, anchor="center")

        self.lbl_status = tk.Label(self, text="ready", font=("", 9),
                                   bg=BG, fg=FG_DIM)
        self.lbl_status.place(relx=0.5, y=210, anchor="center")

        # controls
        ctrl = tk.Frame(self, bg=BG)
        ctrl.pack(pady=(24, 8))
        self.btn_reset = tk.Button(ctrl, text="↻", font=("", 16),
                                   bg=BG, fg=FG, relief="flat", bd=0,
                                   activebackground=BG, activeforeground=ACCENT,
                                   command=self.reset)
        self.btn_reset.pack(side="left", padx=10)
        self.btn_start = tk.Button(ctrl, text="▶", font=("", 20),
                                   bg=ACCENT, fg="#fff", relief="flat", bd=0,
                                   padx=14, pady=6,
                                   activebackground="#c73550", activeforeground="#fff",
                                   command=self.toggle)
        self.btn_start.pack(side="left", padx=10)
        self.btn_skip = tk.Button(ctrl, text="⏭", font=("", 16),
                                  bg=BG, fg=FG, relief="flat", bd=0,
                                  activebackground=BG, activeforeground=ACCENT,
                                  command=self.skip)
        self.btn_skip.pack(side="left", padx=10)

        # session counter
        self.lbl_count = tk.Label(self, text="", font=("", 9), bg=BG, fg="#555")
        self.lbl_count.pack(pady=(0, 6))

        # pin toggle
        self.pinned = tk.BooleanVar(value=True)
        self.chk_pin = tk.Checkbutton(self, text="pin on top", font=("", 8),
                                      bg=BG, fg=FG_DIM, selectcolor=BG,
                                      variable=self.pinned, relief="flat",
                                      activebackground=BG, activeforeground=FG_DIM,
                                      command=self._toggle_pin)
        self.chk_pin.pack()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    def _draw_ring(self, ratio):
        self.canvas.delete("ring")
        cx, cy, r = 120, 120, 100
        start = 90  # 12 o'clock
        extent = -360 * ratio
        # track
        self.canvas.create_arc(cx-r, cy-r, cx+r, cy+r,
                               start=0, extent=359.9,
                               style="arc", outline=SURFACE, width=8,
                               tags="ring")
        # progress
        if ratio > 0.001:
            self.canvas.create_arc(cx-r, cy-r, cx+r, cy+r,
                                   start=start, extent=extent,
                                   style="arc", outline=ACCENT, width=8,
                                   tags="ring")

    # ------------------------------------------------------------------
    def _update_labels(self):
        m, s = divmod(self.remaining, 60)
        self.lbl_time.configure(text=f"{m:02d}:{s:02d}")
        status_map = {"work": "focus", "break": "break"}
        self.lbl_status.configure(text=status_map.get(self.mode, ""))

    # ------------------------------------------------------------------
    def _tick(self):
        if not self.running:
            return
        self.remaining -= 1
        ratio = self.remaining / self.total if self.total else 0
        self._draw_ring(ratio)
        self._update_labels()

        if self.remaining <= 0:
            self.running = False
            self.btn_start.configure(text="▶")
            self._beep()
            if self.mode == "work":
                self.sessions += 1
                self.lbl_count.configure(text="🍅" * self.sessions)
                self.switch("break")
            else:
                self.switch("work")
            return

        self._job = self.after(1000, self._tick)

    # ------------------------------------------------------------------
    def _beep(self):
        def _b():
            for _ in range(3):
                winsound.Beep(880, 180)
        threading.Thread(target=_b, daemon=True).start()

    # ------------------------------------------------------------------
    def switch(self, mode):
        if self.running:
            self.running = False
            if self._job:
                self.after_cancel(self._job)
                self._job = None
            self.btn_start.configure(text="▶")

        self.mode = mode
        self.remaining = WORK_SEC if mode == "work" else BREAK_SEC
        self.total = self.remaining
        self._draw_ring(1.0)
        self._update_labels()

        if mode == "work":
            self.btn_work.configure(bg=ACCENT, fg="#fff")
            self.btn_break.configure(bg=SURFACE, fg=FG_DIM)
        else:
            self.btn_work.configure(bg=SURFACE, fg=FG_DIM)
            self.btn_break.configure(bg=ACCENT, fg="#fff")

    # ------------------------------------------------------------------
    def toggle(self):
        if self.running:
            self.running = False
            if self._job:
                self.after_cancel(self._job)
                self._job = None
            self.btn_start.configure(text="▶")
            self.lbl_status.configure(text="paused")
        else:
            self.running = True
            self.btn_start.configure(text="⏸")
            status_map = {"work": "focus", "break": "break"}
            self.lbl_status.configure(text=status_map.get(self.mode, ""))
            self._job = self.after(1000, self._tick)

    # ------------------------------------------------------------------
    def reset(self):
        if self.running:
            self.running = False
            if self._job:
                self.after_cancel(self._job)
                self._job = None
            self.btn_start.configure(text="▶")
        self.remaining = WORK_SEC if self.mode == "work" else BREAK_SEC
        self.total = self.remaining
        self._draw_ring(1.0)
        self._update_labels()
        self.lbl_status.configure(text="ready")

    # ------------------------------------------------------------------
    def skip(self):
        if self.running:
            self.running = False
            if self._job:
                self.after_cancel(self._job)
                self._job = None
            self.btn_start.configure(text="▶")
        if self.mode == "work":
            self.switch("break")
        else:
            self.sessions += 1
            self.lbl_count.configure(text="🍅" * self.sessions)
            self.switch("work")

    # ------------------------------------------------------------------
    def _toggle_pin(self):
        self.attributes("-topmost", self.pinned.get())

    # ------------------------------------------------------------------
    def _on_close(self):
        self.running = False
        if self._job:
            self.after_cancel(self._job)
        self.destroy()


if __name__ == "__main__":
    app = Pomodoro()
    app.mainloop()
