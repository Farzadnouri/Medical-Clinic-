#!/usr/bin/env python3
# =============================================================================
#  Medical Clinic — LEGO Edition  (macOS / Intel)
#  Requires: Python 3.10+  (Tkinter ships with the python.org installer)
#  Run:  python3 medical_clinic_mac.py
# =============================================================================

import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
from datetime import date, datetime
import pickle, os, copy

# ── Persistence file ──────────────────────────────────────────────────────────
DATA_FILE = os.path.join(os.path.expanduser("~"), ".medical_clinic_lego.pkl")

# ─────────────────────────────────────────────────────────────────────────────
#  COLOUR PALETTE
# ─────────────────────────────────────────────────────────────────────────────
C = dict(
    red        = "#DA291C",
    red_dark   = "#9E1A13",
    yellow     = "#FFD700",
    yellow_dk  = "#B8960C",
    blue       = "#006CB7",
    blue_dark  = "#004F8B",
    green      = "#00A850",
    green_dark = "#006B34",
    white      = "#FFFFFF",
    off_white  = "#F5F0E8",
    light      = "#E8E0D0",
    dark       = "#1A1A1A",
    grey       = "#6B6B6B",
    grey_light = "#C8C0B0",
    card       = "#FAFAF5",
    bg         = "#EDE8DC",
)

# ─────────────────────────────────────────────────────────────────────────────
#  DATA CLASSES  (mirrors classes.py logic, no pickle dependency on old file)
# ─────────────────────────────────────────────────────────────────────────────

class MedicalStaff:
    def __init__(self, name, staff_id):
        self.name               = name
        self.staff_id           = staff_id
        self.hours_worked_today = 0.0

    def log_hours(self, hours):
        if hours <= 0:
            raise ValueError("Hours must be positive.")
        if self.hours_worked_today + hours > 24:
            avail = 24 - self.hours_worked_today
            raise ValueError(f"Would exceed 24 h. {avail:.1f} h available.")
        self.hours_worked_today += hours

    def reset_daily(self):
        self.hours_worked_today = 0.0

class Nurse(MedicalStaff):
    def __init__(self, name, staff_id):
        super().__init__(name, staff_id)
        self.patients_attended_today = 0

    def attend_patient(self):
        self.patients_attended_today += 1

    def reset_daily(self):
        super().reset_daily()
        self.patients_attended_today = 0

class Doctor(MedicalStaff):
    def __init__(self, name, staff_id, shift_budget=500.0):
        super().__init__(name, staff_id)
        self.shift_budget          = shift_budget
        self.budget_spent          = 0.0
        self.patients_visited_today = 0

    @property
    def budget_remaining(self):
        return self.shift_budget - self.budget_spent

    def check_budget(self, amount):
        return (self.budget_spent + amount) <= self.shift_budget

    def spend_budget(self, amount):
        if not self.check_budget(amount):
            raise ValueError(f"Insufficient budget. Remaining: ${self.budget_remaining:.2f}")
        self.budget_spent += amount

    def visit_patient(self, cost):
        self.spend_budget(cost)
        self.patients_visited_today += 1

    def reset_daily(self):
        super().reset_daily()
        self.budget_spent           = 0.0
        self.patients_visited_today = 0

class Patient:
    def __init__(self, name, contact, patient_id):
        self.name        = name
        self.contact     = contact
        self.patient_id  = patient_id
        self.visit_count = 0
        self.visit_dates = []

    def record_visit(self):
        self.visit_count += 1
        self.visit_dates.append(str(date.today()))

    def get_priority(self):
        return 1

class VIPPatient(Patient):
    TIERS = {"Gold": 3, "Platinum": 5}

    def __init__(self, name, contact, patient_id, tier="Gold"):
        super().__init__(name, contact, patient_id)
        if tier not in self.TIERS:
            raise ValueError(f"Invalid tier '{tier}'.")
        self.tier = tier

    def get_priority(self):
        return self.TIERS[self.tier]

