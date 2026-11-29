import math
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# Enable crisp rendering on Windows high-DPI displays
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


# --- Exact Color Palette Matching Reference Theme ---
COLORS = {
    "bg_white": "#FFFFFF",
    "title_navy": "#003366",
    "banner_blue": "#456B94",
    "tab_inactive": "#456B94",
    "tab_active": "#EEEEEE",
    "card_bg": "#EEEEEE",
    "card_border": "#CCCCCC",
    "input_border": "#4A6B8A",
    "unit_hint": "#888888",
    "green_primary": "#557E2E",
    "green_hover": "#466B24",
    "clear_gray": "#ABABAB",
    "clear_hover": "#949494",
    "text_dark": "#000000",
    "gauge_severe": "#9E2525",      # < 16
    "gauge_moderate": "#C47D7D",    # 16 - 17
    "gauge_mild": "#EED84A",        # 17 - 18.5
    "gauge_normal": "#3B7A3B",      # 18.5 - 25
    "gauge_overweight": "#F2DC4A",  # 25 - 30
    "gauge_obese1": "#C48383",      # 30 - 35
    "gauge_obese2": "#A62C2C",      # 35 - 40
    "gauge_obese3": "#701414",      # > 40
    "needle_shaft": "#666666",
    "needle_pivot": "#777777",
}

# Gauge segments: (min_bmi, max_bmi, start_deg, end_deg, color)
GAUGE_SEGMENTS = [
    (12.0, 16.0, 180.0, 160.0, COLORS["gauge_severe"]),
    (16.0, 17.0, 160.0, 153.0, COLORS["gauge_moderate"]),
    (17.0, 18.5, 153.0, 142.0, COLORS["gauge_mild"]),
    (18.5, 25.0, 142.0, 102.0, COLORS["gauge_normal"]),
    (25.0, 30.0, 102.0, 74.0,  COLORS["gauge_overweight"]),
    (30.0, 35.0, 74.0,  46.0,  COLORS["gauge_obese1"]),
    (35.0, 40.0, 46.0,  18.0,  COLORS["gauge_obese2"]),
    (40.0, 46.0, 18.0,  0.0,   COLORS["gauge_obese3"]),
]

TICK_MARKS = [
    ("16",   160.0, 9),
    ("17",   153.0, 9),
    ("18.5", 142.0, 9),
    ("25",   102.0, 10),
    ("30",   74.0,  10),
    ("35",   46.0,  10),
    ("40",   18.0,  10),
]

OUTER_LABELS = [
    ("Underweight", 161.0),
    ("Normal",      122.0),
    ("Overweight",  88.0),
    ("Obesity",     37.0),
]


def fmt_num(val, decimals=1):
    """Format number cleanly without trailing .0 (e.g., 81.0 -> 81, 59.9 -> 59.9)."""
    return f"{val:.{decimals}f}".rstrip("0").rstrip(".")


class UnitEntry(tk.Frame):
    """White input box with a blue border and subtle right-aligned unit label inside."""

    def __init__(self, parent, unit_text="", default_value="", width=14, on_enter=None):
        super().__init__(
            parent,
            bg=COLORS["bg_white"],
            highlightbackground=COLORS["input_border"],
            highlightcolor=COLORS["title_navy"],
            highlightthickness=1,
        )
        self.var = tk.StringVar(value=default_value)
        self.entry = tk.Entry(
            self,
            textvariable=self.var,
            font=("Arial", 11),
            bd=0,
            bg=COLORS["bg_white"],
            fg=COLORS["text_dark"],
            width=width,
            insertbackground=COLORS["text_dark"],
        )
        self.entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 2), pady=5)

        if unit_text:
            self.unit_lbl = tk.Label(
                self,
                text=unit_text,
                font=("Arial", 11),
                bg=COLORS["bg_white"],
                fg=COLORS["unit_hint"],
            )
            self.unit_lbl.pack(side=tk.RIGHT, padx=(2, 6), pady=5)

        if on_enter:
            self.entry.bind("<Return>", lambda _e: on_enter())

    def get(self):
        return self.var.get().strip()

    def set(self, value):
        self.var.set(value)


