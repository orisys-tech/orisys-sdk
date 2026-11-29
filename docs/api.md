---
title: API Reference
description: Orisys SDK Python API 中文参考
---

# API Reference

安装见[快速开始](./get_started.md)。公开 R02 网格以米为单位，三角形索引从零起算，无需场景密钥。

```python
from orisys import load_viz_scene

parts = load_viz_scene("finger-r02")
surface = parts["sensing_surface"]
vertices, triangles = surface["vertices"], surface["triangles"]
housing = parts["housing"]
```


`resolve_bundle()` 接受目录或加密包。`load_sensor_package(profile)` 提供几何、UV domain、
`identity()` 和快照。`FingerRuntime.open_profile()` 使用声明资产与标定选择。

开发版的 `PairedMiniCapture` 支持 Mini 无序号配对。

## Sensor API

### `Sensor` 类别
#### 描述
读取视频或相机图像，计算形变、光流及力。

#### 输入参数

* **vid_src** (`int | str`, 必填): 传感器 ID、相机编号或视频路径，默认 `0`。
* **config_name** (`str`，可选): 配置名或 JSON 路径，如 `box` 或 `./config/box.json`。
* **cal_path** (`str`，可选): 标定路径；省略时按 `config_name` 读取 `sensors/<type>/force_calibration.json`。
* **auto_calibration** (`bool`): 默认 `True`；`False` 禁止未指定路径时自动查找标定。
* **poisson_backend** (`str`): HHD Poisson 后端，默认 `auto`，另有 `cupy`、`opencl`、`cpu`；`backend` 是兼容别名，同时提供须一致。
* **verbose** (`bool`，可选): 初始化及运行日志，默认 `False`。

  
#### 返回
* 用于采集、形变计算及读数的 `Sensor`。
#### 示例

```python
# Example 1：  用相机编号创建
from orisys import Sensor
sensor = Sensor(0)

# Example 2： 用视频文件创建
sensor = Sensor("/data/data.mp4")
```

### 光流选择与后端

`orisys>=0.7.4` 支持 CUDA Farneback 及 `poisson_backend`。
`tracker.algorithm="dis"` 用 CPU；`"farneback"` 用 CUDA。CUDA 禁用、组件缺失或初始化失败时警告并按 `dis_preset`、`dis_mode` 回退 DIS。参数错误或运行中失败直接报错。
`tracker.poisson_backend` 只控制 HHD，优先于构造参数；旧 `tracker.backend` 为别名，冲突报错。
`ImageSettings.from_config()` 同样接受 `poisson_backend`/`backend`。
`ImagePipeline.requested_settings` 保留请求，`settings.tracker_config` 记录实际算法及参数；
`Tracker.effective_algorithm`、`effective_device`、`fallback_reason` 提供诊断。
Schema 3 校正绑定实际算法；未证明可共用 DIS 校正。旧 schema 1/2 无算法签名。

`orisys>=0.7.5` 支持空载静止多帧平均。只有稳定帧参与归零，条件不满足时回退单帧。
`ImagePipeline.reference_frames_used` 与 `reference_fallback_reason` 可查结果。设置改变会影响空载 FN 底噪，标定不可混用。


### `Sensor.get_img` 方法

#### 描述

采集并预处理一帧。


#### 返回
* `bool`：是否成功读取图像。

#### 状态更新
* 成功时更新 `sensor.img`（BGR，`uint8`，尺寸为 `resolution_stitch`）。
#### 示例

```python
sensor.get_img() 
```
### `Sensor.compute_deformation` 方法

#### 描述

基于当前帧图像计算光流/形变向量场，并通过 HHD 分解将形变场分解为法向/切向分量，同时估计法向力、切向力与扭矩等标量输出。该方法会更新
`sensor`的形变场与力相关状态，并返回当前帧的光流场。
调用前置条件：需要先通过`get_img()`成功更新图像。

