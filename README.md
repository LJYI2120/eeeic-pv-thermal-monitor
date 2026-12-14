# 清洗水梯级利用与水凝胶—低温相变材料耦合的光伏组件除尘控温系统

第六届高校电气电子工程创新大赛赛道A硬件作品“清洗水梯级利用与水凝胶—低温相变材料耦合的光伏组件除尘控温系统”的配套监测、控制与演示软件。

![监测平台界面](docs/screenshot.png)

## 核心功能

- 清洗水回收、过滤和背面水凝胶补湿数据监测；
- 组件、PCM、凝胶、环境和水路温度测量；
- 温降、发电增益、累计补水量、水回收率和玻璃透光率实时显示；
- 水箱液位、凝胶质量、喷水流量、浊度、过滤压差和泵功率监测；
- 按温度、凝胶质量和透光率自动补湿，也支持手动清洗/补湿；
- 硬件模式手动补湿前确认，并提供独立“紧急停泵”按钮；
- 可编辑高温、缺水、低液位、过滤堵塞和浑浊度阈值；
- 高温、缺液、缺水、过滤堵塞和回收水浑浊报警；
- 自动导出UTF-8 CSV和实验摘要JSON；
- 串口硬件模式及无需硬件的仿真演示模式。

## 运行

```powershell
python -m pip install -r requirements.txt
python main.py
```

无图形界面自检：

```powershell
python main.py --smoke-test
```

## 构建Windows成品

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

生成文件：`dist/EEEIC_PV_Thermal_Monitor.exe`。

桌面界面由React、Tailwind CSS、Radix/shadcn风格组件和Recharts构成，通过pywebview嵌入原生窗口。脚本会自动执行：

```powershell
cd web
npm install
npm run build
```

旧版Tkinter界面仍可通过`python main.py --legacy-ui`启动，默认启动新版工业测控Dashboard。

## 实验组别

- 裸组件对照
- 直接喷水
- 凝胶补湿
- 清洗水回用
- 回用+PCM
- 回用+PCM+按需控制

## 自动补湿逻辑

软件以定时检查作为最低保障。满足以下任一条件且达到最小补湿间隔时执行一次定量补湿：

- 组件温度超过58 ℃；
- 凝胶质量低于330 g；
- 玻璃透光率低于86%。

单次补水量和最小间隔可在左侧设置。现场应用应增加水箱低液位、管路压力和硬件超时保护。
过滤压差过高、回收水浑浊或水箱液位不足时，软件不会自动启动补湿。

## 串口协议

详细字段、上传数据帧和补湿命令见[`docs/serial-protocol.md`](docs/serial-protocol.md)。

## ESP32实机控制

[`firmware`](firmware)目录包含可直接编译的ESP32参考固件，支持SHT31、DS18B20、HX711、流量计、浊度/压差/液位模拟量、INA219和泵阀继电器控制。默认引脚、标定方法和真实接入顺序见[`firmware/docs/wiring_and_calibration.md`](firmware/docs/wiring_and_calibration.md)。

固件本地实施低水位、漏水、急停和泵连续运行超时保护；PC端实施数据超时、过滤压差、回收水浑浊和自动补湿控制。即使USB通信中断，开发板仍会停止危险泵阀动作。

## 数据真实性

仿真模式所有CSV行均写入`data_type=DEMO`，备注为“仿真数据，仅用于界面演示”。硬件模式写入`data_type=HARDWARE`。不得将仿真数据作为实测结果用于竞赛报告。

## 测试

```powershell
python -m unittest discover -s tests -v
```

## 版权与授权

本仓库当前未声明开源许可证。公开可见不等于授权复制、修改、分发或商业使用；如需开放复用，请由权利人明确选择并添加许可证。

版权所有 © 2026 刘俊逸，保留一切权利。源代码、文档和设计材料均为作者知识产权。未经作者书面授权，不得复制、修改、二次分发、用于竞赛或商业项目。

授权申请联系：`748942850@qq.com`
