#!/usr/bin/env python3
# BikeMap, Parts 1-5.
#
#   Part 1: read the ride's GeoJSON and print the first 10 [lon, lat] points.
#   Part 2: POST the map settings as JSON to staticmap and save the PNG it returns.
#   Part 3: Start/Stripe markers, plus the route as 10-segment paths alternating
#           blue/brown, each starting where the last one ended.
#   Part 4a: for each landmark, a white marker on it and a red/green marker on the nearest
#            ride point (red if the ride point is lower than the landmark).
#   Part 5: color each segment by its speed (km/h), joining consecutive segments of the
#           same color into one path.
#
# Run from this folder (python/), as the README says: ./nato.py   (or python3 nato.py)
# That's why the data paths start with ../ and the images are saved here.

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
# Extract the coordinates from ride-simple.json and print the first ten coordinates.
# The data files are one folder up, because we run from python/.
with open("../ride-simple.json") as f:
    data = json.load(f)

# The coordinates are nested under features[0].geometry.coordinates (seen by opening the
# file). Each point is [lon, lat]: GeoJSON puts longitude FIRST.
coordinates = data["features"][0]["geometry"]["coordinates"]
for coord in coordinates[:10]:
    print(coord)


# Part 2: Draw a Map
# POST the map parameters as JSON to staticmap and save the PNG.
import requests

# Copied from staticmap_example.json. Every later part reuses these settings.
map_params = {
    "center": {"lat": 47.579, "lon": -122.31},
    "width": 400,
    "height": 600,
    "zoom": 13,
}

# 2-staticmap.md: POST with a JSON body. json= turns the dict into JSON and sets the
# content type for us.
response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

# The response is PNG bytes, so write binary ("wb") from .content (.text would corrupt it).
with open("bikemap2.png", "wb") as f:
    f.write(response.content)


# Part 3: Draw Dashed Paths on a Map
# GeoJSON is [lon, lat], staticmap wants {"lat": ..., "lon": ...}, so unpack lon first.
positions = [{"lat": lat, "lon": lon} for lon, lat in coordinates]

# The issue: a white "Start" marker at the first point and a blue "Stripe" one at the last.
markers = [
    {"color": "white", "label": "Start", "coord": positions[0]},
    {"color": "blue", "label": "Stripe", "coord": positions[-1]},
]

# Each path covers 10 segments = 11 points. Step by 10 but slice 11, so the next path
# starts on the last point of the previous one and the paths join up with no gaps.
# (i // 10) % 2 alternates the colors: path 0 blue, path 1 brown, path 2 blue...
# len - 1 so we don't start a path on the very last point.
paths = []
colors = ["blue", "brown"]
for i in range(0, len(positions) - 1, 10):
    paths.append({
        "color": colors[(i // 10) % 2],
        "positions": positions[i:i + 11],
    })

# Add the markers and paths to the same map settings and draw it.
map_params["markers"] = markers
map_params["paths"] = paths

response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

with open("bikemap3a.png", "wb") as f:
    f.write(response.content)


# Part 4a: Landmarks
# Each ride coordinate is [lon, lat, altitude, timestamp, name].
import math


# Copied from the issue: distance in km between two points (an approximation that's
# fine for points a few km apart).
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


# The enhanced ride (Parts 4a and 5 both use it) and the landmarks. landmarks.json uses
# full words (latitude, longitude, altitude, place), not lat/lon.
with open("../ride-altitude-timestamp-name.json") as f:
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]

with open("../landmarks.json") as f:
    landmarks = json.load(f)["landmarks"]

markers = []
for landmark in landmarks:
    lm_lat = landmark["latitude"]
    lm_lon = landmark["longitude"]
    lm_alt = landmark["altitude"]

    # Ride point closest to this landmark: min() over all points, comparing them by their
    # distance to the landmark. p[1] is lat and p[0] is lon (GeoJSON order again).
    nearest = min(ride, key=lambda p: distance(lm_lat, lm_lon, p[1], p[0]))
    # Name every field of the nearest point, so the color rule below reads like the issue.
    lon, lat, alt, timestamp, name = nearest

    # One white marker on the landmark itself...
    markers.append({
        "color": "white",
        "label": landmark["place"],
        "coord": {"lat": lm_lat, "lon": lm_lon},
    })
    # ...and one on the nearest ride point: red if the ride point is LOWER than the
    # landmark, otherwise green.
    markers.append({
        "color": "red" if alt < lm_alt else "green",
        "label": name,
        "coord": {"lat": lat, "lon": lon},
    })

# Keep the Part 3 route paths for context, replace the markers.
map_params["markers"] = markers

response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

with open("bikemap4a.png", "wb") as f:
    f.write(response.content)


# Part 5: Draw Paths Colored by Speed
# Speed is per SEGMENT (point i -> i+1) = distance (km) / time (hours). The timestamps
# look like 2019-08-28T21:34:23Z, so parse them to subtract them.
from datetime import datetime


# The issue's table, in order. Each "if" only runs when the ones above failed, so
# "kph < 7" here means 4-7.
def speed_color(kph):
    if kph < 4:
        return "red"
    if kph < 7:
        return "blue"
    if kph < 10:
        return "brown"
    if kph < 15:
        return "gray"
    if kph < 20:
        return "orange"
    if kph < 25:
        return "white"
    return "green"


paths = []
# One loop step per segment, so len - 1 pairs of neighbouring points.
for i in range(len(ride) - 1):
    lon1, lat1, _, time1, name1 = ride[i]
    lon2, lat2, _, time2, name2 = ride[i + 1]

    # Time between the two points in hours. The format matches the timestamps exactly
    # (the Z is literal), and subtracting two datetimes gives a timedelta.
    seconds = (datetime.strptime(time2, "%Y-%m-%dT%H:%M:%SZ")
               - datetime.strptime(time1, "%Y-%m-%dT%H:%M:%SZ")).total_seconds()
    kph = distance(lat1, lon1, lat2, lon2) / (seconds / 3600)
    color = speed_color(kph)

    # The issue's example: 8.2, 7.9, 9.1 kph is ONE brown path through i..i+3. So if this
    # segment has the same color as the last path, just add its end point to that path.
    # Otherwise start a new path at this segment's start point, so paths stay connected.
    # "name" is ignored by staticmap (the issue's tip) but helps when debugging.
    end = {"lat": lat2, "lon": lon2, "name": name2}
    if paths and paths[-1]["color"] == color:
        paths[-1]["positions"].append(end)
    else:
        paths.append({"color": color, "positions": [{"lat": lat1, "lon": lon1, "name": name1}, end]})

# "Use the same map parameters as before": same center/size/zoom, now with only the speed
# paths (drop Part 4a's landmark markers).
map_params["paths"] = paths
del map_params["markers"]

response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

with open("bikemap5.png", "wb") as f:
    f.write(response.content)
