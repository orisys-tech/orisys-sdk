# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["orisys==0.8.1"]
# ///
"""Print the contact state of each Finger R02 frame. Requires Orisys SDK 0.8.1."""
import argparse

from orisys import Sensor


def source_args(parser):
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--video", help="video file path")
    source.add_argument("--camera", type=int, default=0, help="camera index (default 0)")
    parser.add_argument("--profile", default="finger-r02")
    parser.add_argument("--sensor-id", default="index")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source_args(parser)
    args = parser.parse_args()
    if not hasattr(Sensor, "open"):
        parser.error('This example requires Sensor.open(). Install it with: python -m pip install "orisys==0.8.1"')
    with Sensor.open(source=args.video or args.camera, profile=args.profile,
                     sensor_id=args.sensor_id, include=("contact",)) as sensor:
        while True:
            try:
                frame = sensor.read()
            except EOFError:
                break
            contact = frame.contact
            line = f"frame={frame.stamp.source_frame_id} status={contact.detection_status}"
            if contact.detection_status == "detected":
                line += f" pixel_count={contact.contacts[0].pixel_count}"
            print(line)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
