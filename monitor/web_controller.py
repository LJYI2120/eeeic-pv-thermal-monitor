from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from pathlib import Path

from . import __version__
from .logger import ExperimentLogger, RunMetadata, default_records_dir
from .model import Sample
from .serial_source import DeviceEvent, SerialError, SerialSource, available_ports
from .simulation import DemoGenerator


DEFAULT_THRESHOLDS = {
    "high_temp_c": 70.0,
    "auto_temp_c": 58.0,
    "low_gel_g": 330.0,
    "alarm_gel_g": 260.0,
    "low_tank_pct": 10.0,
    "high_filter_dp_kpa": 6.0,
    "high_turbidity_ntu": 20.0,
    "low_transmittance_pct": 86.0,
}


class WebController:
    """Thread-safe control and serial backend exposed to the desktop WebView."""

    def __init__(self):
        self.records_dir = default_records_dir()
        self.settings_path = self.records_dir / "gui_settings.json"
        self.thresholds = dict(DEFAULT_THRESHOLDS)
        self._load_settings()

        self.recorder = ExperimentLogger(self.records_dir)
        self.generator = DemoGenerator()
        self.serial_source: SerialSource | None = None
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._worker: threading.Thread | None = None
        self.running = False
        self.paused = False
        self.source_mode = "simulation"
        self.experiment = "回用+PCM+按需控制"
        self.interval_s = 1.0
        self.auto_enabled = True
        self.auto_interval_s = 60.0
        self.dose_ml = 30.0
        self.device_online = False
        self.last_sample_at = 0.0
        self.run_started_at = 0.0
        self.paused_at = 0.0
        self.paused_total = 0.0
        self.last_auto_spray_at = 0.0
        self.last_sample: Sample | None = None
        self.current_csv = ""
        self.current_summary = ""
        self.last_summary: dict | None = None
        self.active_alarms: set[str] = set()
        self.logs: list[dict] = []
        self.alarm_history: list[dict] = []
        self.series: dict[str, list[float]] = {
            "elapsed_s": [],
            "base_temp_c": [],
            "test_temp_c": [],
            "pcm_temp_c": [],
            "gel_temp_c": [],
            "base_power_w": [],
            "test_power_w": [],
            "spray_flow_ml_min": [],
            "makeup_water_ml": [],
            "recovered_water_ml": [],
            "gel_mass_g": [],
        }
        self._append_log("info", "监测平台已启动，等待选择串口或进入仿真模式。")

    def _load_settings(self):
        try:
            payload = json.loads(self.settings_path.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                for key in self.thresholds:
                    if key in payload:
                        self.thresholds[key] = float(payload[key])
        except (OSError, ValueError, TypeError):
            pass

    def _save_settings(self) -> bool:
        try:
            self.records_dir.mkdir(parents=True, exist_ok=True)
            self.settings_path.write_text(
                json.dumps(self.thresholds, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return True
        except OSError:
            return False

    def _append_log(self, level: str, message: str):
        self.logs.append(
            {
                "time": datetime.now().strftime("%H:%M:%S"),
                "level": level,
                "message": message,
            }
        )
        if len(self.logs) > 300:
            del self.logs[: len(self.logs) - 300]

    def _append_series(self, sample: Sample):
        values = {
            "elapsed_s": sample.elapsed_s,
            "base_temp_c": sample.base_temp_c,
            "test_temp_c": sample.test_temp_c,
            "pcm_temp_c": sample.pcm_temp_c,
            "gel_temp_c": sample.gel_temp_c,
            "base_power_w": sample.base_power_w,
            "test_power_w": sample.test_power_w,
            "spray_flow_ml_min": sample.spray_flow_ml_min,
            "makeup_water_ml": sample.makeup_water_ml,
            "recovered_water_ml": sample.recovered_water_ml,
            "gel_mass_g": sample.gel_mass_g,
        }
        for key, value in values.items():
            self.series[key].append(round(float(value), 3))
        for values_list in self.series.values():
            if len(values_list) > 240:
                del values_list[: len(values_list) - 240]

    def scan_ports(self):
        ports = available_ports()
        with self._lock:
            self._append_log(
                "info",
                f"扫描串口：{', '.join(ports)}" if ports else "未发现可用串口。",
            )
        return ports

    def start_experiment(self, payload: dict):
        with self._lock:
            if self.running:
                return {"ok": False, "message": "当前实验仍在运行。"}
            source = payload.get("source", "simulation")
            experiment = str(payload.get("experiment") or "回用+PCM+按需控制")
            sample_name = str(payload.get("sample_name") or "PV-实验")
            port = str(payload.get("port") or "")
            baud = int(payload.get("baud") or 115200)
            try:
                interval = max(0.2, min(10.0, float(payload.get("interval_s") or 1.0)))
            except (TypeError, ValueError):
                interval = 1.0
            if source == "hardware" and not port:
                return {"ok": False, "message": "请选择串口。"}
            try:
                csv_path = self.recorder.start(
                    RunMetadata(
                        experiment=experiment,
                        operator="参赛团队",
                        sample_name=sample_name,
                        data_mode="串口硬件" if source == "hardware" else "仿真演示",
                        started_at=datetime.now().isoformat(timespec="seconds"),
                        application_version=__version__,
                    )
                )
            except Exception as exc:
                return {"ok": False, "message": f"无法创建记录文件：{exc}"}

            self.current_csv = str(csv_path)
            self.current_summary = ""
            self.last_summary = None
            self.source_mode = source
            self.experiment = experiment
            self.interval_s = interval
            self.running = True
            self.paused = False
            self.device_online = False
            self.last_sample = None
            self.last_sample_at = time.monotonic()
            self.run_started_at = self.last_sample_at
            self.paused_at = 0.0
            self.paused_total = 0.0
            self.last_auto_spray_at = 0.0
            self.active_alarms.clear()
            self.alarm_history.clear()
            for values in self.series.values():
                values.clear()
            self.generator = DemoGenerator(seed=int(time.time()))
            self._stop_event.clear()
            self.serial_source = None
            if source == "hardware":
                self.serial_source = SerialSource(port, baudrate=baud, timeout_s=1.0)
                self.serial_source.start(experiment)
            self._worker = threading.Thread(
                target=self._sample_loop,
                name="monitor-sampler",
                daemon=True,
            )
            self._worker.start()
            self._append_log(
                "info",
                f"开始实验：{experiment}；来源：{'串口硬件' if source == 'hardware' else '仿真演示'}。",
            )
            return {"ok": True, "message": "实验已开始。"}

    def pause_experiment(self):
        with self._lock:
            if not self.running:
                return {"ok": False, "message": "当前没有运行中的实验。"}
            self.paused = not self.paused
            if self.paused:
                self.paused_at = time.monotonic()
            else:
                self.paused_total += time.monotonic() - self.paused_at
            self._append_log("warning" if self.paused else "info", "实验已暂停。" if self.paused else "实验已继续。")
            return {"ok": True, "paused": self.paused}

    def _current_elapsed(self) -> float:
        if not self.running:
            return 0.0
        if self.paused:
            return max(
                0.0,
                self.paused_at - self.run_started_at - self.paused_total,
            )
        return max(
            0.0,
            time.monotonic() - self.run_started_at - self.paused_total,
        )

    def stop_experiment(self):
        with self._lock:
            if not self.running:
                return {"ok": False, "message": "当前没有运行中的实验。"}
            self.running = False
            self.paused = False
            self._stop_event.set()
            serial_source = self.serial_source
            self.serial_source = None
        if serial_source:
            serial_source.send_json({"cmd": "stop"})
            serial_source.stop()
        worker = self._worker
        if worker and worker is not threading.current_thread():
            worker.join(timeout=2.0)
        self._worker = None
        summary = self.recorder.close()
        with self._lock:
            if summary is not None:
                self.last_summary = {
                    "sample_count": summary.sample_count,
                    "duration_s": summary.duration_s,
                    "average_temp_reduction_k": summary.average_temp_reduction_k,
                    "max_temp_reduction_k": summary.max_temp_reduction_k,
                    "average_power_gain_pct": summary.average_power_gain_pct,
                    "makeup_water_ml": summary.makeup_water_ml,
                    "recovered_water_ml": summary.recovered_water_ml,
                    "water_recovery_pct": summary.water_recovery_pct,
                }
            self.current_summary = str(self.recorder.summary_path or "")
            self.device_online = False
            self._append_log("info", "实验已停止，CSV和摘要文件已保存。")
        return {"ok": True, "summary": self.last_summary, "csv": self.current_csv}

    def _sample_loop(self):
        next_due = time.monotonic()
        while not self._stop_event.is_set():
            loop_started = time.monotonic()
            try:
                if not self.paused:
                    if self.source_mode == "hardware":
                        self._poll_serial()
                    else:
                        elapsed = self._current_elapsed()
                        self._ingest(
                            self.generator.next_sample(elapsed, self.experiment),
                            hardware=False,
                        )
                if self.source_mode == "simulation":
                    next_due += self.interval_s
                    wait_s = max(0.05, next_due - time.monotonic())
                    self._stop_event.wait(wait_s)
                else:
                    self._stop_event.wait(0.1)
            except Exception as exc:
                with self._lock:
                    self._append_log("error", f"采样线程异常：{exc}")
                self._stop_event.wait(0.5)
            if loop_started == 0:
                break

    def _poll_serial(self):
        source = self.serial_source
        if not source:
            return
        items = source.poll()
        for item in items:
            if isinstance(item, SerialError):
                with self._lock:
                    self.device_online = False
                    self._append_log("error", item.message)
            elif isinstance(item, DeviceEvent):
                with self._lock:
                    if item.kind == "hello":
                        self.device_online = True
                        self._append_log("info", str(item.payload.get("message", "控制器已就绪")))
                    elif item.kind == "ack":
                        self._append_log(
                            "info",
                            f"硬件确认：{item.payload.get('cmd', '命令')}",
                        )
                    elif item.kind in {"interlock", "no_water", "pump_timeout", "filter_high", "turbidity_high", "error"}:
                        message = str(item.payload.get("message", item.kind))
                        self._append_log("error", f"硬件安全事件：{message}")
                        self._add_alarm(item.kind, message)
            elif isinstance(item, Sample):
                with self._lock:
                    first_sample = not self.device_online
                    self.device_online = True
                    if first_sample:
                        source.send_json({"cmd": "auto", "enabled": False})
                        self._append_log("info", "硬件已连接，PC端接管按需补湿。")
                self._ingest(item, hardware=True)
        if (
            time.monotonic() - self.last_sample_at > 3.5
            and self.running
            and not self.paused
            and "data_timeout" not in self.active_alarms
        ):
            with self._lock:
                self.device_online = False
                self._append_log("error", "硬件数据超过3.5秒未更新。")
                self._add_alarm("data_timeout", "硬件通信超时")

    def _ingest(self, sample: Sample, *, hardware: bool):
        with self._lock:
            self.last_sample = sample
            self.last_sample_at = time.monotonic()
            if hardware:
                self.device_online = True
            self.recorder.append(sample)
            self._append_series(sample)
            self._evaluate_alarms(sample)
            if self.auto_enabled and not self.paused:
                self._maybe_auto_spray(sample)

    def _evaluate_alarms(self, sample: Sample):
        checks = {
            "high_temp": (sample.test_temp_c > self.thresholds["high_temp_c"], f"组件温度超过阈值：{sample.test_temp_c:.1f} °C"),
            "temperature_reduction": (sample.temp_reduction_k < 0.0, "复合组件温度高于裸组件"),
            "gel_low": (sample.gel_mass_g < self.thresholds["alarm_gel_g"], f"凝胶质量偏低：{sample.gel_mass_g:.0f} g"),
            "tank_low": (sample.water_tank_pct < self.thresholds["low_tank_pct"], f"水箱低液位：{sample.water_tank_pct:.0f}%"),
            "filter_high": (sample.filter_pressure_drop_kpa > self.thresholds["high_filter_dp_kpa"], f"过滤压差偏高：{sample.filter_pressure_drop_kpa:.1f} kPa"),
            "turbidity_high": (sample.turbidity_ntu > self.thresholds["high_turbidity_ntu"], f"回收水浑浊：{sample.turbidity_ntu:.1f} NTU"),
        }
        for key, (active, message) in checks.items():
            if active and key not in self.active_alarms:
                self._add_alarm(key, message)
            elif not active:
                self.active_alarms.discard(key)

    def _add_alarm(self, key: str, message: str):
        if key not in self.active_alarms:
            self.active_alarms.add(key)
            self.alarm_history.append(
                {
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "level": "error" if key in {"filter_high", "turbidity_high", "interlock", "no_water", "pump_timeout", "data_timeout"} else "warning",
                    "message": message,
                }
            )
            self._append_log("error", f"告警：{message}")

    def _maybe_auto_spray(self, sample: Sample):
        if sample.elapsed_s - self.last_auto_spray_at < self.auto_interval_s:
            return
        unsafe_water = (
            sample.water_tank_pct < self.thresholds["low_tank_pct"]
            or sample.filter_pressure_drop_kpa > self.thresholds["high_filter_dp_kpa"]
            or sample.turbidity_ntu > self.thresholds["high_turbidity_ntu"]
        )
        needs_water = (
            sample.gel_mass_g < self.thresholds["low_gel_g"]
            or sample.test_temp_c >= self.thresholds["auto_temp_c"]
            or sample.glass_transmittance_pct < self.thresholds["low_transmittance_pct"]
        )
        if unsafe_water or not needs_water:
            return
        self.last_auto_spray_at = sample.elapsed_s
        self._trigger_spray_locked(self.dose_ml, automatic=True)

    def trigger_spray(self, volume_ml=None, manual=True):
        with self._lock:
            if not self.running:
                return {"ok": False, "message": "请先开始实验。"}
            volume = self.dose_ml if volume_ml is None else max(5.0, min(500.0, float(volume_ml)))
            if manual and self.last_sample:
                if self.last_sample.water_tank_pct < self.thresholds["low_tank_pct"]:
                    self._append_log("error", "补湿被阻止：水箱低液位。")
                    return {"ok": False, "message": "水箱低液位，补湿已禁止。"}
                if self.last_sample.filter_pressure_drop_kpa > self.thresholds["high_filter_dp_kpa"]:
                    self._append_log("error", "补湿被阻止：过滤压差过高。")
                    return {"ok": False, "message": "过滤压差过高，请处理滤芯。"}
                if self.last_sample.turbidity_ntu > self.thresholds["high_turbidity_ntu"]:
                    self._append_log("error", "补湿被阻止：回收水浑浊。")
                    return {"ok": False, "message": "回收水浑浊，不能进入凝胶。"}
            return self._trigger_spray_locked(volume, automatic=not manual)

    def _trigger_spray_locked(self, volume_ml: float, *, automatic: bool):
        if self.source_mode == "hardware" and self.serial_source:
            sent = self.serial_source.send_json({"cmd": "spray", "volume_ml": volume_ml})
            if not sent:
                return {"ok": False, "message": "串口命令发送失败。"}
        else:
            actual = self.generator.request_spray(volume_ml)
            if actual <= 0:
                return {"ok": False, "message": "仿真补水箱水量不足。"}
        self._append_log(
            "info",
            f"{'自动' if automatic else '手动'}补湿：{volume_ml:.0f} mL。",
        )
        return {"ok": True, "message": f"已启动 {volume_ml:.0f} mL 补湿。"}

    def emergency_stop(self):
        with self._lock:
            if not self.running:
                return {"ok": False, "message": "当前没有运行中的实验。"}
            if self.source_mode == "hardware" and self.serial_source:
                sent = self.serial_source.send_json({"cmd": "stop"})
                self._append_log("error", "已向硬件发送紧急停泵命令。")
                return {"ok": sent, "message": "紧急停泵命令已发送。" if sent else "命令发送失败。"}
            self.generator.emergency_stop()
            self._append_log("error", "仿真补湿已紧急停止。")
            return {"ok": True, "message": "已停止仿真补湿。"}

    def set_auto(self, enabled: bool, dose_ml: float, interval_s: float):
        with self._lock:
            self.auto_enabled = bool(enabled)
            self.dose_ml = max(5.0, min(500.0, float(dose_ml)))
            self.auto_interval_s = max(10.0, float(interval_s))
            self._append_log(
                "info",
                f"自动补湿{'开启' if self.auto_enabled else '关闭'}；单次 {self.dose_ml:g} mL，间隔 {self.auto_interval_s:g} s。",
            )
            return {"ok": True}

    def update_thresholds(self, values: dict):
        try:
            updated = {key: float(values[key]) for key in DEFAULT_THRESHOLDS}
        except (KeyError, TypeError, ValueError):
            return {"ok": False, "message": "参数必须是有效数字。"}
        if updated["alarm_gel_g"] >= updated["low_gel_g"]:
            return {"ok": False, "message": "凝胶缺水报警值必须小于自动补湿值。"}
        with self._lock:
            self.thresholds.update(updated)
            saved = self._save_settings()
            if saved:
                self._append_log("info", "报警和补湿阈值已更新。")
            return {"ok": saved, "message": "已保存。" if saved else "保存失败。"}

    def get_state(self):
        with self._lock:
            sample = self.last_sample
            current = sample.to_dict() if sample else None
            if sample:
                current["moisture_pct"] = max(
                    0.0,
                    min(100.0, (sample.gel_mass_g - 120.0) / 4.2),
                )
                if sample.pcm_temp_c >= 42:
                    current["pcm_state"] = "峰值削峰"
                elif sample.pcm_temp_c >= 38:
                    current["pcm_state"] = "相变窗口"
                else:
                    current["pcm_state"] = "低温待机"
            status = "running" if self.running and not self.paused else "paused" if self.running else "idle"
            return {
                "version": __version__,
                "running": self.running,
                "paused": self.paused,
                "status": status,
                "source_mode": self.source_mode,
                "experiment": self.experiment,
                "device_online": self.device_online,
                "last_sample_age_s": max(0.0, time.monotonic() - self.last_sample_at) if self.running else None,
                "current": current,
                "series": {key: list(value) for key, value in self.series.items()},
                "alarms": self.alarm_history[-12:],
                "active_alarms": sorted(self.active_alarms),
                "logs": self.logs[-100:],
                "thresholds": dict(self.thresholds),
                "auto": {
                    "enabled": self.auto_enabled,
                    "dose_ml": self.dose_ml,
                    "interval_s": self.auto_interval_s,
                },
                "current_csv": self.current_csv,
                "current_summary": self.current_summary,
                "last_summary": self.last_summary,
                "ports": available_ports(),
            }

    def shutdown(self):
        if self.running:
            self.stop_experiment()
        elif self.serial_source:
            self.serial_source.stop()
