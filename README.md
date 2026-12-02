# Orisys SDK

使用叠动科技的视触觉相机或已有录像，在 Python 中读取触觉图像，观察接触区域、光流与深度。以下单指示例使用 SDK 0.8.1。

```bash
python -m pip install "orisys==0.8.1"
```

支持 Python 3.10 / 3.11 / 3.12，Windows x64 与 Ubuntu x64。

## 用一根手指读取接触状态

连接一台 Finger R02 相机，在任意目录运行 wheel 自带的示例。按 Ctrl+C 停止。也可用自己的录像回放，读完自动结束。

```bash
python -m orisys.examples.read_contact --camera 0
# 回放录像
python -m orisys.examples.read_contact --video index.mp4
```

一次录像回放得到以下两行。第 1 帧已处理，未检测到接触。第 85 帧检测到接触，最大接触区在处理后图像上覆盖 155 个像素。像素数随接触区域和图像分辨率变化。

```text
frame=1 status=no_contact
frame=85 status=detected pixel_count=155
```

使用 GitHub 示例时，下载与 SDK 配套的 `v0.8.1`，从仓库根目录运行 `python examples/read_contact.py --camera 0`。[示例源码](https://github.com/Orisys-Tech/orisys-sdk/blob/v0.8.1/examples/read_contact.py) · [从同帧取得图像和坐标](https://github.com/Orisys-Tech/orisys-sdk/blob/v0.8.1/docs/get_started.md)

## 安装选项

- `orisys` — CPU / 基础流程
- `orisys[gui]` — Open3D 网格可视化（`orisys.finger.UVMeshViewer`）
- `orisys[cuda12]` / `orisys[cuda13]` — NVIDIA GPU 加速
- `orisys[gui,cuda12]` — GUI + CUDA 12

`orisys[cuda]` 与 `orisys[cuda12]` 等价。

## 配置

配置解析顺序：

1. 显式 JSON 文件路径
2. 内置配置名（`box`、`mini`、`finger` 等）
3. 产品别名（如 `dd02` -> `dd02-ov`）
4. 向后兼容的 JSON `"name"` 匹配

```python
import orisys

sensor = orisys.Sensor(0, config_name="box")
print(sensor.filters_state())
```

## 示例

SDK 0.8.1 将 `mini_pipeline.py` 并入 `basic_pipeline.py`。安装 wheel 后，在任意目录运行下列命令。默认使用 BOX，MINI 需显式选择 `-c mini`。

```bash
python -m orisys.examples.basic_pipeline
python -m orisys.examples.basic_pipeline -c mini
```

从配套 GitHub 仓库根目录运行：

```bash
python examples/basic_pipeline.py -v 0 -c box
python examples/basic_pipeline.py -v 0 -c mini
python examples/finger_pipeline.py --camera_id 0 --config finger
```

无相机时可以改用视频文件：

```bash
python examples/finger_pipeline.py --video ./sample.mp4 --config finger
```

## 支持与反馈

- 官网：[https://www.orisys-tech.cn](https://www.orisys-tech.cn)
- [快速开始](https://github.com/Orisys-Tech/orisys-sdk/blob/v0.8.1/docs/get_started.md) · [API 参考](https://github.com/Orisys-Tech/orisys-sdk/blob/v0.8.1/docs/api.md) · [示例](https://github.com/Orisys-Tech/orisys-sdk/tree/v0.8.1/examples)
- [问题反馈](https://github.com/Orisys-Tech/orisys-sdk/issues)
