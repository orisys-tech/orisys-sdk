"""ORY-BOX / ORY-MINI 入门示例。读取相机或视频，查看每帧的触觉结果。

StreamPipeline 负责采集、预处理并计算形变和力。读取成功时，pipe.wait()
返回一个 FrameSnapshot，其中的力值和所选图像、接触数据都来自同一帧。
如需自行调度各处理阶段，参见 examples/archive/basic_pipeline_manual.py。

在仓库根目录选择一条命令运行。

    python examples/basic_pipeline.py  # 默认使用相机 0 和 box 配置
    python examples/basic_pipeline.py -v 0 -c mini  # 使用 ORY-MINI
    python examples/basic_pipeline.py -v recording.mp4 -c box  # 回放视频
    python examples/basic_pipeline.py --no-show  # 只输出读数，不打开窗口
    python examples/basic_pipeline.py -v 0 -c box --calibration-dir data/calibrations --device-id BOX-001

SDK 0.8.1 起，原 mini_pipeline.py 已并入本示例。安装 wheel 后可从任意目录运行：

    python -m orisys.examples.basic_pipeline -c mini

显示窗口打开时，按 q 退出，按 r 重置跟踪器。
"""

import argparse
import os
import sys

# 在导入 OpenCV 前设置 MSMF 的默认选项，避免采集后端对图像执行额外的硬件转换。
os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")

import cv2

import orisys

if __package__:
    from ._display import depth_to_color, draw_contact, draw_flow_arrows
else:
    from _display import depth_to_color, draw_contact, draw_flow_arrows


def main() -> int:
    parser = argparse.ArgumentParser(description="Read tactile data from ORY-BOX or ORY-MINI.")
    parser.add_argument("-v", "--video", default="0",
                        help="camera index or video file path (default: 0)")
    parser.add_argument("-c", "--config", default="box",
                        help="product config name or file path (default: box; use mini for ORY-MINI)")
    calibration = parser.add_mutually_exclusive_group()
    calibration.add_argument("--cal", default=None,
                             help="force calibration file; omit to use the sensor bundle's own")
    calibration.add_argument("--calibration-dir", default=None,
                             help="root containing <product>/<device-id>.json")
    parser.add_argument("--device-id", default=None,
                        help="physical sensor ID; required with --calibration-dir")
    parser.add_argument("--no-show", dest="show", action="store_false",
                        help="do not open the display windows")
    parser.add_argument("--verbose", "-verbose", action="store_true", help="enable SDK verbose logs")
    args = parser.parse_args()
    if args.calibration_dir is not None and args.device_id is None:
        parser.error("--calibration-dir requires --device-id")
    if args.device_id is not None and args.calibration_dir is None and args.cal is None:
        parser.error("--device-id requires --calibration-dir or --cal")

    # 视频源可以是相机编号或视频文件路径。
    try:
        source = int(args.video)
    except ValueError:
        source = args.video
    sensor = orisys.Sensor(
        source, config_name=args.config, cal_path=args.cal,
        calibration_dir=args.calibration_dir, device_id=args.device_id,
        verbose=args.verbose,
    )
    fn_unit, fx_unit, fy_unit = sensor.force_units
    selected = sensor.calibration.source_path if sensor.calibration else None
    print(f"Force calibration: {selected or 'none'}")
    print(f"Force units: FN={fn_unit}, FX={fx_unit}, FY={fy_unit}")
    if sensor.device_calibration_missing:
        print(
            f"Warning: no calibration for {args.device_id!r} under "
            f"{args.calibration_dir}; force is raw."
        )

    # contact=True 启用接触分析。include 选择每帧结果携带的数组，未选择的字段为 None。
    include = ("image", "flow", "depth", "centroid", "contour") if args.show else ()

    if args.show:
        print("Keys: 'q' quit, 'r' reset tracker.")

    # 实时相机等待更新的源帧，避免重复处理上一帧，并用较浅的队列减少积压。
    # 视频文件每次读取时解码一帧，可以预读。
    live = sensor.is_live_camera

    def produce_frame():
        return sensor.get_img(wait_for_new=live)

    try:
        with orisys.StreamPipeline(
            sensor,
            produce_frame,
            contact=True,
            include=include,
            depth=1 if live else 2,
        ) as pipe:
            while True:
                # 等待更新的处理结果。
                frame = pipe.wait()
                if frame is None:
                    print("\nInput ended.")
                    break

                # *_raw 是未经滤波和标定的积分结果。
                touching = "yes" if frame.contact_found else "no"
                fn_unit, fx_unit, fy_unit = sensor.force_units
                print(
                    f"FPS={frame.fps:5.1f}  "
                    f"normal={frame.normal_force:8.4f} {fn_unit} (raw {frame.normal_force_raw:10.2f})  "
                    f"shear=({frame.shear_x:7.4f} {fx_unit}, {frame.shear_y:7.4f} {fy_unit})  "
                    f"contact={touching}  age={frame.age_ms:4.1f} ms",
                    end="\r",
                )

                if args.show and frame.image is not None:
                    if frame.flow is not None:
                        cv2.imshow("deformation", draw_flow_arrows(
                            frame.image, frame.flow, threshold=2, grid_spacing=20))
                    if frame.contour is not None and frame.centroid is not None:
                        cv2.imshow("contact", draw_contact(
                            frame.image, frame.contour, frame.centroid))
                    colour = depth_to_color(frame.depth)
                    if colour is not None:
                        cv2.imshow("depth", colour)

                key = cv2.waitKey(1) & 0xFF if args.show else -1
                if key == ord("q"):
                    print("\nExiting.")
                    break
                if key == ord("r"):
                    # 重置请求会在光流阶段执行，可以从读取循环发起。
                    pipe.reset()
                    print("\nTracker reset.")
    except KeyboardInterrupt:
        print("\nInterrupted.")
    finally:
        sensor.disconnect()
        if args.show:
            cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    sys.exit(main())
