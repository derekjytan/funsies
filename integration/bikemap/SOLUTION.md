# BikeMap: walkthrough and solution

How a person solves this live: open the data, print a little, then build each part on the last.
The parts come from the GitHub issues (`issue1.pdf` … `issue5.pdf`). **Part 5 (speed colors) is only
in issue5.pdf**, not in README.md.

The code below is the simple inline version to type live. It was verified against the real data,
with the HTTP call stubbed, because `staticmap.stripesandbox.com` returns 404 from here and there's no
local server in this folder. [python/main.py](python/main.py) is an older structured version (class + helpers) of Parts 1–4.

> Interview: clone, open the folder on its own, follow its README, and run from the project root
> (data files sit next to the script). Debug with **Python Debugger: Debug Python File**.

**Your code file starts empty.** By the end, the top of the file looks like this (each part below adds its import when it first needs it):
```python
import json
import math
from datetime import datetime
import requests

MAP_URL = "https://staticmap.stripesandbox.com/map.png"   # README: "the map service is https://staticmap..."
MAP = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}
```
- `MAP_URL` is from the README. For local practice, the README says to use `http://127.0.0.1:12112/map.png` instead.
- `MAP` is copied from `staticmap_example.json` (center/width/height/zoom). Every part reuses it.
- No auth: the README and `2-staticmap.md` only say "POST a JSON request body", and neither mentions a token or header.

---

## Part 1: Parse JSON

### Look first
Open `ride-simple.json`. The coordinates are nested:
`{"type": "FeatureCollection", "features": [{"geometry": {"coordinates": [[-122.2851, 47.55126], ...]}}]}`.
Each pair is **[longitude, latitude]** (GeoJSON order, which is easy to get backwards).

**Say:** "The coordinates are under features[0].geometry.coordinates, and GeoJSON puts longitude first. I'll remember that when I build lat/lon objects."

### Write
The whole file. `# NEW` = added in this part:
```python
import json                                    # NEW: the ride files are JSON


# NEW: Part 1: parse JSON
with open("ride-simple.json") as f:            # NEW: data files sit next to the script; run from the project root
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]   # NEW: nested: seen by opening the file
for coord in ride[:10]:                        # NEW: the first 10 points
    print(coord)                               # NEW: [lon, lat]: GeoJSON puts longitude first
```
Output: `[-122.2851, 47.55126]` … `[-122.28767, 47.55127]` (10 lines). `len(ride)` is 495.

---

## Part 2: Draw a map

### Look first
`staticmap_example.json` is the request body format. The service takes **POST with a JSON body**
and returns **PNG bytes**.

### Write
The whole file. `# NEW` = added in this part:
```python
import json                                    # the ride files are JSON
import requests                                # NEW: POST the map request

MAP_URL = "https://staticmap.stripesandbox.com/map.png"   # NEW: README: the map service URL
MAP = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}   # NEW: copied from staticmap_example.json


# Part 1: parse JSON
with open("ride-simple.json") as f:            # data files sit next to the script; run from the project root
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]   # nested: seen by opening the file
for coord in ride[:10]:                        # the first 10 points
    print(coord)                               # [lon, lat]: GeoJSON puts longitude first


# NEW: Part 2: draw a map
def render(filename, body):                    # NEW: Parts 3-5 call this again, so one helper
    response = requests.post(MAP_URL, json=body)   # NEW: POST with a JSON body (2-staticmap.md)
    print(filename, response.status_code)      # NEW: not 200? print response.text: it's an error message
    with open(filename, "wb") as f:            # NEW: "wb": the response is PNG bytes
        f.write(response.content)              # NEW: .content = bytes (.text would corrupt the image)

render("bikemap2.png", MAP)                    # NEW: just the map, no markers or paths
```
**Why:**
- `json=body` serializes the dict and sets the JSON content type.
- `"wb"` + `response.content`: the response is binary image data, not text (`.text` would corrupt it).
- Print the status: if it's not 200, open the PNG file in a text editor or print `response.text`, because it's probably an error message.
- `render` is the one helper worth writing, since Parts 3–5 each call it again.