class CustomRadioButton(tk.Frame):
    """Canvas-drawn circular blue radio button matching the reference UI."""

    def __init__(self, parent, text, variable, value, bg=COLORS["card_bg"]):
        super().__init__(parent, bg=bg, cursor="hand2")
        self.variable = variable
        self.value = value

        self.canvas = tk.Canvas(self, width=20, height=20, bg=bg, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT)

        self.label = tk.Label(
            self, text=text, font=("Arial", 11), bg=bg, fg=COLORS["text_dark"]
        )
        self.label.pack(side=tk.LEFT, padx=(4, 10))

        self.canvas.bind("<Button-1>", self._select)
        self.label.bind("<Button-1>", self._select)
        self.variable.trace_add("write", lambda *_: self._draw())
        self._draw()

    def _select(self, _event=None):
        self.variable.set(self.value)

    def _draw(self):
        self.canvas.delete("all")
        selected = self.variable.get() == self.value
        if selected:
            self.canvas.create_oval(
                2, 2, 18, 18,
                fill=COLORS["banner_blue"],
                outline=COLORS["banner_blue"],
                width=2,
            )
            self.canvas.create_oval(
                7, 7, 13, 13,
                fill=COLORS["bg_white"],
                outline=COLORS["bg_white"],
            )
        else:
            self.canvas.create_oval(
                2, 2, 18, 18,
                fill=COLORS["bg_white"],
                outline=COLORS["banner_blue"],
                width=2,
            )


class BMICalculatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("BMI Calculator")
        self.root.configure(bg=COLORS["bg_white"])
        self.root.geometry("880x510")
        self.root.minsize(840, 490)

        self.active_tab = "Metric"
        self.gender_var = tk.StringVar(value="Male")
        self.last_report_text = ""

        # Persistent input values across tabs
        self.age_val = "25"
        self.metric_cm = "180"
        self.metric_kg = "65"
        self.us_ft = "5"
        self.us_in = "10"
        self.us_lbs = "160"
        self.other_h_val = "1.80"
        self.other_h_unit = tk.StringVar(value="meters")
        self.other_w_val = "65"
        self.other_w_unit = tk.StringVar(value="kg")

        self._build_ui()
        self.calculate_bmi()

    def _build_ui(self):
        main = tk.Frame(self.root, bg=COLORS["bg_white"], padx=28, pady=16)
        main.pack(fill=tk.BOTH, expand=True)

        # --- Title ---
        tk.Label(
            main,
            text="BMI Calculator",
            font=("Arial", 20, "bold"),
            fg=COLORS["title_navy"],
            bg=COLORS["bg_white"],
            anchor="w",
        ).pack(fill=tk.X, pady=(0, 10))

        # --- Blue Instruction Banner ---
        banner = tk.Frame(main, bg=COLORS["banner_blue"], height=38)
        banner.pack(fill=tk.X, pady=(0, 12))
        banner.pack_propagate(False)

        banner_inner = tk.Frame(banner, bg=COLORS["banner_blue"])
        banner_inner.pack(expand=True)

        icon_cv = tk.Canvas(
            banner_inner, width=26, height=26, bg=COLORS["banner_blue"], highlightthickness=0
        )
        icon_cv.pack(side=tk.LEFT, padx=(0, 12))
        icon_cv.create_oval(2, 2, 24, 24, fill=COLORS["bg_white"], outline=COLORS["bg_white"])
        icon_cv.create_polygon(8, 10, 18, 10, 13, 18, fill=COLORS["banner_blue"])

        tk.Label(
            banner_inner,
            text="Modify the values and click the Calculate button to use",
            font=("Arial", 11),
            fg=COLORS["bg_white"],
            bg=COLORS["banner_blue"],
        ).pack(side=tk.LEFT)

        # --- Main Two-Column Content Area ---
        content = tk.Frame(main, bg=COLORS["bg_white"])
        content.pack(fill=tk.BOTH, expand=True)

        # Left Column (Tabs + Form Card)
        left_col = tk.Frame(content, bg=COLORS["bg_white"], width=370)
        left_col.pack(side=tk.LEFT, fill=tk.Y, anchor="n")
        left_col.pack_propagate(False)

        self._build_left_panel(left_col)

        # Right Column (Result Header + Gauge + Stats)
        right_col = tk.Frame(content, bg=COLORS["bg_white"])
        right_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(28, 0))

        self._build_right_panel(right_col)

    def _build_left_panel(self, parent):
        # Tab Bar
        self.tab_bar = tk.Frame(parent, bg=COLORS["bg_white"])
        self.tab_bar.pack(fill=tk.X, anchor="w")

        self.tab_buttons = {}
        tab_defs = [("US", "US Units"), ("Metric", "Metric Units"), ("Other", "Other Units")]
        for key, label in tab_defs:
            btn = tk.Label(
                self.tab_bar,
                text=label,
                font=("Arial", 10, "bold"),
                padx=12,
                pady=8,
                cursor="hand2",
            )
            btn.pack(side=tk.LEFT, padx=(0, 3))
            btn.bind("<Button-1>", lambda _e, k=key: self.switch_tab(k))
            self.tab_buttons[key] = btn

        # Gray Form Card
        self.card = tk.Frame(
            parent,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["card_border"],
            highlightthickness=1,
            padx=16,
            pady=14,
        )
        self.card.pack(fill=tk.X)

        self.form_container = tk.Frame(self.card, bg=COLORS["card_bg"])
        self.form_container.pack(fill=tk.X)

        # Buttons Row
        btn_row = tk.Frame(self.card, bg=COLORS["card_bg"])
        btn_row.pack(fill=tk.X, pady=(16, 4))

        # Spacer to align under inputs
        tk.Frame(btn_row, bg=COLORS["card_bg"], width=72).pack(side=tk.LEFT)

        # Calculate Button (Green with white play circle)
        self.calc_btn = tk.Frame(
            btn_row, bg=COLORS["green_primary"], cursor="hand2", padx=14, pady=8
        )
        self.calc_btn.pack(side=tk.LEFT, padx=(0, 8))

        calc_lbl = tk.Label(
            self.calc_btn,
            text="Calculate",
            font=("Arial", 11, "bold"),
            fg=COLORS["bg_white"],
            bg=COLORS["green_primary"],
            cursor="hand2",
        )
        calc_lbl.pack(side=tk.LEFT, padx=(0, 8))

        play_cv = tk.Canvas(
            self.calc_btn, width=20, height=20, bg=COLORS["green_primary"], highlightthickness=0
        )
        play_cv.pack(side=tk.LEFT)
        play_cv.create_oval(1, 1, 19, 19, fill="#9DB686", outline="#9DB686")
        play_cv.create_polygon(8, 5, 15, 10, 8, 15, fill=COLORS["bg_white"])

        for w in (self.calc_btn, calc_lbl, play_cv):
            w.bind("<Button-1>", lambda _e: self.calculate_bmi())
            w.bind("<Enter>", lambda _e: self._set_calc_hover(True, calc_lbl, play_cv))
            w.bind("<Leave>", lambda _e: self._set_calc_hover(False, calc_lbl, play_cv))

        # Clear Button (Gray)
        self.clear_btn = tk.Label(
            btn_row,
            text="Clear",
            font=("Arial", 11),
            fg=COLORS["bg_white"],
            bg=COLORS["clear_gray"],
            padx=14,
            pady=9,
            cursor="hand2",
        )
        self.clear_btn.pack(side=tk.LEFT)
        self.clear_btn.bind("<Button-1>", lambda _e: self.clear_inputs())
        self.clear_btn.bind("<Enter>", lambda _e: self.clear_btn.config(bg=COLORS["clear_hover"]))
        self.clear_btn.bind("<Leave>", lambda _e: self.clear_btn.config(bg=COLORS["clear_gray"]))

        self._style_tabs()
        self._render_form_fields()

    def _set_calc_hover(self, hovering, lbl, cv):
        bg = COLORS["green_hover"] if hovering else COLORS["green_primary"]
        self.calc_btn.config(bg=bg)
        lbl.config(bg=bg)
        cv.config(bg=bg)

    def _style_tabs(self):
        for key, btn in self.tab_buttons.items():
            if key == self.active_tab:
                btn.config(
                    bg=COLORS["tab_active"],
                    fg=COLORS["text_dark"],
                    highlightbackground=COLORS["card_border"],
                    highlightthickness=1,
                )
            else:
                btn.config(
                    bg=COLORS["tab_inactive"],
                    fg=COLORS["bg_white"],
                    highlightthickness=0,
                )

    def _save_current_entries(self):
        if hasattr(self, "age_entry"):
            self.age_val = self.age_entry.get()
        if self.active_tab == "Metric" and hasattr(self, "h_cm_entry"):
            self.metric_cm = self.h_cm_entry.get()
            self.metric_kg = self.w_kg_entry.get()
        elif self.active_tab == "US" and hasattr(self, "h_ft_entry"):
            self.us_ft = self.h_ft_entry.get()
            self.us_in = self.h_in_entry.get()
            self.us_lbs = self.w_lbs_entry.get()
        elif self.active_tab == "Other" and hasattr(self, "h_other_entry"):
            self.other_h_val = self.h_other_entry.get()
            self.other_w_val = self.w_other_entry.get()

    def switch_tab(self, tab_key):
        if tab_key == self.active_tab:
            return
        self._save_current_entries()
        self.active_tab = tab_key
        self._style_tabs()
        self._render_form_fields()
        self.calculate_bmi()

    def _render_form_fields(self):
        for w in self.form_container.winfo_children():
            w.destroy()

        # Row 0: Age
        tk.Label(
            self.form_container, text="Age", font=("Arial", 11), bg=COLORS["card_bg"]
        ).grid(row=0, column=0, sticky="w", pady=7, padx=(0, 14))

        age_wrap = tk.Frame(self.form_container, bg=COLORS["card_bg"])
        age_wrap.grid(row=0, column=1, sticky="w", pady=7)

        self.age_entry = UnitEntry(
            age_wrap, unit_text="", default_value=self.age_val, width=10, on_enter=self.calculate_bmi
        )
        self.age_entry.pack(side=tk.LEFT)
        tk.Label(
            age_wrap, text="ages: 2 - 120", font=("Arial", 10), bg=COLORS["card_bg"]
        ).pack(side=tk.LEFT, padx=(10, 0))

        # Row 1: Gender
        tk.Label(
            self.form_container, text="Gender", font=("Arial", 11), bg=COLORS["card_bg"]
        ).grid(row=1, column=0, sticky="w", pady=7, padx=(0, 14))

        gender_wrap = tk.Frame(self.form_container, bg=COLORS["card_bg"])
        gender_wrap.grid(row=1, column=1, sticky="w", pady=7)

        CustomRadioButton(gender_wrap, "Male", self.gender_var, "Male").pack(side=tk.LEFT)
        CustomRadioButton(gender_wrap, "Female", self.gender_var, "Female").pack(side=tk.LEFT)

        # Row 2 & 3: Height & Weight per tab
        tk.Label(
            self.form_container, text="Height", font=("Arial", 11), bg=COLORS["card_bg"]
        ).grid(row=2, column=0, sticky="w", pady=7, padx=(0, 14))

        tk.Label(
            self.form_container, text="Weight", font=("Arial", 11), bg=COLORS["card_bg"]
        ).grid(row=3, column=0, sticky="w", pady=7, padx=(0, 14))

        if self.active_tab == "Metric":
            self.h_cm_entry = UnitEntry(
                self.form_container, "cm", self.metric_cm, width=21, on_enter=self.calculate_bmi
            )
            self.h_cm_entry.grid(row=2, column=1, sticky="ew", pady=7)

            self.w_kg_entry = UnitEntry(
                self.form_container, "kg", self.metric_kg, width=21, on_enter=self.calculate_bmi
            )
            self.w_kg_entry.grid(row=3, column=1, sticky="ew", pady=7)

        elif self.active_tab == "US":
            h_wrap = tk.Frame(self.form_container, bg=COLORS["card_bg"])
            h_wrap.grid(row=2, column=1, sticky="w", pady=7)

            self.h_ft_entry = UnitEntry(
                h_wrap, "feet", self.us_ft, width=7, on_enter=self.calculate_bmi
            )
            self.h_ft_entry.pack(side=tk.LEFT, padx=(0, 8))

            self.h_in_entry = UnitEntry(
                h_wrap, "inches", self.us_in, width=7, on_enter=self.calculate_bmi
            )
            self.h_in_entry.pack(side=tk.LEFT)

            self.w_lbs_entry = UnitEntry(
                self.form_container, "pounds", self.us_lbs, width=18, on_enter=self.calculate_bmi
            )
            self.w_lbs_entry.grid(row=3, column=1, sticky="ew", pady=7)

        else:  # Other Units
            h_wrap = tk.Frame(self.form_container, bg=COLORS["card_bg"])
            h_wrap.grid(row=2, column=1, sticky="w", pady=7)

            self.h_other_entry = UnitEntry(
                h_wrap, "", self.other_h_val, width=12, on_enter=self.calculate_bmi
            )
            self.h_other_entry.pack(side=tk.LEFT, padx=(0, 6))

            ttk.Combobox(
                h_wrap,
                textvariable=self.other_h_unit,
                values=["meters", "cm", "feet", "inches"],
                state="readonly",
                width=8,
            ).pack(side=tk.LEFT)

            w_wrap = tk.Frame(self.form_container, bg=COLORS["card_bg"])
            w_wrap.grid(row=3, column=1, sticky="w", pady=7)

            self.w_other_entry = UnitEntry(
                w_wrap, "", self.other_w_val, width=12, on_enter=self.calculate_bmi
            )
            self.w_other_entry.pack(side=tk.LEFT, padx=(0, 6))

            ttk.Combobox(
                w_wrap,
                textvariable=self.other_w_unit,
                values=["kg", "pounds"],
                state="readonly",
                width=8,
            ).pack(side=tk.LEFT)

    def _build_right_panel(self, parent):
        # Green Result Header Bar
        res_bar = tk.Frame(parent, bg=COLORS["green_primary"], height=36)
        res_bar.pack(fill=tk.X)
        res_bar.pack_propagate(False)

        tk.Label(
            res_bar,
            text="Result",
            font=("Arial", 14),
            fg=COLORS["bg_white"],
            bg=COLORS["green_primary"],
        ).pack(side=tk.LEFT, padx=10)

        # Save Button (Floppy icon + "save")
        save_wrap = tk.Frame(res_bar, bg=COLORS["green_primary"], cursor="hand2")
        save_wrap.pack(side=tk.RIGHT, padx=8)

        save_cv = tk.Canvas(
            save_wrap, width=16, height=16, bg=COLORS["green_primary"], highlightthickness=0
        )
        save_cv.pack(side=tk.TOP)
        # Minimalist floppy disk icon
        save_cv.create_rectangle(2, 2, 14, 14, fill=COLORS["bg_white"], outline=COLORS["bg_white"])
        save_cv.create_rectangle(4, 2, 11, 7, fill=COLORS["green_primary"], outline="")
        save_cv.create_rectangle(5, 9, 11, 13, fill=COLORS["green_primary"], outline="")

        save_lbl = tk.Label(
            save_wrap,
            text="save",
            font=("Arial", 7),
            fg=COLORS["bg_white"],
            bg=COLORS["green_primary"],
            cursor="hand2",
        )
        save_lbl.pack(side=tk.TOP)

        for w in (save_wrap, save_cv, save_lbl):
            w.bind("<Button-1>", lambda _e: self.save_result())

        # Result Headline: BMI = 20.1 kg/m²  (Normal)
        headline = tk.Frame(parent, bg=COLORS["bg_white"])
        headline.pack(fill=tk.X, pady=(10, 2))

        self.bmi_main_lbl = tk.Label(
            headline,
            text="BMI = 20.1 kg/m\u00b2",
            font=("Arial", 14, "bold"),
            fg=COLORS["text_dark"],
            bg=COLORS["bg_white"],
        )
        self.bmi_main_lbl.pack(side=tk.LEFT)

        tk.Label(
            headline, text="  (", font=("Arial", 14), fg=COLORS["text_dark"], bg=COLORS["bg_white"]
        ).pack(side=tk.LEFT)

        self.category_lbl = tk.Label(
            headline,
            text="Normal",
            font=("Arial", 14, "bold"),
            fg=COLORS["gauge_normal"],
            bg=COLORS["bg_white"],
        )
        self.category_lbl.pack(side=tk.LEFT)

        tk.Label(
            headline, text=")", font=("Arial", 14), fg=COLORS["text_dark"], bg=COLORS["bg_white"]
        ).pack(side=tk.LEFT)

        # Semi-Circular BMI Gauge Canvas
        self.gauge_canvas = tk.Canvas(
            parent, width=410, height=225, bg=COLORS["bg_white"], highlightthickness=0
        )
        self.gauge_canvas.pack(anchor="w", pady=(2, 4))

        # Bullet Details Below Gauge
        stats_frame = tk.Frame(parent, bg=COLORS["bg_white"])
        stats_frame.pack(fill=tk.X, pady=(2, 0))

        self.stat_labels = []
        for _ in range(4):
            lbl = tk.Label(
                stats_frame,
                text="",
                font=("Arial", 11),
                fg=COLORS["text_dark"],
                bg=COLORS["bg_white"],
                anchor="w",
            )
            lbl.pack(fill=tk.X, pady=1)
            self.stat_labels.append(lbl)

    def _get_metric_values(self):
        """Parse active tab inputs and return (age, height_m, weight_kg)."""
        age = float(self.age_entry.get())
        if not (2 <= age <= 120):
            raise ValueError("Please enter an age between 2 and 120.")

        if self.active_tab == "Metric":
            cm = float(self.h_cm_entry.get())
            kg = float(self.w_kg_entry.get())
            height_m = cm / 100.0
            weight_kg = kg
        elif self.active_tab == "US":
            ft = float(self.h_ft_entry.get() or 0)
            inches = float(self.h_in_entry.get() or 0)
            lbs = float(self.w_lbs_entry.get())
            height_m = (ft * 12.0 + inches) * 0.0254
            weight_kg = lbs * 0.45359237
        else:
            h_val = float(self.h_other_entry.get())
            w_val = float(self.w_other_entry.get())
            h_unit = self.other_h_unit.get()
            w_unit = self.other_w_unit.get()

            height_factors = {"meters": 1.0, "cm": 0.01, "feet": 0.3048, "inches": 0.0254}
            weight_factors = {"kg": 1.0, "pounds": 0.45359237}
            height_m = h_val * height_factors[h_unit]
            weight_kg = w_val * weight_factors[w_unit]

        if height_m <= 0 or weight_kg <= 0:
            raise ValueError("Height and weight must be positive numbers.")

        return age, height_m, weight_kg

    def _classify_bmi(self, bmi):
        if bmi < 16:
            return "Severe Thinness", COLORS["gauge_severe"]
        elif bmi < 17:
            return "Moderate Thinness", "#B35656"
        elif bmi < 18.5:
            return "Mild Thinness", "#C49E00"
        elif bmi < 25:
            return "Normal", COLORS["gauge_normal"]
        elif bmi < 30:
            return "Overweight", "#C99A00"
        elif bmi < 35:
            return "Obese Class I", "#B35656"
        elif bmi < 40:
            return "Obese Class II", COLORS["gauge_obese2"]
        else:
            return "Obese Class III", COLORS["gauge_obese3"]

    def _bmi_to_angle(self, bmi):
        """Map BMI value onto the exact angle of its gauge segment (180 deg left -> 0 deg right)."""
        if bmi <= GAUGE_SEGMENTS[0][0]:
            return 180.0
        if bmi >= GAUGE_SEGMENTS[-1][1]:
            return 0.0
        for lo, hi, a_start, a_end, _ in GAUGE_SEGMENTS:
            if lo <= bmi <= hi:
                ratio = (bmi - lo) / (hi - lo)
                return a_start + ratio * (a_end - a_start)
        return 90.0

    def _draw_annular_sector(self, cv, cx, cy, r_in, r_out, start_deg, end_deg, fill):
        """Draw a smooth, crisp colored arc wedge using polygon vertices."""
        steps = max(8, int(abs(start_deg - end_deg) / 2))
        outer_pts = []
        inner_pts = []
        for i in range(steps + 1):
            deg = start_deg + (end_deg - start_deg) * (i / steps)
            rad = math.radians(deg)
            outer_pts.extend([cx + r_out * math.cos(rad), cy - r_out * math.sin(rad)])
            inner_pts.insert(0, cy - r_in * math.sin(rad))
            inner_pts.insert(0, cx + r_in * math.cos(rad))
        cv.create_polygon(outer_pts + inner_pts, fill=fill, outline="")

    def _draw_outlined_text(self, cv, x, y, text, font, angle=0):
        """Draw black text with a 1px white halo so tick numbers pop cleanly over colors."""
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            cv.create_text(x + dx, y + dy, text=text, font=font, fill="#FFFFFF", angle=angle)
        cv.create_text(x, y, text=text, font=font, fill="#000000", angle=angle)

    def _draw_gauge(self, bmi):
        cv = self.gauge_canvas
        cv.delete("all")

        cx, cy = 205, 196
        r_out = 142
        r_in = 88

        # 1. Colored Gauge Segments
        for _lo, _hi, a_start, a_end, color in GAUGE_SEGMENTS:
            self._draw_annular_sector(cv, cx, cy, r_in, r_out, a_start, a_end, color)

        # 2. Boundary Tick Numbers (16, 17, 18.5, 25, 30, 35, 40)
        r_tick = 119
        for text, deg, size in TICK_MARKS:
            rad = math.radians(deg)
            tx = cx + r_tick * math.cos(rad)
            ty = cy - r_tick * math.sin(rad)
            self._draw_outlined_text(cv, tx, ty, text, ("Arial", size, "bold"), angle=deg - 90)

        # 3. Outer Category Labels (Underweight, Normal, Overweight, Obesity)
        r_lbl = 156
        for text, deg in OUTER_LABELS:
            rad = math.radians(deg)
            lx = cx + r_lbl * math.cos(rad)
            ly = cy - r_lbl * math.sin(rad)
            cv.create_text(
                lx, ly, text=text, font=("Arial", 11), fill=COLORS["text_dark"], angle=deg - 90
            )

        # 4. Needle Shaft (drawn behind center BMI value for readability)
        angle_deg = self._bmi_to_angle(bmi)
        rad = math.radians(angle_deg)
        tip_r = r_in - 3
        shaft_end_r = tip_r - 14

        x_shaft = cx + shaft_end_r * math.cos(rad)
        y_shaft = cy - shaft_end_r * math.sin(rad)
        cv.create_line(cx, cy, x_shaft, y_shaft, fill=COLORS["needle_shaft"], width=2)

        # 5. Center BMI Value
        cv.create_text(
            cx,
            cy - 36,
            text=f"BMI = {bmi:.1f}",
            font=("Arial", 21, "bold"),
            fill=COLORS["text_dark"],
        )

        # 6. Crisp Black Arrowhead + Gray Pivot Dot
        x_tip = cx + tip_r * math.cos(rad)
        y_tip = cy - tip_r * math.sin(rad)
        perp = rad + math.pi / 2.0
        half_w = 7
        base_r = tip_r - 18
        bx = cx + base_r * math.cos(rad)
        by = cy - base_r * math.sin(rad)

        cv.create_polygon(
            x_tip, y_tip,
            bx + half_w * math.cos(perp), by - half_w * math.sin(perp),
            bx - half_w * math.cos(perp), by + half_w * math.sin(perp),
            fill="#000000",
            outline="#000000",
        )
        cv.create_oval(
            cx - 5, cy - 5, cx + 5, cy + 5,
            fill=COLORS["needle_pivot"],
            outline=COLORS["needle_pivot"],
        )

    def calculate_bmi(self):
        try:
            age, height_m, weight_kg = self._get_metric_values()
        except ValueError as err:
            messagebox.showwarning("Invalid Input", str(err))
            return

        bmi = weight_kg / (height_m ** 2)
        bmi_prime = bmi / 25.0
        ponderal = weight_kg / (height_m ** 3)
        category, cat_color = self._classify_bmi(bmi)

        min_w_kg = 18.5 * (height_m ** 2)
        max_w_kg = 25.0 * (height_m ** 2)

        if self.active_tab == "US":
            min_w_lbs = min_w_kg / 0.45359237
            max_w_lbs = max_w_kg / 0.45359237
            healthy_w_str = f"{fmt_num(min_w_lbs)} lbs - {fmt_num(max_w_lbs)} lbs"
        else:
            healthy_w_str = f"{fmt_num(min_w_kg)} kg - {fmt_num(max_w_kg)} kg"

        # Update Headline
        self.bmi_main_lbl.config(text=f"BMI = {bmi:.1f} kg/m\u00b2")
        self.category_lbl.config(text=category, fg=cat_color)

        # Redraw Semi-Circular Gauge
        self._draw_gauge(bmi)

        # Update Bullet Points
        lines = [
            f"\u2022  Healthy BMI range: 18.5 kg/m\u00b2 - 25 kg/m\u00b2",
            f"\u2022  Healthy weight for the height: {healthy_w_str}",
            f"\u2022  BMI Prime: {fmt_num(bmi_prime, 2)}",
            f"\u2022  Ponderal Index: {ponderal:.1f} kg/m\u00b3",
        ]
        for lbl, text in zip(self.stat_labels, lines):
            lbl.config(text=text)

        self.last_report_text = (
            f"BMI Calculator Report\n"
            f"---------------------\n"
            f"Age: {int(age)} | Gender: {self.gender_var.get()}\n"
            f"BMI: {bmi:.1f} kg/m² ({category})\n"
            + "\n".join(lines)
            + "\n"
        )

    def clear_inputs(self):
        self.age_entry.set("")
        if self.active_tab == "Metric":
            self.h_cm_entry.set("")
            self.w_kg_entry.set("")
        elif self.active_tab == "US":
            self.h_ft_entry.set("")
            self.h_in_entry.set("")
            self.w_lbs_entry.set("")
        else:
            self.h_other_entry.set("")
            self.w_other_entry.set("")

    def save_result(self):
        if not self.last_report_text:
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt")],
            initialfile="bmi_result.txt",
            title="Save BMI Result",
        )
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(self.last_report_text)
            messagebox.showinfo("Saved", f"BMI result saved to:\n{file_path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = BMICalculatorApp(root)
    root.mainloop()
    