"""Read fingers independently and deliver compact contact observations to a controller.

    python examples/read_multiple_sensors.py --video index finger-r02 index.mp4 --video thumb finger-r02 thumb.mp4
    python examples/read_multiple_sensors.py --camera index finger-r02 0 --camera thumb finger-r02 1
"""
from __future__ import annotations

import argparse
import multiprocessing as mp
from queue import Empty, Full
import sys
from time import perf_counter_ns
from typing import NamedTuple

import cv2
from orisys import Sensor


class SensorSpec(NamedTuple):
    sensor_id: str
    profile: str
    source: str | int


def worker(spec, limit, threads, messages, stop):
    cv2.setNumThreads(threads)
    dropped = skipped = count = 0
    error = None
    try:
        with Sensor.open(source=spec.source, profile=spec.profile, sensor_id=spec.sensor_id,
                         include=("image", "contact")) as sensor:
            while not stop.is_set() and (limit is None or count < limit):
                try:
                    frame = sensor.read(timeout=0.5)
                except TimeoutError:
                    continue
                except EOFError:
                    break
                contact = frame.contact
                point = None
                gray = None
                if contact.detection_status == "detected":
                    x, y = point = contact.contacts[0].centroid_domain_px
                    gray = int(frame.image[int(y + 0.5), int(x + 0.5)])
                row = ("frame", spec.sensor_id, frame.stamp.frame_id, frame.stamp.source_frame_id,
                       frame.timing.input_ready_ns, contact.detection_status, point, gray)
                if isinstance(spec.source, int):
                    try:
                        messages.put_nowait(row)
                    except Full:
                        dropped += 1
                else:
                    messages.put(row)
                count += 1
            skipped = sensor.diagnostics["skipped_unread_frames"]
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    messages.put(("end", spec.sensor_id, count, skipped, dropped, error))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", action="append", nargs=3, metavar=("ID", "PROFILE", "PATH"), default=[])
    parser.add_argument("--camera", action="append", nargs=3, metavar=("ID", "PROFILE", "INDEX"), default=[])
    parser.add_argument("--frames", type=int, help="Maximum observations per finger")
    parser.add_argument("--threads", type=int, default=2, help="OpenCV threads per worker")
    args = parser.parse_args(argv)
    specs = [SensorSpec(*item) for item in args.video]
    for name, profile, index in args.camera:
        if not index.isdecimal():
            parser.error("camera indices must be nonnegative integers")
        specs.append(SensorSpec(name, profile, int(index)))
    if not specs or len({s.sensor_id for s in specs}) != len(specs):
        parser.error("give one or more inputs with unique installation IDs")
    if (args.frames is not None and args.frames <= 0) or args.threads < 1:
        parser.error("--frames and --threads must be positive")

    ctx = mp.get_context("spawn")
    messages = ctx.Queue(maxsize=2 * len(specs))
    stop = ctx.Event()
    workers = {}
    finished = set()
    failed = False
    try:
        for spec in specs:
            process = ctx.Process(target=worker, args=(spec, args.frames, args.threads, messages, stop))
            process.start()
            workers[spec.sensor_id] = process
        while len(finished) < len(workers):
            try:
                kind, name, *fields = messages.get(timeout=0.2)
            except Empty:
                for name, process in workers.items():
                    if name not in finished and process.exitcode is not None:
                        print(f"{name}: worker exited unexpectedly ({process.exitcode})", file=sys.stderr)
                        finished.add(name)
                        failed = True
                continue
            if kind == "frame":
                frame_id, source_id, ready_ns, status, point, gray = fields
                age_ms = (perf_counter_ns() - ready_ns) / 1e6
                print(name, frame_id, source_id, status, point, gray, f"{age_ms:.2f} ms")
            else:
                count, skipped, dropped, error = fields
                print(f"{name}: read={count} sdk_skipped={skipped} transport_dropped={dropped} {error or 'done'}")
                finished.add(name)
                failed |= error is not None
    except KeyboardInterrupt:
        return 130
    finally:
        stop.set()
        for process in workers.values():
            process.join(timeout=1)
            if process.is_alive():
                process.terminate()
                process.join()
        messages.close()
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
