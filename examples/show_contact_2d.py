"""Overlay the measured centroid on the same unwrapped frame. Press q to quit."""
import argparse
import cv2

from orisys import Sensor
from read_contact import source_args


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source_args(parser)
    args = parser.parse_args()
    try:
        with Sensor.open(source=args.video or args.camera, profile=args.profile, sensor_id=args.sensor_id,
                         include=("image", "contact")) as sensor:
            while True:
                try:
                    frame = sensor.read(timeout=0.05)
                except TimeoutError:
                    if cv2.waitKey(1) & 0xff == ord("q"):
                        break
                    continue
                except EOFError:
                    break
                display = cv2.cvtColor(frame.image, cv2.COLOR_GRAY2BGR)
                if frame.contact.detection_status == "detected":
                    x, y = frame.contact.contacts[0].centroid_domain_px
                    cv2.drawMarker(display, (int(x + 0.5), int(y + 0.5)), (0, 0, 255))
                cv2.imshow("Contact (domain pixels)", display)
                if cv2.waitKey(1) & 0xff == ord("q"):
                    break
    finally:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