class ClinicManager:
    def __init__(self, clinic_name="MediCare Clinic"):
        self.clinic_name = clinic_name
        self.staff: dict   = {}
        self.patients: dict = {}

    def add_staff(self, m):
        if m.staff_id in self.staff:
            raise ValueError(f"Staff ID '{m.staff_id}' already exists.")
        self.staff[m.staff_id] = m

    def add_patient(self, p):
        if p.patient_id in self.patients:
            raise ValueError(f"Patient ID '{p.patient_id}' already exists.")
        self.patients[p.patient_id] = p

    def remove_staff(self, sid):
        if sid not in self.staff: raise KeyError(sid)
        del self.staff[sid]

    def remove_patient(self, pid):
        if pid not in self.patients: raise KeyError(pid)
        del self.patients[pid]

    def daily_report(self):
        nurses  = [s for s in self.staff.values()    if isinstance(s, Nurse)]
        doctors = [s for s in self.staff.values()    if isinstance(s, Doctor)]
        vips    = [p for p in self.patients.values() if isinstance(p, VIPPatient)]
        sorted_pts = sorted(self.patients.values(), key=lambda p: p.get_priority(), reverse=True)
        return dict(
            date                    = str(date.today()),
            nurse_count             = len(nurses),
            doctor_count            = len(doctors),
            total_staff             = len(self.staff),
            total_patients          = len(self.patients),
            vip_patient_count       = len(vips),
            patients_attended_today = sum(n.patients_attended_today for n in nurses),
            doctor_visits_today     = sum(d.patients_visited_today  for d in doctors),
            total_budget            = sum(d.shift_budget   for d in doctors),
            total_spent             = sum(d.budget_spent   for d in doctors),
            budget_remaining        = sum(d.budget_remaining for d in doctors),
            staff_list              = list(self.staff.values()),
            patient_list            = sorted_pts,
        )

    def reset_all_daily(self):
        for m in self.staff.values(): m.reset_daily()

    def save(self):
        with open(DATA_FILE, "wb") as f: pickle.dump(self, f)

    @staticmethod
    def load():
        if not os.path.exists(DATA_FILE): return ClinicManager._seeded()
        try:
            with open(DATA_FILE, "rb") as f: return pickle.load(f)
        except Exception:
            return ClinicManager._seeded()

    @staticmethod
    def _seeded():
        cm = ClinicManager("Medical Clinic")
        cm.add_staff(Nurse("Alice Chen",       "N001"))
        cm.add_staff(Nurse("Bob Martinez",     "N002"))
        cm.add_staff(Doctor("Dr. Sarah Kim",   "D001", 800))
        cm.add_staff(Doctor("Dr. James Okafor","D002", 600))
        cm.staff["N001"].patients_attended_today = 8
        cm.staff["N001"].hours_worked_today      = 6.5
        cm.staff["N002"].hours_worked_today      = 4.0
        cm.staff["D001"].budget_spent            = 430.0
        cm.staff["D001"].patients_visited_today  = 12
        cm.staff["D001"].hours_worked_today      = 7.0
        cm.staff["D002"].budget_spent            = 200.0
        cm.staff["D002"].patients_visited_today  = 9
        cm.staff["D002"].hours_worked_today      = 5.5
        cm.add_patient(VIPPatient("Eleanor Voss",  "0411-000-001", "V001", "Platinum"))
        cm.add_patient(VIPPatient("Marcus Gold",   "0411-000-002", "V002", "Gold"))
        cm.add_patient(VIPPatient("Diana Prince",  "0411-000-005", "V003", "Platinum"))
        cm.add_patient(Patient("Tim Nguyen",  "0411-000-003", "P001"))
        cm.add_patient(Patient("Priya Sharma","0411-000-004", "P002"))
        for p in cm.patients.values():
            for _ in range(3): p.record_visit()
        return cm

# ─────────────────────────────────────────────────────────────────────────────
#  LEGO WIDGET HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def lego_button(parent, text, command, bg=None, fg="white",
                width=None, padx=18, pady=7, font_size=11):
    bg = bg or C["red"]
    # Determine shadow colour
    shadows = {C["red"]:C["red_dark"], C["blue"]:C["blue_dark"],
                C["green"]:C["green_dark"], C["yellow"]:C["yellow_dk"]}
    shadow = shadows.get(bg, "#333333")
    fg_col = C["dark"] if bg == C["yellow"] else fg

    f = tk.Frame(parent, bg=parent.cget("bg") if hasattr(parent,"cget") else C["bg"])
    btn = tk.Label(
        f, text=text, bg=bg, fg=fg_col,
        font=("Helvetica Neue", font_size, "bold"),
        padx=padx, pady=pady,
        cursor="hand2",
        relief="flat",
        **({"width": width} if width else {}),
    )
    btn.pack()
    shadow_bar = tk.Frame(f, bg=shadow, height=5)
    shadow_bar.pack(fill="x")

    def on_enter(_):
        btn.config(relief="sunken", pady=pady+3)
        shadow_bar.config(height=2)
    def on_leave(_):
        btn.config(relief="flat", pady=pady)
        shadow_bar.config(height=5)
    def on_click(_):
        command()

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.bind("<Button-1>", on_click)
    shadow_bar.bind("<Button-1>", on_click)
    return f

def stud_row(parent, bg, count=10, height=22):
    row = tk.Frame(parent, bg=bg, height=height)
    row.pack_propagate(False)
    inner = tk.Frame(row, bg=bg)
    inner.pack(pady=2, padx=8, anchor="w")
    for _ in range(count):
        stud = tk.Frame(inner, width=18, height=18, bg=bg,
                        relief="raised", bd=2,
                        highlightbackground=C["dark"],
                        highlightthickness=0)
        stud.pack(side="left", padx=2)
        stud.pack_propagate(False)
        dot = tk.Frame(stud, width=10, height=10,
                       bg=_lighten(bg), relief="flat")
        dot.place(relx=0.5, rely=0.5, anchor="center")
    return row

def _lighten(hex_color):
    """Return a slightly lighter shade of a hex colour."""
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2],16), int(hex_color[2:4],16), int(hex_color[4:6],16)
    r = min(255, r+50); g = min(255, g+50); b = min(255, b+50)
    return f"#{r:02X}{g:02X}{b:02X}"

def brick_frame(parent, header_text, header_bg, stud_count=8, **kw):
    """A LEGO-brick styled LabelFrame with a stud header."""
    outer = tk.Frame(parent, bg=C["dark"], bd=0)
    stud_row(outer, header_bg, count=stud_count)
    hdr = tk.Frame(outer, bg=header_bg, pady=6)
    hdr.pack(fill="x")
    fg = C["dark"] if header_bg == C["yellow"] else C["white"]
    tk.Label(hdr, text=header_text, bg=header_bg, fg=fg,
             font=("Helvetica Neue", 11, "bold"),
             padx=12).pack(anchor="w")
    body = tk.Frame(outer, bg=C["card"], padx=12, pady=10)
    body.pack(fill="both", expand=True)
    return outer, body