Open `bikemap2.png` to check it.

---

## Part 3: Dashed paths

### Understand
- Markers: white "Start" at the first point, blue "Stripe" at the last.
- Paths: first **10 segments** blue, next 10 brown, alternating. **Contiguous** means each path
  starts at the point where the previous one ended.
- 10 segments = **11 points**. That's the key detail.

### Write
The whole file. `# NEW` = added in this part:
```python
import json                                    # the ride files are JSON
import requests                                # POST the map request

MAP_URL = "https://staticmap.stripesandbox.com/map.png"   # README: the map service URL
MAP = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}   # copied from staticmap_example.json


# Part 1: parse JSON
with open("ride-simple.json") as f:            # data files sit next to the script; run from the project root
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]   # nested: seen by opening the file
for coord in ride[:10]:                        # the first 10 points
    print(coord)                               # [lon, lat]: GeoJSON puts longitude first


# Part 2: draw a map
def render(filename, body):                    # Parts 3-5 call this again, so one helper
    response = requests.post(MAP_URL, json=body)   # POST with a JSON body (2-staticmap.md)
    print(filename, response.status_code)      # not 200? print response.text: it's an error message
    with open(filename, "wb") as f:            # "wb": the response is PNG bytes
        f.write(response.content)              # .content = bytes (.text would corrupt the image)

render("bikemap2.png", MAP)                    # just the map, no markers or paths


# NEW: Part 3: dashed paths
positions = []                                 # NEW: staticmap wants {"lat", "lon"} objects
for lon, lat in ride:                          # NEW: unpack in GeoJSON order: lon first
    positions.append({"lat": lat, "lon": lon})   # NEW

markers = [   # NEW
    {"color": "white", "label": "Start", "coord": positions[0]},    # NEW: the issue: white Start at the first point
    {"color": "blue", "label": "Stripe", "coord": positions[-1]},   # NEW: blue Stripe at the last
]   # NEW

colors = ["blue", "brown"]                     # NEW: alternate: blue, brown, blue...
paths = []   # NEW
for i in range(0, len(positions) - 1, 10):     # NEW: step 10 segments; len - 1 avoids a 1-point last path
    paths.append({"color": colors[(i // 10) % 2], "positions": positions[i:i + 11]})   # NEW: 10 segments = 11 points; shares the endpoint

render("bikemap3.png", {**MAP, "markers": markers, "paths": paths})   # NEW: {**MAP, ...}: copy MAP, add markers/paths
```

### Why
- `for lon, lat in ride`: unpack in **GeoJSON order**, then build `{"lat", "lon"}` as staticmap wants.
- `range(0, len - 1, 10)` + `positions[i:i + 11]`: each path starts at i and ends at i+10. The next
  path starts at i+10, the same point, so there are no gaps. `len - 1` stops a final 1-point path.
- `(i // 10) % 2`: path 0 blue, path 1 brown, path 2 blue…
- `{**MAP, ...}`: copy the map settings and add markers/paths without changing `MAP`.

### Check (verified)
50 paths of 11 points (the last has 5), each path's last point == the next path's first point,
and the last path is brown.

**Say:** "Ten segments is eleven points, and I step by ten so neighbours share an endpoint. That's what makes them contiguous."

---

## Part 4a: Landmarks

### Look first
- `ride-altitude-timestamp-name.json`: same structure, but each point is
  `[lon, lat, altitude, timestamp, name]`, e.g. `[-122.2851, 47.55126, 64.7, '2019-08-28T21:34:23Z', 'start-point']`.
- `landmarks.json`: `{"landmarks": [{"place", "latitude", "longitude", "altitude"}]}`. Note it uses
  full words, not `lat`/`lon`.

