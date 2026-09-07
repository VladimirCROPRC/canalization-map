# BSCI Canalization Map

Interactive satellite map for converted MapInfo layers.

## Features

- 149 selectable GeoJSON layers, enabled by default
- satellite basemap
- exact search by junction name or site code
- address and coordinate search
- visible pin for the searched location
- live refresh of visible elements within a 10 km radius while panning

## Run locally

The browser must load the GeoJSON files over HTTP rather than directly from the filesystem:

```bash
python3 -m http.server 8000 --directory dist
```

Then open <http://localhost:8000>.

## Rebuild the data

The Python scripts in the repository convert MapInfo inputs and regenerate the layer manifest and exact-match search index. The original MapInfo archive is intentionally not stored in Git because of its size.

## Hosted version

<https://bsci-canalization-map.vladimir-carlan.chatgpt.site>