#### 输入参数
* **decompose** (`bool`，可选): 是否在计算光流后继续执行 HHD 分解，默认 `True`。
* **check_motion** (`bool`，可选): 是否启用运动检测门控。当前不推荐依赖该功能；新代码建议显式传入 `False`，让每帧都执行 HHD 分解。为兼容旧代码，函数默认值仍为 `True`。

#### 兼容参数（暂不推荐）

以下参数只在 `check_motion=True` 时生效。由于运动检测门控目前不稳定，建议在新代码中暂时不要使用：

* **threshold** (`float`，可选): 运动检测阈值，默认 `6`。
* **tail_frames** (`int`，可选): 运动低于阈值后继续解算多少帧，默认 `10`。

#### 返回

* `None`: 当 `check_motion=False` 时返回。推荐用法下不要依赖该返回值判断接触状态。
* `bool`: 仅当 `check_motion=True` 时返回运动检测结果；该模式目前暂不推荐。

#### 示例

```python
sensor.get_img()
sensor.compute_deformation(check_motion=False)
sensor.compute_contact()
```
### `Sensor.compute_contact` 方法

#### 描述
基于已计算的法向形变场进行接触区域分析，输出接触质心与轮廓等信息，并生成接触深度图，默认配置在`json`文件中，可按需调节。

调用前置条件：需先执行`compute_deformation()`。

#### 返回
`dict`为接触分析结果字典，至少包含以下键：

* **expansion_mask**: 扩张区域掩码（`np.ndarray`）。
* **contraction_mask**: 收缩区域掩码（`np.ndarray`）。
* **divergence_map**: 散度图（`np.ndarray`）。
* **centroid**: 质心坐标（单点模式为 `(x, y)`；多点模式为列表）。
* **centroid_found**: 是否检测到接触区域（`bool`）。
* **contour**: 最大轮廓或轮廓列表（可选字段，存在时返回）。

#### 状态更新

* **sensor.centroid**: 接触质心（单点为 `(x, y)`，多点为列表）。
* **sensor.centroid_found**: 是否找到质心（`bool`）。

#### 示例
```python
sensor.compute_contact()
centroid, contour, depth = sensor.read_info(
    sensor.info.CENTROID,
    sensor.info.CONTOUR,
    sensor.info.DEPTH,
)
```
### `Sensor.read_info` 方法

#### 描述

按传入参数顺序返回状态元组。

#### 输入参数

* **args**: 任意数量的 `Sensor.info` 枚举。

#### 支持的 info keys

向量/图像类

* VRAW: 原始光流场, `np.ndarray`，shape=(H, W, 2)
* VNORMAL: 法向光流场, `np.ndarray`，shape=(H, W, 2)
* VSHEAR: 切向光流场, `np.ndarray`，shape=(H, W,2)
* DEPTH: 深度场（可选）, 未启用/未生成时返回空数组`np.array([])`。

标量类

* FNORMAL: 法向力，`float`。
* FSHEARX: X切向力，`float`。
* FSHEARY: Y切向力，`float`。
* FNORMAL_RAW: 未经过低通滤波的原始法向力，`float`。
* FSHEARX_RAW: 未经过低通滤波的原始 X 切向力，`float`。
* FSHEARY_RAW: 未经过低通滤波的原始 Y 切向力，`float`。
* FPS: 输出帧率，`float`。
* CENTROID： 触碰点的坐标，(x, y)。
* CONTOUR： 触碰区域轮廓，`np.ndarray`, shape=(H, W), 未生成时返回`np.empty`

时间戳

* TIMESTAMP: 时间戳字符串（HH:MM:SS），`str`。

注：H/W 由当前`json`文件中的`resolution_stitch`配置分辨率决定。

#### 返回

元组长度等于有效参数数；类型见上述说明，未生成的向量/图像返回空数组。

#### 示例
```python
# Example 1：读取标量数据
fps, fn, fx, fy = sensor.read_info(
    sensor.info.FPS,
    sensor.info.FNORMAL,
    sensor.info.FSHEARX,
    sensor.info.FSHEARY,
)

# Example 2： 读取单个向量场（注意解包方式）
flow = sensor.read_info(sensor.info.VRAW)
```
### `Sensor.disconnect` 方法

