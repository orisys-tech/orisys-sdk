# Examples

Run checkout commands from the repository root. The examples share OpenCV drawing helpers in `_display.py`.

## Start here

The Finger R02 reader uses SDK 0.8.1. Install it with `python -m pip install "orisys==0.8.1"`, then run `python -m orisys.examples.read_contact --camera 0` anywhere. With the matching GitHub checkout, run the scripts below from the repository root. `Sensor.read()` returns the requested channels from one frame.

| Example | Output |
|---|---|
| [read_contact.py](read_contact.py) | Source frame number, contact state and, on detection, pixel count of the largest contact region. |
| [read_multiple_sensors.py](read_multiple_sensors.py) | Contact per installation ID, in arrival order. Images stay in the worker. |
| [show_contact_2d.py](show_contact_2d.py) | Centroid drawn on the same processed image. |
| [show_contact_3d.py](show_contact_3d.py) | Valid contact positions on the surface in meters. Supply the verified outward-normal array, datum and axis descriptions. Requires Matplotlib. |
| [multi_stream.py](multi_stream.py) | Per-worker delivery latency and throughput. Use `--pipeline` for the original stage timings or `--record` for the flow overlay. |

```bash
python examples/read_contact.py --video index.mp4
python examples/read_multiple_sensors.py --camera index finger-r02 0 --camera thumb finger-r02 1
```

## Flow and force displays

These demos use the existing stage pipeline and its flow, contour and depth arrays.

| Product | Entry | Selected config |
|---------|-------|----------------|
| ORY-BOX | `basic_pipeline.py` | `box` |
| ORY-MINI | `basic_pipeline.py -c mini` | `mini` |
| ORY-FINGER | `finger_pipeline.py` | `finger` |

SDK 0.8.1 merges `mini_pipeline.py` into `basic_pipeline.py`. BOX is the default.

```bash
# MINI from a GitHub checkout
python examples/basic_pipeline.py -c mini
# MINI from an installed wheel, in any directory
python -m orisys.examples.basic_pipeline -c mini
```

For headless replay, add `-v recording.mp4 --no-show`.
For SDK logs, replace `--verbose True` with `--verbose`.

```python
# ORY-BOX / ORY-MINI
sensor = orisys.Sensor(0, config_name="box")
with orisys.StreamPipeline(sensor, sensor.get_img, contact=True) as pipe:
    while (frame := pipe.wait()) is not None:
        print(frame.normal_force, frame.shear_x, frame.shear_y)

# ORY-FINGER - the runtime owns camera, Blender export, unroll map and valid mask
runtime = FingerRuntime.open(config="finger", video=0)
with runtime.pipeline(contact=True) as pipe:
    while (frame := pipe.wait()) is not None:
        print(frame.normal_force, frame.shear_x, frame.shear_y)
```

With `contact=True`, read `frame.contact_found` to tell whether this frame contains a contact.
Use `include=()` for scalar readings only. To draw a result, request the arrays you need
(`image`, `flow`, `vnormal`, `vshear`, `depth`, `centroid` or `contour`). Omitted arrays are `None`.
`frame.image_size_raw` gives the original capture resolution. Call `pipe.reset()` from the read loop to reset tracking.

### Typical usage

```bash
python examples/basic_pipeline.py -v 0 -c box            # first camera, ORY-BOX
python examples/basic_pipeline.py -v 0 -c mini           # ORY-MINI
python examples/basic_pipeline.py -v recording.mp4 -c box
python examples/basic_pipeline.py --no-show              # headless: print only
python examples/finger_pipeline.py --camera_id 0 --config finger
python examples/finger_pipeline.py --video recording.mp4
```

Keys in both: `q` quits, `r` resets the tracker.

## The manual form, for when you need the stages

`examples/archive/` holds the previous versions of these two examples. They call the stages by
hand:

```python
sensor.get_img()
sensor.compute_deformation()
sensor.compute_contact()
fps, flow, vnormal, img, ... = sensor.read_info( ... )   # positional, 13 elements
```

Use the archived examples when your application schedules the stages itself.
The SDK still supports these calls.

## Other root examples

- [two_sensor_pipeline.py](two_sensor_pipeline.py) demonstrates manual staging in two processes. For same-frame image and contact, start with [read_multiple_sensors.py](read_multiple_sensors.py).

## Requirements

- The matching SDK wheel, or an editable install from the SDK source repository.
- a camera index or a test video path
- matching config names under `./config/` or the packaged `orisys/configs/`
