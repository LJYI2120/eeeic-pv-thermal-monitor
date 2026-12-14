from __future__ import annotations

import math
import os
import json
import time
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk

from . import __version__
from .logger import ExperimentLogger, RunMetadata, default_records_dir
from .model import Sample
from .serial_source import DeviceEvent, SerialError, SerialSource, available_ports
from .simulation import DemoGenerator


COLORS = {
    "navy": "#17365D",
    "navy_hover": "#28557F",
    "teal": "#2E8B84",
    "teal_light": "#E5F4F2",
    "orange": "#D88A35",
    "blue": "#4B79B8",
    "red": "#B5473B",
    "green": "#2E7D5B",
    "bg": "#F4F7FB",
    "panel": "#FFFFFF",
    "sidebar": "#FFFFFF",
    "soft_blue": "#EEF4FA",
    "soft_teal": "#EDF8F6",
    "soft_red": "#FCEFED",
    "border": "#DEE7F0",
    "text": "#1E2A36",
    "muted": "#6B7A8C",
}

UI_FONT = "Noto Sans SC"
NUM_FONT = "Bahnschrift SemiBold"
SYSTEM_TITLE = "清洗水梯级利用与水凝胶—低温相变材料耦合的光伏组件除尘控温系统"


class TrendChart(tk.Canvas):
    def __init__(self, master, *, title: str, unit: str, colors: tuple[str, str]):
        super().__init__(
            master,
            background=COLORS["panel"],
            highlightthickness=0,
            height=210,
        )
        self.title = title
        self.unit = unit
        self.colors = colors
        self.x_values: list[float] = []
        self.series: tuple[list[float], list[float]] = ([], [])
        self.bind("<Configure>", lambda _event: self.redraw())

    def set_data(
        self,
        x_values: list[float],
        first: list[float],
        second: list[float],
    ):
        self.x_values = list(x_values)
        self.series = (list(first), list(second))
        self.redraw()

    def redraw(self):
        self.delete("all")
        width = max(self.winfo_width(), 500)
        height = max(self.winfo_height(), 280)
        left, right, top, bottom = 58, 24, 58, 42
        plot_w = width - left - right
        plot_h = height - top - bottom

        self.create_text(
            20,
            20,
            anchor="w",
            text=self.title,
            fill=COLORS["text"],
            font=(UI_FONT, 14, "bold"),
        )
        self.create_line(
            width - 280,
            24,
            width - 260,
            24,
            fill=self.colors[0],
            width=3,
        )
        self.create_text(
            width - 252,
            24,
            anchor="w",
            text="裸组件",
            fill=COLORS["muted"],
            font=(UI_FONT, 10),
        )
        self.create_line(
            width - 160,
            24,
            width - 140,
            24,
            fill=self.colors[1],
            width=3,
        )
        self.create_text(
            width - 132,
            24,
            anchor="w",
            text="复合组件",
            fill=COLORS["muted"],
            font=(UI_FONT, 10),
        )

        for i in range(6):
            y = top + plot_h * i / 5
            self.create_line(left, y, left + plot_w, y, fill="#E8EDF1")
        for i in range(7):
            x = left + plot_w * i / 6
            self.create_line(x, top, x, top + plot_h, fill="#EFF2F5")

        all_values = self.series[0] + self.series[1]
        if not all_values:
            lower, upper = 0.0, 1.0
        else:
            minimum = min(all_values)
            maximum = max(all_values)
            span = max(maximum - minimum, 1.0)
            lower = math.floor((minimum - span * 0.12) * 2) / 2
            upper = math.ceil((maximum + span * 0.12) * 2) / 2

        for i in range(6):
            ratio = i / 5
            y = top + plot_h * ratio
            value = upper - (upper - lower) * ratio
            self.create_text(
                left - 10,
                y,
                anchor="e",
                text=f"{value:.1f}",
                fill=COLORS["muted"],
                font=(NUM_FONT, 10),
            )
        self.create_text(
            14,
            top + plot_h / 2,
            angle=90,
            text=self.unit,
            fill=COLORS["muted"],
            font=(UI_FONT, 10),
        )

        self.create_line(
            left,
            top + plot_h,
            left + plot_w,
            top + plot_h,
            fill=COLORS["border"],
            width=1,
        )
        self.create_line(
            left,
            top,
            left,
            top + plot_h,
            fill=COLORS["border"],
            width=1,
        )

        if len(self.x_values) < 2:
            self.create_text(
                left + plot_w / 2,
                top + plot_h / 2,
                text="等待实验数据…",
                fill=COLORS["muted"],
                font=(UI_FONT, 13),
            )
            return

        x_min, x_max = self.x_values[0], self.x_values[-1]
        if x_max <= x_min:
            x_max = x_min + 1.0

        def point(index: int, value: float) -> tuple[float, float]:
            x = left + (self.x_values[index] - x_min) / (x_max - x_min) * plot_w
            y = top + (upper - value) / max(upper - lower, 0.001) * plot_h
            return x, y

        for series_index, values in enumerate(self.series):
            points: list[float] = []
            for idx, value in enumerate(values):
                points.extend(point(idx, value))
            if len(points) >= 4:
                self.create_line(
                    *points,
                    fill=self.colors[series_index],
                    width=2.5,
                    smooth=False,
                )
                last_x, last_y = points[-2], points[-1]
                self.create_oval(
                    last_x - 3,
                    last_y - 3,
                    last_x + 3,
                    last_y + 3,
                    fill=self.colors[series_index],
                    outline="white",
                )

        for i in range(6):
            ratio = i / 5
            x = left + plot_w * ratio
            value = x_min + (x_max - x_min) * ratio
            self.create_text(
                x,
                top + plot_h + 16,
                text=f"{value:.0f}s",
                fill=COLORS["muted"],
                font=(NUM_FONT, 9),
            )


