---
title: 快速开始
description: 安装并运行 Orisys SDK 的基础步骤
---

# 快速开始

## 读取一根手指

准备一段 Finger R02 录像，或连接一台相机。即使手指没有接触物体，也能从输出的源帧号判断是否成功读到了图像。

在 Python 3.10–3.12 环境中安装本示例对应的 SDK 0.8.1，然后从任意目录读取你的 Finger R02 录像。

```bash
python -m pip install "orisys==0.8.1"
python -m orisys.examples.read_contact --video index.mp4
```

将 `index.mp4` 换成自己的录像路径，读完自动退出。实时读取用 `--camera 0`，按 Ctrl+C 停止。如果已下载 GitHub 的 `v0.8.1` 示例，也可从仓库根目录运行 `python examples/read_contact.py --camera 0`。下面是一次回放中的两行。

```text
frame=1 status=no_contact
frame=85 status=detected pixel_count=155
```

`frame` 是源帧号，`status` 是 SDK 的 `detection_status`。第 1 帧已处理，未检测到接触。第 85 帧最大接触区在处理后图像上覆盖 155 个像素。仅在 `detected` 时输出 `pixel_count`。要取得二维坐标，使用下方的同帧接口。[可视化示例](../examples/README.md#start-here)

### 在自己的程序中取坐标

```python
from orisys import Sensor

with Sensor.open(source="index.mp4", profile="finger-r02", sensor_id="index",
                 include=("image", "contact")) as sensor:
    frame = sensor.read(timeout=2.0)
    image, contact = frame.image, frame.contact
    print(image.shape, contact.detection_status)
    if contact.detection_status == "detected":
        print(contact.contacts[0].centroid_domain_px)
```

读取超时会抛出 `TimeoutError`；录像已读尽会抛出 `EOFError`。只有 `detected` 状态下才读取 `contacts[0]`。[读帧接口](api.md#sensor-v1)

### 增加第二根手指

为每一路输入取唯一名称。下面的两段录像各读五帧，结果按到达顺序交付。两段录像都足够长时，最后应分别看到 `index` 和 `thumb` 的 `read=5` 摘要。五指时再加三组输入即可。

```bash
python examples/read_multiple_sensors.py --video index finger-r02 index.mp4 --video thumb finger-r02 thumb.mp4 --frames 5
```

## 安装环境

支持 Windows、Ubuntu 和 Python 3.10 至 3.12。

项目链接：

- PyPI 安装页：[https://pypi.org/project/orisys/](https://pypi.org/project/orisys/)
- 项目文档/代码：[https://github.com/Orisys-Tech/orisys-sdk](https://github.com/Orisys-Tech/orisys-sdk)

## 基础环境设置

已有独立 Python 环境可直接安装 SDK。使用 [Anaconda](https://www.anaconda.com/download) 时，在终端或 Anaconda Prompt 中建立环境：

```bash
conda create -n orisys python=3.10
conda activate orisys
```

首次回放可使用 CPU。需要 GPU 时，请安装与设备匹配的 [CUDA Toolkit](https://developer.nvidia.com/cuda/toolkit) 及 cuDNN，并按下方安装说明选择对应的 CuPy。

## 安装 orisys SDK

本页单指示例对应 SDK 0.8.1，可使用 PyPI 或配套的 wheel 安装。

### 使用 PyPI 安装（推荐）
确认已经激活 `orisys` 虚拟环境后，运行：

```bash
python -m pip install "orisys==0.8.1"
```

如果需要升级到最新版本，运行：

```bash
pip install --upgrade orisys
```

如果当前网络无法访问 PyPI，或需要安装客服提供的指定版本，可以使用下方 `.whl` 文件安装方式。

### 使用 .whl 文件安装（离线或指定版本）
从官方渠道获取 .whl 文件，文件名格式通常为：
orisys-{版本}-{Python版本}-{Python版本}-{操作系统}_{硬件架构}.whl
例如 `orisys-<版本>-cp310-cp310-win_amd64.whl` 表示：

版本：`<版本>`（以实际下载的文件名为准，可用 `python -c "import orisys; print(orisys.__version__)"` 确认）
Python 版本：3.10（cp310）
操作系统：Windows（win）
硬件架构：64位（amd64）

请根据您的系统选择对应的文件，或者咨询客服索取。

将下载好的 `.whl` 文件放在一个文件夹中，打开命令行（确保已激活 `orisys` 环境或使用 “Anaconda Prompt”），使用 `cd` 命令切换到该文件夹，然后运行：

```bash
# 请将文件名替换为您实际下载的文件名
pip install orisys-<版本>-cp310-cp310-win_amd64.whl
```

### 安装 CuPy（可选）
注意：如果您没有安装 CUDA，或者使用 CPU 运行，可以跳过这一步。

CuPy 是一个与 NumPy 类似但支持 GPU 加速的库，您需要根据您安装的 CUDA 版本选择对应的 CuPy 版本。

方法一（使用 extras 参数，推荐）：
在安装 orisys 时，可以直接指定 CUDA 版本，pip 会自动安装配套的 CuPy：

```bash
# 如果您的 CUDA 版本是 12.x
pip install "orisys[cuda12]"

# 如果您的 CUDA 版本是 13.x
pip install "orisys[cuda13]"
```
如果之前已经安装了 orisys，可以单独安装 CuPy：

方法二（手动安装）：

```bash
# CUDA 12.x
pip install "cupy-cuda12x>=12.3.0"

# CUDA 13.x
pip install "cupy-cuda13x>=13.0.0"
```

### 测试安装
在已激活的环境中查看已安装的版本：

```bash
python -c "import orisys; print(orisys.__version__)"
```

## 在旧构造接口中选择设备力标定

摄像头编号与设备 ID 是两个独立参数。命令中的 `-v 0` 或 `--camera_id 0` 只表示选择第 0 个视频源；`device_id` 才是传感器的设备编号（SN），目前需要人工确认并填写。

将**这台设备实际测得**的标定 JSON 放在自行选择的目录中，不要放进 SDK 的 `config/`，也不要覆盖 `sensors/<产品>/force_calibration.json`。目录结构如下，路径可由用户更改：

```text
D:/orisys_data/calibrations/
├── box/
│   └── BOX-001.json
├── mini/
│   └── MINI-001.json
└── finger/
    └── FINGER-001.json
```

例如，使用 `BOX-001` 时，`calibration_dir` 指向上图的 `calibrations` 目录，`device_id` 填 `BOX-001`：

```python
import orisys

sensor = orisys.Sensor(
    0,  # 摄像头编号，不是设备 ID
    config_name="box",
    calibration_dir="D:/orisys_data/calibrations",
    device_id="BOX-001",
    verbose=True,
)
try:
    print(sensor.calibration.source_path if sensor.calibration else "未加载标定")
    print(sensor.force_units)  # 依次为 FN、FX、FY 的单位
finally:
    sensor.disconnect()
```
或者使用命令：
```bash
python examples/basic_pipeline.py -v 0 -c box --calibration-dir data/calibrations --device-id BOX-001
```

若该设备的标定文件不存在，SDK 不应用标定，力值保持 raw，也不会回退到产品默认标定。若文件存在，但其中的设备 ID、产品类型或测量设置与当前设备不匹配，SDK 会报错。手指示例也支持 `--calibration-dir` 与 `--device-id`。

### 运行示例程序

BOX 和 MINI 共用 `basic_pipeline.py`，可查看光流、接触区域与深度。原 `mini_pipeline.py` 用户请选择 `-c mini`。省略配置时使用 BOX。

先确认相机编号：

- Windows 可在 PowerShell 运行 `Get-PnpDevice -PresentOnly -Class Camera` 查看已连接设备，再确认对应的 OpenCV 相机编号。
- Ubuntu：运行 `v4l2-ctl --list-devices`，从新增的设备名取编号（`/dev/video0` 即 ID `0`）。

安装 wheel 后，在任意目录运行（相机编号以 `0` 为例）：

```bash
python -m orisys.examples.basic_pipeline -v 0 -c box
python -m orisys.examples.basic_pipeline -v 0 -c mini
```

从配套 GitHub 仓库运行 MINI 时，使用 `python examples/basic_pipeline.py -c mini`。窗口中按 `q` 退出、按 `r` 重置跟踪器。无相机时可将 `-v 0` 换成 `-v recording.mp4`，加 `--no-show` 即可只看终端读数。
