import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  BellRing,
  ChartNoAxesCombined,
  CircleStop,
  Clock3,
  Droplet,
  Droplets,
  FlaskConical,
  Gauge,
  Play,
  Pause,
  Radio,
  RefreshCw,
  ScrollText,
  Settings,
  ShieldAlert,
  Snowflake,
  Square,
  Thermometer,
  Usb,
  Waves,
  Wifi,
  WifiOff,
  Zap,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  ComposedChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Dialog,
  Input,
  NativeSelect,
  Switch,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "./components/ui";
import { cn } from "./lib/utils";

const statusColors = {
  normal: "#00B42A",
  warning: "#FF7D00",
  fault: "#F5222D",
  accent: "#1677FF",
};

const thresholdFields = [
  ["high_temp_c", "组件高温报警", "°C"],
  ["auto_temp_c", "自动补湿温度", "°C"],
  ["low_gel_g", "凝胶自动补湿质量", "g"],
  ["alarm_gel_g", "凝胶缺水报警质量", "g"],
  ["low_tank_pct", "水箱低液位报警", "%"],
  ["high_filter_dp_kpa", "过滤压差报警", "kPa"],
  ["high_turbidity_ntu", "回收水浑浊报警", "NTU"],
  ["low_transmittance_pct", "自动补湿透光率", "%"],
];

function buildMockState() {
  const current = {
    timestamp: new Date().toISOString(),
    elapsed_s: 76,
    data_type: "DEMO",
    experiment: "回用+PCM+按需控制",
    irradiance_w_m2: 842,
    ambient_temp_c: 31.2,
    base_temp_c: 63.8,
    test_temp_c: 53.4,
    temp_reduction_k: 10.4,
    pcm_temp_c: 41.4,
    gel_temp_c: 52.2,
    relative_humidity_pct: 29,
    base_power_w: 142.6,
    test_power_w: 149.3,
    base_voltage_v: 28.7,
    base_current_a: 4.97,
    test_voltage_v: 28.8,
    test_current_a: 5.18,
    efficiency_pct: 20.9,
    power_gain_pct: 4.7,
    water_tank_pct: 83,
    gel_mass_g: 418,
    spray_flow_ml_min: 0,
    makeup_water_ml: 150,
    recovered_water_ml: 102,
    water_recovery_pct: 68,
    turbidity_ntu: 7.8,
    filter_pressure_drop_kpa: 0.9,
    pump_power_w: 0,
    glass_transmittance_pct: 93.6,
    moisture_pct: 71,
    pcm_state: "相变窗口",
  };
  const series = {
    elapsed_s: [],
    base_temp_c: [],
    test_temp_c: [],
    pcm_temp_c: [],
    gel_temp_c: [],
    base_power_w: [],
    test_power_w: [],
    spray_flow_ml_min: [],
    makeup_water_ml: [],
    recovered_water_ml: [],
    gel_mass_g: [],
  };
  for (let i = 0; i < 42; i += 1) {
    const t = i * 2;
    const pulse = Math.max(0, Math.sin((t - 22) / 8)) * 180;
    const base = 57 + 6 * Math.sin(i / 7) + Math.max(0, i - 18) * 0.16;
    const reduction = 9.2 + 1.4 * Math.sin(i / 8);
    series.elapsed_s.push(t);
    series.base_temp_c.push(Number(base.toFixed(1)));
    series.test_temp_c.push(Number((base - reduction).toFixed(1)));
    series.pcm_temp_c.push(Number((base - reduction - 4.5).toFixed(1)));
    series.gel_temp_c.push(Number((base - reduction - 1.2).toFixed(1)));
    series.base_power_w.push(Number((120 + i * 0.4).toFixed(1)));
    series.test_power_w.push(Number((126 + i * 0.4).toFixed(1)));
    series.spray_flow_ml_min.push(Number(pulse.toFixed(0)));
    series.makeup_water_ml.push(i >= 26 && i < 32 ? Math.max(0, (i - 25) * 30) : i < 26 ? 0 : 180);
    series.recovered_water_ml.push(i >= 27 && i < 34 ? Math.max(0, (i - 26) * 21) : i < 27 ? 0 : 126);
    series.gel_mass_g.push(418 + pulse * 0.2);
  }
  return {
    version: "4.1.0 · 预览数据",
    running: true,
    paused: false,
    status: "running",
    source_mode: "simulation",
    experiment: "回用+PCM+按需控制",
    device_online: false,
    last_sample_age_s: 0.4,
    current,
    series,
    alarms: [
      { time: "10:24:16", level: "warning", message: "回收水浊度接近回用阈值" },
    ],
    active_alarms: [],
    logs: [
      { time: "10:24:18", level: "info", message: "数据采样正常，I—V扫描已完成" },
      { time: "10:24:16", level: "warning", message: "回收水浊度 16.2 NTU，继续观察" },
      { time: "10:24:15", level: "info", message: "凝胶质量低于400 g，自动补湿30 mL" },
      { time: "10:24:13", level: "info", message: "ESP32串口握手成功" },
    ],
    thresholds: {
      high_temp_c: 70,
      auto_temp_c: 58,
      low_gel_g: 330,
      alarm_gel_g: 260,
      low_tank_pct: 10,
      high_filter_dp_kpa: 6,
      high_turbidity_ntu: 20,
      low_transmittance_pct: 86,
    },
    auto: { enabled: true, dose_ml: 30, interval_s: 60 },
    current_csv: "records/20261214_102418_demo.csv",
    current_summary: "",
    last_summary: null,
    ports: ["COM3"],
  };
}