#### 描述

释放传感器相关资源并停止后台异步线程。 调用后将关闭视频/摄像头输入源，并销毁所有 OpenCV 窗口。

建议退出前调用。

### 读取力值

```python
fn, fx, fy = sensor.read_info(
    sensor.info.FNORMAL,
    sensor.info.FSHEARX,
    sensor.info.FSHEARY,
)
```

原始力使用 `FNORMAL_RAW`、`FSHEARX_RAW`、`FSHEARY_RAW`。

## Signal Processing API

### `orisys.signal_processing.lowpass_filter` 函数

#### 描述

对一维、等间隔采样数据执行零相位 Butterworth 低通滤波，适合示例程序或图表中对历史数据做平滑处理。

默认参数为 `cutoff_hz=5.0`、`sample_rate_hz=30.0`、`order=2`。

#### 输入参数

* **data**: 一维数据序列。
* **cutoff_hz** (`float`，可选): 截止频率，默认 `5.0`。传入 `0` 时不做滤波并返回数据副本。
* **sample_rate_hz** (`float`，可选): 采样率，默认 `30.0`。
* **order** (`int`，可选): Butterworth 滤波器阶数，默认 `2`。

#### 返回

* `np.ndarray`: 滤波后的 `float64` 数组。

#### 示例

```python
from orisys.signal_processing import lowpass_filter

filtered_force = lowpass_filter(force_values, cutoff_hz=5.0, sample_rate_hz=30.0)
```

### `orisys.signal_processing.LowpassFilter` 类别

#### 描述

有状态的因果 Butterworth 低通滤波器；`process()` 逐帧处理多通道样本。

`Sensor.configure()` 使用该类。默认关闭滤波；30 fps 推荐 `cutoff_hz=5.0`、`sample_rate_hz=30.0`。

#### 输入参数

* **cutoff_hz** (`float`，可选): 截止频率，默认 `0.0`，表示关闭滤波。
* **sample_rate_hz** (`float`，可选): 采样率，默认 `30.0`。
* **order** (`int`，可选): Butterworth 滤波器阶数，默认 `2`。
* **n_channels** (`int`，可选): 每个样本的通道数，默认 `3`。

#### 常用方法

* **configure(...)**: 运行时更新 `cutoff_hz`、`sample_rate_hz` 或 `order`。
* **reset(x0=None)**: 清除滤波器状态；传入 `x0` 时会用该样本初始化稳态。
* **process(values)**: 滤波一个多通道样本，返回 shape 为 `(n_channels,)` 的 `np.ndarray`。

#### 示例

```python
from orisys.signal_processing import LowpassFilter

filt = LowpassFilter(cutoff_hz=5.0, sample_rate_hz=30.0, n_channels=3)
filtered = filt.process([fnormal, fshearx, fsheary])
```

## 力读数工作流

会话入口 `ForceSession`（`orisys.force_session`，`WORKFLOW_VERSION="studio-force/1"`）：
同帧测量、空载归零、逐帧推断、raw/N 后处理；旧 `Sensor` 语义不变。

## Finger Pipeline API

### `orisys.finger` 手指 UV pipeline

`examples/finger_pipeline.py` 展示手指/单相机 API：

1. 使用 `FingerRuntime.open()` 打开视频源、加载 Blender 导出的资产，并构建 UV 展开映射。
2. 用 `grab_and_process()` 或 `read_source() + process_frame()` 获取一帧展开后的触觉图像。
3. 通过 `runtime.tactile`（`TactileProcessor`）调用 `compute_deformation()`、`compute_contact()`、`read_info()`。
4. 退出前调用 `runtime.close()` 释放视频源和内部 `Sensor` 资源。

`FingerRuntime` 封装视频读取、相机尺寸、UV 展开和有效掩码传递。

### `FingerRuntime.open` 方法

#### 描述

创建手指 UV runtime：