### Write
The whole file. `# NEW` = added in this part:
```python
import json                                    # the ride files are JSON
import math                                    # NEW: cos/sqrt/radians for the distance formula
import requests                                # POST the map request

MAP_URL = "https://staticmap.stripesandbox.com/map.png"   # README: the map service URL
MAP = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}   # copied from staticmap_example.json


# Part 1: parse JSON
with open("ride-simple.json") as f:            # data files sit next to the script; run from the project root
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]   # nested: seen by opening the file
for coord in ride[:10]:                        # the first 10 points
    print(coord)                               # [lon, lat]: GeoJSON puts longitude first


# Part 2: draw a map
def render(filename, body):                    # Parts 3-5 call this again, so one helper
    response = requests.post(MAP_URL, json=body)   # POST with a JSON body (2-staticmap.md)
    print(filename, response.status_code)      # not 200? print response.text: it's an error message
    with open(filename, "wb") as f:            # "wb": the response is PNG bytes
        f.write(response.content)              # .content = bytes (.text would corrupt the image)

render("bikemap2.png", MAP)                    # just the map, no markers or paths


# Part 3: dashed paths
positions = []                                 # staticmap wants {"lat", "lon"} objects
for lon, lat in ride:                          # unpack in GeoJSON order: lon first
    positions.append({"lat": lat, "lon": lon})

markers = [
    {"color": "white", "label": "Start", "coord": positions[0]},    # the issue: white Start at the first point
    {"color": "blue", "label": "Stripe", "coord": positions[-1]},   # blue Stripe at the last
]

colors = ["blue", "brown"]                     # alternate: blue, brown, blue...
paths = []
for i in range(0, len(positions) - 1, 10):     # step 10 segments; len - 1 avoids a 1-point last path
    paths.append({"color": colors[(i // 10) % 2], "positions": positions[i:i + 11]})   # 10 segments = 11 points; shares the endpoint

render("bikemap3.png", {**MAP, "markers": markers, "paths": paths})   # {**MAP, ...}: copy MAP, add markers/paths


# NEW: Part 4a: landmarks
def distance(lat1, lon1, lat2, lon2):          # NEW: copied from the README / issue text (not in any code file)
    lat_dist = 110.25   # NEW
    dy = lat2 - lat1   # NEW
    dx = (lon2 - lon1) * math.cos(math.radians(lat1))   # NEW
    return lat_dist * math.sqrt(dx*dx + dy*dy)   # NEW

with open("ride-altitude-timestamp-name.json") as f:   # NEW
    ride4 = json.load(f)["features"][0]["geometry"]["coordinates"]   # NEW: each point: [lon, lat, altitude, timestamp, name]
with open("landmarks.json") as f:   # NEW
    landmarks = json.load(f)["landmarks"]      # NEW: full words: latitude / longitude / altitude / place

markers4 = []   # NEW
for landmark in landmarks:   # NEW
    nearest = None                             # NEW: keep the best so far
    nearest_dist = None   # NEW
    for point in ride4:                        # NEW: 495 points x 9 landmarks: fast enough
        d = distance(landmark["latitude"], landmark["longitude"], point[1], point[0])   # NEW: point[1] = lat, point[0] = lon
        if nearest is None or d < nearest_dist:   # NEW
            nearest = point   # NEW
            nearest_dist = d   # NEW
    lon, lat, altitude, timestamp, name = nearest   # NEW: name every field, so the color line reads like the spec

    markers4.append({"color": "white", "label": landmark["place"],   # NEW
                     "coord": {"lat": landmark["latitude"], "lon": landmark["longitude"]}})   # NEW: the landmark itself
    color = "red" if altitude < landmark["altitude"] else "green"   # NEW: lower ride point -> red; equal counts as green
    markers4.append({"color": color, "label": name, "coord": {"lat": lat, "lon": lon}})     # NEW: the nearest ride point
    print(landmark["place"], "->", name, altitude, landmark["altitude"], color)          # NEW: spot-check by hand

render("bikemap4a.png", {**MAP, "markers": markers4})   # NEW
```

