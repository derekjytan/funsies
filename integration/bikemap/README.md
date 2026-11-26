# BikeMap Integration Interview

Welcome to the BikeMap _integration_ interview.
You will be reading bicycle ride JSON data
and sending HTTP requests to a REST API
that renders map images.

Please write this code as you would anything
that you plan on running for a long time:
Focus on maintainability and readability!

## Setup

Python 3. Install dependencies with `python -m pip install -r requirements.txt`.

In the original exercise the map service is `https://staticmap.stripesandbox.com/map.png`. For offline practice, start the compatible local service in another terminal:

```sh
python server/staticmap_server.py
```

Use `http://127.0.0.1:12112/map.png` instead of the original URL. The local renderer draws a coordinate grid, paths and markers, not actual Seattle street tiles. Its HTTP request/PNG response and JSON structure follow the supplied example. The remote endpoint was not tested. See [Staticmap API](STATICMAP.md) and `staticmap_example.json`.

Run your work with `python demo.py` from this directory. Open PNGs manually, e.g. `start bikemap2.png` (Windows cmd), `Invoke-Item bikemap2.png` (PowerShell), `open bikemap2.png` (macOS), or `xdg-open bikemap2.png` (Linux).

## Part 1: Parse JSON

Let's parse some JSON data. `ride-simple.json` is GPS data from a bicycle trip to Stripe's Seattle office encoded as GeoJSON.

- Extract the coordinates from `ride-simple.json`.
- Print the first ten coordinate pairs to stdout (there are nearly 500 points).

Use Python's built-in `json` module. GeoJSON coordinate arrays are ordered `[longitude, latitude]`.

## Part 2: Draw a Map

Programmatically render a simple map image.

- Send an HTTP POST request with a JSON body to staticmap at the `/map.png` endpoint.
- Save the binary response image data to `bikemap2.png`.
- Open the image manually. Keep the code in the same file as Part 1.

Use these map parameters (the same values as `staticmap_example.json`):

```json
{
  "center": { "lat": 47.579, "lon": -122.31 },
  "width": 400,
  "height": 600,
  "zoom": 13
}
```

Use the `requests` library for HTTP.

## Part 3: Draw Dashed Paths on a Map

Extend your previous solution. Render markers and paths using `ride-simple.json`.

- Draw a white marker at the first coordinate labeled `Start`.
- Draw a blue marker at the last coordinate labeled `Stripe`.
- Draw a blue path through the first ten line segments between coordinates.
- Draw a brown path through the second ten line segments.
- Continue alternating blue and brown until all coordinates are used. Paths must be contiguous.
- Use the same center, width, height and zoom. Save the response to `bikemap3.png` and open manually.

## Part 4: Landmarks

Use the coordinates in `ride-altitude-timestamp-name.json`, the same ride enhanced with altitude (meters), timestamp (UTC), and a human-friendly name for debugging. Each coordinate is `[longitude, latitude, altitude, timestamp, name]`.

`landmarks.json` contains nearby places and their coordinates and altitudes.

For each landmark:

- Find the coordinate in the ride data nearest to the landmark using the distance function below.
- Draw a white marker at the landmark, labeled with its place name.
- Draw a marker at the nearest ride coordinate, labeled with that coordinate's human-friendly name (e.g. `turbulent-grasp`). If the ride coordinate's altitude is lower than the landmark's altitude, use red; otherwise use green.

Use the same map parameters as before, save the response to `bikemap4a.png`, and open manually. You may retain the route paths for context; the screenshot does not explicitly say whether they should be retained.

Use the following distance function (provided in the question):

```python
import math

def distance(lat1, lon1, lat2, lon2):
    """Approximate distance in kilometers for nearby coordinates."""
    lat_dist = 110.25
    dy = lat2 - lat1
    dx = (lon2 - lon1) * math.cos(math.radians(lat1))
    return lat_dist * math.sqrt(dx*dx + dy*dy)
```

## Files

- `demo.py`: empty starter for all four parts.
- `ride-simple.json`: original GeoJSON ride.
- `ride-altitude-timestamp-name.json`: enriched original ride.
- `landmarks.json`: original landmarks.
- `staticmap_example.json`: original API request example.
- `STATICMAP.md`: reconstructed API reference.
- `server/staticmap_server.py`: practice-only map service (not a solution).
- `PYTHON.md`: original Python guidance.
