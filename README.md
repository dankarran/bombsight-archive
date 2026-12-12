# Bomb Sight - Mapping the World War 2 London Blitz Bomb Census

Static archive of the Bomb Sight project (2011-2013).

![Screenshot](screenshot.png)

## About the project

The Bomb Sight project was mapping the London WW2 bomb census between 7/10/1940 and 06/06/1941. 

Previously available only by viewing in the Reading Room at The National Archives, Bomb Sight is making the maps available to citizen researchers, academics and students. 

They will be able to explore where the bombs fell and to discover memories and photographs from the period.

## Website access

NOTE: the website is gradually being rebuilt as a static snapshot, and not all functionality is available yet.

| Label                         | URL                                                       |
|-------------------------------|-----------------------------------------------------------|
| Original                      | https://bombsight.org                                     |
| Temporary (S3 http)           | http://bombsight-web.s3-website-eu-west-1.amazonaws.com   |
| Temporary (S3 via CloudFront) | https://d3i7uuksfqccvr.cloudfront.net                     |

For a record of the December 2026 work, including static markers, bomb detail pages and Google Ads removal, see [docs/2026-12-static-relaunch.md](docs/2026-12-static-relaunch.md).

### Remaining issues

* Website
  * Bomb detail pages (`/bombs/<id>/`) are now generated from the data (see [Bomb detail pages](#bomb-detail-pages)). Nearby memories and images from the original pages are not included
* Mapping and data
  * Geoserver needs restarting/replacing (possibly with static)
    * Clickable bomb and defence site markers now load from static files (see [Static vector tiles](#static-vector-tiles)), so the home page map no longer needs Geoserver
  * Update Leaflet to newer version (currently 0.4.5!)
  * Area pages
    * Add bomb layers to zoom 15 (for smaller wards)
* Background mapping provider
  * Base map provider should be replaced with new provider (currently OpenStreetMap, previously Carto)
  * Nominatim geocoder should be replaced with new provider (currently OpenStreetMap, previously Mapquest)
  * Aerial imagery layer to be re-added if available (previously Bing)
* Third party services
  * AddThis needs removing
  * Google Analytics may need updating
  * Google Ads removed pending discussion with the original project team (see [Google Ads](#google-ads)). The "Why are we using google ads?" section on `about/funding/` still mentions them

### Data issues to investigate

* First Night of the Blitz (`day_bomb`)
  * **Currently hidden on the site.** The home page map leaves it out of the dataset menu (set `DAY_BOMBS_ENABLED = true` in `web/index.html` to bring it back), and the "First 24h" tabs on the area pages under `web/explore/` are commented out.
  * **Raster tiles and markers use different versions of the data.** The raster tiles in `static/tms/prod_day_bomb` (zoom 14 and below) were seeded on 17 April 2026 from an older export: 676 records, IDs 148–823, all created 19 February 2012. The current dataset in `data/` and `static/vector/prod_day_bomb` (zoom 15 and above) has 843 records, IDs 37962–38804, last modified 26 November 2012, with reverse-geocoded addresses. Only about 200 bombs are within 10 m of each other in the two versions, so markers seem to jump when crossing between zoom 14 and 15.
  * **Both versions have failed geocodes.**
    * Current version: 105 records sit at `-7.5572, 49.7673`, in the sea off the Isles of Scilly, which looks like a "United Kingdom" fallback point. One record (ID 38329, "North Side Import Dock, West India Docks") is in Chicago, at `-87.6334, 41.9003`.
    * Old version: 148 records are piled on `-0.079302, 51.524689` and 113 on `-0.12777, 51.500302` (central Westminster, the generic "London" point).
  * **Where geocoding worked, the current version looks more accurate.** For example, Narrow Street, Limehouse and Eade Road, Harringay are correct in the new version, but placed on the generic points in the old one.
  * **Possible fix:** use the current version, re-geocode the failed records (perhaps using the old coordinates where those aren't fallback points), then regenerate both the raster and vector tiles from the same file.
  * **Times differ by exactly 5 hours between the two versions** (e.g. 18:08 vs 23:08 UTC for the same incident). Check the time zone handling, and which one matches the source.
* Weekly Bomb Census points (`week_bomb`): IDs changed between exports, but all 1,920 points are within 10 m of each other. Raster and markers agree, so no action is needed.
* Aggregate Bomb Census points (`agg_bomb`): the current export rounds coordinates to 4 decimal places, which moves points by at most 7 m from the older export. Raster and markers agree, so no action is needed for that.
  * 4 records (IDs 6406, 6523, 6553, 6647) have a start date of 1899-12-30, which looks like a null-date placeholder. Their end date (6 June 1941) is normal.
  * Some reverse-geocoded addresses have the wrong postcode: 119 Hertfordshire addresses contain E20 (e.g. "Mimms Lane, E20, Hertfordshire", where E20 is Stratford). The coordinates look right, so only the address text is affected.
  * 3,048 records fall outside the Greater London ward and borough boundaries (Epping Forest, Reigate and Banstead, St Albans and so on), so they have no ward or borough to link to.
* Defence Sites (`defence_site`): `address` and `address_road` are empty for all 756 records. All `source_url` values are wrapped in stray quote marks.

## Data snapshot

| Dataset                                                | Layer Name                             | Type   | Files                                                                                                                               |
|--------------------------------------------------------|----------------------------------------|--------|-------------------------------------------------------------------------------------------------------------------------------------|
| First Night of the Blitz (7 Sep 1940)                  | day_bomb                               | Point  | [CSV](data/csv/day_bomb.csv)<br>[GeoJSON](data/geojson/day_bomb.geojson)<br>[GeoPackage](data/geopackage/day_bomb.gpkg)             |
| Aggregate Bomb Census points (7 Oct 1940 - 6 Jun 1941) | agg_bomb                               | Point  | [CSV](data/csv/agg_bomb.csv)<br>[GeoJSON](data/geojson/agg_bomb.geojson)<br>[GeoPackage](data/geopackage/agg_bomb.gpkg)             |
| Aggregate Bomb Census map (7 Oct 1940 - 6 Jun 1941)    | agg_mosaic_auto_contrast_sharpen_15    | Raster | [TMS](static/tms/agg_mosaic_auto_contrast_sharpen_15)                                                                               |
| Weekly Bomb Census points (7-14 Oct 1940)              | week_bomb                              | Point  | [CSV](data/csv/week_bomb.csv)<br>[GeoJSON](data/geojson/week_bomb.geojson)<br>[GeoPackage](data/geopackage/week_bomb.gpkg)          |
| Weekly Bomb Census map (7-14 Oct 1940)                 | weekly_mosaic_auto_contrast_sharpen_15 | Raster | [TMS](static/tms/weekly_mosaic_auto_contrast_sharpen_15)                                                                            |
| Defence Sites                                          | defence_site                           | Point  | [CSV](data/csv/defence_site.csv)<br>[GeoJSON](data/geojson/defence_site.geojson)<br>[GeoPackage](data/geopackage/defence_site.gpkg) |

## Terms of use

All material on this website and the mobile App is made available free of charge for non-commercial individual, academic and research use only.

All material on this website and the mobile App is not  intended for any commercial or legal activities.

Commercial exploitation of the maps, datasets, and background material provided on this website, whether in their original form or in maps of data created on this site, is prohibited.

* For the original Bomb Census Maps both weekly and aggregate, permission is required from The National Archives, London, England.
* For the 24 hours of the 7th September permission is required from the Guardian
* For the Imperial War Museum images – permission is required from the Imperial War Museum
* For the BBC history WW2 memories, permission is required as appropriate from the original contributor of the story.
* For the bomb site locations dataset permission is required from the project via the University of Portsmouth
* For the Defence of Britain dataset, permission is required from the Council of British Archaeology.

## Disclaimer

The Bomb Sight Project gives no warranty to the accuracy, completeness or fitness for purpose of the information provided. Commercial exploitation of the images, maps, datasets, and background material provided on this website is prohibited. Material should be used only for purposes of non-commercial research, private study or education.
The Bomb Sight project was funded as part of JISC's Content Programme 2011-13

## External resources
* [The National Archives](https://www.nationalarchives.gov.uk/)
  * [Bomb Census survey 1940-1945 - research guide](https://www.nationalarchives.gov.uk/help-with-your-research/research-guides/bomb-census-survey-records-1940-1945/)
  * [London Bomb Census Maps - scanned maps](https://images.nationalarchives.gov.uk/search/?searchQuery=London+bomb+census)

## Dev notes

### Archival using wget

`wget` can be used to retrieve all the pages from the original site and rewrite the URLs for local use, though it will still require a little manual fixing.

```
wget -rH -Dbombsight.org,static.prod.bombsight.org,static.prod.bombsight.org -l 5 -p --convert-links -i seed-urls.txt
```

### Geoserver

To pull:
```
docker pull docker.osgeo.org/geoserver:2.28.0
```

To run:
```
docker run  -it -p 8080:8080 \
  --mount type=bind,src=<path>/geoserver/data,target=/opt/geoserver_data \
  --env SKIP_DEMO_DATA=true \
  --env ENABLE_JSONP=true \
  docker.osgeo.org/geoserver:2.28.0
```

To login: http://127.0.0.1:8080/geoserver/web (admin/geoserver)

#### Docker compose

Once Geoserver is configured as desired using the mounted data directory (see above), you can run the following to build and run using a snapshot of that data directory.

Copy the `.env.example` file to `.env` and configure appropriately.

```
docker compose up --build
```

#### TODO
  * deployment and security/stability review

### GeoWebCache to TMS static tile caching

To seed the tiles using GeoWebCache (GWC), go to the Tilesets page, click seed, choose zoom levels 5-14 (or 5-17 for raster maps), and start.

To copy tiles cached by GeoWebCache into a static TMS directory structure:

```
python scripts/gwc_to_tms.py geoserver/data/gwc/sit_prod_agg_bomb static/tms/prod_agg_bomb
```

### Static vector tiles

At zoom 15 and above, the home page map shows clickable markers for bombs and defence sites. These used to come from Geoserver's WFS. They now load from static files made from the GeoJSON in `data/geojson`.

The files are split into zoom-14 map tiles and written as small JavaScript files, not plain JSON, so they load with a `<script>` tag. That way the static bucket needs no CORS setup, and they also work in web archives. To regenerate them:

```
python scripts/geojson_to_tiles.py data/geojson static/vector
```

The output goes to `static/vector/<layer>/`: an `index.js` listing the tiles, plus `14/<x>/<y>.js` tile files. Upload it to the static bucket next to `tms/`. The map reads them from `VECTOR_URL`. Set `VECTOR_SOURCE = 'wfs'` on a page to switch back to a live Geoserver.

### Bomb detail pages

Each bomb in the aggregate and weekly datasets has a page at `/bombs/<id>/`, linked from the "Read more" link in the map popups. To regenerate them:

```
python scripts/generate_bomb_pages.py
```

This writes 33,293 pages to `web/bombs/` (about 440 MB), replacing what's there. It needs `shapely`. Each page shows the bomb type, source, date, present-day address and further details, with a breadcrumb to its present-day borough and ward. The script finds these by checking which ward boundary the bomb falls in, using the boundaries in the area pages under `web/explore/greater-london/`. Bombs outside Greater London get a breadcrumb that stops at Greater London.

The page title is "<type> at <road>". Where there's no road, it's "<type> in <ward> ward, <borough>", or "<type> in <address>" outside Greater London.

The small map on each page is drawn by `static/js/bomb.js`. It uses the same OpenStreetMap background as the other maps and loads nearby bombs from the [static vector tiles](#static-vector-tiles), so no GeoJSON is embedded in the pages. After changing `bomb.js`, upload it to the static bucket alongside `main.js`.

First Night of the Blitz pages are left out while that dataset is hidden. When it's re-enabled, regenerate with `--include-day`, or its popups' "Read more" links will 404. To test locally against a local copy of `static/`, pass `--static-url http://localhost:8001/` and `--out-dir` somewhere outside `web/`.

### Google Ads

Google Ads were removed from every page, pending discussion with the original project team. Each page has a placeholder comment where the ad block used to be:

```html
<!-- Google Ads placeholder: ads removed pending discussion with the original project team. See README ("Google Ads") to restore. -->
```

To restore them, replace each placeholder with the original block below, after updating it to current AdSense code if needed. The link's `href` was relative to each page, e.g. `../../../../about/funding/index.html` on ward pages.

```html
<div id="google_ad"><!-- jasia 221112 google ads -->
    <h3>Google Ads</h3>

    <script type="text/javascript"><!--
    google_ad_client = "ca-pub-1952517583355649";
    /* BombSight2 */
    google_ad_slot = "9519032897";
    google_ad_width = 180;
    google_ad_height = 150;
    //-->
    </script>
    <script type="text/javascript"
            src="http://pagead2.googlesyndication.com/pagead/show_ads.js">
    </script>

    <div><a href="about/funding/index.html" class="why_ad">Why is this site using Google ads?</a>   </div>
</div><!-- end google_ads -->
```
