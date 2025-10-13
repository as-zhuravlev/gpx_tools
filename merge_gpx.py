import sys
import gpxpy

def merge_gpx(files, output_file):
    merged_gpx = gpxpy.gpx.GPX()

    for file in files:
        with open(file, 'r', encoding='utf-8') as f:
            gpx = gpxpy.parse(f)

            # Add all tracks from this file
            for track in gpx.tracks:
                merged_gpx.tracks.append(track)

            # Add all routes
            for route in gpx.routes:
                merged_gpx.routes.append(route)

            # Add all waypoints
            for waypoint in gpx.waypoints:
                merged_gpx.waypoints.append(waypoint)

    # Save merged GPX
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(merged_gpx.to_xml())

    print(f"Merged {len(files)} GPX files → {output_file}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python merge_gpx.py output.gpx input1.gpx input2.gpx ...")
    else:
        output = sys.argv[1]
        inputs = sys.argv[2:]
        merge_gpx(inputs, output)