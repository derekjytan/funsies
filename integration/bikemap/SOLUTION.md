# BikeMap: walkthrough and solution

How a person solves this live: open the data, print a little, then build each part on the last.
The parts come from the GitHub issues (`issue1.pdf` … `issue5.pdf`). **Part 5 (speed colors) is only
in issue5.pdf**, not in README.md.

The code below is exactly [python/nato.py](python/nato.py), the main file, built up one part at a time.
It was verified against the real data with the HTTP call stubbed, because `staticmap.stripesandbox.com`
returns 404 from here and there's no local server in this folder.

## Setup: where the code goes and where to run it

- **Write in `python/nato.py`.** It's the starter: the python README says to run `./nato.py`, and it
  starts with a commented-out JSON primer example (`import json` plus the `nato` demo). Leave that and
  write each part below it.
- **Run it from `python/`:** `cd python && python3 nato.py`. The data files are one folder up, so every
  path starts with `../`, and the images are saved in `python/`.
- **No auth:** the README and `2-staticmap.md` only say "POST a JSON request body", and neither
  mentions a token or header. The map URL is from the README; for local practice the README says to
  use `http://127.0.0.1:12112/map.png` instead.

> ⚠️ **Debugger:** "Python Debugger: Debug Python File" runs from the folder you opened (`bikemap/`),
> not `python/`, so `../ride-simple.json` gives `FileNotFoundError`. Either run from the terminal in
> `python/`, or drop the `../` while debugging.

---

## Part 1: Parse JSON

### Look first
Open `ride-simple.json`. The coordinates are nested:
`{"type": "FeatureCollection", "features": [{"geometry": {"coordinates": [[-122.2851, 47.55126], ...]}}]}`.
Each pair is **[longitude, latitude]** (GeoJSON order, which is easy to get backwards).

**Say:** "The coordinates are under features[0].geometry.coordinates, and GeoJSON puts longitude first. I'll remember that when I build lat/lon objects."

### Google it
| I need | Google | What the top answer gives |
|---|---|---|
| Load a JSON file | `python load json file` | `with open(path) as f: data = json.load(f)` |

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
import json

# See ../1-json-primer.md for an explanation
# json_text = '{"foo": {"bar": [{"nato": "oscar"}, {"nato": "papa"}, {"nato": "quebec"}]}}'
# data = json.loads(json_text)

# nato_letter = data["foo"]["bar"][1]["nato"]
# print(nato_letter)  # "papa"

# data["foo"]["quux"] = {"stuff": "nonsense", "nums": [2.718, 3.142]}

# result = json.dumps(data, indent=4)
# print(result)


# NEW: Part 1: Parse JSON
# Extract the coordinates from ride-simple.json and print the first ten coordinates.
# The data files are one folder up, because we run from python/.
with open("../ride-simple.json") as f:
    data = json.load(f)

# NEW: The coordinates are nested under features[0].geometry.coordinates (seen by opening the
# file). Each point is [lon, lat]: GeoJSON puts longitude FIRST.
coordinates = data["features"][0]["geometry"]["coordinates"]
for coord in coordinates[:10]:
    print(coord)
```

Output: `[-122.2851, 47.55126]` … `[-122.28767, 47.55127]` (10 lines). `len(coordinates)` is 495.

---

## Part 2: Draw a map

### Look first
`staticmap_example.json` is the request body format. The service takes **POST with a JSON body**
and returns **PNG bytes**.

### Google it
| I need | Google | What the top answer gives |
|---|---|---|
| POST a JSON body | `python requests post json` | `requests.post(url, json=body)` (sets the JSON content type for you) |
| Save the image that comes back | `python requests save image to file` | `open(name, "wb").write(response.content)`: `wb` + `.content` because it's bytes, not text |

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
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


# NEW: Part 2: Draw a Map
# POST the map parameters as JSON to staticmap and save the PNG.
import requests

# NEW: Copied from staticmap_example.json. Every later part reuses these settings.
map_params = {
    "center": {"lat": 47.579, "lon": -122.31},
    "width": 400,
    "height": 600,
    "zoom": 13,
}

# NEW: 2-staticmap.md: POST with a JSON body. json= turns the dict into JSON and sets the
# content type for us.
response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

# NEW: The response is PNG bytes, so write binary ("wb") from .content (.text would corrupt it).
with open("bikemap2.png", "wb") as f:
    f.write(response.content)
```

### Why
- `map_params` is copied from `staticmap_example.json` (center/width/height/zoom). Every later part
  adds `markers` / `paths` to this same dict and posts it again.
- `json=map_params` serializes the dict and sets the JSON content type.
- `"wb"` + `response.content`: the response is binary image data, not text (`.text` would corrupt it).
- If `bikemap2.png` won't open, print `response.status_code` and `response.text`: it's probably an
  error message, not an image.

