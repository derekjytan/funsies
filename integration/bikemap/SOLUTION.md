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

### Google it
| I need | Google | What the top answer gives |
|---|---|---|
| Load a JSON file | `python load json file` | `with open(path) as f: data = json.load(f)` |

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
# NEW: The ride and landmark files are JSON.
import json


# NEW: Part 1: parse JSON.
# The data files sit next to the script; run from the project root. The coordinates are
# nested under features[0].geometry.coordinates (seen by opening the file).
with open("ride-simple.json") as f:
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]

# NEW: Print the first 10 points. Each is [longitude, latitude]: GeoJSON puts longitude FIRST,
# which is easy to get backwards later.
for coord in ride[:10]:
    print(coord)
```
Output: `[-122.2851, 47.55126]` … `[-122.28767, 47.55127]` (10 lines). `len(ride)` is 495.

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
# The ride and landmark files are JSON.
import json
# NEW: POST the map request to the staticmap service (Part 2).
import requests

# NEW: The map service URL is from the README. The map settings (center, size, zoom) are
# copied from staticmap_example.json, and every part reuses them.
MAP_URL = "https://staticmap.stripesandbox.com/map.png"
MAP = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}


# Part 1: parse JSON.
# The data files sit next to the script; run from the project root. The coordinates are
# nested under features[0].geometry.coordinates (seen by opening the file).
with open("ride-simple.json") as f:
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]

# Print the first 10 points. Each is [longitude, latitude]: GeoJSON puts longitude FIRST,
# which is easy to get backwards later.
for coord in ride[:10]:
    print(coord)


# NEW: Part 2: draw a map.
# Parts 3-5 each draw a map too, so this is the one helper worth writing.
def render(filename, body):
    # NEW: 2-staticmap.md: POST with a JSON body. json= serializes the dict and sets the content type.
    response = requests.post(MAP_URL, json=body)
    # NEW: Not 200? Print response.text: it's probably an error message, not an image.
    print(filename, response.status_code)
    # NEW: The response is PNG bytes, so write binary ("wb") from .content (.text would corrupt it).
    with open(filename, "wb") as f:
        f.write(response.content)


# NEW: Just the map: no markers or paths yet. Open bikemap2.png to check it.
render("bikemap2.png", MAP)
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
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
# The ride and landmark files are JSON.
import json
# POST the map request to the staticmap service (Part 2).
import requests

# The map service URL is from the README. The map settings (center, size, zoom) are
# copied from staticmap_example.json, and every part reuses them.
MAP_URL = "https://staticmap.stripesandbox.com/map.png"
MAP = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}


# Part 1: parse JSON.
# The data files sit next to the script; run from the project root. The coordinates are
# nested under features[0].geometry.coordinates (seen by opening the file).
with open("ride-simple.json") as f:
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]

# Print the first 10 points. Each is [longitude, latitude]: GeoJSON puts longitude FIRST,
# which is easy to get backwards later.
for coord in ride[:10]:
    print(coord)


# Part 2: draw a map.
# Parts 3-5 each draw a map too, so this is the one helper worth writing.
def render(filename, body):
    # 2-staticmap.md: POST with a JSON body. json= serializes the dict and sets the content type.
    response = requests.post(MAP_URL, json=body)
    # Not 200? Print response.text: it's probably an error message, not an image.
    print(filename, response.status_code)
    # The response is PNG bytes, so write binary ("wb") from .content (.text would corrupt it).
    with open(filename, "wb") as f:
        f.write(response.content)


# Just the map: no markers or paths yet. Open bikemap2.png to check it.
render("bikemap2.png", MAP)


# NEW: Part 3: dashed paths.
# staticmap wants {"lat", "lon"} objects. Unpack each point in GeoJSON order: lon first.
positions = []
for lon, lat in ride:
    positions.append({"lat": lat, "lon": lon})

# NEW: The issue: a white "Start" marker at the first point and a blue "Stripe" one at the last.
markers = [
    {"color": "white", "label": "Start", "coord": positions[0]},
    {"color": "blue", "label": "Stripe", "coord": positions[-1]},
]

# NEW: The issue: paths of 10 segments, alternating blue and brown, and CONTIGUOUS (each path
# starts where the last one ended). 10 segments = 11 points, so step by 10 and slice 11:
# neighbours share an endpoint. len - 1 stops a 1-point path at the end.
# (i // 10) % 2 gives path 0 blue, path 1 brown, path 2 blue...
colors = ["blue", "brown"]
paths = []
for i in range(0, len(positions) - 1, 10):
    paths.append({"color": colors[(i // 10) % 2], "positions": positions[i:i + 11]})

# NEW: {**MAP, ...} copies the map settings and adds markers and paths, without changing MAP.
render("bikemap3.png", {**MAP, "markers": markers, "paths": paths})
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
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
# The ride and landmark files are JSON.
import json
# NEW: cos, sqrt and radians for the distance formula (Part 4a).
import math
# POST the map request to the staticmap service (Part 2).
import requests

# The map service URL is from the README. The map settings (center, size, zoom) are
# copied from staticmap_example.json, and every part reuses them.
MAP_URL = "https://staticmap.stripesandbox.com/map.png"
MAP = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}


# Part 1: parse JSON.
# The data files sit next to the script; run from the project root. The coordinates are
# nested under features[0].geometry.coordinates (seen by opening the file).
with open("ride-simple.json") as f:
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]

# Print the first 10 points. Each is [longitude, latitude]: GeoJSON puts longitude FIRST,
# which is easy to get backwards later.
for coord in ride[:10]:
    print(coord)


# Part 2: draw a map.
# Parts 3-5 each draw a map too, so this is the one helper worth writing.
def render(filename, body):
    # 2-staticmap.md: POST with a JSON body. json= serializes the dict and sets the content type.
    response = requests.post(MAP_URL, json=body)
    # Not 200? Print response.text: it's probably an error message, not an image.
    print(filename, response.status_code)
    # The response is PNG bytes, so write binary ("wb") from .content (.text would corrupt it).
    with open(filename, "wb") as f:
        f.write(response.content)


# Just the map: no markers or paths yet. Open bikemap2.png to check it.
render("bikemap2.png", MAP)


# Part 3: dashed paths.
# staticmap wants {"lat", "lon"} objects. Unpack each point in GeoJSON order: lon first.
positions = []
for lon, lat in ride:
    positions.append({"lat": lat, "lon": lon})

# The issue: a white "Start" marker at the first point and a blue "Stripe" one at the last.
markers = [
    {"color": "white", "label": "Start", "coord": positions[0]},
    {"color": "blue", "label": "Stripe", "coord": positions[-1]},
]

# The issue: paths of 10 segments, alternating blue and brown, and CONTIGUOUS (each path
# starts where the last one ended). 10 segments = 11 points, so step by 10 and slice 11:
# neighbours share an endpoint. len - 1 stops a 1-point path at the end.
# (i // 10) % 2 gives path 0 blue, path 1 brown, path 2 blue...
colors = ["blue", "brown"]
paths = []
for i in range(0, len(positions) - 1, 10):
    paths.append({"color": colors[(i // 10) % 2], "positions": positions[i:i + 11]})

# {**MAP, ...} copies the map settings and adds markers and paths, without changing MAP.
render("bikemap3.png", {**MAP, "markers": markers, "paths": paths})


# NEW: Part 4a: landmarks.
# The distance formula is printed in the README / issue text (not in any code file), so copy it in.
def distance(lat1, lon1, lat2, lon2):
    lat_dist = 110.25
    dy = lat2 - lat1
    dx = (lon2 - lon1) * math.cos(math.radians(lat1))
    return lat_dist * math.sqrt(dx*dx + dy*dy)


# NEW: A new ride file: each point is [lon, lat, altitude, timestamp, name]. landmarks.json uses
# full words (latitude, longitude, altitude, place), not lat/lon.
with open("ride-altitude-timestamp-name.json") as f:
    ride4 = json.load(f)["features"][0]["geometry"]["coordinates"]
with open("landmarks.json") as f:
    landmarks = json.load(f)["landmarks"]

markers4 = []
for landmark in landmarks:
    # NEW: Find the nearest ride point with a plain "keep the best so far" loop. 495 points x 9
    # landmarks is fast enough. point[1] is lat and point[0] is lon: GeoJSON order again.
    nearest = None
    nearest_dist = None
    for point in ride4:
        d = distance(landmark["latitude"], landmark["longitude"], point[1], point[0])
        if nearest is None or d < nearest_dist:
            nearest = point
            nearest_dist = d
    # NEW: Name every field of the nearest point, so the color rule below reads like the spec.
    lon, lat, altitude, timestamp, name = nearest

    # NEW: One white marker on the landmark itself...
    markers4.append({"color": "white", "label": landmark["place"],
                     "coord": {"lat": landmark["latitude"], "lon": landmark["longitude"]}})
    # NEW: ...and one on the nearest ride point: red if the ride point is LOWER than the
    # landmark, otherwise green ("otherwise" includes equal, so <, not <=).
    color = "red" if altitude < landmark["altitude"] else "green"
    markers4.append({"color": color, "label": name, "coord": {"lat": lat, "lon": lon}})
    # NEW: Print each decision so it can be spot-checked by hand (62.8 < 73.0 -> red).
    print(landmark["place"], "->", name, altitude, landmark["altitude"], color)

render("bikemap4a.png", {**MAP, "markers": markers4})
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

### Google it
| I need | Google | What the top answer gives |
|---|---|---|
| Turn `2019-08-28T21:34:23Z` into a time | `python parse iso timestamp with Z strptime` | `datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ")` (needs `from datetime import datetime`) |
| Seconds between two times | `python difference between two datetimes in seconds` | `(t2 - t1).total_seconds()` |

