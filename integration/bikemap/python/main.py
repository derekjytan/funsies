#!/usr/bin/env python3

import json
import math

import requests

MAP_URL = "https://staticmap.stripesandbox.com/map.png"


class StaticMap:
    """Renders map images using the staticmap service."""

    def __init__(self, url, center, width, height, zoom):
        self.url = url
        self.center = center
        self.width = width
        self.height = height
        self.zoom = zoom

    def render(self, filename, markers=None, paths=None):
        """POST the map as JSON and save the returned PNG to filename."""
        params = {
            "center": self.center,
            "width": self.width,
            "height": self.height,
            "zoom": self.zoom,
        }
        if markers:
            params["markers"] = markers
        if paths:
            params["paths"] = paths

        response = requests.post(self.url, json=params)
        response.raise_for_status()

        with open(filename, "wb") as f:
            f.write(response.content)


def load_ride(filename):
    """Return the list of coordinates from a GeoJSON ride file."""
    with open(filename) as f:
        return json.load(f)["features"][0]["geometry"]["coordinates"]


def to_position(coord):
    """GeoJSON is [lon, lat, ...], staticmap wants {"lat": ..., "lon": ...}."""
    return {"lat": coord[1], "lon": coord[0]}


def dashed_paths(positions, colors, segments_per_path=10):
    """
    Split positions into paths of segments_per_path segments, cycling colors.
    Each path starts on the last point of the previous one so there are no gaps.
    """
    paths = []
    for i in range(0, len(positions) - 1, segments_per_path):
        paths.append({
            "color": colors[(i // segments_per_path) % len(colors)],
            "positions": positions[i:i + segments_per_path + 1],
        })
    return paths


def distance(lat1, lon1, lat2, lon2):
    """
    Distance in kilometers between (lat1, lon1) and (lat2, lon2).

    This is an approximation, but it's good enough when the coordinates
    are within a few kilometers of each other.
    """
    lat_dist = 110.25  # Distance between two lines of latitude (km)
    dy = lat2 - lat1
    dx = (lon2 - lon1) * math.cos(math.radians(lat1))
    return lat_dist * math.sqrt(dx*dx + dy*dy)


def landmark_markers(ride, landmarks):
    """
    For each landmark, a white marker at the landmark and a marker at the
    nearest ride point: red if the ride point is lower than the landmark,
    green otherwise. Ride points are [lon, lat, altitude, timestamp, name].
    """
    markers = []
    for landmark in landmarks:
        lm_lat = landmark["latitude"]
        lm_lon = landmark["longitude"]

        nearest = min(ride, key=lambda p: distance(lm_lat, lm_lon, p[1], p[0]))
        lon, lat, alt, timestamp, name = nearest

        markers.append({
            "color": "white",
            "label": landmark["place"],
            "coord": {"lat": lm_lat, "lon": lm_lon},
        })
        markers.append({
            "color": "red" if alt < landmark["altitude"] else "green",
            "label": name,
            "coord": {"lat": lat, "lon": lon},
        })
    return markers


def main():
    seattle = StaticMap(
        MAP_URL,
        center={"lat": 47.579, "lon": -122.31},
        width=400,
        height=600,
        zoom=13,
    )

    # Part 1: Parse JSON
    ride = load_ride("../ride-simple.json")
    for coord in ride[:10]:
        print(coord)

    # Part 2: Draw a Map
    seattle.render("bikemap2.png")

    # Part 3: Draw Dashed Paths on a Map
    positions = [to_position(coord) for coord in ride]
    markers = [
        {"color": "white", "label": "Start", "coord": positions[0]},
        {"color": "blue", "label": "Stripe", "coord": positions[-1]},
    ]
    paths = dashed_paths(positions, ["blue", "brown"])
    seattle.render("bikemap3.png", markers, paths)

    # Part 4a: Landmarks (keep the route paths for context)
    enriched_ride = load_ride("../ride-altitude-timestamp-name.json")
    with open("../landmarks.json") as f:
        landmarks = json.load(f)["landmarks"]
    seattle.render("bikemap4a.png", landmark_markers(enriched_ride, landmarks), paths)


if __name__ == "__main__":
    main()
