import sys
import gpxpy
import matplotlib.pyplot as plt
import geopy.distance
import numpy as np
from osmand_elevation import calc_osmand_elevation_diff

def load_gpx(file_path):
    with open(file_path, 'r') as f:
        gpx = gpxpy.parse(f)
    return gpx

def load_track_points(file_path):
    gpx = load_gpx(file_path)
    ele = float('nan')
    track_points = []
    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                # Some points from osmand have missed elevation
                if(point.elevation is None):
                    point.elevation = ele
                ele = point.elevation
                track_points.append(point)
    return track_points

# Function to calculate cumulative distance
def calculate_cumulative_distance(track_points):
    distances = [0]  # Initialize distance with 0
    total_distance = 0
    for i in range(1, len(track_points)):
        # Calculate the distance between consecutive points using geopy
        coords_1 = (track_points[i-1].latitude, track_points[i-1].longitude)
        coords_2 = (track_points[i].latitude, track_points[i].longitude)
        
        # Calculate distance in kilometers
        dist = geopy.distance.distance(coords_1, coords_2).km
        total_distance += dist
        distances.append(total_distance)
    
    return distances

def calculate_cumulative_distance_and_elevation(gpx_file):
    track_points = load_track_points(gpx_file)

    # Extract distance and altitude data
    distances = calculate_cumulative_distance(track_points)
    altitudes = [point.elevation for point in track_points]
    return (distances, altitudes, track_points)

# Main script
def compare_altitude(gpx_files):
    plt.figure(figsize=(10, 6))
    for gpx_file in gpx_files:
        (distances, altitudes, track_points) = calculate_cumulative_distance_and_elevation(gpx_file)
        alt = np.array(altitudes, dtype=np.float64)
        np.sum(alt)
        alt_diff = np.diff(alt)
        uphill = int(np.sum(alt_diff[alt_diff >=0]))
        
        (osmand_uphill, osmand_downhill) = calc_osmand_elevation_diff(track_points)
        plt.plot(distances, altitudes, label = f"{gpx_file} [raw uphill: {uphill}m, osmand uphill: {int(osmand_uphill)}m ]")
    plt.xlabel('Distance (km)')
    plt.ylabel('Elevation (m)')
    plt.grid(True)
    plt.legend()
    plt.show()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        compare_altitude(sys.argv[1:])
    else:
        print("Usage: python elevation_compare.py <list of gpx files>")



