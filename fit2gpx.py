import sys
import fitparse
import gpxpy
import gpxpy.gpx

def fit_to_gpx(fit_file_path, gpx_file_path):
    # Load FIT file
    fitfile = fitparse.FitFile(fit_file_path)

    # Create GPX structure
    gpx = gpxpy.gpx.GPX()
    gpx_track = gpxpy.gpx.GPXTrack()
    gpx.tracks.append(gpx_track)
    gpx_segment = gpxpy.gpx.GPXTrackSegment()
    gpx_track.segments.append(gpx_segment)

    # Iterate over FIT messages
    for record in fitfile.get_messages("record"):
        data = {}
        for record_data in record:
            data[record_data.name] = record_data.value

        lat = data.get("position_lat")
        lon = data.get("position_long")
        ele = data.get("altitude")
        time = data.get("timestamp")

        # Convert Garmin semicircles to degrees
        if lat is not None and lon is not None:
            lat = lat * (180 / 2**31)
            lon = lon * (180 / 2**31)

            point = gpxpy.gpx.GPXTrackPoint(latitude=lat, longitude=lon,
                                            elevation=ele, time=time)
            gpx_segment.points.append(point)

    # Save GPX file
    with open(gpx_file_path, "w") as f:
        f.write(gpx.to_xml())

    print(f"Converted {fit_file_path} → {gpx_file_path}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python fit2gpx.py input.fit output.gpx")
    else:
        fit_to_gpx(sys.argv[1], sys.argv[2])