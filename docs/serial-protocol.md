# 串口通信协议

## 仪器映射

- **EKO MP-11**：通过串口桥或采集脚本发送`p_test`（或`test_power_w`）、`v_test`、`i_test`，软件实时显示Pmax、Vmp、Imp和发电增益。
- **K型热电偶**：ESP32通过4路MAX31855采集成`t_base`、`t_test`、`t_pcm`、`t_gel`，分别对应裸组件、复合组件、PCM和水凝胶温度。
- 建议两类仪器使用统一时间戳或将JSON采集桥接至同一个ESP32串口；未同步的数据在CSV中标注原始时间戳。

## 连接参数

- 波特率：115200
- 数据位：8
- 校验：无
- 停止位：1
- 编码：UTF-8
- 上行数据：每行一个JSON对象，以换行结束
- 下行命令：每行一个JSON对象，以换行结束

## 硬件上传数据

### 最小数据帧

```json
{"irradiance":850,"t_ambient":30,"t_base":62.3,"t_test":52.1,"v_base":30.8,"i_base":5.2,"v_test":30.9,"i_test":5.4}
```

未发送功率时，软件自动按`电压 × 电流`计算。

### 完整水路数据帧

```json
{
  "timestamp": "2026-12-13T15:20:30",
  "elapsed_s": 125,
  "experiment": "回用+PCM+按需控制",
  "irradiance_w_m2": 850,
  "ambient_temp_c": 30,
  "base_temp_c": 62.3,
  "test_temp_c": 52.1,
  "pcm_temp_c": 42.0,
  "gel_temp_c": 50.6,
  "relative_humidity_pct": 30,
  "wind_speed_m_s": 1.4,
  "base_voltage_v": 30.8,
  "base_current_a": 5.2,
  "test_voltage_v": 30.9,
  "test_current_a": 5.4,
  "water_tank_pct": 72,
  "gel_mass_g": 410,
  "spray_flow_ml_min": 180,
  "makeup_water_ml": 120,
  "recovered_water_ml": 78,
  "turbidity_ntu": 8.5,
  "filter_pressure_drop_kpa": 1.3,
  "pump_power_w": 3.4,
  "glass_transmittance_pct": 93.2
}
```

## 下行补湿命令

软件点击“立即清洗 / 补湿”，或自动触发后，会发送：

```json
{"cmd":"spray","volume_ml":30}
```

控制器收到命令后应开启低流量喷淋，并控制单次补水量。建议增加硬件超时、缺水和溢流保护。

## 字段别名

| 标准字段 | 兼容字段 |
|---|---|
| `irradiance_w_m2` | `irradiance`, `g` |
| `ambient_temp_c` | `t_ambient`, `t_amb` |
| `base_temp_c` | `t_base` |
| `test_temp_c` | `t_test` |
| `pcm_temp_c` | `t_pcm` |
| `gel_temp_c` | `t_gel` |
| `relative_humidity_pct` | `rh`, `humidity` |
| `wind_speed_m_s` | `wind`, `wind_speed` |
| `base_voltage_v` | `v_base` |
| `base_current_a` | `i_base` |
| `test_voltage_v` | `v_test` |
| `test_current_a` | `i_test` |
| `water_tank_pct` | `tank_pct`, `tank_level` |
| `gel_mass_g` | `water_remaining_g`, `water_g` |
| `spray_flow_ml_min` | `flow_ml_min`, `flow` |
| `makeup_water_ml` | `makeup_ml`, `total_spray_ml` |
| `recovered_water_ml` | `recovered_ml` |
| `turbidity_ntu` | `turbidity` |
| `filter_pressure_drop_kpa` | `filter_dp_kpa`, `filter_dp` |
| `pump_power_w` | `pump_w` |
| `glass_transmittance_pct` | `transmittance_pct`, `transmittance` |
