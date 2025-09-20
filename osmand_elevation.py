import geopy.distance

# src: OsmAnd\OsmAnd-java\src\main\java\net\osmand\gpx\ElevationApproximator.java
class ElevationApproximator:
    SLOPE_THRESHOLD = 70.0

    def __init__(self, points):
        self.points = points
        self.distances = None
        self.elevations = None

    def get_point_latitude(self, index: int) -> float:
        return self.points[index].latitude

    def get_point_longitude(self, index: int) -> float:
         return self.points[index].longitude

    def get_point_elevation(self, index: int) -> float:
         return self.points[index].elevation

    def get_points_count(self) -> int:
        return len(self.points)


    def get_distances(self):
        return self.distances

    def get_elevations(self):
        return self.elevations

    def approximate(self) -> bool:
        points_count = self.get_points_count()
        if points_count < 4:
            return False

        survived = [False] * points_count
        last_survived = 0
        survived_count = 0

        # Step 1: detect turning points
        for i in range(1, points_count - 1):
            prev_ele = self.get_point_elevation(last_survived)
            ele = self.get_point_elevation(i)
            ele_next = self.get_point_elevation(i + 1)
            if (ele - prev_ele) * (ele_next - ele) > 0:
                survived[i] = True
                last_survived = i
                survived_count += 1

        if survived_count < 2:
            return False

        # Step 2: filter steep slopes
        last_survived = 0
        survived_count = 0
        for i in range(1, points_count - 1):
            if not survived[i]:
                continue
            ele = self.get_point_elevation(i)
            prev_ele = self.get_point_elevation(last_survived)
            dist = geopy.distance.distance(
                (self.get_point_latitude(i), self.get_point_longitude(i)),
                (self.get_point_latitude(last_survived), self.get_point_longitude(last_survived))
            ).m
            slope = (ele - prev_ele) * 100 / dist if dist != 0 else float("inf")
            if abs(slope) > self.SLOPE_THRESHOLD:
                survived[i] = False
                continue
            last_survived = i
            survived_count += 1

        if survived_count < 2:
            return False

        # Step 3: finalize survivors
        survived[0] = True
        survived[points_count - 1] = True

        distances = [0.0] * (survived_count + 2)
        elevations = [0.0] * (survived_count + 2)

        k = 0
        last_survived = 0
        for i in range(points_count):
            if not survived[i]:
                continue
            distances[k] = 0 if last_survived == 0 else geopy.distance.distance(
                (self.get_point_latitude(i), self.get_point_longitude(i)),
                (self.get_point_latitude(last_survived), self.get_point_longitude(last_survived))
            ).m
            elevations[k] = self.get_point_elevation(i)
            k += 1
            last_survived = i

        self.distances = distances
        self.elevations = elevations
        return True

class Extremum:
    def __init__(self, dist: float, ele: float):
        self.dist = dist
        self.ele = ele

    def get_dist(self) -> float:
        return self.dist

    def get_ele(self) -> float:
        return self.ele


class MapUtils:
    @staticmethod
    def scalar_multiplication(fromx, fromy, tox, toy, x, y):
        """
        Mimics MapUtils.scalarMultiplication from Java.
        Returns projection scalar of vector (x,y) onto line (from,to).
        """
        return (x - fromx) * (tox - fromx) + (y - fromy) * (toy - fromy)


# src: OsmAnd\OsmAnd-java\src\main\java\net\osmand\gpx\ElevationDiffsCalculator.java
class ElevationDiffsCalculator():
    ELE_THRESHOLD = 7.0

    def __init__(self, distances: list[float], elevation: list[float]):
        self.diff_elevation_up = 0.0
        self.diff_elevation_down = 0.0
        self.distances = distances
        self.elevation = elevation
        self.extremums: list[Extremum] = []

    def get_point_distance(self, index: int) -> float:
        return self.distances[index]

    def get_point_elevation(self, index: int) -> float:
        return self.elevation[index]

    def get_points_count(self) -> int:
        return len(self.distances)

    def get_diff_elevation_up(self) -> float:
        return self.diff_elevation_up

    def get_diff_elevation_down(self) -> float:
        return self.diff_elevation_down

    def get_extremums(self) -> list[Extremum]:
        return list(self.extremums)  # copy

    @staticmethod
    def get_projection_dist(x, y, fromx, fromy, tox, toy) -> float:
        m_dist = (fromx - tox) ** 2 + (fromy - toy) ** 2
        projection = MapUtils.scalar_multiplication(fromx, fromy, tox, toy, x, y)
        if projection < 0:
            prx, pry = fromx, fromy
        elif projection >= m_dist:
            prx, pry = tox, toy
        else:
            prx = fromx + (tox - fromx) * (projection / m_dist)
            pry = fromy + (toy - fromy) * (projection / m_dist)
        return ((prx - x) ** 2 + (pry - y) ** 2)**0.5

    def find_maximum_extremum_between(self, start: int, end: int, points: list[bool]):
        first_point_dist = self.get_point_distance(start)
        first_point_ele = self.get_point_elevation(start)
        end_point_ele = self.get_point_elevation(end)
        end_point_dist = self.get_point_distance(end)

        max_index = start
        max_diff = self.ELE_THRESHOLD

        for i in range(start + 1, end):
            md = self.get_projection_dist(
                self.get_point_distance(i), self.get_point_elevation(i),
                first_point_dist, first_point_ele,
                end_point_dist, end_point_ele
            )
            if md > max_diff:
                max_index = i
                max_diff = md

        if max_index != start:
            points[max_index] = True
            self.find_maximum_extremum_between(start, max_index, points)
            self.find_maximum_extremum_between(max_index, end, points)

    def calculate_elevation_diffs(self):
        points_count = self.get_points_count()
        if points_count < 2:
            return

        points = [False] * points_count
        points[0] = True
        points[points_count - 1] = True
        self.find_maximum_extremum_between(0, points_count - 1, points)

        self.extremums = [Extremum(self.get_point_distance(i), self.get_point_elevation(i))
                          for i in range(points_count) if points[i]]

        for i in range(1, len(self.extremums)):
            prev_elevation = self.extremums[i - 1].ele
            elevation = self.extremums[i].ele
            ele_diff_summ = elevation - prev_elevation
            if ele_diff_summ > 0:
                self.diff_elevation_up += ele_diff_summ
            else:
                self.diff_elevation_down -= ele_diff_summ

# src: OsmAnd\OsmAnd-java\src\main\java\net\osmand\gpx\GPXTrackAnalysis.java
def calc_osmand_elevation_diff(track_points):
    approximator = ElevationApproximator(track_points)
    approximator.approximate()
    distances = approximator.get_distances()
    elevations = approximator.get_elevations()
    elevationDiffsCalc = ElevationDiffsCalculator(distances, elevations)
    elevationDiffsCalc.calculate_elevation_diffs()
    return (elevationDiffsCalc.get_diff_elevation_up(), elevationDiffsCalc.get_diff_elevation_down())
