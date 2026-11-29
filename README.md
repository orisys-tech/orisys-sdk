# Orisys SDK

叠动科技视触觉传感器配套的 Python SDK，提供图像采集、拼接、稠密光流、Helmholtz-Hodge 分解、接触与深度估计，以及可运行的示例。


```bash
python -m pip install orisys
```

支持 Python 3.10 / 3.11 / 3.12，Windows x64 与 Ubuntu x64。

## 快速开始

```bash
python -c "import orisys; print(orisys.__version__)"
python -c "import orisys; print(orisys.list_config())"
```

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

示例随 wheel 一起分发，位于 `orisys/examples/`。也可以从项目仓库获取：

```bash
python examples/basic_pipeline.py -v 0 -c box
python examples/finger_pipeline.py --camera_id 0 --config finger
```

无相机时可以改用视频文件：

```bash
python examples/finger_pipeline.py --video ./sample.mp4 --config finger
```

## 支持与反馈

- 官网：[https://www.orisys-tech.cn](https://www.orisys-tech.cn)
- [快速开始](https://github.com/Orisys-Tech/orisys-sdk/blob/main/docs/get_started.md) · [API 参考](https://github.com/Orisys-Tech/orisys-sdk/blob/main/docs/api.md) · [示例](https://github.com/Orisys-Tech/orisys-sdk/tree/main/examples)
- [问题反馈](https://github.com/Orisys-Tech/orisys-sdk/issues)