- 解析 `export_dir` 下的 `mesh.npz`、`camera_intrinsics.npz`、`world_to_cam.npy`
- 根据配置和标定信息构建/加载 `unroll_map_uv.npz`
- 打开相机或视频文件
- 创建内部 `Sensor("external", ...)`
- 创建 `FrameUnwarper` 与 `TactileProcessor`

#### 输入参数

* **export_dir** (`str`，可选): 手指导出资产目录，默认值来自 `orisys.finger.DEFAULT_FINGER_EXPORT_DIR`。目录下通常需要包含 `mesh.npz`、`camera_intrinsics.npz`、`world_to_cam.npy`。
* **config** (`str`，可选): Orisys 配置文件名称或路径，默认 `finger`。
* **map_cache** (`str`，可选): UV 展开缓存文件路径，默认值来自 `orisys.finger.DEFAULT_FINGER_MAP_CACHE`。
* **source_scale** (`float`，可选): 输入相机分辨率缩放比例；未提供时根据配置自动推断。
* **calib** (`str | None`，可选): 外部相机标定文件路径；未提供时优先使用导出资产中的内参。
* **video** (`int | str`，可选): 相机编号、数字字符串或视频路径，默认 `0`。
* **camera_id** (`int | None`，可选): `video` 的别名；若提供则优先使用。
* **flip_source_vertical** (`bool`，可选): 是否在 UV 展开前垂直翻转输入源，默认 `True`。
* **verbose** (`bool`，可选): 是否输出初始化日志。
* **mirror** (`bool`，可选): 是否对内部触觉图再做镜像，默认 `False`。

#### 返回

* `FingerRuntime` 实例。

#### 示例

```python
from orisys.finger import FingerRuntime

runtime = FingerRuntime.open(
    config="finger",
    video=0,
    verbose=True,
)
```

### `FingerRuntime` 常用属性

* **runtime.geometry**: `FingerGeometry`，包含输入/输出分辨率、导出资产路径、相机内参、缓存路径等一次性初始化结果。
* **runtime.domain**: UV 展开域对象，内部包含 remap、valid mask 以及可选 surface 数据。
* **runtime.tactile**: `TactileProcessor`，用于执行形变、接触和数据读取。
* **runtime.capture**: OpenCV `VideoCapture` 对象。
* **runtime.valid_mask**: 当前 UV 域有效像素掩码。

### `FingerRuntime.read_source` 方法

#### 描述

读取下一帧可用原始图像。文件对齐请用 `read_frame_result()`。
连续拒收耗尽同步读取额度时，抛出 `orisys.capture.CaptureRejectedError`，可继续读取。

#### 返回

* `(ok, frame)`:
  * **ok** (`bool`): 是否成功读取。
  * **frame** (`np.ndarray | None`): 原始 BGR 帧。

### `FingerRuntime.process_frame` 方法

#### 描述

对一帧原始输入执行源图预处理、UV 展开，并把展开后的结果送入内部 `TactileProcessor`。这是 `examples/finger_pipeline.py` 中 profile 模式使用的方法。

#### 输入参数

* **frame** (`np.ndarray`，必填): 原始输入帧。
* **color** (`bool`，可选): 为 `False` 时走灰度展开流程；为 `True` 时保留 BGR 颜色展开。默认 `False`。

#### 返回

* `np.ndarray`: 展开后的触觉图像。`color=False` 时通常为单通道灰度图；`color=True` 时为 BGR 图。

### `FingerRuntime.grab_and_process` 方法

#### 描述

先读取一帧视频源，再调用 `process_frame()` 完成 UV 展开并推入内部触觉处理器。非 profile 模式下，`examples/finger_pipeline.py` 使用该方法作为主循环入口。

#### 输入参数

* **color** (`bool`，可选): 是否保留颜色，默认 `False`。

#### 返回

* `(ok, unrolled)`:
  * **ok** (`bool`): 是否成功读取并处理。
  * **unrolled** (`np.ndarray | None`): 展开后的触觉图像。

### `FingerRuntime.get_img` 方法

#### 描述

`Sensor.get_img()` 风格的别名：内部执行一次采集和 UV 展开，并在成功时返回当前展开图，否则返回 `None`。