The distance formula isn't a search: copy it from the issue text (Part 4a).

### Write
The whole file. The comment above each step says what it does and why. `# NEW` = added in this part:
```python
# The ride and landmark files are JSON.
import json
# cos, sqrt and radians for the distance formula (Part 4a).
import math
# NEW: Parse the ride timestamps to get the time between points (Part 5).
from datetime import datetime
# POST the map request to the staticmap service (Part 2).
import requests

# The map service URL is from the README. The map settings (center, size, zoom) are
# copied from staticmap_example.json, and every part reuses them.
MAP_URL = "https://staticmap.stripesandbox.com/map.png"
MAP = {"center": {"lat": 47.579, "lon": -122.31}, "width": 400, "height": 600, "zoom": 13}


# Part 1: parse JSON.
# The data files sit next to the script; run from the project root. The coordinates are
# nested under features[0].geometry.coordinates (seen by opening the file).
with open("ride-simple.json") as f:
    ride = json.load(f)["features"][0]["geometry"]["coordinates"]

# Print the first 10 points. Each is [longitude, latitude]: GeoJSON puts longitude FIRST,
# which is easy to get backwards later.
for coord in ride[:10]:
    print(coord)


# Part 2: draw a map.
# Parts 3-5 each draw a map too, so this is the one helper worth writing.
def render(filename, body):
    # 2-staticmap.md: POST with a JSON body. json= serializes the dict and sets the content type.
    response = requests.post(MAP_URL, json=body)
    # Not 200? Print response.text: it's probably an error message, not an image.
    print(filename, response.status_code)
    # The response is PNG bytes, so write binary ("wb") from .content (.text would corrupt it).
    with open(filename, "wb") as f:
        f.write(response.content)


# Just the map: no markers or paths yet. Open bikemap2.png to check it.
render("bikemap2.png", MAP)


# Part 3: dashed paths.
# staticmap wants {"lat", "lon"} objects. Unpack each point in GeoJSON order: lon first.
positions = []
for lon, lat in ride:
    positions.append({"lat": lat, "lon": lon})

# The issue: a white "Start" marker at the first point and a blue "Stripe" one at the last.
markers = [
    {"color": "white", "label": "Start", "coord": positions[0]},
    {"color": "blue", "label": "Stripe", "coord": positions[-1]},
]

# The issue: paths of 10 segments, alternating blue and brown, and CONTIGUOUS (each path
# starts where the last one ended). 10 segments = 11 points, so step by 10 and slice 11:
# neighbours share an endpoint. len - 1 stops a 1-point path at the end.
# (i // 10) % 2 gives path 0 blue, path 1 brown, path 2 blue...
colors = ["blue", "brown"]
paths = []
for i in range(0, len(positions) - 1, 10):
    paths.append({"color": colors[(i // 10) % 2], "positions": positions[i:i + 11]})

# {**MAP, ...} copies the map settings and adds markers and paths, without changing MAP.
render("bikemap3.png", {**MAP, "markers": markers, "paths": paths})


# Part 4a: landmarks.
# The distance formula is printed in the README / issue text (not in any code file), so copy it in.
def distance(lat1, lon1, lat2, lon2):
    lat_dist = 110.25
    dy = lat2 - lat1
    dx = (lon2 - lon1) * math.cos(math.radians(lat1))
    return lat_dist * math.sqrt(dx*dx + dy*dy)


# A new ride file: each point is [lon, lat, altitude, timestamp, name]. landmarks.json uses
# full words (latitude, longitude, altitude, place), not lat/lon.
with open("ride-altitude-timestamp-name.json") as f:
    ride4 = json.load(f)["features"][0]["geometry"]["coordinates"]
with open("landmarks.json") as f:
    landmarks = json.load(f)["landmarks"]

markers4 = []
for landmark in landmarks:
    # Find the nearest ride point with a plain "keep the best so far" loop. 495 points x 9
    # landmarks is fast enough. point[1] is lat and point[0] is lon: GeoJSON order again.
    nearest = None
    nearest_dist = None
    for point in ride4:
        d = distance(landmark["latitude"], landmark["longitude"], point[1], point[0])
        if nearest is None or d < nearest_dist:
            nearest = point
            nearest_dist = d
    # Name every field of the nearest point, so the color rule below reads like the spec.
    lon, lat, altitude, timestamp, name = nearest

    # One white marker on the landmark itself...
    markers4.append({"color": "white", "label": landmark["place"],
                     "coord": {"lat": landmark["latitude"], "lon": landmark["longitude"]}})
    # ...and one on the nearest ride point: red if the ride point is LOWER than the
    # landmark, otherwise green ("otherwise" includes equal, so <, not <=).
    color = "red" if altitude < landmark["altitude"] else "green"
    markers4.append({"color": color, "label": name, "coord": {"lat": lat, "lon": lon}})
    # Print each decision so it can be spot-checked by hand (62.8 < 73.0 -> red).
    print(landmark["place"], "->", name, altitude, landmark["altitude"], color)

render("bikemap4a.png", {**MAP, "markers": markers4})


# NEW: Part 5: paths colored by speed (issue5.pdf).
# issue5's color ranges. An ordered chain of "if < X: return" means each check only runs
# when the earlier ones failed, so the ranges never overlap.
def speed_color(kph):
    if kph < 4: return "red"
    if kph < 7: return "blue"
    if kph < 10: return "brown"
    if kph < 15: return "gray"
    if kph < 20: return "orange"
    if kph < 25: return "white"
    return "green"


paths5 = []
# NEW: Speed belongs to a SEGMENT (point i -> i+1), so loop over len - 1 pairs.
for i in range(len(ride4) - 1):
    lon1, lat1, _, t1, name1 = ride4[i]
    lon2, lat2, _, t2, name2 = ride4[i + 1]
    # NEW: Time between the two points. strptime with the exact format; the Z is matched
    # literally, and both are UTC, so subtracting is fine.
    seconds = (datetime.strptime(t2, "%Y-%m-%dT%H:%M:%SZ") - datetime.strptime(t1, "%Y-%m-%dT%H:%M:%SZ")).total_seconds()
    # NEW: km / hours = kph.
    kph = distance(lat1, lon1, lat2, lon2) / (seconds / 3600)
    color = speed_color(kph)

    # NEW: The issue: consecutive segments with the SAME color form ONE path. Same color as the
    # last path -> just extend it with this segment's end point. New color -> start a new
    # path at this segment's start point, so paths stay contiguous. The extra "name" field
    # is ignored by staticmap (issue tip) but helps when debugging.
    end = {"lat": lat2, "lon": lon2, "name": name2}
    if paths5 and paths5[-1]["color"] == color:
        paths5[-1]["positions"].append(end)
    else:
        paths5.append({"color": color, "positions": [{"lat": lat1, "lon": lon1, "name": name1}, end]})

render("bikemap5.png", {**MAP, "paths": paths5})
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