def stat_card(parent, label, value, color):
    card = tk.Frame(parent, bg=C["dark"], bd=0)
    top  = tk.Frame(card, bg=color, padx=10, pady=4)
    top.pack(fill="x")
    fg = C["dark"] if color == C["yellow"] else C["white"]
    tk.Label(top, text=label.upper(), bg=color, fg=fg,
             font=("Helvetica Neue", 9, "bold")).pack(anchor="w")
    bot = tk.Frame(card, bg=C["white"], padx=10, pady=8)
    bot.pack(fill="x")
    val_lbl = tk.Label(bot, text=str(value), bg=C["white"], fg=C["dark"],
                       font=("Helvetica Neue", 26, "bold"))
    val_lbl.pack()
    return card, val_lbl

def divider(parent, color=None):
    tk.Frame(parent, bg=color or C["grey_light"], height=2).pack(fill="x", pady=6)

# ─────────────────────────────────────────────────────────────────────────────
#  MODAL DIALOG HELPER
# ─────────────────────────────────────────────────────────────────────────────

class LegoDialog(tk.Toplevel):
    def __init__(self, parent, title, header_bg):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.configure(bg=C["dark"])
        self.grab_set()
        # Centre over parent
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        w, h   = 420, 10
        self.geometry(f"{w}x10+{px+(pw-w)//2}+{py+(ph-300)//2}")

        stud_row(self, header_bg, count=10)
        hdr = tk.Frame(self, bg=header_bg, pady=8)
        hdr.pack(fill="x")
        fg = C["dark"] if header_bg == C["yellow"] else C["white"]
        tk.Label(hdr, text=title.upper(), bg=header_bg, fg=fg,
                 font=("Helvetica Neue", 13, "bold"),
                 padx=16).pack(side="left")
        tk.Button(hdr, text="✕", bg=header_bg, fg=fg,
                  font=("Helvetica Neue", 14, "bold"),
                  bd=0, cursor="hand2",
                  command=self.destroy).pack(side="right", padx=10)

        self.body = tk.Frame(self, bg=C["off_white"], padx=20, pady=16)
        self.body.pack(fill="both", expand=True)

    def lego_entry(self, label, row, textvariable, choices=None):
        tk.Label(self.body, text=label, bg=C["off_white"], fg=C["dark"],
                 font=("Helvetica Neue", 11, "bold"),
                 anchor="w").grid(row=row*2, column=0, sticky="w", pady=(8,0))
        if choices:
            w = ttk.Combobox(self.body, textvariable=textvariable,
                             values=choices, state="readonly", width=30)
        else:
            w = tk.Entry(self.body, textvariable=textvariable,
                         font=("Helvetica Neue", 12),
                         bd=2, relief="solid", bg=C["white"],
                         fg=C["dark"], width=32,
                         highlightbackground=C["dark"],
                         highlightthickness=1)
        w.grid(row=row*2+1, column=0, sticky="ew", pady=(2,0))
        return w

# ─────────────────────────────────────────────────────────────────────────────
#  MAIN APPLICATION
# ─────────────────────────────────────────────────────────────────────────────

class MedicalClinicApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.clinic = ClinicManager.load()
        self.title("🧱 Medical Clinic — LEGO Edition")
        self.configure(bg=C["bg"])
        self.minsize(920, 640)

        # ── fonts ──
        self.f_title  = tkfont.Font(family="Helvetica Neue", size=20, weight="bold")
        self.f_head   = tkfont.Font(family="Helvetica Neue", size=13, weight="bold")
        self.f_body   = tkfont.Font(family="Helvetica Neue", size=11)
        self.f_small  = tkfont.Font(family="Helvetica Neue", size=10)
        self.f_stat   = tkfont.Font(family="Helvetica Neue", size=26, weight="bold")
        self.f_tag    = tkfont.Font(family="Helvetica Neue", size=9,  weight="bold")
        self.f_btn    = tkfont.Font(family="Helvetica Neue", size=11, weight="bold")

        # Centre window
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h   = 980, 700
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        self._build_ui()
        self._show_tab("dashboard")

    # ── UI skeleton ──────────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_header()
        self._build_nav()
        # Tab content area
        self.content = tk.Frame(self, bg=C["bg"])
        self.content.pack(fill="both", expand=True)
        self._build_dashboard_tab()
        self._build_staff_tab()
        self._build_patients_tab()
        self._build_footer()

    def _build_header(self):
        hdr = tk.Frame(self, bg=C["red"])
        hdr.pack(fill="x")
        stud_row(hdr, C["red"], count=26)
        inner = tk.Frame(hdr, bg=C["red"], pady=10)
        inner.pack(fill="x", padx=18)

        # Logo brick
        logo = tk.Frame(inner, bg=C["white"], width=52, height=52,
                        bd=3, relief="solid",
                        highlightbackground=C["dark"],
                        highlightthickness=2)
        logo.pack(side="left", padx=(0,14))
        logo.pack_propagate(False)
        tk.Label(logo, text="🧱", bg=C["white"],
                 font=("Helvetica Neue", 26)).place(relx=.5, rely=.5, anchor="center")

        title_f = tk.Frame(inner, bg=C["red"])
        title_f.pack(side="left")
        tk.Label(title_f, text="MEDICAL CLINIC", bg=C["red"], fg=C["white"],
                 font=("Helvetica Neue", 22, "bold")).pack(anchor="w")
        tk.Label(title_f,
                 text=datetime.now().strftime("%A, %d %B %Y  ·  LEGO Edition"),
                 bg=C["red"], fg="white",
                 font=("Helvetica Neue", 11)).pack(anchor="w")

        # Reset button right side
        rb = lego_button(inner, "⏰  Reset Day",
                         command=self._reset_day,
                         bg=C["yellow"], padx=14, pady=6, font_size=10)
        rb.pack(side="right")

    def _build_nav(self):
        nav = tk.Frame(self, bg=C["dark"])
        nav.pack(fill="x")
        self._nav_btns = {}
        tabs = [("dashboard","📊  Dashboard"), ("staff","👔  Staff"), ("patients","🏥  Patients")]
        for tab_id, label in tabs:
            btn = tk.Label(nav, text=label, bg=C["dark"], fg=C["grey_light"],
                           font=self.f_head,
                           padx=28, pady=12, cursor="hand2")
            btn.pack(side="left")
            btn.bind("<Button-1>", lambda e, t=tab_id: self._show_tab(t))
            btn.bind("<Enter>", lambda e, b=btn, t=tab_id:
                     b.config(fg=C["white"]) if t != self._active_tab else None)
            btn.bind("<Leave>", lambda e, b=btn, t=tab_id:
                     b.config(fg=C["grey_light"]) if t != self._active_tab else None)
            self._nav_btns[tab_id] = btn

        # Status dot
        status = tk.Frame(nav, bg=C["dark"])
        status.pack(side="right", padx=16)
        tk.Frame(status, bg=C["green"], width=10, height=10).pack(side="left", padx=(0,6))
        tk.Label(status, text="System Online", bg=C["dark"], fg=C["grey_light"],
                 font=self.f_small).pack(side="left")

        self._active_tab = None

    def _show_tab(self, tab_id):
        self._active_tab = tab_id
        tab_colors = {"dashboard": C["blue"], "staff": C["green"], "patients": C["red"]}
        for tid, btn in self._nav_btns.items():
            if tid == tab_id:
                btn.config(bg=tab_colors[tid],
                           fg=C["white"])
            else:
                btn.config(bg=C["dark"], fg=C["grey_light"])
        for name in ("dashboard","staff","patients"):
            self._tabs[name].pack_forget()
        self._tabs[tab_id].pack(fill="both", expand=True)
        if tab_id == "dashboard":   self._refresh_dashboard()
        elif tab_id == "staff":     self._refresh_staff()
        elif tab_id == "patients":  self._refresh_patients()

    # ── Dashboard ────────────────────────────────────────────────────────────

    def _build_dashboard_tab(self):
        tab = tk.Frame(self.content, bg=C["bg"])
        self._tabs = getattr(self, "_tabs", {})
        self._tabs["dashboard"] = tab

        # Scrollable
        canvas = tk.Canvas(tab, bg=C["bg"], highlightthickness=0)
        sb = tk.Scrollbar(tab, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        self._dash_inner = tk.Frame(canvas, bg=C["bg"])
        win = canvas.create_window((0,0), window=self._dash_inner, anchor="nw")
        self._dash_inner.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
            lambda e: canvas.itemconfig(win, width=e.width))
        canvas.bind_all("<MouseWheel>",
            lambda e: canvas.yview_scroll(int(-1*(e.delta/120)),"units"))

    def _refresh_dashboard(self):
        for w in self._dash_inner.winfo_children(): w.destroy()
        r = self.clinic.daily_report()
        p = self._dash_inner

        # ── row 1: staff / patient counts ──
        tk.Label(p, text="TODAY'S OVERVIEW", bg=C["bg"], fg=C["dark"],
                 font=("Helvetica Neue",12,"bold"),
                 padx=16).pack(anchor="w", pady=(16,4))

        row1 = tk.Frame(p, bg=C["bg"])
        row1.pack(fill="x", padx=16, pady=4)
        cards1 = [
            ("Total Staff",    r["total_staff"],             C["blue"]),
            ("Nurses",         r["nurse_count"],              C["blue"]),
            ("Doctors",        r["doctor_count"],             C["green"]),
            ("Total Patients", r["total_patients"],           C["red"]),
            ("VIP Patients",   r["vip_patient_count"],        C["yellow"]),
            ("Nurse Attended", r["patients_attended_today"],  C["green"]),
            ("Doctor Visits",  r["doctor_visits_today"],      C["blue"]),
        ]
        self._dash_val_labels = {}
        for i,(label,val,color) in enumerate(cards1):
            card, vlbl = stat_card(row1, label, val, color)
            card.grid(row=0, column=i, padx=5, sticky="nsew")
            row1.columnconfigure(i, weight=1)
            self._dash_val_labels[label] = vlbl

        divider(p)

        # ── row 2: budget ──
        tk.Label(p, text="SHIFT BUDGET", bg=C["bg"], fg=C["dark"],
                 font=("Helvetica Neue",12,"bold"),
                 padx=16).pack(anchor="w", pady=(4,4))

        row2 = tk.Frame(p, bg=C["bg"])
        row2.pack(fill="x", padx=16, pady=4)
        budget_cards = [
            ("Total Budget",  f"${r['total_budget']:.2f}",    C["blue"]),
            ("Spent Today",   f"${r['total_spent']:.2f}",     C["red"]),
            ("Remaining",     f"${r['budget_remaining']:.2f}",C["green"]),
        ]
        for i,(label,val,color) in enumerate(budget_cards):
            card, _ = stat_card(row2, label, val, color)
            card.grid(row=0, column=i, padx=5, sticky="nsew")
            row2.columnconfigure(i, weight=1)

        # Budget bar
        if r["total_budget"] > 0:
            pct = r["total_spent"] / r["total_budget"]
        else:
            pct = 0
        bar_outer, bar_body = brick_frame(p, f"BUDGET GAUGE  —  {pct*100:.1f}% used",
                                          C["yellow"], stud_count=12)
        bar_outer.pack(fill="x", padx=16, pady=(8,4))
        bar_track = tk.Frame(bar_body, bg=C["light"], height=24,
                             bd=2, relief="sunken")
        bar_track.pack(fill="x", pady=4)
        bar_fill  = tk.Frame(bar_track, bg=C["red"], height=24)
        bar_fill.place(relx=0, rely=0, relwidth=pct, relheight=1)

        divider(p)

        # ── Staff list ──
        sf_outer, sf_body = brick_frame(p, "👔  STAFF ON RECORD", C["green"], stud_count=10)
        sf_outer.pack(fill="x", padx=16, pady=(4,4))
        self._render_staff_list(sf_body, r["staff_list"])

        divider(p)

        # ── Patient list ──
        pt_outer, pt_body = brick_frame(p, "🏥  PATIENTS — highest priority first", C["red"], stud_count=10)
        pt_outer.pack(fill="x", padx=16, pady=(4,4))
        self._render_patient_list(pt_body, r["patient_list"])

        divider(p)

        # Refresh button
        rb = lego_button(p, "🔄  Refresh Dashboard",
                         command=self._refresh_dashboard,
                         bg=C["blue"], padx=20, pady=8)
        rb.pack(pady=(0,20))

    def _render_staff_list(self, parent, staff_list):
        for i, s in enumerate(staff_list):
            row_bg = C["card"] if i % 2 == 0 else C["light"]
            row = tk.Frame(parent, bg=row_bg, pady=6)
            row.pack(fill="x", padx=2, pady=1)
            is_nurse = isinstance(s, Nurse)
            role_col = C["blue"] if is_nurse else C["green"]
            tk.Label(row, text="💉 Nurse" if is_nurse else "🩺 Doctor",
                     bg=row_bg, fg=role_col,
                     font=self.f_tag, width=10, anchor="w").pack(side="left", padx=8)
            tk.Label(row, text=s.name, bg=row_bg, fg=C["dark"],
                     font=self.f_body, anchor="w").pack(side="left", padx=4)
            tk.Label(row, text=f"ID: {s.staff_id}", bg=row_bg, fg=C["grey"],
                     font=self.f_small).pack(side="left", padx=6)
            detail = (f"Attended: {s.patients_attended_today}" if is_nurse
                      else f"Budget left: ${s.budget_remaining:.2f}")
            tk.Label(row, text=detail, bg=row_bg, fg=C["blue"],
                     font=self.f_small).pack(side="right", padx=8)
            tk.Label(row, text=f"{s.hours_worked_today:.1f}h", bg=row_bg, fg=C["grey"],
                     font=self.f_small).pack(side="right", padx=4)

    def _render_patient_list(self, parent, patient_list):
        for i, p in enumerate(patient_list):
            row_bg = C["card"] if i % 2 == 0 else C["light"]
            row = tk.Frame(parent, bg=row_bg, pady=6)
            row.pack(fill="x", padx=2, pady=1)
            is_vip = isinstance(p, VIPPatient)
            if is_vip:
                badge_col = C["grey"] if p.tier == "Platinum" else C["yellow_dk"]
                badge_txt = f"⭐ {p.tier}"
                badge_fg  = C["white"]
            else:
                badge_col, badge_txt, badge_fg = C["grey_light"], "Regular", C["dark"]
            tk.Label(row, text=badge_txt, bg=badge_col, fg=badge_fg,
                     font=self.f_tag, width=10, anchor="w",
                     padx=4).pack(side="left", padx=8)
            tk.Label(row, text=p.name, bg=row_bg, fg=C["dark"],
                     font=self.f_body, anchor="w").pack(side="left", padx=4)
            tk.Label(row, text=f"ID: {p.patient_id}", bg=row_bg, fg=C["grey"],
                     font=self.f_small).pack(side="left", padx=6)
            tk.Label(row, text=f"Visits: {p.visit_count}", bg=row_bg, fg=C["blue"],
                     font=self.f_small).pack(side="right", padx=8)
            stars = "★" * p.get_priority()
            tk.Label(row, text=stars, bg=row_bg, fg=C["yellow_dk"],
                     font=self.f_small).pack(side="right", padx=4)

    # ── Staff Tab ────────────────────────────────────────────────────────────

    def _build_staff_tab(self):
        tab = tk.Frame(self.content, bg=C["bg"])
        self._tabs["staff"] = tab

        hdr = tk.Frame(tab, bg=C["bg"], pady=10)
        hdr.pack(fill="x", padx=16)
        tk.Label(hdr, text="👔  STAFF MANAGEMENT", bg=C["bg"], fg=C["dark"],
                 font=self.f_title).pack(side="left")
        ab = lego_button(hdr, "+ Add Staff", command=self._dialog_add_staff,
                         bg=C["green"], padx=14, pady=6, font_size=10)
        ab.pack(side="right")

        # Scrollable list
        canvas = tk.Canvas(tab, bg=C["bg"], highlightthickness=0)
        sb = tk.Scrollbar(tab, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        self._staff_inner = tk.Frame(canvas, bg=C["bg"])
        win = canvas.create_window((0,0), window=self._staff_inner, anchor="nw")
        self._staff_inner.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
            lambda e: canvas.itemconfig(win, width=e.width))

    def _refresh_staff(self):
        for w in self._staff_inner.winfo_children(): w.destroy()
        staff = list(self.clinic.staff.values())
        if not staff:
            tk.Label(self._staff_inner, text="No staff on record.",
                     bg=C["bg"], fg=C["grey"],
                     font=self.f_body).pack(pady=40)
            return
        for s in staff:
            self._staff_card(self._staff_inner, s)

    def _staff_card(self, parent, s):
        is_nurse = isinstance(s, Nurse)
        color    = C["blue"] if is_nurse else C["green"]
        outer    = tk.Frame(parent, bg=C["dark"], bd=0)
        outer.pack(fill="x", padx=16, pady=6)

        # Header
        hdr = tk.Frame(outer, bg=color, pady=8)
        hdr.pack(fill="x")
        tk.Label(hdr, text="💉 Nurse" if is_nurse else "🩺 Doctor",
                 bg=color, fg=C["white"],
                 font=self.f_tag, padx=12).pack(side="left")
        tk.Label(hdr, text=s.name, bg=color, fg=C["white"],
                 font=("Helvetica Neue",13,"bold")).pack(side="left", padx=4)
        tk.Label(hdr, text=s.staff_id, bg=color, fg=C["white"],
                 font=self.f_small).pack(side="right", padx=12)

        # Body
        body = tk.Frame(outer, bg=C["white"], pady=10, padx=14)
        body.pack(fill="x")

        info = tk.Frame(body, bg=C["white"])
        info.pack(side="left", fill="x", expand=True)

        row1 = tk.Frame(info, bg=C["white"])
        row1.pack(anchor="w")
        tk.Label(row1, text=f"⏱  {s.hours_worked_today:.1f}h today",
                 bg=C["white"], fg=C["grey"],
                 font=self.f_small).pack(side="left", padx=(0,12))
        if is_nurse:
            tk.Label(row1, text=f"✅  {s.patients_attended_today} patients attended",
                     bg=C["white"], fg=C["blue"],
                     font=self.f_small).pack(side="left")
        else:
            tk.Label(row1, text=f"🩺  {s.patients_visited_today} visits",
                     bg=C["white"], fg=C["green"],
                     font=self.f_small).pack(side="left", padx=(0,12))
            tk.Label(row1, text=f"💸  ${s.budget_spent:.0f} / ${s.shift_budget:.0f}",
                     bg=C["white"], fg=C["red"],
                     font=self.f_small).pack(side="left")

        if not is_nurse:
            pct = s.budget_spent / s.shift_budget if s.shift_budget else 0
            track = tk.Frame(info, bg=C["light"], height=8, bd=1, relief="sunken")
            track.pack(fill="x", pady=(6,0))
            fill  = tk.Frame(track, bg=C["red"], height=8)
            fill.place(relx=0, rely=0, relwidth=min(pct,1), relheight=1)

        btns = tk.Frame(body, bg=C["white"])
        btns.pack(side="right", padx=8)
        b1 = lego_button(btns, "+ Hours",
                         command=lambda sid=s.staff_id: self._dialog_log_hours(sid),
                         bg=C["blue"], padx=10, pady=4, font_size=9)
        b1.pack(side="left", padx=4)
        if is_nurse:
            b2 = lego_button(btns, "Attend Patient",
                             command=lambda sid=s.staff_id: self._attend_patient(sid),
                             bg=C["green"], padx=10, pady=4, font_size=9)
        else:
            b2 = lego_button(btns, "Visit Patient",
                             command=lambda sid=s.staff_id: self._dialog_visit_patient(sid),
                             bg=C["yellow"], padx=10, pady=4, font_size=9)
        b2.pack(side="left", padx=4)
        b3 = lego_button(btns, "Remove",
                         command=lambda sid=s.staff_id: self._remove_staff(sid),
                         bg=C["red"], padx=10, pady=4, font_size=9)
        b3.pack(side="left", padx=4)

    # ── Patients Tab ─────────────────────────────────────────────────────────

    def _build_patients_tab(self):
        tab = tk.Frame(self.content, bg=C["bg"])
        self._tabs["patients"] = tab

        hdr = tk.Frame(tab, bg=C["bg"], pady=10)
        hdr.pack(fill="x", padx=16)
        tk.Label(hdr, text="🏥  PATIENT MANAGEMENT", bg=C["bg"], fg=C["dark"],
                 font=self.f_title).pack(side="left")
        ab = lego_button(hdr, "+ Add Patient", command=self._dialog_add_patient,
                         bg=C["red"], padx=14, pady=6, font_size=10)
        ab.pack(side="right")

        canvas = tk.Canvas(tab, bg=C["bg"], highlightthickness=0)
        sb = tk.Scrollbar(tab, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        self._patient_inner = tk.Frame(canvas, bg=C["bg"])
        win = canvas.create_window((0,0), window=self._patient_inner, anchor="nw")
        self._patient_inner.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
            lambda e: canvas.itemconfig(win, width=e.width))

    def _refresh_patients(self):
        for w in self._patient_inner.winfo_children(): w.destroy()
        patients = sorted(self.clinic.patients.values(),
                          key=lambda p: p.get_priority(), reverse=True)
        if not patients:
            tk.Label(self._patient_inner, text="No patients on record.",
                     bg=C["bg"], fg=C["grey"],
                     font=self.f_body).pack(pady=40)
            return
        for i, p in enumerate(patients):
            self._patient_card(self._patient_inner, p, rank=i+1)

    def _patient_card(self, parent, p, rank):
        is_vip = isinstance(p, VIPPatient)
        if is_vip:
            color = C["grey"] if p.tier == "Platinum" else C["yellow_dk"]
        else:
            color = C["red"]
        outer = tk.Frame(parent, bg=C["dark"], bd=0)
        outer.pack(fill="x", padx=16, pady=6)

        hdr = tk.Frame(outer, bg=color, pady=8)
        hdr.pack(fill="x")
        rank_fg = C["dark"] if color==C["yellow_dk"] else C["white"]
        tk.Label(hdr, text=f"#{rank}", bg=color, fg=rank_fg,
                 font=("Helvetica Neue",13,"bold"), width=4).pack(side="left", padx=4)
        tk.Label(hdr, text="⭐" if is_vip else "👤",
                 bg=color, font=("Helvetica Neue",14)).pack(side="left")
        tk.Label(hdr, text=p.name, bg=color, fg=rank_fg,
                 font=("Helvetica Neue",13,"bold")).pack(side="left", padx=6)
        if is_vip:
            tk.Label(hdr, text=f" {p.tier} ", bg=C["white"],
                     fg=color, font=self.f_tag,
                     relief="flat", padx=4).pack(side="left", padx=4)
        tk.Label(hdr, text=p.patient_id, bg=color, fg=rank_fg,
                 font=self.f_small).pack(side="right", padx=12)

        body = tk.Frame(outer, bg=C["white"], pady=10, padx=14)
        body.pack(fill="x")

        info = tk.Frame(body, bg=C["white"])
        info.pack(side="left", fill="x", expand=True)

        row = tk.Frame(info, bg=C["white"])
        row.pack(anchor="w")
        tk.Label(row, text=f"📞  {p.contact}", bg=C["white"], fg=C["grey"],
                 font=self.f_small).pack(side="left", padx=(0,16))
        tk.Label(row, text=f"🗓  {p.visit_count} visits", bg=C["white"], fg=C["blue"],
                 font=self.f_small).pack(side="left", padx=(0,12))
        stars = "★" * p.get_priority() + "☆" * (5 - p.get_priority())
        tk.Label(row, text=f"Priority: {stars}", bg=C["white"], fg=C["yellow_dk"],
                 font=self.f_small).pack(side="left")

        btns = tk.Frame(body, bg=C["white"])
        btns.pack(side="right", padx=8)
        b1 = lego_button(btns, "Record Visit",
                         command=lambda pid=p.patient_id: self._record_visit(pid),
                         bg=C["blue"], padx=10, pady=4, font_size=9)
        b1.pack(side="left", padx=4)
        b2 = lego_button(btns, "Remove",
                         command=lambda pid=p.patient_id: self._remove_patient(pid),
                         bg=C["red"], padx=10, pady=4, font_size=9)
        b2.pack(side="left", padx=4)

    # ── Footer ───────────────────────────────────────────────────────────────

    def _build_footer(self):
        foot = tk.Frame(self, bg=C["dark"], pady=6)
        foot.pack(fill="x", side="bottom")
        stud_row(foot, C["dark"], count=28)
        tk.Label(foot, text="© 2026 Medical Clinic  ·  LEGO Design System  🧱",
                 bg=C["dark"], fg=C["grey"],
                 font=self.f_small).pack(pady=4)

    # ── Actions ──────────────────────────────────────────────────────────────

    def _reset_day(self):
        if messagebox.askyesno("Reset Day", "Reset all daily counters for every staff member?"):
            self.clinic.reset_all_daily()
            self.clinic.save()
            self._refresh_dashboard()
            messagebox.showinfo("Done", "Daily counters have been reset.")

    def _attend_patient(self, sid):
        s = self.clinic.staff[sid]
        s.attend_patient()
        self.clinic.save()
        self._refresh_staff()

    def _record_visit(self, pid):
        p = self.clinic.patients[pid]
        p.record_visit()
        self.clinic.save()
        self._refresh_patients()

    def _remove_staff(self, sid):
        name = self.clinic.staff[sid].name
        if messagebox.askyesno("Remove Staff", f"Remove {name} from the system?"):
            self.clinic.remove_staff(sid)
            self.clinic.save()
            self._refresh_staff()

    def _remove_patient(self, pid):
        name = self.clinic.patients[pid].name
        if messagebox.askyesno("Remove Patient", f"Remove {name} from the system?"):
            self.clinic.remove_patient(pid)
            self.clinic.save()
            self._refresh_patients()

    # ── Dialogs ──────────────────────────────────────────────────────────────

    def _dialog_log_hours(self, sid):
        s    = self.clinic.staff[sid]
        dlg  = LegoDialog(self, "Log Hours", C["blue"])
        hours_var = tk.StringVar(value="1")
        dlg.lego_entry(f"Hours to add for {s.name}  (worked: {s.hours_worked_today:.1f}h)",
                       0, hours_var)

        def submit():
            try:
                h = float(hours_var.get())
                s.log_hours(h)
                self.clinic.save()
                dlg.destroy()
                self._refresh_staff()
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=dlg)

        b = lego_button(dlg.body, "Log Hours", submit, bg=C["blue"])
        b.grid(row=2, column=0, pady=14, sticky="w")
        dlg.update_idletasks()
        dlg.geometry(f"420x{dlg.winfo_reqheight()}+{dlg.winfo_x()}+{dlg.winfo_y()}")

    def _dialog_visit_patient(self, sid):
        d    = self.clinic.staff[sid]
        dlg  = LegoDialog(self, "Doctor — Visit Patient", C["green"])
        cost_var = tk.StringVar(value="100")
        dlg.lego_entry(
            f"Consultation cost ($)  —  Budget left: ${d.budget_remaining:.2f}",
            0, cost_var)

        def submit():
            try:
                cost = float(cost_var.get())
                d.visit_patient(cost)
                self.clinic.save()
                dlg.destroy()
                self._refresh_staff()
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=dlg)

        b = lego_button(dlg.body, "Record Visit", submit, bg=C["green"])
        b.grid(row=2, column=0, pady=14, sticky="w")
        dlg.update_idletasks()
        dlg.geometry(f"420x{dlg.winfo_reqheight()}+{dlg.winfo_x()}+{dlg.winfo_y()}")

    def _dialog_add_staff(self):
        dlg      = LegoDialog(self, "Add Staff Member", C["green"])
        type_var = tk.StringVar(value="Nurse")
        name_var = tk.StringVar()
        id_var   = tk.StringVar(value=f"S{len(self.clinic.staff)+1:03d}")
        bud_var  = tk.StringVar(value="500")

        dlg.lego_entry("Role",       0, type_var, choices=["Nurse","Doctor"])
        dlg.lego_entry("Full Name",  1, name_var)
        dlg.lego_entry("Staff ID",   2, id_var)

        # Budget field shown only for Doctor
        bud_lbl = tk.Label(dlg.body, text="Shift Budget ($)", bg=C["off_white"], fg=C["dark"],
                           font=("Helvetica Neue",11,"bold"), anchor="w")
        bud_entry = tk.Entry(dlg.body, textvariable=bud_var,
                             font=("Helvetica Neue",12), bd=2, relief="solid",
                             bg=C["white"], fg=C["dark"], width=32,
                             highlightbackground=C["dark"], highlightthickness=1)

        def on_type_change(*_):
            if type_var.get() == "Doctor":
                bud_lbl.grid(row=6, column=0, sticky="w", pady=(8,0))
                bud_entry.grid(row=7, column=0, sticky="ew", pady=(2,0))
            else:
                bud_lbl.grid_remove(); bud_entry.grid_remove()

        type_var.trace_add("write", on_type_change)
        on_type_change()

        def submit():
            name = name_var.get().strip()
            sid  = id_var.get().strip()
            if not name or not sid:
                messagebox.showerror("Error", "Name and ID are required.", parent=dlg)
                return
            try:
                if type_var.get() == "Nurse":
                    m = Nurse(name, sid)
                else:
                    m = Doctor(name, sid, float(bud_var.get() or 500))
                self.clinic.add_staff(m)
                self.clinic.save()
                dlg.destroy()
                self._refresh_staff()
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=dlg)

        b = lego_button(dlg.body, "Add Staff Member", submit, bg=C["green"])
        b.grid(row=8, column=0, pady=14, sticky="w")
        dlg.update_idletasks()
        dlg.geometry(f"420x{dlg.winfo_reqheight()}+{dlg.winfo_x()}+{dlg.winfo_y()}")

    def _dialog_add_patient(self):
        dlg      = LegoDialog(self, "Add Patient", C["red"])
        type_var = tk.StringVar(value="Regular")
        name_var = tk.StringVar()
        cont_var = tk.StringVar()
        id_var   = tk.StringVar(value=f"P{len(self.clinic.patients)+1:03d}")
        tier_var = tk.StringVar(value="Gold")

        dlg.lego_entry("Patient Type", 0, type_var, choices=["Regular","VIP"])
        dlg.lego_entry("Full Name",    1, name_var)
        dlg.lego_entry("Contact",      2, cont_var)
        dlg.lego_entry("Patient ID",   3, id_var)

        tier_lbl = tk.Label(dlg.body, text="VIP Tier", bg=C["off_white"], fg=C["dark"],
                            font=("Helvetica Neue",11,"bold"), anchor="w")
        tier_cb  = ttk.Combobox(dlg.body, textvariable=tier_var,
                                values=["Gold","Platinum"], state="readonly", width=30)

        def on_type(*_):
            if type_var.get() == "VIP":
                tier_lbl.grid(row=8, column=0, sticky="w", pady=(8,0))
                tier_cb.grid(row=9, column=0, sticky="ew", pady=(2,0))
            else:
                tier_lbl.grid_remove(); tier_cb.grid_remove()

        type_var.trace_add("write", on_type); on_type()

        def submit():
            name = name_var.get().strip()
            pid  = id_var.get().strip()
            if not name or not pid:
                messagebox.showerror("Error","Name and ID are required.", parent=dlg)
                return
            try:
                if type_var.get() == "VIP":
                    p = VIPPatient(name, cont_var.get() or "N/A", pid, tier_var.get())
                else:
                    p = Patient(name, cont_var.get() or "N/A", pid)
                self.clinic.add_patient(p)
                self.clinic.save()
                dlg.destroy()
                self._refresh_patients()
            except ValueError as e:
                messagebox.showerror("Error", str(e), parent=dlg)

        b = lego_button(dlg.body, "Add Patient", submit, bg=C["red"])
        b.grid(row=10, column=0, pady=14, sticky="w")
        dlg.update_idletasks()
        dlg.geometry(f"420x{dlg.winfo_reqheight()}+{dlg.winfo_x()}+{dlg.winfo_y()}")


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = MedicalClinicApp()
    app.mainloop()