function createMockBridge() {
  let state = buildMockState();
  return {
    async get_state() {
      state.current.elapsed_s += 1;
      state.current.base_temp_c = Number((60 + 3 * Math.sin(state.current.elapsed_s / 20)).toFixed(1));
      state.current.test_temp_c = Number((state.current.base_temp_c - 9.8).toFixed(1));
      state.current.temp_reduction_k = Number((state.current.base_temp_c - state.current.test_temp_c).toFixed(1));
      state.series.elapsed_s.push(state.current.elapsed_s);
      state.series.base_temp_c.push(state.current.base_temp_c);
      state.series.test_temp_c.push(state.current.test_temp_c);
      state.series.pcm_temp_c.push(41.5);
      state.series.gel_temp_c.push(52.2);
      state.series.base_power_w.push(142.6);
      state.series.test_power_w.push(149.3);
      state.series.spray_flow_ml_min.push(0);
      state.series.makeup_water_ml.push(180);
      state.series.recovered_water_ml.push(126);
      state.series.gel_mass_g.push(418);
      for (const line of Object.values(state.series)) line.splice(0, Math.max(0, line.length - 80));
      return structuredClone(state);
    },
    async scan_ports() {
      return state.ports;
    },
    async start_experiment(payload) {
      state.running = true;
      state.paused = false;
      state.status = "running";
      state.experiment = payload.experiment;
      state.source_mode = payload.source === "hardware" ? "hardware" : "simulation";
      state.logs.unshift({ time: "现在", level: "info", message: `开始实验：${payload.experiment}` });
      return { ok: true };
    },
    async pause_experiment() {
      state.paused = !state.paused;
      state.status = state.paused ? "paused" : "running";
      return { ok: true, paused: state.paused };
    },
    async stop_experiment() {
      state.running = false;
      state.paused = false;
      state.status = "idle";
      state.logs.unshift({ time: "现在", level: "info", message: "实验停止，记录已保存" });
      return { ok: true };
    },
    async trigger_spray(volumeMl) {
      state.current.makeup_water_ml += Number(volumeMl || 30);
      state.logs.unshift({ time: "现在", level: "info", message: `手动补湿 ${volumeMl || 30} mL` });
      return { ok: true, message: "补湿已启动" };
    },
    async emergency_stop() {
      state.logs.unshift({ time: "现在", level: "error", message: "紧急停泵命令已发送" });
      return { ok: true, message: "已停止泵阀" };
    },
    async set_auto(enabled, doseMl, intervalS) {
      state.auto = { enabled, dose_ml: doseMl, interval_s: intervalS };
      return { ok: true };
    },
    async update_thresholds(values) {
      state.thresholds = { ...state.thresholds, ...values };
      return { ok: true, message: "参数已保存" };
    },
  };
}

function formatNumber(value, digits = 1, fallback = "--") {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return fallback;
  return Number(value).toFixed(digits);
}

function statusMeta(state) {
  if (state.paused) return { label: "已暂停", color: statusColors.warning };
  if (state.running) return { label: "运行中", color: statusColors.normal };
  return { label: "待机", color: "#7B8EA3" };
}

function MetricCard({ title, value, unit, icon: Icon, accent, delay = 0, detail }) {
  return (
    <div
      className="reveal relative overflow-hidden rounded-xl border border-slate-700/50 bg-slate-900/55 p-4 shadow-soft"
      style={{ "--delay": `${delay}ms` }}
    >
      <div className="absolute inset-x-0 top-0 h-px" style={{ background: accent }} />
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-xs font-medium tracking-wide text-slate-400">{title}</p>
          <div className="mt-3 flex items-end gap-1.5">
            <span className="metric-number text-3xl font-semibold text-slate-50">{value}</span>
            <span className="mb-1 text-xs text-slate-500">{unit}</span>
          </div>
          {detail ? <p className="mt-2 text-[11px] text-slate-500">{detail}</p> : null}
        </div>
        <span className="rounded-lg border border-white/5 bg-white/[0.035] p-2 text-slate-400">
          <Icon className="h-4 w-4" />
        </span>
      </div>
    </div>
  );
}

function MiniData({ label, value, unit, color = "text-slate-200" }) {
  return (
    <div className="rounded-lg border border-slate-700/40 bg-slate-950/25 px-3 py-2.5">
      <p className="text-[10px] uppercase tracking-[0.14em] text-slate-500">{label}</p>
      <p className={cn("metric-number mt-1 text-lg font-semibold", color)}>
        {value}
        <span className="ml-1 text-[10px] font-normal text-slate-500">{unit}</span>
      </p>
    </div>
  );
}

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-slate-600/70 bg-slate-950/95 px-3 py-2 shadow-xl">
      <p className="mb-1.5 text-[10px] text-slate-500">时间 {label}s</p>
      {payload.map((item) => (
        <div key={item.dataKey} className="flex min-w-32 items-center justify-between gap-5 py-0.5 text-xs">
          <span className="flex items-center gap-1.5 text-slate-400">
            <span className="h-2 w-2 rounded-full" style={{ background: item.color || item.stroke }} />
            {item.name}
          </span>
          <span className="metric-number text-slate-100">{formatNumber(item.value, 1)}</span>
        </div>
      ))}
    </div>
  );
}

