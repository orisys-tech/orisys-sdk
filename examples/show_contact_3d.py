"""Show verified metric contact on the finger surface. Close the figure to exit."""
import argparse
import numpy as np

from orisys import ContactGeometry, Sensor
from orisys.sensors import CalibrationSelection, load_sensor_package, resolve_named_bundle
from read_contact import source_args


def main():
    import matplotlib.pyplot as plt

    parser = argparse.ArgumentParser(description=__doc__)
    source_args(parser)
    parser.add_argument("--normals", required=True, help="verified outward normals, (H,W,3) .npy in asset axes")
    parser.add_argument("--datum", required=True, help="physical origin description for this geometry")
    parser.add_argument("--axes", nargs=3, required=True, metavar=("X", "Y", "Z"),
                        help="physical directions of the three positive axes")
    args = parser.parse_args()
    profile = resolve_named_bundle(args.profile, calibration_selection=CalibrationSelection.NONE)
    geometry = ContactGeometry.from_package(load_sensor_package(profile), spatial_frame=args.sensor_id,
                                            datum_description=args.datum, positive_axis_descriptions=tuple(args.axes),
                                            normals_asset=np.load(args.normals, allow_pickle=False))
    points = geometry.positions_m[geometry.valid_mask]
    points = points[np.isfinite(points).all(axis=1)]
    if not len(points):
        parser.error("geometry has no valid surface points")
    figure = plt.figure()
    axes = figure.add_subplot(projection="3d")
    axes.scatter(*points[::max(1, len(points)//2500)].T, s=1, color="silver")
    axes.set(xlabel="X (m)", ylabel="Y (m)", zlabel="Z (m)", title=args.sensor_id)
    axes.set_box_aspect(np.maximum(np.ptp(points, axis=0), 1e-8))
    marker, = axes.plot([], [], [], "ro")
    try:
        with Sensor.open(source=args.video or args.camera, profile=args.profile, sensor_id=args.sensor_id,
                         include=("contact",), contact_geometry=geometry) as sensor:
            while plt.fignum_exists(figure.number):
                try:
                    frame = sensor.read(timeout=0.05)
                except TimeoutError:
                    plt.pause(0.001)
                    continue
                except EOFError:
                    break
                patch = next(iter(frame.contact.contacts), None)
                xyz = patch.position_m if patch and patch.surface_mapping_status == "valid" else None
                marker.set_data_3d(*([[v] for v in xyz] if xyz is not None else [[], [], []]))
                plt.pause(0.001)
    finally:
        plt.close(figure)


if __name__ == "__main__":
    main()
