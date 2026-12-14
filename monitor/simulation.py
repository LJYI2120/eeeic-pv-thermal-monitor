from __future__ import annotations

import math
import random
import time
from datetime import datetime

from .model import Sample


class DemoGenerator:
    """Simulation for cascade cleaning-water use and hydrogel cooling."""

    def __init__(
        self,
        *,
        cycle_s: float = 180.0,
        peak_irradiance: float = 950.0,
        pv_area_m2: float = 1.0,
        seed: int | None = None,
    ):
        self.cycle_s = max(30.0, cycle_s)
        self.peak_irradiance = max(100.0, peak_irradiance)
        self.pv_area_m2 = max(0.05, pv_area_m2)
        self.random = random.Random(seed)
        self.base_voltage = 31.2
        self.base_current = 7.4
        self.tank_capacity_ml = 2000.0
        self.water_tank_ml = 1700.0
        self.makeup_water_ml = 0.0
        self.recovered_water_ml = 0.0
        self.gel_mass_g = 420.0
        self.gel_dry_mass_g = 120.0
        self.spray_remaining_ml = 0.0
        self.spray_rate_ml_min = 180.0
        self.turbidity_ntu = 7.0
        self.filter_dp_kpa = 0.8
        self.pump_power_w = 0.0
        self.glass_transmittance_pct = 88.5
        self.last_elapsed = 0.0

    def request_spray(self, volume_ml: float) -> float:
        volume_ml = max(5.0, min(float(volume_ml), 500.0))
        volume_ml = min(volume_ml, self.water_tank_ml)
        if volume_ml <= 0:
            return 0.0
        self.spray_remaining_ml += volume_ml
        self.water_tank_ml -= volume_ml
        self.makeup_water_ml += volume_ml
        return volume_ml

    def emergency_stop(self) -> None:
        self.spray_remaining_ml = 0.0
        self.pump_power_w = 0.0

    def _update_spray(self, dt_s: float, experiment: str):
        if self.spray_remaining_ml <= 0:
            self.pump_power_w = 0.0
            return 0.0
        max_volume = self.spray_rate_ml_min / 60.0 * dt_s
        sprayed = min(max_volume, self.spray_remaining_ml)
        self.spray_remaining_ml -= sprayed
        uses_recovery = "回用" in experiment
        recovered = sprayed * 0.68 if uses_recovery else 0.0
        self.recovered_water_ml += recovered
        self.water_tank_ml = min(self.tank_capacity_ml, self.water_tank_ml + recovered)
        if "凝胶" in experiment or uses_recovery:
            self.gel_mass_g = min(720.0, self.gel_mass_g + sprayed * 0.55)
        self.glass_transmittance_pct = min(
            96.0, self.glass_transmittance_pct + sprayed * 0.025
        )
        self.turbidity_ntu = min(26.0, self.turbidity_ntu + sprayed * 0.015)
        self.filter_dp_kpa = min(9.5, self.filter_dp_kpa + recovered * 0.0008)
        self.pump_power_w = 3.5 if self.spray_remaining_ml > 0 else 0.0
        return sprayed

    def next_sample(self, elapsed_s: float, experiment: str) -> Sample:
        dt_s = max(0.0, min(10.0, elapsed_s - self.last_elapsed))
        self.last_elapsed = elapsed_s
        sprayed_ml = self._update_spray(dt_s, experiment)
        phase = 2.0 * math.pi * (elapsed_s % self.cycle_s) / self.cycle_s
        daylight = 0.5 - 0.5 * math.cos(phase)
        irradiance = 180.0 + (self.peak_irradiance - 180.0) * daylight
        ambient = 27.0 + 5.0 * daylight + self.random.uniform(-0.15, 0.15)
        base_temp = (
            ambient
            + 6.0
            + 0.054 * irradiance
            + 0.7 * math.sin(phase * 1.1)
            + self.random.uniform(-0.18, 0.18)
        )

        moisture = max(
            0.0, min(1.0, (self.gel_mass_g - self.gel_dry_mass_g) / 420.0)
        )
        evaporation_loss = (
            0.008 + 0.030 * max(0.0, irradiance - 250.0) / 700.0
        ) * moisture * dt_s
        gel_used = any(key in experiment for key in ("凝胶", "回用"))
        if not gel_used:
            evaporation_loss = 0.0
        self.gel_mass_g = max(self.gel_dry_mass_g, self.gel_mass_g - evaporation_loss)

        group_factor = {
            "裸组件对照": 0.0,
            "直接喷水": 0.45,
            "凝胶补湿": 0.62,
            "清洗水回用": 0.78,
            "回用+PCM": 0.90,
            "回用+PCM+按需控制": 1.00,
        }.get(experiment, 0.75)
        moisture_effect = 0.35 + 0.65 * moisture
        spray_effect = 0.12 if sprayed_ml > 0 else 0.0
        available_delta = 5.0 + 0.0048 * irradiance
        transient = 0.82 + 0.18 * min(1.0, elapsed_s / 25.0)
        reduction = (
            group_factor
            * available_delta
            * transient
            * (moisture_effect + spray_effect)
        )
        test_temp = base_temp - reduction + self.random.uniform(-0.08, 0.08)

        pcm_temp = test_temp - (1.5 if "PCM" in experiment else 0.0)
        gel_temp = test_temp - 0.8 * moisture
        base_v = max(20.0, self.base_voltage - 0.090 * (base_temp - 25.0))
        test_v = max(20.0, self.base_voltage - 0.090 * (test_temp - 25.0))
        transmittance_factor = self.glass_transmittance_pct / 92.0
        base_i = max(0.0, self.base_current * irradiance / 1000.0)
        test_i = base_i * transmittance_factor * 1.005
        efficiency = 0.205 * (1.0 - 0.0035 * (test_temp - 25.0))
        base_power = (
            irradiance
            * self.pv_area_m2
            * efficiency
            * (1.0 - 0.0035 * (base_temp - test_temp))
            * 0.945
        )
        test_power = irradiance * self.pv_area_m2 * efficiency * transmittance_factor

        if sprayed_ml <= 0:
            self.glass_transmittance_pct = max(
                72.0, self.glass_transmittance_pct - 0.0003 * dt_s
            )

        return Sample(
            timestamp=datetime.now().isoformat(timespec="seconds"),
            elapsed_s=elapsed_s,
            data_type="DEMO",
            experiment=experiment,
            irradiance_w_m2=irradiance,
            ambient_temp_c=ambient,
            base_temp_c=base_temp,
            test_temp_c=test_temp,
            pcm_temp_c=pcm_temp,
            gel_temp_c=gel_temp,
            relative_humidity_pct=30.0 + 8.0 * (1.0 - daylight),
            wind_speed_m_s=1.4 + 0.4 * math.sin(phase * 0.7),
            base_voltage_v=base_v,
            base_current_a=base_i,
            base_power_w=base_power,
            test_voltage_v=test_v,
            test_current_a=test_i,
            test_power_w=test_power,
            efficiency_pct=efficiency * 100.0,
            water_tank_pct=self.water_tank_ml / self.tank_capacity_ml * 100.0,
            gel_mass_g=self.gel_mass_g,
            spray_flow_ml_min=self.spray_rate_ml_min if sprayed_ml > 0 else 0.0,
            makeup_water_ml=self.makeup_water_ml,
            recovered_water_ml=self.recovered_water_ml,
            turbidity_ntu=self.turbidity_ntu,
            filter_pressure_drop_kpa=self.filter_dp_kpa,
            pump_power_w=self.pump_power_w,
            glass_transmittance_pct=self.glass_transmittance_pct,
            note="仿真数据，仅用于界面演示",
        )
