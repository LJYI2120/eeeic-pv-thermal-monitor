from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from monitor import __version__
from monitor.logger import default_records_dir
from monitor.model import sample_from_serial
from monitor.serial_source import available_ports
from monitor.simulation import DemoGenerator
from monitor.web_controller import WebController


def run_smoke_test() -> int:
    generator = DemoGenerator(seed=7)
    generator.request_spray(30)
    samples = [
        generator.next_sample(index * 2.0, "回用+PCM+按需控制") for index in range(8)
    ]
    if not all(sample.temp_reduction_k > 0 for sample in samples):
        raise RuntimeError("Simulation temperature reduction is not positive")
    if not all(sample.test_power_w > sample.base_power_w for sample in samples):
        raise RuntimeError("Simulation power gain is not positive")
    parsed = sample_from_serial(
        {
            "irradiance": 900,
            "t_ambient": 30,
            "t_base": 62,
            "t_test": 52,
            "v_base": 31,
            "i_base": 5,
            "v_test": 31,
            "i_test": 5.25,
            "water_tank_pct": 73,
            "gel_mass_g": 410,
            "makeup_water_ml": 90,
            "recovered_water_ml": 60,
            "turbidity_ntu": 8,
            "filter_dp_kpa": 1.1,
            "pump_power_w": 3.5,
            "glass_transmittance_pct": 92,
        },
        experiment="清洗水回用",
        elapsed_s=3,
    )
    result = {
        "version": __version__,
        "demo_samples": len(samples),
        "last_demo_sample": samples[-1].to_dict(),
        "serial_parse": parsed.to_dict(),
        "ports": available_ports(),
        "records_dir": str(default_records_dir()),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Photovoltaic dust-removal and thermal-control monitor")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Validate simulation and serial parsing without opening the GUI",
    )
    parser.add_argument(
        "--legacy-ui",
        action="store_true",
        help="Use the legacy Tkinter dashboard",
    )
    args = parser.parse_args(argv)
    if args.smoke_test:
        return run_smoke_test()

    if args.legacy_ui:
        import tkinter as tk
        from monitor.app import MonitorApp

        root = tk.Tk()
        app = MonitorApp(root)
        app.update_clock()
        root.mainloop()
        return 0

    try:
        import webview
    except ImportError as exc:
        raise RuntimeError("缺少pywebview，请执行 pip install -r requirements.txt") from exc

    if getattr(sys, "frozen", False):
        web_root = Path(getattr(sys, "_MEIPASS")) / "web_dist"
    else:
        web_root = Path(__file__).resolve().parent / "web" / "dist"
    index_file = web_root / "index.html"
    if not index_file.exists():
        raise FileNotFoundError(
            f"未找到前端构建文件：{index_file}。请先在web目录执行 npm run build。"
        )

    controller = WebController()
    window = webview.create_window(
        f"光伏组件除尘控温监测平台 v{__version__}",
        index_file.as_uri(),
        js_api=controller,
        width=1600,
        height=1000,
        min_size=(1280, 760),
        background_color="#07111f",
    )
    window.events.closed += controller.shutdown
    webview.start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
