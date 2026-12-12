# San Francisco • Blender 4.3

**Pacific edition — start here:** `San Francisco - Pacific.blend` is the high-detail dusk scene. Open in Blender 4.3 or later, use camera view and press F12 for the full Cycles lighting and glow. Solid mode omits the photo textures, lighting, sky and reflections. Cameras 10–15 cover downtown from the bay, Fort Point, Telegraph Hill, the Golden Gate deck, the Embarcadero and North Beach. All required images are packed. `09 / Pacific • fine details` groups the extra modeled infrastructure, traffic, lighting, terrain and rooftop equipment.

The Pacific edition maps orthoimagery onto the ground and blends it onto roofs. Images are not façade photographs; window designs, occupancy, fixtures and vehicles are synthesized. Aerial imagery can include shadows and positional offsets. The horizon uses a lower-resolution terrain grid and regional imagery outside the city, not detailed buildings throughout the Bay Area.

**Golden Hour edition:** Open `San Francisco - Golden Hour.blend` for the enhanced version. The original daylight file and renders 01–04 remain unchanged. Cameras 05–09 cover the Ferry Building, Golden Gate, Market Street, downtown skyline and clock tower. The new edition adds modeled pier decks, pilings, bridge approaches, ferries, street trees, vehicles and architectural trim. Road positions come from the tile network; vehicle and tree placement is procedural, not a real-time or survey dataset. Use Cycles for the sky, materials and atmospheric depth.

Open `San Francisco.blend` directly. The street atlas is packed. No add-ons, network access or Python environment are required to view the model. Use Material Preview or Cycles to see streets and glazing. Select a camera in **07 / Photography** and use View → Cameras → Set Active Object as Camera. Buildings are batched by map tile; use Edit Mode → Select Linked to work with an individual shell.

This is an aerial-scale interpretation, not a survey or a street-level digital twin. North is +Y, units are meters. Coverage includes the main peninsula, Treasure Island, Yerba Buena, Alcatraz and a cropped section of the Marin Headlands. Roads and park boundaries are a surface texture. Building parts can overlap; missing heights use estimates. Trees, watercraft, traffic, façade patterns, roof fixtures and landmark geometry are illustrative. No interiors.

## Data credits

- Pacific edition: USGS, USDA, The National Map: Orthoimagery. January 09, 2025 (service credit, not a single flight date). [USGS NAIP imagery service](https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer). City mosaic 13,824 × 12,288; regional backdrop 3,980 × 3,980.
- Pacific sky: [Kloofendal 48d Partly Cloudy (Pure Sky)](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky), Poly Haven, CC0. Extended horizon: AWS Terrain Tiles, Terrarium zoom 10.

- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Vector tiles via [OpenFreeMap](https://openfreemap.org/) using [OpenMapTiles](https://openmaptiles.org/), snapshot `20261122_124456_pt`. The derived footprint database is available under ODbL 1.0; use `geography.py` with the included tiles to reproduce it.
- Terrain: [AWS Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), Terrarium zoom 12, Mapzen / Tilezen, [source credits](https://github.com/tilezen/joerd/blob/master/docs/attribution.md).

## Optional rebuild

With `uv` and Python 3.11 on Apple Silicon, run the following in this folder. `fetch.py` is only needed if tiles are missing. Rebuilding overwrites the generated scene and renders; save edits under a different name first.

```sh
uv venv --python 3.11
uv pip install bpy==4.3.0 numpy==1.26.4 mapbox-vector-tile==2.3.0 pillow
.venv/bin/python geography.py
.venv/bin/python city.py
.venv/bin/python render.py 100 12 05 06 07 08 09
```

Pacific rebuild uses the Golden Hour blend, `dem.npy`, `blocks.gz`, the included `tiles/`, `Peninsula.jpg`, `Region.jpg` and `sky.hdr`. Run `windows.py` and `pacific.py` in that order with the same environment. `ortho.py` can optionally refresh the aerial images from USGS. `render.py 100 24 10 11 12 13 14 15` renders the six Pacific cameras at 2400 × 1350; percentage 160 renders 3840 × 2160. The optional environment variable `METAL=1` selects the Apple GPU. The render script uses the first camera number to select the edition, so keep each invocation to one edition.