function TemperatureChart({ series }) {
  const data = series.elapsed_s.map((elapsed, index) => ({
    elapsed,
    裸组件: series.base_temp_c[index],
    复合组件: series.test_temp_c[index],
    PCM: series.pcm_temp_c[index],
    水凝胶: series.gel_temp_c[index],
  }));
  return (
    <ResponsiveContainer width="100%" height={260}>
      <ComposedChart data={data} margin={{ top: 10, right: 8, left: -14, bottom: 0 }}>
        <defs>
          <linearGradient id="baseFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#FF7D00" stopOpacity={0.2} />
            <stop offset="100%" stopColor="#FF7D00" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="testFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#1677FF" stopOpacity={0.22} />
            <stop offset="100%" stopColor="#1677FF" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#DDE7F1" strokeDasharray="2 6" vertical={false} />
        <XAxis dataKey="elapsed" tick={{ fill: "#71849A", fontSize: 10 }} axisLine={false} tickLine={false} unit="s" />
        <YAxis tick={{ fill: "#71849A", fontSize: 10 }} axisLine={false} tickLine={false} domain={["auto", "auto"]} />
        <Tooltip content={<ChartTooltip />} />
        <Area type="monotone" dataKey="裸组件" stroke="#FF7D00" strokeWidth={2} fill="url(#baseFill)" isAnimationActive animationDuration={350} />
        <Area type="monotone" dataKey="复合组件" stroke="#1677FF" strokeWidth={2.2} fill="url(#testFill)" isAnimationActive animationDuration={350} />
        <Line type="monotone" dataKey="PCM" stroke="#8B72FF" strokeWidth={1.5} dot={false} isAnimationActive animationDuration={350} />
        <Line type="monotone" dataKey="水凝胶" stroke="#00B42A" strokeWidth={1.5} dot={false} isAnimationActive animationDuration={350} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

function WaterChart({ series }) {
  const data = series.elapsed_s.map((elapsed, index) => ({
    elapsed,
    瞬时流量: series.spray_flow_ml_min[index],
    累计补水: series.makeup_water_ml[index],
    回收水量: series.recovered_water_ml[index],
  }));
  return (
    <ResponsiveContainer width="100%" height={260}>
      <AreaChart data={data} margin={{ top: 10, right: 8, left: -16, bottom: 0 }}>
        <defs>
          <linearGradient id="flowFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#00B42A" stopOpacity={0.24} />
            <stop offset="100%" stopColor="#00B42A" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#DDE7F1" strokeDasharray="2 6" vertical={false} />
        <XAxis dataKey="elapsed" tick={{ fill: "#71849A", fontSize: 10 }} axisLine={false} tickLine={false} unit="s" />
        <YAxis yAxisId="left" tick={{ fill: "#71849A", fontSize: 10 }} axisLine={false} tickLine={false} />
        <YAxis yAxisId="right" orientation="right" tick={{ fill: "#71849A", fontSize: 10 }} axisLine={false} tickLine={false} />
        <Tooltip content={<ChartTooltip />} />
        <Area yAxisId="left" type="monotone" dataKey="瞬时流量" stroke="#00B42A" strokeWidth={2} fill="url(#flowFill)" isAnimationActive animationDuration={350} />
        <Line yAxisId="right" type="monotone" dataKey="累计补水" stroke="#1677FF" strokeWidth={1.8} dot={false} isAnimationActive animationDuration={350} />
        <Line yAxisId="right" type="monotone" dataKey="回收水量" stroke="#C1903F" strokeWidth={1.8} dot={false} isAnimationActive animationDuration={350} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

function LogPanel({ logs }) {
  const levelStyle = {
    info: "border-blue-500/25 bg-blue-500/[0.055] text-blue-300",
    warning: "border-orange-500/25 bg-orange-500/[0.055] text-orange-300",
    error: "border-red-500/25 bg-red-500/[0.055] text-red-300",
  };
  return (
    <div className="max-h-[285px] space-y-2 overflow-auto pr-1">
      {logs.length ? logs.slice(0, 30).map((log, index) => (
        <div key={`${log.time}-${index}`} className="grid grid-cols-[58px_1fr] gap-3 rounded-lg border border-slate-800/65 bg-slate-950/25 px-3 py-2">
          <span className="metric-number pt-0.5 text-[10px] text-slate-600">{log.time}</span>
          <div className="flex items-start gap-2">
            <span className={cn("mt-1 rounded-full border px-1.5 py-0.5 text-[9px] font-medium uppercase", levelStyle[log.level] || levelStyle.info)}>
              {log.level === "error" ? "ERR" : log.level === "warning" ? "WARN" : "INFO"}
            </span>
            <span className="text-xs leading-5 text-slate-400">{log.message}</span>
          </div>
        </div>
      )) : <p className="py-12 text-center text-xs text-slate-600">暂无运行日志</p>}
    </div>
  );
}

function ThresholdDialog({ open, onOpenChange, thresholds, onSave }) {
  const [values, setValues] = useState({});
  useEffect(() => {
    if (open) setValues({ ...thresholds });
  }, [open, thresholds]);
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title="监测与控制阈值"
      description="用于上位机自动补湿与告警判断。ESP32现场安全保护将继续独立执行。"
      footer={
        <>
          <Button variant="ghost" onClick={() => onOpenChange(false)}>取消</Button>
          <Button variant="primary" onClick={() => onSave(values)}>保存参数</Button>
        </>
      }
    >
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {thresholdFields.map(([key, label, unit]) => (
          <label key={key} className="rounded-xl border border-slate-700/45 bg-slate-950/25 p-3">
            <span className="text-xs text-slate-400">{label}</span>
            <div className="mt-2 flex items-center rounded-lg border border-slate-700/70 bg-slate-950/60 px-3">
              <input
                type="number"
                value={values[key] ?? ""}
                onChange={(event) => setValues((old) => ({ ...old, [key]: event.target.value }))}
                className="metric-number h-10 min-w-0 flex-1 bg-transparent text-slate-100 outline-none"
              />
              <span className="text-xs text-slate-500">{unit}</span>
            </div>
          </label>
        ))}
      </div>
    </Dialog>
  );
}

function ManualSprayDialog({ open, onOpenChange, volume, setVolume, onConfirm, hardware }) {
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title="定量清洗 / 补湿"
      description={hardware ? "确认后将向ESP32发送补湿命令。" : "当前为仿真预览，将模拟一次水凝胶补湿。"}
      footer={
        <>
          <Button variant="ghost" onClick={() => onOpenChange(false)}>取消</Button>
          <Button variant="primary" onClick={onConfirm}>确认执行</Button>
        </>
      }
    >
      <div className="flex items-end gap-3">
        <label className="flex-1">
          <span className="text-xs text-slate-400">单次补湿水量</span>
          <div className="mt-2 flex items-center rounded-lg border border-slate-700/70 bg-slate-950/45 px-3">
            <input
              type="number"
              min="5"
              max="500"
              value={volume}
              onChange={(event) => setVolume(event.target.value)}
              className="metric-number h-11 min-w-0 flex-1 bg-transparent text-lg text-slate-100 outline-none"
            />
            <span className="text-sm text-slate-500">mL</span>
          </div>
        </label>
        <Badge variant="blue">允许范围 5—500 mL</Badge>
      </div>
    </Dialog>
  );
}

export default function App() {
  const [bridge, setBridge] = useState(null);
  const [state, setState] = useState(buildMockState);
  const [source, setSource] = useState("simulation");
  const [experiment, setExperiment] = useState("回用+PCM+按需控制");
  const [sampleName, setSampleName] = useState(`PV-${new Date().toISOString().slice(0, 10).replaceAll("-", "")}`);
  const [port, setPort] = useState("COM3");
  const [baud, setBaud] = useState("115200");
  const [interval, setIntervalValue] = useState("1.0");
  const [dose, setDose] = useState("30");
  const [autoInterval, setAutoInterval] = useState("60");
  const [sprayDialog, setSprayDialog] = useState(false);
  const [thresholdDialog, setThresholdDialog] = useState(false);
  const [toast, setToast] = useState(null);
  const mockBridge = useRef(createMockBridge());
  const toastTimer = useRef(null);

  useEffect(() => {
    const onReady = () => {
      if (window.pywebview?.api) setBridge(window.pywebview.api);
    };
    if (window.pywebview?.api) {
      onReady();
    } else {
      window.addEventListener("pywebviewready", onReady, { once: true });
      const timer = window.setTimeout(() => {
        if (!window.pywebview?.api) setBridge(mockBridge.current);
      }, 900);
      return () => {
        window.clearTimeout(timer);
        window.removeEventListener("pywebviewready", onReady);
      };
    }
  }, []);

  useEffect(() => {
    let active = true;
    const tick = async () => {
      if (!bridge) return;
      try {
        const next = await bridge.get_state();
        if (active) {
          setState(next);
          if (next.ports?.length && !next.ports.includes(port)) setPort(next.ports[0]);
        }
      } catch (error) {
        if (active) showToast("error", error?.message || "读取设备状态失败");
      }
    };
    tick();
    const timer = window.setInterval(tick, bridge === mockBridge.current ? 1000 : 650);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [bridge]);

  function showToast(type, message) {
    setToast({ type, message });
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 3200);
  }

  async function callBridge(method, ...args) {
    const api = bridge || mockBridge.current;
    try {
      const result = await api[method](...args);
      if (result?.ok === false) throw new Error(result.message || "操作失败");
      showToast("success", result?.message || "操作完成");
      return result;
    } catch (error) {
      showToast("error", error?.message || "操作失败");
      return null;
    }
  }

  async function scanPorts() {
    const api = bridge || mockBridge.current;
    const ports = await api.scan_ports();
    if (ports?.length) {
      setPort(ports[0]);
      showToast("success", `发现 ${ports.length} 个串口`);
    } else {
      showToast("warning", "未发现可用串口");
    }
  }

  async function startExperiment() {
    await callBridge("start_experiment", {
      source,
      experiment,
      sample_name: sampleName,
      port,
      baud: Number(baud),
      interval_s: Number(interval),
    });
  }

  async function manualSpray() {
    const result = await callBridge("trigger_spray", Number(dose), true);
    if (result) setSprayDialog(false);
  }

  const current = state.current;
  const status = statusMeta(state);
  const normalWater = current?.water_tank_pct >= state.thresholds.low_tank_pct
    && current?.filter_pressure_drop_kpa <= state.thresholds.high_filter_dp_kpa
    && current?.turbidity_ntu <= state.thresholds.high_turbidity_ntu;
  const gelLevel = current?.moisture_pct ?? 0;
  const pcmPhase = current?.pcm_state || "待采样";
  const activeAlarms = useMemo(() => {
    const labels = {
      high_temp: "组件高温",
      temperature_reduction: "负温降",
      gel_low: "凝胶质量偏低",
      tank_low: "水箱低液位",
      filter_high: "过滤压差过高",
      turbidity_high: "回收水浑浊",
      data_timeout: "硬件通信超时",
    };
    return (state.active_alarms || []).map((key) => labels[key] || key);
  }, [state.active_alarms]);

  return (
    <div className="dashboard-grid min-h-screen text-slate-200">
      {[...Array(9)].map((_, index) => (
        <i
          key={index}
          className="particle"
          style={{
            left: `${8 + index * 11}%`,
            top: `${15 + (index % 4) * 19}%`,
            "--duration": `${13 + index * 1.4}s`,
            "--delay": `${-index * 2.1}s`,
            "--shift": `${index % 2 ? -25 : 28}px`,
          }}
        />
      ))}

      <header className="sticky top-0 z-30 border-b border-slate-700/65 bg-white/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1920px] items-center justify-between gap-4 px-4 py-3 lg:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl border border-blue-400/25 bg-blue-500/10 text-blue-300">
              <Activity className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <h1 className="truncate text-base font-semibold tracking-wide text-slate-50 xl:text-lg">
                清洗水梯级利用与水凝胶—低温相变材料耦合的光伏组件除尘控温系统
              </h1>
              <p className="mt-0.5 text-[11px] tracking-[0.12em] text-slate-500">
                INDUSTRIAL THERMAL CONTROL · REAL-TIME SENSOR & ACTUATOR PLATFORM
              </p>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            <Badge variant={state.source_mode === "hardware" ? "blue" : "neutral"}>
              {state.source_mode === "hardware" ? <Usb className="h-3 w-3" /> : <Radio className="h-3 w-3" />}
              {state.source_mode === "hardware" ? "串口硬件" : "仿真模式"}
            </Badge>
            <span className="hidden text-[11px] text-slate-500 sm:block">{state.version}</span>
          </div>
        </div>
      </header>

      <main className="mx-auto grid max-w-[1920px] grid-cols-1 gap-5 px-4 py-5 lg:grid-cols-[330px_minmax(0,1fr)] lg:px-6 xl:grid-cols-[350px_minmax(0,1fr)]">
        <aside className="space-y-4">
          <Card className="reveal" style={{ "--delay": "30ms" }}>
            <CardHeader>
              <div>
                <CardTitle className="flex items-center gap-2"><Usb className="h-4 w-4 text-blue-400" />设备串口连接</CardTitle>
                <CardDescription>实机采集、串口握手与实验配置</CardDescription>
              </div>
              <span className={cn("status-dot", state.device_online ? "text-normal" : "text-slate-500")} data-live={state.device_online} />
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-2 rounded-lg border border-slate-700/55 bg-slate-950/30 p-1">
                {[
                  ["simulation", "仿真演示", Radio],
                  ["hardware", "串口硬件", Usb],
                ].map(([value, label, Icon]) => (
                  <button
                    key={value}
                    onClick={() => setSource(value)}
                    className={cn(
                      "flex h-9 items-center justify-center gap-2 rounded-md text-xs transition",
                      source === value
                        ? "border border-blue-500/30 bg-blue-50 text-blue-600 shadow-sm"
                        : "text-slate-500 hover:text-slate-200",
                    )}
                  >
                    <Icon className="h-3.5 w-3.5" />{label}
                  </button>
                ))}
              </div>
              <div className="grid grid-cols-[1fr_105px_76px] gap-2">
                <NativeSelect value={port} onChange={(event) => setPort(event.target.value)} disabled={source !== "hardware"} aria-label="串口">
                  {state.ports?.length ? state.ports.map((item) => <option key={item}>{item}</option>) : <option>COM3</option>}
                </NativeSelect>
                <NativeSelect value={baud} onChange={(event) => setBaud(event.target.value)} disabled={source !== "hardware"} aria-label="波特率">
                  {["115200", "57600", "9600"].map((item) => <option key={item}>{item}</option>)}
                </NativeSelect>
                <Button variant="secondary" className="px-2" onClick={scanPorts}><RefreshCw className="h-3.5 w-3.5" /></Button>
              </div>
              <NativeSelect value={experiment} onChange={(event) => setExperiment(event.target.value)} aria-label="实验组别">
                {["裸组件对照", "直接喷水", "凝胶补湿", "清洗水回用", "回用+PCM", "回用+PCM+按需控制"].map((item) => <option key={item}>{item}</option>)}
              </NativeSelect>
              <div className="grid grid-cols-[1fr_90px] gap-2">
                <Input value={sampleName} onChange={(event) => setSampleName(event.target.value)} placeholder="样品编号" />
                <NativeSelect value={interval} onChange={(event) => setIntervalValue(event.target.value)} aria-label="采样间隔">
                  {["0.5", "1.0", "2.0", "5.0"].map((item) => <option key={item} value={item}>{item}s</option>)}
                </NativeSelect>
              </div>
              <div className="grid grid-cols-2 gap-2 pt-1">
                <Button variant="primary" disabled={state.running} onClick={startExperiment}><Play className="h-4 w-4" />启动采集</Button>
                <Button variant="secondary" disabled={!state.running} onClick={() => callBridge("pause_experiment")}>
                  {state.paused ? <Play className="h-4 w-4" /> : <Pause className="h-4 w-4" />}{state.paused ? "继续" : "暂停"}
                </Button>
                <Button variant="danger" disabled={!state.running} onClick={() => callBridge("stop_experiment")}><Square className="h-4 w-4" />停止记录</Button>
                <Button variant="danger" disabled={!state.running} onClick={() => callBridge("emergency_stop")}><CircleStop className="h-4 w-4" />紧急停泵</Button>
              </div>
            </CardContent>
          </Card>

          <Card className="reveal" style={{ "--delay": "90ms" }}>
            <CardHeader>
              <div>
                <CardTitle className="flex items-center gap-2"><Droplets className="h-4 w-4 text-emerald-400" />按需清洗与补湿</CardTitle>
                <CardDescription>少量、多次，按温度与凝胶质量触发</CardDescription>
              </div>
              <Settings className="h-4 w-4 cursor-pointer text-slate-500 transition hover:text-slate-200" onClick={() => setThresholdDialog(true)} />
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center justify-between rounded-xl border border-slate-700/45 bg-slate-950/25 px-3 py-3">
                <div>
                  <p className="text-sm text-slate-200">自动补湿</p>
                  <p className="mt-0.5 text-[11px] text-slate-500">水质、压差和液位安全联锁始终生效</p>
                </div>
                <Switch checked={state.auto?.enabled} onCheckedChange={(enabled) => callBridge("set_auto", enabled, Number(dose), Number(autoInterval))} />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <label>
                  <span className="mb-1.5 block text-[11px] text-slate-500">单次补湿 / mL</span>
                  <Input type="number" value={dose} onChange={(event) => setDose(event.target.value)} />
                </label>
                <label>
                  <span className="mb-1.5 block text-[11px] text-slate-500">最小间隔 / s</span>
                  <Input type="number" value={autoInterval} onChange={(event) => setAutoInterval(event.target.value)} />
                </label>
              </div>
              <Button
                variant="success"
                className="w-full"
                onClick={() => {
                  callBridge("set_auto", state.auto?.enabled, Number(dose), Number(autoInterval));
                  setSprayDialog(true);
                }}
              >
                <Droplet className="h-4 w-4" />定量清洗 / 补湿
              </Button>
            </CardContent>
          </Card>
        </aside>

        <section className="min-w-0 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-medium uppercase tracking-[0.2em] text-blue-400/80">PV REAL-TIME MONITORING</p>
              <h2 className="mt-1 text-2xl font-semibold tracking-tight text-slate-50">光伏实时监测数据</h2>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant={state.device_online ? "green" : state.source_mode === "hardware" ? "orange" : "blue"}>
                {state.device_online ? <Wifi className="h-3 w-3" /> : <WifiOff className="h-3 w-3" />}
                {state.source_mode === "hardware" ? (state.device_online ? "硬件在线" : "等待硬件") : "仿真数据"}
              </Badge>
              <span className="inline-flex items-center gap-2 rounded-md border border-slate-700/55 bg-slate-900/45 px-2.5 py-1.5 text-xs text-slate-300">
                <span className="status-dot" style={{ color: status.color }} data-live={state.running && !state.paused} />
                {status.label}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
            <MetricCard title="裸组件温度" value={formatNumber(current?.base_temp_c)} unit="°C" icon={Thermometer} accent={statusColors.warning} delay={50} />
            <MetricCard title="复合组件温度" value={formatNumber(current?.test_temp_c)} unit="°C" icon={Thermometer} accent={statusColors.accent} delay={80} />
            <MetricCard title="实时温降" value={formatNumber(current?.temp_reduction_k, 2)} unit="K" icon={Snowflake} accent="#8B72FF" delay={110} />
            <MetricCard title="发电增益" value={formatNumber(current?.power_gain_pct, 2)} unit="%" icon={Zap} accent={statusColors.normal} delay={140} />
            <MetricCard title="累计补水" value={formatNumber(current?.makeup_water_ml, 0)} unit="mL" icon={Droplets} accent="#25C6DA" delay={170} />
            <MetricCard title="水回收率" value={formatNumber(current?.water_recovery_pct, 0)} unit="%" icon={RefreshCw} accent="#C1903F" delay={200} />
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <Card className="reveal overflow-hidden" style={{ "--delay": "150ms" }}>
              <CardHeader>
                <div>
                  <CardTitle className="flex items-center gap-2"><Gauge className="h-4 w-4 text-blue-400" />EKO MP-11 光伏测试模块</CardTitle>
                  <CardDescription>实时传回I—V曲线、峰值功率与转换效率</CardDescription>
                </div>
                <Badge variant={state.source_mode === "hardware" ? "blue" : "green"}>{state.source_mode === "hardware" ? "仪器回传" : "接口就绪"}</Badge>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  <MiniData label="Pmax" value={formatNumber(current?.test_power_w, 2)} unit="W" color="text-blue-300" />
                  <MiniData label="Vmp" value={formatNumber(current?.test_voltage_v, 2)} unit="V" color="text-blue-300" />
                  <MiniData label="Imp" value={formatNumber(current?.test_current_a, 2)} unit="A" color="text-blue-300" />
                  <MiniData label="发电增益" value={formatNumber(current?.power_gain_pct, 2)} unit="%" color="text-emerald-300" />
                </div>
                <div className="mt-3 flex items-center justify-between rounded-lg border border-blue-500/15 bg-blue-50 px-3 py-2 text-[11px] text-blue-600">
                  <span>测试接口：EKO MP-11 / 电子负载数据帧</span>
                  <span className="font-mono">实时 · {formatNumber(current?.irradiance_w_m2, 0)} W/m²</span>
                </div>
              </CardContent>
            </Card>

            <Card className="reveal overflow-hidden" style={{ "--delay": "185ms" }}>
              <CardHeader>
                <div>
                  <CardTitle className="flex items-center gap-2"><Thermometer className="h-4 w-4 text-orange-400" />K型热电偶温度采集模块</CardTitle>
                  <CardDescription>四通道实时温度：裸组件、复合组件、PCM、水凝胶</CardDescription>
                </div>
                <Badge variant={state.device_online ? "green" : state.source_mode === "hardware" ? "orange" : "blue"}>
                  {state.device_online ? "4通道在线" : state.source_mode === "hardware" ? "等待采集" : "仿真通道"}
                </Badge>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  {[
                    ["CH1 裸组件", current?.base_temp_c, "text-orange-300"],
                    ["CH2 复合组件", current?.test_temp_c, "text-blue-300"],
                    ["CH3 PCM", current?.pcm_temp_c, "text-violet-300"],
                    ["CH4 水凝胶", current?.gel_temp_c, "text-emerald-300"],
                  ].map(([label, value, color]) => (
                    <MiniData key={label} label={label} value={formatNumber(value, 1)} unit="°C" color={color} />
                  ))}
                </div>
                <div className="mt-3 flex items-center justify-between rounded-lg border border-orange-500/15 bg-orange-50 px-3 py-2 text-[11px] text-orange-600">
                  <span>传感器：K型热电偶 + MAX31855冷端补偿</span>
                  <span className="font-mono">1 s 实时回传</span>
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <Card className="reveal overflow-hidden" style={{ "--delay": "170ms" }}>
              <CardHeader>
                <div>
                  <CardTitle className="flex items-center gap-2"><FlaskConical className="h-4 w-4 text-emerald-400" />水凝胶蒸发参数</CardTitle>
                  <CardDescription>湿态储水、缓释蒸发与干态辐射状态</CardDescription>
                </div>
                <Badge variant={gelLevel > 35 ? "green" : gelLevel > 18 ? "orange" : "red"}>{gelLevel > 35 ? "湿润" : gelLevel > 18 ? "待补湿" : "缺水"}</Badge>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  <MiniData label="凝胶质量" value={formatNumber(current?.gel_mass_g, 0)} unit="g" />
                  <MiniData label="含水量" value={formatNumber(current?.moisture_pct, 0)} unit="%" color={gelLevel > 35 ? "text-emerald-300" : "text-orange-300"} />
                  <MiniData label="瞬时喷淋" value={formatNumber(current?.spray_flow_ml_min, 0)} unit="mL/min" />
                  <MiniData label="控制方式" value={state.auto?.enabled ? "自动" : "手动"} unit="" color={state.auto?.enabled ? "text-emerald-300" : "text-orange-300"} />
                </div>
                <div className="mt-4">
                  <div className="mb-2 flex justify-between text-[11px] text-slate-500">
                    <span>蒸发可用水比例</span><span>{formatNumber(gelLevel, 0)}%</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                    <div className="h-full rounded-full bg-gradient-to-r from-emerald-600 to-emerald-400 transition-all duration-500" style={{ width: `${Math.max(3, Math.min(100, gelLevel))}%` }} />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="reveal overflow-hidden" style={{ "--delay": "210ms" }}>
              <CardHeader>
                <div>
                  <CardTitle className="flex items-center gap-2"><Snowflake className="h-4 w-4 text-violet-400" />相变储能削峰参数</CardTitle>
                  <CardDescription>PCM仅承担峰值热负荷，不作为持续排热热沉</CardDescription>
                </div>
                <Badge variant={pcmPhase === "峰值削峰" ? "orange" : pcmPhase === "相变窗口" ? "blue" : "neutral"}>{pcmPhase}</Badge>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  <MiniData label="PCM温度" value={formatNumber(current?.pcm_temp_c)} unit="°C" color="text-violet-300" />
                  <MiniData label="相变窗口" value="38–45" unit="°C" />
                  <MiniData label="凝胶温度" value={formatNumber(current?.gel_temp_c)} unit="°C" />
                  <MiniData label="环境温度" value={formatNumber(current?.ambient_temp_c)} unit="°C" />
                </div>
                <div className="mt-4 grid grid-cols-3 gap-1.5">
                  {["低温待机", "相变窗口", "峰值削峰"].map((phase, index) => (
                    <div key={phase} className={cn(
                      "rounded-md border px-2 py-2 text-center text-[10px] transition",
                      pcmPhase === phase
                        ? "border-violet-400/35 bg-violet-500/15 text-violet-200"
                        : "border-slate-800 bg-slate-950/25 text-slate-600",
                    )}>
                      <span className="mb-1 block h-1.5 rounded-full bg-current opacity-65" />
                      {phase}
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          <Card className="reveal" style={{ "--delay": "250ms" }}>
            <CardHeader>
              <div>
                <CardTitle className="flex items-center gap-2"><ChartNoAxesCombined className="h-4 w-4 text-blue-400" />实时监测曲线</CardTitle>
                <CardDescription>每秒平滑刷新，保留最近240组同步数据</CardDescription>
              </div>
              <Badge variant="neutral"><Clock3 className="h-3 w-3" />{formatNumber(current?.irradiance_w_m2, 0)} W/m²</Badge>
            </CardHeader>
            <CardContent>
              <Tabs defaultValue="temperatures">
                <TabsList>
                  <TabsTrigger value="temperatures">温度与相变趋势</TabsTrigger>
                  <TabsTrigger value="water">梯级用水流量</TabsTrigger>
                </TabsList>
                <TabsContent value="temperatures"><TemperatureChart series={state.series} /></TabsContent>
                <TabsContent value="water"><WaterChart series={state.series} /></TabsContent>
              </Tabs>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-[0.85fr_1.15fr]">
            <Card className="reveal" style={{ "--delay": "290ms" }}>
              <CardHeader>
                <div>
                  <CardTitle className="flex items-center gap-2"><BellRing className="h-4 w-4 text-orange-400" />运行状态与告警</CardTitle>
                  <CardDescription>水质、液位、过滤和温度边界状态</CardDescription>
                </div>
                <Badge variant={activeAlarms.length ? "red" : "green"}>{activeAlarms.length ? `${activeAlarms.length} 项告警` : "系统正常"}</Badge>
              </CardHeader>
              <CardContent className="space-y-2">
                <div className="rounded-xl border border-slate-700/40 bg-slate-950/25 p-3">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-2 text-xs text-slate-300"><ShieldAlert className="h-4 w-4 text-normal" />回用水安全</span>
                    <Badge variant={normalWater ? "green" : "red"}>{normalWater ? "允许补湿" : "禁止补湿"}</Badge>
                  </div>
                  <div className="mt-3 grid grid-cols-3 gap-2 text-center">
                    {[
                      ["水箱", `${formatNumber(current?.water_tank_pct, 0)}%`, state.thresholds.low_tank_pct],
                      ["滤压", `${formatNumber(current?.filter_pressure_drop_kpa, 1)}kPa`, state.thresholds.high_filter_dp_kpa],
                      ["浊度", `${formatNumber(current?.turbidity_ntu, 1)}NTU`, state.thresholds.high_turbidity_ntu],
                    ].map(([label, value]) => (
                      <div key={label} className="rounded-lg bg-slate-900/55 px-2 py-2">
                        <p className="text-[10px] text-slate-600">{label}</p><p className="metric-number mt-1 text-xs text-slate-200">{value}</p>
                      </div>
                    ))}
                  </div>
                </div>
                {activeAlarms.length ? activeAlarms.map((item) => (
                  <div key={item} className="flex items-center gap-2 rounded-lg border border-red-500/20 bg-red-500/[0.055] px-3 py-2 text-xs text-red-300">
                    <ShieldAlert className="h-3.5 w-3.5" />{item}
                  </div>
                )) : (
                  <div className="flex items-center gap-2 rounded-lg border border-emerald-500/15 bg-emerald-500/[0.045] px-3 py-2 text-xs text-emerald-300">
                    <Gauge className="h-3.5 w-3.5" />温度、液位、过滤压差和粒径阈值均在正常范围
                  </div>
                )}
                <div className="grid grid-cols-2 gap-2">
                  <MiniData label="玻璃透光率" value={formatNumber(current?.glass_transmittance_pct, 1)} unit="%" color="text-blue-300" />
                  <MiniData label="泵功率" value={formatNumber(current?.pump_power_w, 1)} unit="W" color="text-emerald-300" />
                </div>
              </CardContent>
            </Card>

            <Card className="reveal" style={{ "--delay": "330ms" }}>
              <CardHeader>
                <div>
                  <CardTitle className="flex items-center gap-2"><ScrollText className="h-4 w-4 text-slate-400" />实时运行日志</CardTitle>
                  <CardDescription>采集、补水、安全联锁和硬件确认事件</CardDescription>
                </div>
                <Badge variant="neutral">{state.logs?.length || 0} 条</Badge>
              </CardHeader>
              <CardContent><LogPanel logs={state.logs || []} /></CardContent>
            </Card>
          </div>

          <footer className="flex flex-wrap items-center justify-between gap-2 px-1 pb-2 text-[11px] text-slate-600">
            <span>清洗水梯级利用 · 水凝胶蒸发 · 低温相变材料峰值削峰</span>
            <span className="flex items-center gap-2"><span className="status-dot text-blue-400" />嵌入式测控平台 · {state.version}</span>
          </footer>
        </section>
      </main>

      <ThresholdDialog
        open={thresholdDialog}
        onOpenChange={setThresholdDialog}
        thresholds={state.thresholds}
        onSave={async (values) => {
          const result = await callBridge("update_thresholds", values);
          if (result) setThresholdDialog(false);
        }}
      />
      <ManualSprayDialog
        open={sprayDialog}
        onOpenChange={setSprayDialog}
        volume={dose}
        setVolume={setDose}
        onConfirm={manualSpray}
        hardware={state.source_mode === "hardware"}
      />
      {toast ? (
        <div className={cn(
          "fixed bottom-5 right-5 z-[60] max-w-sm rounded-xl border px-4 py-3 text-sm shadow-2xl backdrop-blur-xl",
          toast.type === "error"
            ? "border-red-500/35 bg-red-950/90 text-red-200"
            : toast.type === "warning"
              ? "border-orange-500/35 bg-orange-950/90 text-orange-200"
              : "border-emerald-500/35 bg-emerald-950/90 text-emerald-200",
        )}>
          {toast.message}
        </div>
      ) : null}
    </div>
  );
}