class KpiCard(tk.Frame):
    def __init__(self, master, title: str, value: str, suffix: str, accent: str):
        super().__init__(
            master,
            background=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.accent = accent
        tk.Frame(self, bg=accent, height=4).pack(fill="x")
        tk.Label(
            self,
            text=title,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=(UI_FONT, 10),
        ).pack(anchor="w", padx=10, pady=(7, 0))
        row = tk.Frame(self, bg=COLORS["panel"])
        row.pack(fill="x", padx=10, pady=(0, 7))
        self.value = tk.Label(
            row,
            text=value,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=(NUM_FONT, 25),
        )
        self.value.pack(side="left")
        tk.Label(
            row,
            text=suffix,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=(UI_FONT, 10),
        ).pack(side="left", padx=(5, 0), pady=(8, 0))

    def set(self, value: str):
        self.value.configure(text=value)


class MonitorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{SYSTEM_TITLE} v{__version__}")
        self.root.geometry("1500x920+20+15")
        self.root.minsize(1240, 760)
        self.root.configure(bg=COLORS["bg"])
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.records_dir = default_records_dir()
        self.settings_path = self.records_dir / "gui_settings.json"
        self.thresholds = {
            "high_temp_c": 70.0,
            "auto_temp_c": 58.0,
            "low_gel_g": 330.0,
            "alarm_gel_g": 260.0,
            "low_tank_pct": 10.0,
            "high_filter_dp_kpa": 6.0,
            "high_turbidity_ntu": 20.0,
            "low_transmittance_pct": 86.0,
        }
        self._load_settings()
        self.recorder = ExperimentLogger(self.records_dir)
        self.generator = DemoGenerator()
        self.serial_source: SerialSource | None = None
        self.running = False
        self.paused = False
        self.start_monotonic = 0.0
        self.paused_total = 0.0
        self.paused_at = 0.0
        self.tick_job: str | None = None
        self.sample_index = 0
        self.elapsed_values: list[float] = []
        self.base_temp_values: list[float] = []
        self.test_temp_values: list[float] = []
        self.base_power_values: list[float] = []
        self.test_power_values: list[float] = []
        self.active_alarms: set[str] = set()
        self.last_sample: Sample | None = None
        self.summary_on_stop = True
        self.last_auto_spray_at = 0.0
        self.last_hardware_sample_at = 0.0
        self.hardware_timeout_reported = False
        self.device_online = False

        self._configure_style()
        self._build_header()
        self._build_layout()
        self._refresh_ports()
        self._log_event("应用已启动。可监测喷水、回收、凝胶、透光率和PCM温度等水路数据。")
        self._set_status("待机", COLORS["muted"])

    def _configure_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.root.option_add("*Font", "{Noto Sans SC} 11")
        style.configure(
            "TCombobox",
            padding=6,
            fieldbackground="white",
            background="white",
            bordercolor=COLORS["border"],
            arrowcolor=COLORS["navy"],
        )
        style.configure(
            "Treeview",
            rowheight=28,
            font=(UI_FONT, 10),
            background="white",
            fieldbackground="white",
            bordercolor=COLORS["border"],
        )
        style.configure(
            "Treeview.Heading",
            font=(UI_FONT, 10, "bold"),
            foreground=COLORS["navy"],
            background="#EAF0F5",
        )
        style.map("Treeview", background=[("selected", "#DDF3F0")])
        style.configure(
            "TNotebook",
            background=COLORS["panel"],
            borderwidth=0,
        )
        style.configure(
            "TNotebook.Tab",
            padding=(18, 8),
            font=(UI_FONT, 10, "bold"),
        )

    def _load_settings(self):
        try:
            payload = json.loads(self.settings_path.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                for key, value in payload.items():
                    if key in self.thresholds:
                        self.thresholds[key] = float(value)
        except (FileNotFoundError, ValueError, TypeError, OSError):
            pass

    def _save_settings(self):
        try:
            self.records_dir.mkdir(parents=True, exist_ok=True)
            self.settings_path.write_text(
                json.dumps(self.thresholds, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return True
        except OSError as exc:
            messagebox.showerror("参数保存失败", str(exc))
            return False

    def show_settings(self):
        existing = getattr(self, "settings_window", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus_force()
            return
        window = tk.Toplevel(self.root)
        self.settings_window = window
        window.title("监测与控制参数")
        window.geometry("520x610")
        window.resizable(False, False)
        window.configure(bg=COLORS["panel"])
        window.transient(self.root)
        window.grab_set()

        tk.Label(
            window,
            text="监测与控制参数",
            bg=COLORS["panel"],
            fg=COLORS["navy"],
            font=(UI_FONT, 17, "bold"),
        ).pack(anchor="w", padx=26, pady=(22, 4))
        tk.Label(
            window,
            text="修改后点击“保存参数”，设置将用于上位机报警和自动补湿判断。",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=(UI_FONT, 10),
        ).pack(anchor="w", padx=26, pady=(0, 14))

        labels = {
            "high_temp_c": ("组件高温报警", "°C"),
            "auto_temp_c": ("自动补湿温度", "°C"),
            "low_gel_g": ("凝胶自动补湿质量", "g"),
            "alarm_gel_g": ("凝胶缺水报警质量", "g"),
            "low_tank_pct": ("水箱低液位报警", "%"),
            "high_filter_dp_kpa": ("过滤压差报警", "kPa"),
            "high_turbidity_ntu": ("回收水浑浊报警", "NTU"),
            "low_transmittance_pct": ("自动补湿透光率", "%"),
        }
        vars_map = {}
        form = tk.Frame(window, bg=COLORS["panel"])
        form.pack(fill="x", padx=26)
        for row, (key, (title, unit)) in enumerate(labels.items()):
            tk.Label(
                form,
                text=title,
                bg=COLORS["panel"],
                fg=COLORS["text"],
                font=(UI_FONT, 10),
            ).grid(row=row, column=0, sticky="w", pady=7)
            var = tk.StringVar(value=f"{self.thresholds[key]:g}")
            vars_map[key] = var
            tk.Entry(
                form,
                textvariable=var,
                width=10,
                relief="solid",
                bd=1,
                bg="#F7FAFC",
                fg=COLORS["text"],
                font=(NUM_FONT, 11),
                justify="center",
            ).grid(row=row, column=1, padx=(20, 5), pady=6, ipady=5)
            tk.Label(
                form,
                text=unit,
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                font=(UI_FONT, 9),
            ).grid(row=row, column=2, sticky="w")

        def save_and_close():
            updated = {}
            for key, var in vars_map.items():
                try:
                    value = float(var.get())
                except ValueError:
                    messagebox.showerror("参数格式错误", f"{labels[key][0]}必须是数字。", parent=window)
                    return
                updated[key] = value
            if updated["alarm_gel_g"] >= updated["low_gel_g"]:
                messagebox.showerror(
                    "参数范围错误",
                    "凝胶缺水报警质量应小于自动补湿质量。",
                    parent=window,
                )
                return
            self.thresholds.update(updated)
            if self._save_settings():
                self._log_event("监测与控制参数已更新。")
                window.destroy()

        button_row = tk.Frame(window, bg=COLORS["panel"])
        button_row.pack(fill="x", padx=26, pady=(18, 0))
        tk.Button(
            button_row,
            text="恢复默认",
            command=lambda: self._restore_default_settings(vars_map, labels),
            bg=COLORS["soft_blue"],
            fg=COLORS["navy"],
            relief="flat",
            font=(UI_FONT, 10),
            padx=18,
            pady=8,
        ).pack(side="left")
        tk.Button(
            button_row,
            text="保存参数",
            command=save_and_close,
            bg=COLORS["teal"],
            fg="white",
            relief="flat",
            font=(UI_FONT, 10, "bold"),
            padx=22,
            pady=8,
        ).pack(side="right")

    def _restore_default_settings(self, vars_map, labels):
        defaults = {
            "high_temp_c": 70.0,
            "auto_temp_c": 58.0,
            "low_gel_g": 330.0,
            "alarm_gel_g": 260.0,
            "low_tank_pct": 10.0,
            "high_filter_dp_kpa": 6.0,
            "high_turbidity_ntu": 20.0,
            "low_transmittance_pct": 86.0,
        }
        for key, value in defaults.items():
            vars_map[key].set(f"{value:g}")

    def _build_header(self):
        header = tk.Frame(
            self.root,
            bg=COLORS["panel"],
            height=86,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(header, bg=COLORS["teal"], width=6).pack(side="left", fill="y")
        left = tk.Frame(header, bg=COLORS["panel"])
        left.pack(side="left", padx=22, pady=10)
        tk.Label(
            left,
            text=SYSTEM_TITLE,
            bg=COLORS["panel"],
            fg=COLORS["navy"],
            font=(UI_FONT, 18, "bold"),
        ).pack(anchor="w")
        tk.Label(
            left,
            text="水凝胶定量补湿 · 低温PCM削峰 · 水—热—电协同监测",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=(UI_FONT, 10),
        ).pack(anchor="w", pady=(3, 0))

        right = tk.Frame(header, bg=COLORS["panel"])
        right.pack(side="right", padx=24)
        self.mode_badge = tk.Label(
            right,
            text="仿真数据",
            bg=COLORS["teal"],
            fg="white",
            font=(UI_FONT, 10, "bold"),
            padx=12,
            pady=6,
        )
        self.mode_badge.pack(side="left", padx=8)
        self.clock_label = tk.Label(
            right,
            text="",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=(NUM_FONT, 10),
        )
        self.clock_label.pack(side="left", padx=8)

    def _build_layout(self):
        body = tk.Frame(self.root, bg=COLORS["bg"])
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self.sidebar = tk.Frame(
            body,
            bg=COLORS["sidebar"],
            width=304,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.content = tk.Frame(body, bg=COLORS["bg"])
        self.content.grid(row=0, column=1, sticky="nsew", padx=18, pady=14)

        self._build_sidebar()
        self._build_content()

    def _sidebar_label(self, text: str) -> tk.Label:
        return tk.Label(
            self.sidebar,
            text=text,
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            font=(UI_FONT, 10),
            anchor="w",
        )

    def _build_sidebar(self):
        pad = {"padx": 20}
        tk.Label(
            self.sidebar,
            text="实验控制",
            bg=COLORS["sidebar"],
            fg=COLORS["navy"],
            font=(UI_FONT, 16, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(18, 10), **pad)

        self._sidebar_label("数据来源").pack(fill="x", **pad)
        self.source_var = tk.StringVar(value="仿真演示")
        self._last_source = "仿真演示"
        self.source_combo = ttk.Combobox(
            self.sidebar,
            textvariable=self.source_var,
            values=("仿真演示", "串口硬件"),
            state="readonly",
        )
        self.source_combo.pack(fill="x", pady=(3, 6), **pad)
        self.source_combo.bind("<<ComboboxSelected>>", self._on_source_change)

        self._sidebar_label("实验组别").pack(fill="x", **pad)
        self.experiment_var = tk.StringVar(value="回用+PCM+按需控制")
        ttk.Combobox(
            self.sidebar,
            textvariable=self.experiment_var,
            values=(
                "裸组件对照",
                "直接喷水",
                "凝胶补湿",
                "清洗水回用",
                "回用+PCM",
                "回用+PCM+按需控制",
            ),
            state="readonly",
        ).pack(fill="x", pady=(3, 6), **pad)

        self._sidebar_label("样品编号").pack(fill="x", **pad)
        self.sample_var = tk.StringVar(
            value=f"PV-{datetime.now().strftime('%Y%m%d-%H%M')}"
        )
        tk.Entry(
            self.sidebar,
            textvariable=self.sample_var,
            relief="flat",
            bg="#F5F8FC",
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
        ).pack(fill="x", ipady=7, pady=(3, 7), **pad)

        self.operator_var = tk.StringVar(value="参赛团队")

        self._sidebar_label("串口").pack(fill="x", **pad)
        port_row = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        port_row.pack(fill="x", pady=(3, 6), **pad)
        self.port_var = tk.StringVar(value="")
        self.port_combo = ttk.Combobox(
            port_row,
            textvariable=self.port_var,
            state="disabled",
            width=13,
        )
        self.port_combo.pack(side="left", fill="x", expand=True)
        tk.Button(
            port_row,
            text="扫描",
            command=self._refresh_ports,
            bg=COLORS["soft_blue"],
            fg=COLORS["navy"],
            activebackground="#E2ECF7",
            activeforeground=COLORS["navy"],
            relief="flat",
            cursor="hand2",
            padx=9,
        ).pack(side="left", padx=(6, 0))

        self._sidebar_label("采样间隔（秒）").pack(fill="x", **pad)
        self.interval_var = tk.StringVar(value="1.0")
        interval = ttk.Combobox(
            self.sidebar,
            textvariable=self.interval_var,
            values=("0.2", "0.5", "1.0", "2.0", "5.0"),
            state="readonly",
        )
        interval.pack(fill="x", pady=(3, 6), **pad)

        water_settings = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        water_settings.pack(fill="x", padx=20, pady=(0, 4))
        tk.Label(
            water_settings,
            text="补湿mL",
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            font=(UI_FONT, 10),
        ).pack(side="left")
        self.dose_var = tk.StringVar(value="30")
        tk.Entry(
            water_settings,
            textvariable=self.dose_var,
            width=5,
            relief="flat",
            bg="#F5F8FC",
            fg=COLORS["text"],
        ).pack(side="left", padx=(3, 8), ipady=3)
        tk.Label(
            water_settings,
            text="间隔s",
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            font=(UI_FONT, 10),
        ).pack(side="left")
        self.replenish_interval_var = tk.StringVar(value="60")
        tk.Entry(
            water_settings,
            textvariable=self.replenish_interval_var,
            width=5,
            relief="flat",
            bg="#F5F8FC",
            fg=COLORS["text"],
        ).pack(side="left", padx=(3, 0), ipady=3)

        self.auto_replenish_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            self.sidebar,
            text="按温度与凝胶质量自动补湿",
            variable=self.auto_replenish_var,
            command=self._on_auto_toggle,
            bg=COLORS["sidebar"],
            fg=COLORS["text"],
            activebackground=COLORS["sidebar"],
            activeforeground=COLORS["text"],
            selectcolor=COLORS["teal_light"],
            font=(UI_FONT, 10),
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 3))
        water_action_row = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        water_action_row.pack(fill="x", padx=20, pady=(0, 6))
        self.spray_now_button = tk.Button(
            water_action_row,
            text="立即清洗 / 补湿",
            command=lambda: self.trigger_spray(manual=True),
            state="disabled",
            bg=COLORS["soft_blue"],
            fg=COLORS["navy"],
            disabledforeground=COLORS["muted"],
            activebackground="#E1ECF7",
            activeforeground=COLORS["navy"],
            relief="flat",
            cursor="hand2",
        )
        self.spray_now_button.pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 3))
        self.stop_pump_button = tk.Button(
            water_action_row,
            text="紧急停泵",
            command=self.emergency_stop,
            state="disabled",
            bg=COLORS["soft_red"],
            fg=COLORS["red"],
            disabledforeground=COLORS["muted"],
            activebackground="#F7DDD9",
            activeforeground=COLORS["red"],
            relief="flat",
            cursor="hand2",
        )
        self.stop_pump_button.pack(side="left", fill="x", expand=True, ipady=4, padx=(3, 0))

        self.start_button = tk.Button(
            self.sidebar,
            text="开始实验",
            command=self.start_run,
            bg=COLORS["teal"],
            fg="white",
            disabledforeground="#E6F4F2",
            activebackground="#26766F",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            font=(UI_FONT, 12, "bold"),
        )
        self.start_button.pack(fill="x", ipady=7, pady=(0, 6), **pad)

        action_row = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        action_row.pack(fill="x", padx=20)
        self.pause_button = tk.Button(
            action_row,
            text="暂停",
            command=self.toggle_pause,
            state="disabled",
            bg=COLORS["soft_blue"],
            fg=COLORS["navy"],
            disabledforeground=COLORS["muted"],
            activebackground="#E1ECF7",
            activeforeground=COLORS["navy"],
            relief="flat",
            cursor="hand2",
        )
        self.pause_button.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 4))
        self.stop_button = tk.Button(
            action_row,
            text="停止并记录",
            command=self.stop_run,
            state="disabled",
            bg=COLORS["soft_red"],
            fg=COLORS["red"],
            disabledforeground=COLORS["muted"],
            activebackground="#F7DDD9",
            activeforeground=COLORS["red"],
            relief="flat",
            cursor="hand2",
        )
        self.stop_button.pack(side="left", fill="x", expand=True, ipady=7, padx=(4, 0))

        tk.Frame(self.sidebar, bg=COLORS["border"], height=1).pack(fill="x", padx=20, pady=10)
        self.run_state = tk.Label(
            self.sidebar,
            text="● 待机",
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            font=(UI_FONT, 11, "bold"),
            anchor="w",
        )
        self.run_state.pack(fill="x", padx=20)
        self.run_detail = tk.Label(
            self.sidebar,
            text="尚未开始记录",
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            font=(UI_FONT, 10),
            anchor="w",
            justify="left",
        )
        self.run_detail.pack(fill="x", padx=20, pady=(2, 7))
        utility_row = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        utility_row.pack(fill="x", padx=20, pady=(0, 6))
        tk.Button(
            utility_row,
            text="记录",
            command=self.open_records_dir,
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            activebackground=COLORS["soft_blue"],
            activeforeground=COLORS["navy"],
            relief="flat",
            cursor="hand2",
            anchor="center",
        ).pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 2))
        tk.Button(
            utility_row,
            text="协议",
            command=self.show_protocol,
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            activebackground=COLORS["soft_blue"],
            activeforeground=COLORS["navy"],
            relief="flat",
            cursor="hand2",
            anchor="center",
        ).pack(side="left", fill="x", expand=True, ipady=4, padx=(2, 2))
        tk.Button(
            utility_row,
            text="设置",
            command=self.show_settings,
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            activebackground=COLORS["soft_blue"],
            activeforeground=COLORS["navy"],
            relief="flat",
            cursor="hand2",
            anchor="center",
        ).pack(side="left", fill="x", expand=True, ipady=4, padx=(2, 2))
        tk.Button(
            utility_row,
            text="关于",
            command=self.show_about,
            bg=COLORS["sidebar"],
            fg=COLORS["muted"],
            activebackground=COLORS["soft_blue"],
            activeforeground=COLORS["navy"],
            relief="flat",
            cursor="hand2",
            anchor="center",
        ).pack(side="left", fill="x", expand=True, ipady=4, padx=(2, 0))
    def _build_content(self):
        title_row = tk.Frame(self.content, bg=COLORS["bg"])
        title_row.pack(fill="x", pady=(0, 10))
        tk.Label(
            title_row,
            text="实时监测",
            bg=COLORS["bg"],
            fg=COLORS["text"],
            font=(UI_FONT, 18, "bold"),
        ).pack(side="left")
        self.status_label = tk.Label(
            title_row,
            text="待机",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=(UI_FONT, 11, "bold"),
        )
        self.status_label.pack(side="right")
        self.device_status_label = tk.Label(
            title_row,
            text="● 仿真模式",
            bg=COLORS["bg"],
            fg=COLORS["teal"],
            font=(UI_FONT, 10),
        )
        self.device_status_label.pack(side="right", padx=(0, 14))

        kpi_grid = tk.Frame(self.content, bg=COLORS["bg"])
        kpi_grid.pack(fill="x")
        for col in range(3):
            kpi_grid.grid_columnconfigure(col, weight=1, uniform="kpi")
        self.kpi_base = KpiCard(kpi_grid, "裸组件温度", "--", "°C", COLORS["orange"])
        self.kpi_test = KpiCard(kpi_grid, "复合组件温度", "--", "°C", COLORS["teal"])
        self.kpi_delta = KpiCard(kpi_grid, "实时温降", "--", "K", COLORS["blue"])
        self.kpi_gain = KpiCard(kpi_grid, "发电增益", "--", "%", COLORS["green"])
        self.kpi_irradiance = KpiCard(kpi_grid, "辐照度", "--", "W/m²", "#C99B22")
        self.kpi_water = KpiCard(kpi_grid, "累计补水", "--", "mL", "#7C4D9E")
        cards = (
            self.kpi_base,
            self.kpi_test,
            self.kpi_delta,
            self.kpi_gain,
            self.kpi_irradiance,
            self.kpi_water,
        )
        for idx, card in enumerate(cards):
            card.grid(
                row=idx // 3,
                column=idx % 3,
                sticky="nsew",
                padx=(0 if idx % 3 == 0 else 5, 0 if idx % 3 == 2 else 5),
                pady=(0 if idx < 3 else 6, 0),
            )

        water_strip = tk.Frame(
            self.content,
            bg=COLORS["soft_teal"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        water_strip.pack(fill="x", pady=(8, 0))
        for col in range(4):
            water_strip.grid_columnconfigure(col, weight=1, uniform="water")
        self.water_metrics = {}
        metric_specs = [
            ("water_tank", "水箱"),
            ("gel_mass", "凝胶质量"),
            ("flow", "瞬时流量"),
            ("recovery", "水回收率"),
            ("turbidity", "浊度"),
            ("filter_dp", "过滤压差"),
            ("pump", "泵功率"),
            ("transmittance", "玻璃透光率"),
        ]
        for idx, (key, title) in enumerate(metric_specs):
            frame = tk.Frame(water_strip, bg=COLORS["soft_teal"])
            frame.grid(row=idx // 4, column=idx % 4, sticky="ew", padx=10, pady=4)
            tk.Label(
                frame,
                text=title,
                bg=COLORS["soft_teal"],
                fg=COLORS["muted"],
                font=(UI_FONT, 10),
            ).pack(side="left")
            value = tk.Label(
                frame,
                text="--",
                bg=COLORS["soft_teal"],
                fg=COLORS["navy"],
                font=(NUM_FONT, 11),
            )
            value.pack(side="right")
            self.water_metrics[key] = value

        chart_panel = tk.Frame(
            self.content,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        chart_panel.pack(fill="both", expand=True, pady=(10, 8))
        notebook = ttk.Notebook(chart_panel)
        notebook.pack(fill="both", expand=True, padx=8, pady=8)
        self.temp_chart = TrendChart(
            notebook,
            title="组件温度趋势",
            unit="温度 / °C",
            colors=(COLORS["orange"], COLORS["teal"]),
        )
        self.power_chart = TrendChart(
            notebook,
            title="输出功率趋势",
            unit="功率 / W",
            colors=("#B97828", COLORS["blue"]),
        )
        notebook.add(self.temp_chart, text="温度对比")
        notebook.add(self.power_chart, text="发电功率")

        bottom = tk.Frame(self.content, bg=COLORS["bg"])
        bottom.pack(fill="both", expand=False)
        bottom.grid_columnconfigure(0, weight=3)
        bottom.grid_columnconfigure(1, weight=2)

        table_panel = tk.Frame(
            bottom,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        table_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Label(
            table_panel,
            text="最近采样",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=(UI_FONT, 13, "bold"),
            anchor="w",
        ).pack(fill="x", padx=12, pady=(9, 5))
        columns = ("time", "delta", "gain", "water", "recovery", "trans")
        headings = ("时间", "温降", "增益", "累计补水", "回收率", "透光率")
        self.table = ttk.Treeview(
            table_panel,
            columns=columns,
            show="headings",
            height=4,
        )
        widths = (70, 62, 62, 80, 72, 72)
        for column, heading, width in zip(columns, headings, widths):
            self.table.heading(column, text=heading)
            self.table.column(column, width=width, anchor="center")
        self.table.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        event_panel = tk.Frame(
            bottom,
            bg=COLORS["panel"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        event_panel.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        tk.Label(
            event_panel,
            text="运行记录与报警",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=(UI_FONT, 13, "bold"),
            anchor="w",
        ).pack(fill="x", padx=12, pady=(9, 5))
        self.event_text = tk.Text(
            event_panel,
            height=4,
            wrap="word",
            relief="flat",
            bg="#F8FBFD",
            fg=COLORS["text"],
            font=(UI_FONT, 10),
            padx=10,
            pady=8,
            state="disabled",
        )
        self.event_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _refresh_ports(self):
        ports = available_ports()
        self.port_combo.configure(values=ports)
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])
        if self.source_var.get() == "串口硬件":
            self._log_event(
                f"扫描到串口：{', '.join(ports) if ports else '未发现可用串口'}"
            )

    def _on_source_change(self, _event=None):
        if self.running:
            self.source_var.set(self._last_source)
            messagebox.showwarning("运行中", "请先停止当前实验，再切换数据来源。")
            return
        self._last_source = self.source_var.get()
        hardware = self.source_var.get() == "串口硬件"
        self.port_combo.configure(state="readonly" if hardware else "disabled")
        self.mode_badge.configure(
            text="串口硬件" if hardware else "仿真数据",
            bg=COLORS["blue"] if hardware else COLORS["teal"],
        )
        self.device_status_label.configure(
            text="● 等待硬件数据" if hardware else "● 仿真模式",
            fg=COLORS["orange"] if hardware else COLORS["teal"],
        )
        self.device_online = False

    def _on_auto_toggle(self):
        if self.running and self.source_var.get() == "串口硬件" and self.serial_source:
            enabled = bool(self.auto_replenish_var.get())
            try:
                interval = max(10.0, float(self.replenish_interval_var.get()))
            except ValueError:
                interval = 60.0
            self.serial_source.send_json(
                {"cmd": "auto", "enabled": enabled, "interval_s": interval}
            )
        self._log_event(
            "自动补湿已启用。" if self.auto_replenish_var.get() else "自动补湿已关闭。"
        )

    def _current_elapsed(self) -> float:
        if not self.running:
            return 0.0
        if self.paused:
            return max(0.0, self.paused_at - self.start_monotonic - self.paused_total)
        return max(0.0, time.monotonic() - self.start_monotonic - self.paused_total)

    def start_run(self):
        if self.running:
            return
        experiment = self.experiment_var.get().strip()
        sample_name = self.sample_var.get().strip()
        if not sample_name:
            messagebox.showerror("信息不完整", "请填写样品编号。")
            return
        source_mode = self.source_var.get()
        if source_mode == "串口硬件" and not self.port_var.get():
            messagebox.showerror("串口未选择", "请选择串口，或切换到仿真演示模式。")
            return
        try:
            interval = max(0.2, float(self.interval_var.get()))
        except ValueError:
            interval = 1.0
            self.interval_var.set("1.0")

        self.elapsed_values.clear()
        self.base_temp_values.clear()
        self.test_temp_values.clear()
        self.base_power_values.clear()
        self.test_power_values.clear()
        self.table.delete(*self.table.get_children())
        self.sample_index = 0
        self.active_alarms.clear()
        self.last_sample = None
        self.paused = False
        self.paused_total = 0.0
        self.paused_at = 0.0
        self.start_monotonic = time.monotonic()
        self.last_auto_spray_at = 0.0
        self.last_hardware_sample_at = 0.0
        self.hardware_timeout_reported = False
        self.device_online = False
        self.running = True

        metadata = RunMetadata(
            experiment=experiment,
            operator=self.operator_var.get().strip() or "未填写",
            sample_name=sample_name,
            data_mode=source_mode,
            started_at=datetime.now().isoformat(timespec="seconds"),
            application_version=__version__,
        )
        try:
            path = self.recorder.start(metadata)
        except Exception as exc:
            self.running = False
            messagebox.showerror("记录文件创建失败", str(exc))
            return

        if source_mode == "串口硬件":
            self.serial_source = SerialSource(
                self.port_var.get(),
                baudrate=115200,
                timeout_s=1.0,
            )
            self.serial_source.start(experiment)
            self.last_hardware_sample_at = time.monotonic()
        else:
            self.serial_source = None
            self.generator = DemoGenerator(seed=int(time.time()))
            self.device_status_label.configure(text="● 仿真模式", fg=COLORS["teal"])

        self.start_button.configure(state="disabled")
        self.pause_button.configure(state="normal", text="暂停")
        self.stop_button.configure(state="normal")
        self.spray_now_button.configure(state="normal")
        self.stop_pump_button.configure(state="normal")
        self.source_combo.configure(state="disabled")
        self._set_status("运行中", COLORS["green"])
        self.run_state.configure(text="● 运行中", fg=COLORS["green"])
        self.run_detail.configure(text=f"记录：{path.name[:30]}")
        self._log_event(
            f"开始实验：{experiment}；来源：{source_mode}；样品：{sample_name}。",
        )
        self._schedule_tick(max(0.2, interval))

    def _schedule_tick(self, interval: float):
        if self.tick_job:
            try:
                self.root.after_cancel(self.tick_job)
            except tk.TclError:
                pass
        self.tick_job = self.root.after(int(interval * 1000), lambda: self._tick(interval))

    def _tick(self, interval: float):
        self.tick_job = None
        if not self.running:
            return
        if not self.paused:
            if self.source_var.get() == "串口硬件":
                self._poll_serial()
                if (
                    self.last_hardware_sample_at > 0
                    and time.monotonic() - self.last_hardware_sample_at > 3.5
                    and not self.hardware_timeout_reported
                ):
                    self.hardware_timeout_reported = True
                    self.device_online = False
                    self.device_status_label.configure(
                        text="● 数据超时", fg=COLORS["red"]
                    )
                    self._log_event("硬件数据超过3.5秒未更新，请检查串口和供电。", alarm=True)
            else:
                elapsed = self._current_elapsed()
                self._ingest(self.generator.next_sample(elapsed, self.experiment_var.get()))
        self._schedule_tick(interval)

    def _poll_serial(self):
        if not self.serial_source:
            return
        items = self.serial_source.poll()
        if not items:
            return
        errors = [item for item in items if isinstance(item, SerialError)]
        events = [item for item in items if isinstance(item, DeviceEvent)]
        samples = [item for item in items if isinstance(item, Sample)]
        for error in errors:
            self._log_event(error.message, alarm=True)
            if "串口" in error.message:
                self.device_status_label.configure(text="● 连接异常", fg=COLORS["red"])
        for event in events:
            self._handle_device_event(event)
        if samples:
            self.last_hardware_sample_at = time.monotonic()
            self.hardware_timeout_reported = False
            if not self.device_online:
                self.device_online = True
                self.device_status_label.configure(text="● 硬件在线", fg=COLORS["green"])
                if self.serial_source:
                    self.serial_source.send_json({"cmd": "auto", "enabled": False})
                    self._log_event("硬件已连接，自动补湿由上位机控制。")
            self._ingest(samples[-1])

    def _handle_device_event(self, event: DeviceEvent):
        payload = event.payload
        if event.kind == "hello":
            self.device_online = True
            self.device_status_label.configure(text="● 硬件在线", fg=COLORS["green"])
            self._log_event(str(payload.get("message", "控制器已就绪")))
        elif event.kind == "ack":
            cmd = payload.get("cmd", "command")
            if payload.get("ok", False):
                self._log_event(f"硬件确认命令：{cmd}。")
            else:
                self._log_event(
                    f"硬件拒绝命令：{cmd}；{payload.get('message', '')}", alarm=True
                )
        elif event.kind in {"interlock", "no_water", "pump_timeout", "parse_error", "error"}:
            self._log_event(
                f"硬件控制事件：{event.kind}；{payload.get('message', '')}",
                alarm=True,
            )
        elif event.kind == "dose_complete":
            self._log_event("单次定量补湿已完成。")

    def trigger_spray(self, *, manual: bool = False):
        if not self.running:
            if manual:
                messagebox.showwarning("尚未运行", "请先开始实验，再执行清洗或补湿。")
            return
        try:
            dose_ml = max(5.0, min(500.0, float(self.dose_var.get())))
        except ValueError:
            dose_ml = 30.0
            self.dose_var.set("30")

        if self.source_var.get() == "串口硬件":
            if manual and not messagebox.askyesno(
                "确认补湿",
                f"将向 {self.port_var.get()} 发送 {dose_ml:.0f} mL 补湿命令，是否继续？",
            ):
                return
            sent = bool(
                self.serial_source
                and self.serial_source.send_json(
                    {"cmd": "spray", "volume_ml": dose_ml}
                )
            )
            if sent:
                self._log_event(f"已发送补湿命令：{dose_ml:.0f} mL。")
            else:
                self._log_event("补湿命令发送失败，请检查串口连接。", alarm=True)
        else:
            actual = self.generator.request_spray(dose_ml)
            if actual > 0:
                self._log_event(
                    ("手动" if manual else "自动")
                    + f"清洗/补湿启动：设定 {dose_ml:.0f} mL，实际可用 {actual:.0f} mL。"
                )
            else:
                self._log_event("补湿失败：补水箱水量不足。", alarm=True)

    def emergency_stop(self):
        if not self.running:
            return
        if self.source_var.get() == "串口硬件" and self.serial_source:
            sent = self.serial_source.send_json({"cmd": "stop"})
            self._log_event(
                "紧急停止泵阀命令已发送。" if sent else "紧急停止命令发送失败。",
                alarm=True,
            )
        else:
            self.generator.emergency_stop()
            self._log_event("仿真补湿已紧急停止。", alarm=True)

    def _maybe_auto_replenish(self, sample: Sample):
        if not self.auto_replenish_var.get() or self.paused:
            return
        try:
            interval = max(10.0, float(self.replenish_interval_var.get()))
        except ValueError:
            interval = 60.0
            self.replenish_interval_var.set("60")
        low_gel = sample.gel_mass_g < self.thresholds["low_gel_g"]
        hot = sample.test_temp_c >= self.thresholds["auto_temp_c"]
        dirty = (
            sample.glass_transmittance_pct
            < self.thresholds["low_transmittance_pct"]
        )
        unsafe_water = (
            sample.filter_pressure_drop_kpa
            > self.thresholds["high_filter_dp_kpa"]
            or sample.turbidity_ntu > self.thresholds["high_turbidity_ntu"]
            or sample.water_tank_pct < self.thresholds["low_tank_pct"]
        )
        if unsafe_water:
            return
        if (
            (low_gel or hot or dirty)
            and sample.elapsed_s - self.last_auto_spray_at >= interval
        ):
            self.last_auto_spray_at = sample.elapsed_s
            self.trigger_spray(manual=False)

    def _ingest(self, sample: Sample):
        self.last_sample = sample
        self.sample_index += 1
        try:
            self.recorder.append(sample)
        except Exception as exc:
            self._log_event(f"数据写入失败：{exc}", alarm=True)
        self.elapsed_values.append(sample.elapsed_s)
        self.base_temp_values.append(sample.base_temp_c)
        self.test_temp_values.append(sample.test_temp_c)
        self.base_power_values.append(sample.base_power_w)
        self.test_power_values.append(sample.test_power_w)
        for series in (
            self.elapsed_values,
            self.base_temp_values,
            self.test_temp_values,
            self.base_power_values,
            self.test_power_values,
        ):
            if len(series) > 240:
                del series[: len(series) - 240]

        self.temp_chart.set_data(
            self.elapsed_values,
            self.base_temp_values,
            self.test_temp_values,
        )
        self.power_chart.set_data(
            self.elapsed_values,
            self.base_power_values,
            self.test_power_values,
        )
        self.kpi_base.set(f"{sample.base_temp_c:.1f}")
        self.kpi_test.set(f"{sample.test_temp_c:.1f}")
        self.kpi_delta.set(f"{sample.temp_reduction_k:.2f}")
        self.kpi_gain.set(f"{sample.power_gain_pct:.2f}")
        self.kpi_irradiance.set(f"{sample.irradiance_w_m2:.0f}")
        self.kpi_water.set(f"{sample.makeup_water_ml:.0f}")
        self.water_metrics["water_tank"].configure(text=f"{sample.water_tank_pct:.0f}%")
        self.water_metrics["gel_mass"].configure(text=f"{sample.gel_mass_g:.0f} g")
        self.water_metrics["flow"].configure(text=f"{sample.spray_flow_ml_min:.0f} mL/min")
        self.water_metrics["recovery"].configure(text=f"{sample.water_recovery_pct:.0f}%")
        self.water_metrics["turbidity"].configure(text=f"{sample.turbidity_ntu:.1f} NTU")
        self.water_metrics["filter_dp"].configure(
            text=f"{sample.filter_pressure_drop_kpa:.1f} kPa"
        )
        self.water_metrics["pump"].configure(text=f"{sample.pump_power_w:.1f} W")
        self.water_metrics["transmittance"].configure(
            text=f"{sample.glass_transmittance_pct:.1f}%"
        )
        self.table.insert(
            "",
            0,
            values=(
                sample.timestamp[11:19],
                f"{sample.temp_reduction_k:.2f}",
                f"{sample.power_gain_pct:.1f}%",
                f"{sample.makeup_water_ml:.0f} mL",
                f"{sample.water_recovery_pct:.0f}%",
                f"{sample.glass_transmittance_pct:.1f}%",
            ),
        )
        children = self.table.get_children()
        for item in children[18:]:
            self.table.delete(item)
        self.run_detail.configure(text=f"已记录 {self.recorder.sample_count} 组数据")
        self._evaluate_alarms(sample)
        self._maybe_auto_replenish(sample)

    def _evaluate_alarms(self, sample: Sample):
        checks = {
            "高温报警": (
                sample.test_temp_c > self.thresholds["high_temp_c"],
                f"复合组件温度 {sample.test_temp_c:.1f} °C 超过上限。",
            ),
            "负温降报警": (
                sample.temp_reduction_k < 0.0,
                f"复合组件温度高于裸组件 {abs(sample.temp_reduction_k):.2f} K。",
            ),
            "负发电增益报警": (
                sample.power_gain_pct < -5.0,
                f"发电增益 {sample.power_gain_pct:.2f}%，请检查遮挡或接线。",
            ),
            "凝胶缺水报警": (
                sample.gel_mass_g < self.thresholds["alarm_gel_g"],
                f"凝胶质量降至 {sample.gel_mass_g:.0f} g。",
            ),
            "过滤压差报警": (
                sample.filter_pressure_drop_kpa
                > self.thresholds["high_filter_dp_kpa"],
                f"过滤压差达到 {sample.filter_pressure_drop_kpa:.1f} kPa，请清洗或更换滤芯。",
            ),
            "水箱低液位报警": (
                sample.water_tank_pct < self.thresholds["low_tank_pct"],
                f"水箱液位仅 {sample.water_tank_pct:.0f}%，请立即补水。",
            ),
            "回收水浑浊报警": (
                sample.turbidity_ntu > self.thresholds["high_turbidity_ntu"],
                f"回收水浊度达到 {sample.turbidity_ntu:.1f} NTU，暂停回用于凝胶。",
            ),
        }
        for name, (active, detail) in checks.items():
            if active and name not in self.active_alarms:
                self.active_alarms.add(name)
                self._log_event(f"{name}：{detail}", alarm=True)
                self.recorder.add_alarm(name)
            if not active:
                self.active_alarms.discard(name)

    def toggle_pause(self):
        if not self.running:
            return
        if not self.paused:
            self.paused = True
            self.paused_at = time.monotonic()
            self.pause_button.configure(text="继续")
            self._set_status("已暂停", COLORS["orange"])
            self.run_state.configure(text="● 已暂停", fg=COLORS["orange"])
            self._log_event("实验已暂停，暂停期间不写入数据。")
        else:
            self.paused_total += time.monotonic() - self.paused_at
            self.paused = False
            self.pause_button.configure(text="暂停")
            self._set_status("运行中", COLORS["green"])
            self.run_state.configure(text="● 运行中", fg=COLORS["green"])
            self._log_event("实验继续运行。")

    def stop_run(self):
        if not self.running:
            return
        self.running = False
        self.paused = False
        if self.tick_job:
            try:
                self.root.after_cancel(self.tick_job)
            except tk.TclError:
                pass
            self.tick_job = None
        if self.serial_source:
            self.serial_source.stop()
            self.serial_source = None
        summary = self.recorder.close()
        self.start_button.configure(state="normal")
        self.pause_button.configure(state="disabled", text="暂停")
        self.stop_button.configure(state="disabled")
        self.spray_now_button.configure(state="disabled")
        self.stop_pump_button.configure(state="disabled")
        self.source_combo.configure(state="readonly")
        self._set_status("已停止", COLORS["muted"])
        self.device_online = False
        self.device_status_label.configure(text="● 设备已停止", fg=COLORS["muted"])
        self.run_state.configure(text="● 已停止", fg=COLORS["muted"])
        self.run_detail.configure(text=f"本次记录 {summary.sample_count if summary else 0} 组")
        if self.summary_on_stop and summary:
            messagebox.showinfo(
                "实验记录完成",
                f"采样数量：{summary.sample_count}\n"
                f"平均温降：{summary.average_temp_reduction_k:.2f} K\n"
                f"最大温降：{summary.max_temp_reduction_k:.2f} K\n"
                f"平均发电增益：{summary.average_power_gain_pct:.2f}%\n"
                f"累计补水：{summary.makeup_water_ml:.0f} mL\n"
                f"回收水量：{summary.recovered_water_ml:.0f} mL\n"
                f"水回收率：{summary.water_recovery_pct:.1f}%\n"
                f"最终凝胶质量：{summary.final_gel_mass_g:.0f} g\n\n"
                f"CSV：{self.recorder.csv_path}\n"
                f"摘要：{self.recorder.summary_path}",
            )

    def _set_status(self, text: str, color: str):
        self.status_label.configure(text=f"● {text}", fg=color)

    def _log_event(self, message: str, *, alarm: bool = False):
        if not hasattr(self, "event_text"):
            return
        stamp = datetime.now().strftime("%H:%M:%S")
        prefix = "报警" if alarm else "记录"
        self.event_text.configure(state="normal")
        self.event_text.insert("end", f"[{stamp}] {prefix}  {message}\n")
        if alarm:
            self.event_text.tag_add("alarm", "end-2l", "end-1c")
            self.event_text.tag_config("alarm", foreground=COLORS["red"])
        self.event_text.see("end")
        self.event_text.configure(state="disabled")

    def open_records_dir(self):
        self.records_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(self.records_dir)  # type: ignore[attr-defined]
        except Exception as exc:
            messagebox.showerror("无法打开目录", str(exc))

    def show_protocol(self):
        messagebox.showinfo(
            "串口协议与补湿命令",
            "串口设置为115200 8N1，每行发送一个JSON对象，例如：\n\n"
            '{"irradiance":850,"t_ambient":30,"t_base":62.3,'
            '"t_test":52.1,"t_pcm":42.0,"t_gel":50.6,'
            '"rh":35,"wind":1.2,"v_base":30.8,"i_base":5.2,'
            '"v_test":30.9,"i_test":5.4,"water_tank_pct":75,'
            '"gel_mass_g":420,"spray_flow_ml_min":0,'
            '"makeup_water_ml":120,"recovered_water_ml":75,'
            '"turbidity_ntu":8.2,"filter_dp_kpa":1.1,'
            '"pump_power_w":0,"transmittance_pct":92.5}\n\n'
            "补湿命令：{\"cmd\":\"spray\",\"volume_ml\":30}\n\n"
            "功率未提供时，软件自动按电压×电流计算。完整字段见README。",
        )

    def show_about(self):
        messagebox.showinfo(
            "版权与授权",
            f"{SYSTEM_TITLE}\n"
            f"版本 {__version__}\n\n"
            "版权所有 © 2026 刘俊逸，保留一切权利。\n"
            "源代码、文档和设计材料均为作者知识产权。未经作者书面授权，"
            "不得复制、修改、二次分发、用于竞赛或商业项目。\n\n"
            "授权申请联系：748942850@qq.com",
        )

    def on_close(self):
        if self.running:
            if not messagebox.askyesno("退出", "实验仍在运行，是否停止并退出？"):
                return
            self.summary_on_stop = False
            self.stop_run()
        else:
            self.recorder.close()
        self.root.destroy()

    def update_clock(self):
        self.clock_label.configure(text=datetime.now().strftime("%Y-%m-%d  %H:%M:%S"))
        self.root.after(1000, self.update_clock)
