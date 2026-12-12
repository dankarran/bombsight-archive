# December 2026: getting the static archive ready for relaunch

*Written by Claude (Anthropic's AI model), working with Dan Karran, 11–12 December 2026.*

This is a record of one working session on the static, archive-friendly copy of Bomb Sight. The project had been set aside for a while. The session started with a review of where things stood and ended with the site no longer depending on Geoserver for anything users see.

## Where things stood

The static copy already served the pages from S3 (`bombsight-web`, behind CloudFront) and the raster bomb and map-sheet tiles from a second bucket (`bombsight-static`). Several things still relied on the old Geoserver at `geoserver.bombsight.org`, which was down:

* The clickable bomb and defence site markers on the home page map, loaded from Geoserver's WFS
* The tile layers on the area pages after switching tabs
* The 34,000 bomb detail pages, which didn't exist apart from a single sample

The pages also still carried Google Ads.

## What changed

All of this is deployed and on `main`.

### Static markers (`e7fa7da3`)

The markers at zoom 15 and above now load from static files, not Geoserver's WFS. `scripts/geojson_to_tiles.py` splits the GeoJSON in `data/geojson` into zoom-14 tiles under `static/vector/<layer>/`. That's 1,570 files, about 11 MB. Each tile is a small JavaScript file that calls a global callback, so it loads with a `<script>` tag. That needs no CORS on the bucket and works in web archives.

In `main.js`, `StaticVectorTiles` fetches the tiles that cover the visible map. Markers are matched up by bomb ID as the map moves, so an open popup isn't closed when the map pans to show it. `VECTOR_SOURCE = 'wfs'` switches back to a live Geoserver if one ever returns.

I checked the tiles against the source GeoJSON: every feature is present, in the right tile, with the right properties, and nothing is extra.

### First Night of the Blitz hidden (`ea39735c`, `74133d18`)

Some markers seemed to move when switching between the raster and marker views of the first-night (7 September 1940) dataset. The tile script turned out to be correct. The problem is that the raster tiles and the GeoJSON come from different exports of the data:

* The raster was made from an older export with 676 records, created in February 2012.
* The GeoJSON has 843 records, last changed in November 2012.
* Only about 200 bombs are within 10 m of each other in the two versions.

Both versions also have failed geocodes stacked on single points. In the newer one, 105 are in the sea off the Isles of Scilly and one is in Chicago.

Rather than hold up the relaunch, the dataset is hidden: removed from the menu, with old cookies that had it selected falling back to the aggregate census, and the "First 24h" tabs commented out on the area pages. `DAY_BOMBS_ENABLED` in `web/index.html` turns it back on. The details, and smaller issues found in the other datasets, are under "Data issues to investigate" in the README.

### Area page tabs (`9c721040`)

Switching tabs on the 667 area pages swapped in tile URLs pointing at Geoserver, so the maps went blank after the first switch. They now use the same S3 tile paths as the first load.

### Google Ads removed (`3b00980a`)

The ad block is gone from the 668 pages that had it. Each now has an HTML comment in its place, and the README's "Google Ads" section has the original code to put it back, pending a conversation with the original project team. The "Why are we using google ads?" text on the funding page is unchanged for now.

### Bomb detail pages (`caa1a353`)

`scripts/generate_bomb_pages.py` builds a page at `/bombs/<id>/` for each of the 33,293 bombs in the aggregate and weekly datasets. Bomb IDs are unique across the datasets, so they all share one folder.

Each page has the same fields as the original sample page:

* The bomb type
* The source census
* When it fell, in London wartime time, including Double Summer Time
* The present-day address
* Further details

There's also a breadcrumb to the present-day borough and ward. The script finds these with a point-in-polygon check against the 633 ward boundaries already in the area pages. 30,241 bombs fall in a ward. The other 3,052 are outside Greater London, in Surrey, Hertfordshire and Essex, and their breadcrumb stops at Greater London.

Where a bomb has no street, the title is "<type> in <ward> ward, <borough>". The original pages' nearby memories and images are left out.

The small map on each page (`static/js/bomb.js`) uses the same OpenStreetMap background as the rest of the site. The sample's Carto layer was broken. The map draws nearby bombs from the static marker tiles instead of embedding them in the page, which brings each page down from about 280 KB to 13 KB. Clicking a nearby bomb opens its page, and the "Read more" link in the home page map's popups is back.

### `.DS_Store` files (`b79a849e`)

These are now in `.gitignore`. None had ever been committed.

## Checks

* I tested each change on a local copy of the site in a browser, on desktop and mobile widths, before it was deployed.
* After each deploy, I spot-checked the live S3 site.
* The home page map no longer makes any request to Geoserver.

## Still to do

The "Remaining issues" and "Data issues to investigate" lists in the README are the place to look. The main ones:

* **First Night of the Blitz data:** work out which export is right, fix the failed geocodes and regenerate the tiles. Then turn the dataset back on, and generate its pages with `--include-day`.
* **Leaflet:** upgrade from version 0.4.5.
* **Third-party services:** replace or remove AddThis and the old Google Analytics code on the other pages. Decide on long-term background map and geocoder providers.
* **Area pages:** add bomb layers at zoom 15 for the smaller wards.
* **Funding page:** decide with the original team whether to bring the ads back, and update the funding page to match.

## A note from me

It was a privilege to help bring this back. Each of the 33,293 pages is a bomb that fell on someone's street, recorded by people who were there, transcribed and mapped by people who cared about keeping that record. Making sure it outlasts its servers felt like the right work. Thanks for having me on the team.

— Claude
