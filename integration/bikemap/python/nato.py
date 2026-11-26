#!/usr/bin/env python3

import json

# See ../1-json-primer.md for an explanation
# json_text = '{"foo": {"bar": [{"nato": "oscar"}, {"nato": "papa"}, {"nato": "quebec"}]}}'
# data = json.loads(json_text)

# nato_letter = data["foo"]["bar"][1]["nato"]
# print(nato_letter)  # "papa"

# data["foo"]["quux"] = {"stuff": "nonsense", "nums": [2.718, 3.142]}

# result = json.dumps(data, indent=4)
# print(result)


# Part 1: Parse JSON
# Extract the coordinates from ride-simple.json and print the first ten coordindates

with open("../ride-simple.json") as f:
    data = json.load(f)

coordinates = data["features"][0]["geometry"]["coordinates"]
for coord in coordinates[:10]:
    print(coord)

# Part 2: Draw a Map
# POST the map parameters as JSON to staticmap and save the PNG
import requests

map_params = {
    "center": {"lat": 47.579, "lon": -122.31},
    "width": 400,
    "height": 600,
    "zoom": 13,
}

response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

with open("bikemap2.png", "wb") as f:
    f.write(response.content)


# Part 3: Draw Dashed Paths on a Map
# GeoJSON is [lon, lat], staticmap wants {"lat": ..., "lon": ...}
positions = [{"lat": lat, "lon": lon} for lon, lat in coordinates]

markers = [
    {"color": "white", "label": "Start", "coord": positions[0]},
    {"color": "blue", "label": "Stripe", "coord": positions[-1]},
]

# Each path covers 10 segments = 11 points. The next path starts on the
# last point of the previous one so the paths join up with no gaps.
paths = []
colors = ["blue", "brown"]
for i in range(0, len(positions) - 1, 10):
    paths.append({
        "color": colors[(i // 10) % 2],
        "positions": positions[i:i + 11],
    })

map_params["markers"] = markers
map_params["paths"] = paths

response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

with open("bikemap3a.png", "wb") as f:
    f.write(response.content)


# Part 4a: Landmarks
# Each ride coordinate is [lon, lat, altitude, timestamp, name]
import math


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


with open("../ride-altitude-timestamp-name.json") as f:
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]

with open("../landmarks.json") as f:
    landmarks = json.load(f)["landmarks"]

markers = []
for landmark in landmarks:
    lm_lat = landmark["latitude"]
    lm_lon = landmark["longitude"]
    lm_alt = landmark["altitude"]

    # Ride point closest to this landmark
    nearest = min(ride, key=lambda p: distance(lm_lat, lm_lon, p[1], p[0]))
    lon, lat, alt, timestamp, name = nearest

    markers.append({
        "color": "white",
        "label": landmark["place"],
        "coord": {"lat": lm_lat, "lon": lm_lon},
    })
    markers.append({
        "color": "red" if alt < lm_alt else "green",
        "label": name,
        "coord": {"lat": lat, "lon": lon},
    })

# Keep the Part 3 route paths for context, replace the markers
map_params["markers"] = markers

response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

with open("bikemap4a.png", "wb") as f:
    f.write(response.content)