#### 输入参数

* **color** (`bool`，可选): 是否保留颜色，默认 `False`。

#### 返回

* `np.ndarray | None`

### `FingerRuntime.warmup` 方法

#### 描述

先执行一次采集与 UV 展开，然后调用 `runtime.tactile.warmup()` 预热内部光流/HHD 相关缓存。`examples/finger_pipeline.py` 在进入主循环前会先执行一次 warmup。

#### 输入参数

* **color** (`bool`，可选): 是否保留颜色，默认 `False`。

#### 返回

* `(ok, unrolled)`:
  * **ok** (`bool`): 是否成功完成 warmup 前的采集。
  * **unrolled** (`np.ndarray | None`): warmup 时得到的展开图。

### `FingerRuntime.close` 方法

#### 描述

释放内部 `VideoCapture` 并调用 `runtime.tactile.disconnect()` 清理 `Sensor` 资源。程序退出前应调用。

### `TactileProcessor` 类别

#### 描述

`TactileProcessor` 是对内部 `Sensor("external", ...)` 的窄封装。它保留了 `compute_deformation()`、`compute_contact()`、`read_info()`、`reset()` 等常用接口，同时屏蔽了视频采集与 UV 展开细节。

#### 常用属性

* **raw_sensor**: 底层 `Sensor` 对象。
* **info**: 与 `Sensor.info` 相同的枚举入口。
* **img / flow / vnormal / vshear / depth_map**: 当前帧处理结果。
* **mask_stats**: 有效 UV 区域统计信息；`examples/finger_pipeline.py` 会读取 `mask_stats["coverage"]` 输出当前掩码覆盖率。
* **valid_mask**: 当前有效区域掩码。

#### 说明

除 `push_frame()` / `warmup()` 之外，`TactileProcessor` 的 `compute_deformation()`、`compute_contact()`、`read_info()`、`reset()` 调用方式与 `Sensor` 基本一致，因此可直接复用前文 `Sensor` 章节中的参数说明。

### 最小手指 pipeline 示例

下面的流程与 `examples/finger_pipeline.py` 一致：

```python
import time
import cv2
import orisys
from orisys.finger import FingerRuntime

runtime = FingerRuntime.open(
    config="finger",
    video=0,
    verbose=True,
)

runtime.warmup(color=False)
tactile = runtime.tactile

try:
    while True:
        ok, unrolled = runtime.grab_and_process(color=False)
        if not ok:
            break

        tactile.compute_deformation(check_motion=True, threshold=0)
        tactile.compute_contact()

        fps, flow, vnormal, img, contour, centroid, depth_map, fnormal, fshearx, fsheary = tactile.read_info(
            tactile.info.FPS,
            tactile.info.VRAW,
            tactile.info.VNORMAL,
            tactile.info.IMG,
            tactile.info.CONTOUR,
            tactile.info.CENTROID,
            tactile.info.DEPTH,
            tactile.info.FNORMAL,
            tactile.info.FSHEARX,
            tactile.info.FSHEARY,
        )

        arrows = orisys.util.draw_arrows(
            unrolled,
            flow,
            threshold=0.4,
            grid_spacing=10,
            arrow_scale=1.0,
        )
        cv2.imshow("UV Unrolled", arrows)

        print(
            f"FPS={fps:.2f} normal={fnormal:.2f} "
            f"shear=({fshearx:.2f}, {fsheary:.2f}) "
            f"mask={tactile.mask_stats['coverage']:.2f}",
            end="\r",
        )

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("r"):
            tactile.reset()
finally:
    runtime.close()
    cv2.destroyAllWindows()
```

### 关于 profile 模式

`examples/finger_pipeline.py` 中的 `--profile` / `--profile-every` 是示例脚本参数，不属于 `orisys` SDK 核心 API。本质上它只是把主循环拆成：

1. `runtime.read_source()`
2. `runtime.process_frame(...)`
3. `tactile.compute_deformation(...)`
4. `tactile.compute_contact()`
5. `tactile.read_info(...)`

