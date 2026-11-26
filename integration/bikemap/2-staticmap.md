# staticmap

Original service: `https://staticmap.stripesandbox.com/map.png` (adapted from github.com/Luzifer/staticmap).

Local service: `http://127.0.0.1:12112/map.png`.

POST a JSON request body. The supplied `staticmap_example.json` is the authoritative example of the payload. The response is binary PNG data.

| Field             | Shape                             |
| ----------------- | --------------------------------- |
| `center`          | `{"lat": 47.579, "lon": -122.31}` |
| `width`, `height` | image dimensions in pixels        |
| `zoom`            | integer zoom level                |
| `markers`         | optional list of marker objects   |
| `paths`           | optional list of path objects     |

A marker: `{"color":"blue","label":"Chief Sealth Trail","coord":{"lat":47.55364,"lon":-122.2993}}`. Color defaults to red; label is optional.

A path: `{"color":"purple","positions":[{"lat":47.5590199,"lon":-122.30415},{"lat":47.57677,"lon":-122.30983}]}`.

Try the example without writing candidate code:

```sh
curl --request POST --data-binary @staticmap_example.json http://127.0.0.1:12112/map.png --output example.png
```

For the original remote service, replace the URL. A simple GET with `?center=47.6,-122.38&zoom=9&size=800x500` also works in the local mock. The local mock is schematic and does not download any map tiles.
