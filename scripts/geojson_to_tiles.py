#!/usr/bin/env python3
"""
Split point GeoJSON datasets into static, map-tiled JavaScript files so the
web map can show clickable markers without a live WFS server.

Each tile is written as a small JavaScript file (rather than plain JSON) that
calls a global callback, so it can be loaded with a <script> tag. That avoids
needing CORS on the static bucket, and also works from file:// and in web
archives such as the Wayback Machine.

Output layout (XYZ / "slippy map" tile numbering, not TMS):

    <out_dir>/<layer>/index.js          bombsightVectorIndex("<layer>", ["x/y", ...]);
    <out_dir>/<layer>/<z>/<x>/<y>.js    bombsightVectorTile("<layer>", z, x, y, {FeatureCollection});

Usage:

    python scripts/geojson_to_tiles.py data/geojson static/vector

Only the properties the map popups use are kept, to keep tiles small. The full
attributes remain available in data/.
"""

import argparse
import json
import math
import os
import shutil
import sys

TILE_ZOOM = 14

# Output layer name (as used by the web map, matching static/tms/) -> (source file name, properties to keep)
LAYERS = {
    'prod_agg_bomb': ('agg_bomb', ['id', 'type', 'address', 'address_road']),
    'prod_week_bomb': ('week_bomb', ['id', 'type', 'address', 'address_road']),
    'prod_day_bomb': ('day_bomb', ['id', 'type', 'address', 'address_road']),
    'defence_site': ('defence_site', ['id', 'defence_type', 'description']),
}


def lonlat_to_tile(lon, lat, zoom):
    lat = max(min(lat, 85.0511), -85.0511)
    n = 2 ** zoom
    x = int((lon + 180.0) / 360.0 * n)
    y = int((1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n)
    return min(max(x, 0), n - 1), min(max(y, 0), n - 1)


def dumps(obj):
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False)


def tile_layer(src_path, out_dir, layer, keep, zoom):
    with open(src_path, encoding='utf-8') as f:
        data = json.load(f)

    tiles = {}
    skipped = 0
    for feature in data['features']:
        geom = feature.get('geometry')
        if not geom or geom.get('type') != 'Point' or not geom.get('coordinates'):
            skipped += 1
            continue
        lon, lat = geom['coordinates'][:2]
        props = feature.get('properties') or {}
        tiles.setdefault(lonlat_to_tile(lon, lat, zoom), []).append({
            'type': 'Feature',
            'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
            'properties': {k: props.get(k) for k in keep if props.get(k) is not None},
        })

    layer_dir = os.path.join(out_dir, layer)
    if os.path.isdir(layer_dir):
        shutil.rmtree(layer_dir)

    for (x, y), features in tiles.items():
        tile_dir = os.path.join(layer_dir, str(zoom), str(x))
        os.makedirs(tile_dir, exist_ok=True)
        collection = {'type': 'FeatureCollection', 'features': features}
        with open(os.path.join(tile_dir, '%d.js' % y), 'w', encoding='utf-8') as f:
            f.write('bombsightVectorTile(%s,%d,%d,%d,%s);\n' % (dumps(layer), zoom, x, y, dumps(collection)))

    index = sorted('%d/%d' % xy for xy in tiles)
    with open(os.path.join(layer_dir, 'index.js'), 'w', encoding='utf-8') as f:
        f.write('bombsightVectorIndex(%s,%d,%s);\n' % (dumps(layer), zoom, dumps(index)))

    count = sum(len(v) for v in tiles.values())
    biggest = max(len(v) for v in tiles.values()) if tiles else 0
    print('%s: %d features in %d tiles (max %d per tile), %d skipped'
          % (layer, count, len(tiles), biggest, skipped))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('src_dir', help='directory containing the source .geojson files')
    parser.add_argument('out_dir', help='output directory, e.g. static/vector')
    parser.add_argument('--zoom', type=int, default=TILE_ZOOM, help='tile zoom level (default %d)' % TILE_ZOOM)
    args = parser.parse_args()

    for layer, (source, keep) in LAYERS.items():
        src = os.path.join(args.src_dir, source + '.geojson')
        if not os.path.exists(src):
            print('missing %s, skipping' % src, file=sys.stderr)
            continue
        tile_layer(src, args.out_dir, layer, keep, args.zoom)


if __name__ == '__main__':
    main()