Open `bikemap2.png` to check it.

---

## Part 3: Dashed paths

### Understand
- Markers: white "Start" at the first point, blue "Stripe" at the last.
- Paths: first **10 segments** blue, next 10 brown, alternating. **Contiguous** means each path
  starts at the point where the previous one ended.
- 10 segments = **11 points**. That's the key detail.

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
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


# NEW: Part 3: Draw Dashed Paths on a Map
# GeoJSON is [lon, lat], staticmap wants {"lat": ..., "lon": ...}, so unpack lon first.
positions = [{"lat": lat, "lon": lon} for lon, lat in coordinates]

# NEW: The issue: a white "Start" marker at the first point and a blue "Stripe" one at the last.
markers = [
    {"color": "white", "label": "Start", "coord": positions[0]},
    {"color": "blue", "label": "Stripe", "coord": positions[-1]},
]

# NEW: Each path covers 10 segments = 11 points. Step by 10 but slice 11, so the next path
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

# NEW: Add the markers and paths to the same map settings and draw it.
map_params["markers"] = markers
map_params["paths"] = paths

response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

with open("bikemap3a.png", "wb") as f:
    f.write(response.content)
```

### Why
- `for lon, lat in coordinates`: unpack in **GeoJSON order**, then build `{"lat", "lon"}` as staticmap wants.
- `range(0, len - 1, 10)` + `positions[i:i + 11]`: each path starts at i and ends at i+10. The next
  path starts at i+10, the same point, so there are no gaps. `len - 1` stops a final 1-point path.
- `(i // 10) % 2`: path 0 blue, path 1 brown, path 2 blue…
- `map_params["markers"] = ...`: add to the same map settings, then post again.

### Check (verified)
50 paths of 11 points (the last has 5), each path's last point == the next path's first point,
and the last path is brown. Open `bikemap3a.png`.

**Say:** "Ten segments is eleven points, and I step by ten so neighbours share an endpoint. That's what makes them contiguous."

---

## Part 4a: Landmarks

### Look first
- `ride-altitude-timestamp-name.json`: same structure, but each point is
  `[lon, lat, altitude, timestamp, name]`, e.g. `[-122.2851, 47.55126, 64.7, '2019-08-28T21:34:23Z', 'start-point']`.
- `landmarks.json`: `{"landmarks": [{"place", "latitude", "longitude", "altitude"}]}`. Note it uses
  full words, not `lat`/`lon`.
- The `distance` function is given in the issue: copy it in.

### Google it
| I need | Google | What the top answer gives |
|---|---|---|
| The item in a list with the smallest computed value | `python min of list by key function` | `min(items, key=lambda x: ...)`: compares items by what the key returns |

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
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


# NEW: Part 4a: Landmarks
# Each ride coordinate is [lon, lat, altitude, timestamp, name].
import math


# NEW: Copied from the issue: distance in km between two points (an approximation that's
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


# NEW: The enhanced ride (Parts 4a and 5 both use it) and the landmarks. landmarks.json uses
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

    # NEW: Ride point closest to this landmark: min() over all points, comparing them by their
    # distance to the landmark. p[1] is lat and p[0] is lon (GeoJSON order again).
    nearest = min(ride, key=lambda p: distance(lm_lat, lm_lon, p[1], p[0]))
    # NEW: Name every field of the nearest point, so the color rule below reads like the issue.
    lon, lat, alt, timestamp, name = nearest

    # NEW: One white marker on the landmark itself...
    markers.append({
        "color": "white",
        "label": landmark["place"],
        "coord": {"lat": lm_lat, "lon": lm_lon},
    })
    # NEW: ...and one on the nearest ride point: red if the ride point is LOWER than the
    # landmark, otherwise green.
    markers.append({
        "color": "red" if alt < lm_alt else "green",
        "label": name,
        "coord": {"lat": lat, "lon": lon},
    })

# NEW: Keep the Part 3 route paths for context, replace the markers.
map_params["markers"] = markers

response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

with open("bikemap4a.png", "wb") as f:
    f.write(response.content)
```

### Why
- `min(ride, key=lambda p: distance(...))`: picks the ride point whose distance to the landmark is
  smallest, without writing a "best so far" loop.
- `p[1], p[0]`: lat is index 1, lon is index 0. The GeoJSON order again.
- Unpacking `lon, lat, alt, timestamp, name` names every field, so the color line reads like the spec.
- Lower ride point → red, otherwise green. "Otherwise" includes equal, so use `<`, not `<=`.
- Only `markers` is replaced, so the Part 3 paths stay on the map for context.

### Check (verified)
18 markers (9 landmarks × 2). To spot-check one, set a breakpoint on the red/green `markers.append`
and look at `landmark["place"]`, `name`, `alt` and `lm_alt` in VARIABLES. The real values:
```
Dearborn Park Pickleball and Tennis Court -> ambulance-petition 62.8 vs 73.0 -> red
The Flora Bakehouse -> legume-quote 101.3 vs 43.0 -> green
...
Seattle Public Library - Central Library -> stripe-seattle 65.9 vs 70.0 -> red
```
62.8 < 73.0, so red. ✓

---

## Part 5: Paths colored by speed (from issue5.pdf)

### Understand
- Speed per **segment** (point i → i+1) = distance (km) / time (hours). The timestamps are like `2019-08-28T21:34:23Z`.
- Color by range: <4 red, <7 blue, <10 brown, <15 gray, <20 orange, <25 white, else green.
- **Consecutive segments with the same color form ONE path** (the example: 8.2, 7.9, 9.1 kph → one
  brown path through i…i+3).
- "Use the same map parameters as before", save to `bikemap5.png`.
- Tip from the issue: extra fields like `name` in positions are ignored by staticmap, so put them in to help debugging.

### Google it
| I need | Google | What the top answer gives |
|---|---|---|
| Turn `2019-08-28T21:34:23Z` into a time | `python parse iso timestamp with Z strptime` | `datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ")` (needs `from datetime import datetime`) |
| Seconds between two times | `python difference between two datetimes in seconds` | `(t2 - t1).total_seconds()` |

The distance formula isn't a search: it's the one from Part 4a.

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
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


# NEW: Part 5: Draw Paths Colored by Speed
# Speed is per SEGMENT (point i -> i+1) = distance (km) / time (hours). The timestamps
# look like 2019-08-28T21:34:23Z, so parse them to subtract them.
from datetime import datetime


# NEW: The issue's table, in order. Each "if" only runs when the ones above failed, so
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
# NEW: One loop step per segment, so len - 1 pairs of neighbouring points.
for i in range(len(ride) - 1):
    lon1, lat1, _, time1, name1 = ride[i]
    lon2, lat2, _, time2, name2 = ride[i + 1]

    # NEW: Time between the two points in hours. The format matches the timestamps exactly
    # (the Z is literal), and subtracting two datetimes gives a timedelta.
    seconds = (datetime.strptime(time2, "%Y-%m-%dT%H:%M:%SZ")
               - datetime.strptime(time1, "%Y-%m-%dT%H:%M:%SZ")).total_seconds()
    kph = distance(lat1, lon1, lat2, lon2) / (seconds / 3600)
    color = speed_color(kph)

    # NEW: The issue's example: 8.2, 7.9, 9.1 kph is ONE brown path through i..i+3. So if this
    # segment has the same color as the last path, just add its end point to that path.
    # Otherwise start a new path at this segment's start point, so paths stay connected.
    # "name" is ignored by staticmap (the issue's tip) but helps when debugging.
    end = {"lat": lat2, "lon": lon2, "name": name2}
    if paths and paths[-1]["color"] == color:
        paths[-1]["positions"].append(end)
    else:
        paths.append({"color": color, "positions": [{"lat": lat1, "lon": lon1, "name": name1}, end]})

# NEW: "Use the same map parameters as before": same center/size/zoom, now with only the speed
# paths (drop Part 4a's landmark markers).
map_params["paths"] = paths
del map_params["markers"]

response = requests.post("https://staticmap.stripesandbox.com/map.png", json=map_params)

with open("bikemap5.png", "wb") as f:
    f.write(response.content)
```

### Why
- **Loop over segments** (`len - 1`), since speed belongs to a pair of points, not to one point.
- `strptime` with the exact timestamp format. The `Z` is matched literally, and both are UTC so subtracting is fine.
- `seconds / 3600` gives hours, so km / h = kph.
- **Same color as the last path → append just the end point.** Otherwise start a new path from
  this segment's start point. Starting at the previous endpoint keeps the paths contiguous.
- Ordered `if kph < X: return` chain: each check implies the ones before it failed, so the
  ranges never overlap.
- `del map_params["markers"]`: same center/size/zoom, but only the speed paths on this map.

### Check (verified)
257 paths, colors start `red, blue, red, blue, red, orange, white, ...`, every path joins the
next, and the segments total 494 (= 495 points − 1). To debug one segment, set a breakpoint on
`color = speed_color(kph)` with condition `i == 0` and look at `seconds`, `kph` and `name1` in VARIABLES.

**Say:** "Speed is per segment. I merge consecutive segments of the same color into one path, and each
new path starts where the last one ended."