并对各阶段做耗时统计。因此在业务代码中，也可以按同样方式自行插入计时逻辑。

## 可视化相关

### `util.draw_arrows` 方法

#### 输入参数

* **frame**：背景图像
* **optical_flow**：光流场
* **threshold**：光流箭头显示阈值
* **grid_spacing**：光流箭头间距（pixel）
* **arrow_scale**：箭头大小
* **margin**：箭头最大长度/间距的比例
* **colormap**：色图，如`cv2.COLORMAP_JET`
* **below_threshold_color**：RGB格式的`uint8`颜色，如(0, 0, 255)
* **edge_margin**: 不显示箭头边距（pixel）

#### 返回
`np.ndarray`  ：箭头光流可视化图像

### `util.draw_contact` 方法

#### 输入参数

* **image**：背景图像
* **contour**：轮廓
* **centroid**：触碰点
* **point_color**：触碰点的颜色 (BGR)
* **region_color**：轮廓的颜色 (BGR)

#### 返回
`np.ndarray`  ：箭头光流可视化图像

## 配置标定相关

### 配置读取与导出

`list_config()` 列出可选名称。公开编译版的 `load_config("mini")` 仅返回相机原始分辨率与帧率。传入已有 JSON 的绝对或相对路径可读取用户自己的完整配置。

`export_config(config_name, path="./config/exported_config.json")` 保存配置并返回字典。公开版拒绝导出原厂表；开发版可导出内建设置。

### `export_sensor_bundle` / `export_sensor_bundles` 方法

可编辑包可复制到目标目录。公开版拒绝导出内建包。查找顺序与 `resolve_sensor_bundle` 相同。

#### 输入参数
* **name** / **names**: 单个名字，或名字列表；`export_sensor_bundles` 省略 `names` 时导出已安装的产品及修订包
* **dest_dir**: 目标根目录。产品写入 `<产品>/`，修订写入 `<产品>/<修订>/`（如 `mini/r01/`）
* **include_assets**: 默认 `False`，仅复制 `sensor.json` 以及存在的 `force_calibration.json` / `manifest.json`；为 `True` 时也复制该包的资产。修订子包单独导出
* **overwrite**: 默认 `True`；为 `False` 时已有目标会触发 `FileExistsError`，仅含已注册修订子目录的产品目录可继续写入

#### 返回
* `Path` 或 `list[Path]`：导出后的包目录路径


## 常见问题解答 (FAQ)
### Q1:为什么必须先调用`get_img()`，再调用`compute_deformation()`？
A：`compute_deformation()`依赖最近一次获取并拼接的图像数据进行形变与力计算。
在调用该方法前，必须先通过`get_img()`更新当前帧图像，否则无法进行有效计算。

### Q2:为什么调用了`read_info()`，但读到的数据是空的？
A：`read_info()`仅用于读取当前已计算的数据状态，不会触发任何计算。
部分字段依赖特定计算步骤生成，例如：
* `VRAW / VNORMAL / VSHEAR`依赖`compute_deformation()`；
* `DEPTH / CENTROID / CONTOUR`依赖`compute_contact()`。

### Q3:`compute_contact()`为一定要调用吗？什么时候需要？
A：当需要接触相关信息（如接触质心、轮廓或深度/散度图）时，必须调用`compute_contact()`。
若仅关注形变场或力信息（如光流、法向力、切向力），则无需调用该方法。

### Q4:`read_info()`的返回值顺序是如何确定的？
A：`read_info()`按传入的`sensor.info`参数顺序返回一个元组。
返回值顺序与参数顺序一一对应，与内部存储顺序无关。

### Q5: 运行报错：“AttributeError: 'Stitcher' object has no attribute 'pos_default'”
A: 请检查视频源的编号是否正确，以及是否能正常打开视频源。在linux 使用`v4l2-ctl --list-devices` 或 Windows使用`Get-PnpDevice -PresentOnly | Where-Object { $_.Class -match '^Camera' }` 列出摄像头设备。
