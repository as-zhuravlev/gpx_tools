import sys
import gpxpy
import geopy.distance
import heapdict
import math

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


def triangle_height_bh(ab, bc, ac):
    s = (ab + bc + ac) * 0.5
    area2 = s * (s - ab) * (s - bc) * (s - ac)
    return 2 * math.sqrt(area2) / ac if area2 > 1e-7 else 0.0

def distance_to_line(point, line_a, line_b):
    point_coords = (point.latitude, point.longitude)
    a_coords = (line_a.latitude, line_a.longitude)
    b_coords = (line_b.latitude, line_b.longitude)
    
    ap = geopy.distance.distance(a_coords, point_coords).m
    bp = geopy.distance.distance(b_coords, point_coords).m
    ab = geopy.distance.distance(a_coords, b_coords).m

    ap2 = ap * ap
    bp2 = bp * bp
    ab2 = ab * ab

    if ap2 + ab2 > bp2 and ab2 + bp2 > ap2:
        return triangle_height_bh(ap, bp, ab)
    else:
        return min(ap, bp)


def calc_dist(a, b):
    coords_1 = (a.latitude, a.longitude)
    coords_2 = (b.latitude, b.longitude)
    return geopy.distance.distance(coords_1, coords_2).m

    
def filter_out_position_noise_during_pauses(track_points):
    DISTANCE_THRESHOLD = 70
    curr = 0
    noisy_dist = 0
    filtered_points = [track_points[0]]
    length = 0
    for i in range(1, len(track_points)):
        dist = calc_dist(track_points[curr], track_points[i])
        length += calc_dist(track_points[i-1], track_points[i])
        if dist > DISTANCE_THRESHOLD:
            if length < 210 or i - curr < 4:
                for j in range(curr + 1, i):
                    filtered_points.append(track_points[j])
            length = 0
            curr = i
           
    return filtered_points

def thin_out_gpx(in_path, out_path, point_count):
    points = load_track_points(in_path)
    points = filter_out_position_noise_during_pauses(points)
    dist_to_neighbours = heapdict.heapdict()
    neighbours = {}

    neighbours[0] = (None, 1)
    for i in range(1, len(points) - 1):
        dist_to_neighbours[i] = \
            distance_to_line(points[i], points[i-1], points[i + 1])
        neighbours[i] = (i - 1, i + 1)
    neighbours[len(points) - 1] = (len(points) - 2, None)

    while(len(dist_to_neighbours) > point_count - 2):
        (index, _) = dist_to_neighbours.popitem()
        (prev, next) = neighbours[index]
        neighbours[prev] = (neighbours[prev][0], next)
        neighbours[next] = (prev, neighbours[next][1])
        del neighbours[index]
        if prev > 0:
            dist_to_neighbours[prev] = \
                distance_to_line(points[prev],
                                 points[neighbours[prev][1]],
                                 points[neighbours[prev][0]])
        if next > len(points) - 1:
            dist_to_neighbours[next] = \
                distance_to_line(points[next],
                                 points[neighbours[next][1]],
                                 points[neighbours[next][0]])
            
    indexes = list(neighbours.keys())
    indexes.sort()
    gpx = gpxpy.gpx.GPX()
    gpx_track = gpxpy.gpx.GPXTrack()
    gpx.tracks.append(gpx_track)
    gpx_segment = gpxpy.gpx.GPXTrackSegment()
    gpx_track.segments.append(gpx_segment)
    for i in indexes:
        gpx_segment.points.append(points[i])
    
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(gpx.to_xml())


if __name__ == "__main__":
    if  3 <= len(sys.argv) <= 4:
        point_count = 50_000
        if len(sys.argv) == 4:
            point_count = int(sys.argv[3])
        
        thin_out_gpx(sys.argv[1], sys.argv[2], point_count)
    else:
        print("Usage: python thin_out_gpx.py <in.gpx> <out.gpx> [max point count: default = 50k]")



