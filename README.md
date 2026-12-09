# BSCI Canalization Map

Interactive satellite map for converted MapInfo layers.

## Features

- 156 selectable GeoJSON layers, enabled by default, with Optix first in the layer list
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

To add or refresh Optix on an existing build, use Python 3.12 or later with Fiona installed. Run `python3 import_optix.py /path/to/optix-tables`, then run `python3 build_search_index.py`. The table directory must contain the `.TAB` files and their companion files.

If an older checkout contains unreadable legacy GeoJSON files, add `--skip-invalid-legacy-layers` to the index command to report those files and index the readable layers.

## Hosted version

<https://bsci-canalization-map.vladimir-carlan.chatgpt.site>