### Why
- Nearest = a plain "keep the best so far" loop over all 495 points (×9 landmarks, which is fast enough).
- `point[1], point[0]`: lat is index 1, lon is index 0. The GeoJSON order again.
- Unpacking `lon, lat, altitude, timestamp, name` names every field, so the color line reads like the spec.
- Lower ride point → red, otherwise green. "Otherwise" includes equal, so use `<`, not `<=`.

### Check (verified)
Print `place -> name altitude vs landmark altitude color` while building it:
```
Dearborn Park Pickleball and Tennis Court -> ambulance-petition 62.8 73.0 red
The Flora Bakehouse -> legume-quote 101.3 43.0 green
...
Seattle Public Library - Central Library -> stripe-seattle 65.9 70.0 red
```
Spot-check one by hand: 62.8 < 73.0, so red. ✓

---

## Part 5: Paths colored by speed (from issue5.pdf)

### Understand
- Speed per **segment** (point i → i+1) = distance (km) / time (hours). The timestamps are like `2019-08-28T21:34:23Z`.
- Color by range: <4 red, <7 blue, <10 brown, <15 gray, <20 orange, <25 white, else green.
- **Consecutive segments with the same color form ONE path** (the example: 8.2, 7.9, 9.1 kph → one
  brown path through i…i+3).
- Tip from the issue: extra fields like `name` in positions are ignored by staticmap, so put them in to help debugging.

### Write
The whole file. `# NEW` = added in this part:
```python
import json                                    # the ride files are JSON
import math                                    # cos/sqrt/radians for the distance formula
from datetime import datetime                  # NEW: parse the timestamps for speed
import requests                                # POST the map request

MAP_URL = "https://staticmap.stripesandbox.com/map.png"   # README: the map service URL
MAP = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}   # copied from staticmap_example.json


# Part 1: parse JSON
with open("ride-simple.json") as f:            # data files sit next to the script; run from the project root
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]   # nested: seen by opening the file
for coord in ride[:10]:                        # the first 10 points
    print(coord)                               # [lon, lat]: GeoJSON puts longitude first


# Part 2: draw a map
def render(filename, body):                    # Parts 3-5 call this again, so one helper
    response = requests.post(MAP_URL, json=body)   # POST with a JSON body (2-staticmap.md)
    print(filename, response.status_code)      # not 200? print response.text: it's an error message
    with open(filename, "wb") as f:            # "wb": the response is PNG bytes
        f.write(response.content)              # .content = bytes (.text would corrupt the image)

render("bikemap2.png", MAP)                    # just the map, no markers or paths


# Part 3: dashed paths
positions = []                                 # staticmap wants {"lat", "lon"} objects
for lon, lat in ride:                          # unpack in GeoJSON order: lon first
    positions.append({"lat": lat, "lon": lon})

markers = [
    {"color": "white", "label": "Start", "coord": positions[0]},    # the issue: white Start at the first point
    {"color": "blue", "label": "Stripe", "coord": positions[-1]},   # blue Stripe at the last
]

colors = ["blue", "brown"]                     # alternate: blue, brown, blue...
paths = []
for i in range(0, len(positions) - 1, 10):     # step 10 segments; len - 1 avoids a 1-point last path
    paths.append({"color": colors[(i // 10) % 2], "positions": positions[i:i + 11]})   # 10 segments = 11 points; shares the endpoint

render("bikemap3.png", {**MAP, "markers": markers, "paths": paths})   # {**MAP, ...}: copy MAP, add markers/paths


# Part 4a: landmarks
def distance(lat1, lon1, lat2, lon2):          # copied from the README / issue text (not in any code file)
    lat_dist = 110.25
    dy = lat2 - lat1
    dx = (lon2 - lon1) * math.cos(math.radians(lat1))
    return lat_dist * math.sqrt(dx*dx + dy*dy)

with open("ride-altitude-timestamp-name.json") as f:
    ride4 = json.load(f)["features"][0]["geometry"]["coordinates"]   # each point: [lon, lat, altitude, timestamp, name]
with open("landmarks.json") as f:
    landmarks = json.load(f)["landmarks"]      # full words: latitude / longitude / altitude / place

markers4 = []
for landmark in landmarks:
    nearest = None                             # keep the best so far
    nearest_dist = None
    for point in ride4:                        # 495 points x 9 landmarks: fast enough
        d = distance(landmark["latitude"], landmark["longitude"], point[1], point[0])   # point[1] = lat, point[0] = lon
        if nearest is None or d < nearest_dist:
            nearest = point
            nearest_dist = d
    lon, lat, altitude, timestamp, name = nearest   # name every field, so the color line reads like the spec

    markers4.append({"color": "white", "label": landmark["place"],
                     "coord": {"lat": landmark["latitude"], "lon": landmark["longitude"]}})   # the landmark itself
    color = "red" if altitude < landmark["altitude"] else "green"   # lower ride point -> red; equal counts as green
    markers4.append({"color": color, "label": name, "coord": {"lat": lat, "lon": lon}})     # the nearest ride point
    print(landmark["place"], "->", name, altitude, landmark["altitude"], color)          # spot-check by hand

render("bikemap4a.png", {**MAP, "markers": markers4})


# NEW: Part 5: paths colored by speed (issue5.pdf)
def speed_color(kph):                          # NEW: ordered checks: each one means the earlier ones failed
    if kph < 4: return "red"   # NEW
    if kph < 7: return "blue"   # NEW
    if kph < 10: return "brown"   # NEW
    if kph < 15: return "gray"   # NEW
    if kph < 20: return "orange"   # NEW
    if kph < 25: return "white"   # NEW
    return "green"   # NEW

paths5 = []   # NEW
for i in range(len(ride4) - 1):                # NEW: one speed per SEGMENT (point i -> i+1)
    lon1, lat1, _, t1, name1 = ride4[i]   # NEW
    lon2, lat2, _, t2, name2 = ride4[i + 1]   # NEW
    seconds = (datetime.strptime(t2, "%Y-%m-%dT%H:%M:%SZ") - datetime.strptime(t1, "%Y-%m-%dT%H:%M:%SZ")).total_seconds()   # NEW: both UTC
    kph = distance(lat1, lon1, lat2, lon2) / (seconds / 3600)   # NEW: km / hours
    color = speed_color(kph)   # NEW

    end = {"lat": lat2, "lon": lon2, "name": name2}   # NEW: extra "name" is ignored by staticmap; helps debugging
    if paths5 and paths5[-1]["color"] == color:      # NEW: same color as the last path: extend it
        paths5[-1]["positions"].append(end)   # NEW
    else:                                            # NEW: new color: start a path at this segment's start (contiguous)
        paths5.append({"color": color, "positions": [{"lat": lat1, "lon": lon1, "name": name1}, end]})   # NEW

render("bikemap5.png", {**MAP, "paths": paths5})   # NEW
```

### Why
- **Loop over segments** (`len - 1`), since speed belongs to a pair of points, not to one point.
- `strptime` with the exact timestamp format. The `Z` is matched literally, and both are UTC so subtracting is fine.
- `seconds / 3600` gives hours, so km / h = kph.
- **Same color as the last path → append just the end point.** Otherwise start a new path from
  this segment's start point. Starting at the previous endpoint keeps the paths contiguous.
- Ordered `if kph < X: return` chain: each check implies the ones before it failed, so the
  ranges never overlap.

### Check (verified)
257 paths, colors start `red, blue, red, blue, red, orange, white, ...`, every path joins the
next, and the segments total 494 (= 495 points − 1). To debug one segment, set a breakpoint on
`color = speed_color(kph)` with condition `i == 0` and look at `seconds`, `kph` and `name1` in VARIABLES.

**Say:** "Speed is per segment. I merge consecutive segments of the same color into one path, and each
new path starts where the last one ended."
