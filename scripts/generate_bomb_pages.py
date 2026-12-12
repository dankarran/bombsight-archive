#!/usr/bin/env python3
"""
Generate the static bomb detail pages, web/bombs/<id>/index.html, from data/geojson.

Each page shows the bomb's type, source, date, present-day address and further details, with a
breadcrumb to its present-day borough and ward. Wards and boroughs are found by point-in-polygon
against the boundaries embedded in the area pages under web/explore/greater-london/. Bombs outside
those boundaries get a breadcrumb that stops at Greater London.

The small map is drawn by static/js/bomb.js, which loads nearby bombs from the static vector
tiles (static/vector), so no GeoJSON is embedded in the pages.

Usage:

    python scripts/generate_bomb_pages.py            # aggregate and weekly datasets
    python scripts/generate_bomb_pages.py --include-day

First Night of the Blitz pages are left out by default while that dataset is hidden
(see README, "Data issues to investigate").

Requires shapely.
"""

import argparse
import glob
import html
import json
import os
import re
import shutil
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from shapely.geometry import Point, shape
from shapely.strtree import STRtree

STATIC = 'https://bombsight-static.s3.eu-west-1.amazonaws.com/'
LONDON = ZoneInfo('Europe/London')

# Source file -> vector tile layer name (as used by the web map)
DATASETS = {
    'agg_bomb': 'prod_agg_bomb',
    'week_bomb': 'prod_week_bomb',
    'day_bomb': 'prod_day_bomb',
}

# Names from web/data/sources/
SOURCES = {
    1: '24 hours of Blitz Sept 7th 1940',
    3: 'Aggregate Night Time Bomb Census 7th October 1940 to 6 June 1941',
    4: 'Weekly Bomb Census for 7th to 14th October 1940',
}

# Same mapping as the main map (static/js/main.js)
BOMB_TYPES = {
    'XB': 'High Explosive Bomb',
    'UXB': 'Unexploded Bomb',
    'OIL': 'Oil Bomb',
    'UXOIL': 'UX Oil Bomb',
    'PMINE': 'Parachute Mine',
    'UXPM': 'Unexploded Parachute Mine',
    'INC': 'Incendiary Bomb',
    'IB': 'Incendiary Bomb',
    'UNKNOWN': 'Unknown Bomb Type',
}

# Month abbreviations as on the original site, e.g. "Oct. 7, 1940"
MONTHS = ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.']


def e(value):
    return html.escape(str(value), quote=True)


def local(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(LONDON)


def format_date(d):
    return '%s %d, %d' % (MONTHS[d.month - 1], d.day, d.year)


def fell_text(start, end):
    s, f = local(start), local(end)
    if s.year < 1900:
        # 1899-12-30 is a null-date placeholder in a few records
        return 'before %s' % format_date(f)
    if s == f:
        return 'at %s on %s' % (s.strftime('%H:%M'), format_date(s))
    if s.date() == f.date():
        return 'on %s' % format_date(s)
    return 'between %s and %s' % (format_date(s), format_date(f))


def load_areas(explore_dir):
    """Return (wards, boroughs) from the boundaries embedded in the area pages."""
    pattern = re.compile(r'var boundaryGeoJSON = (\{.*?\})\s*;\s*\n', re.S)

    def load(path):
        with open(path, encoding='utf-8') as f:
            feature = json.loads(pattern.search(f.read()).group(1))['features'][0]
        return shape(feature['geometry']), feature['properties']['name']

    boroughs = {}
    for path in glob.glob(os.path.join(explore_dir, '*', 'index.html')):
        slug = path.split(os.sep)[-2]
        boroughs[slug] = load(path)[1]
    wards = []
    for path in glob.glob(os.path.join(explore_dir, '*', '*', 'index.html')):
        borough, ward = path.split(os.sep)[-3:-1]
        geom, name = load(path)
        wards.append({'geom': geom, 'name': name, 'slug': ward, 'borough': borough, 'borough_name': boroughs[borough]})
    return wards, boroughs


def find_ward(wards, tree, lon, lat):
    point = Point(lon, lat)
    for i in tree.query(point):
        if wards[i]['geom'].covers(point):
            return wards[i]
    return None


def title_for(type_name, props, ward):
    road = (props.get('address_road') or '').strip()
    if road:
        return '%s at %s' % (type_name, road)
    if ward:
        return '%s in %s ward, %s' % (type_name, ward['name'], ward['borough_name'])
    if (props.get('address') or '').strip():
        return '%s in %s' % (type_name, props['address'].strip())
    return type_name


def description_block(type_name, source, fell, address, details, classes, comment):
    parts = ['<div class="well %s"%s>' % (classes, ' style="margin-top: 10px;"' if classes == 'visible-phone' else ''),
             '                    <!-- %s -->' % comment,
             '                    <h2>Description</h2>',
             '                    <h3>%s</h3>' % e(type_name),
             '                    <h4>Source: %s</h4>' % e(source),
             '                    <p>Fell %s</p>' % e(fell)]
    if address:
        parts += ['', '                    <h4>Present-day address</h4>', '                    <p>%s</p>' % e(address)]
    if details:
        parts += ['', '                    <h4>Further details</h4>', '                    <p>%s</p>' % e(details)]
    parts += ['                </div>', '                <!-- end well -->']
    return '\n'.join(parts)


def breadcrumb(ward):
    items = ['''                        <li>
                            <a href="../../explore/">Location Index</a>
                            <span class="divider">/</span>
                        </li>''',
             '''                        <li>
                            <a href="../../explore/greater-london/">Greater London</a>%s
                        </li>''' % ('\n                            <span class="divider">/</span>' if ward else '')]
    if ward:
        items.append('''                        <li>
                            <a class="elements-tooltip" rel="tooltip" data-placement="bottom" data-original-title="Present-day Local Authority" href="../../explore/greater-london/%s/">%s</a>
                            <span class="divider">/</span>
                        </li>''' % (e(ward['borough']), e(ward['borough_name'])))
        items.append('''                        <li>
                            <a class="elements-tooltip" rel="tooltip" data-placement="bottom" data-original-title="Present-day Ward" href="../../explore/greater-london/%s/%s/">%s</a>
                        </li>''' % (e(ward['borough']), e(ward['slug']), e(ward['name'])))
    return '\n'.join(items)


PAGE = '''<!DOCTYPE html>

<html xmlns="http://www.w3.org/1999/html">
<head>

    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.00, maximum-scale=1.00, user-scalable=no"/>
    <meta name="description" content="{meta_description}">
    <meta name="author" content="University of Portsmouth, in collaboration with the National Archives and funded by JISC.">

    <title>{title} - Bomb Sight - Mapping the World War 2 London Blitz</title>

    <link rel="stylesheet" href="{static}css/libs.css" type="text/css" />
    <link rel="stylesheet" href="{static}css/print.css" type="text/css" media="print" />

    <!--[if lte IE 8]>
    <link rel="stylesheet" href="{static}static/lib/leaflet/leaflet.ie.css" />
    <link rel="stylesheet" href="{static}static/lib/leaflet/L.Control.Zoomslider.ie.css" />
    <link rel="stylesheet" href="{static}static/lib/leaflet/L.Control.Pan.ie.css" />
    <![endif]-->
    <!--[if IE]><script language="javascript" type="text/javascript" src="{static}static/lib/flot/excanvas.js"></script><![endif]-->

    <link href='https://fonts.googleapis.com/css?family=Merriweather:400,700,900' rel='stylesheet' type='text/css'>

    <link rel="shortcut icon" href="{static}static/img/favicon.ico" type="image/vnd.microsoft.icon" />
    <link rel="icon" href="{static}static/img/favicon.ico" type="image/vnd.microsoft.icon" />

    <script type="text/javascript" src="{static}js/main.js"></script>

    <link rel="stylesheet" href="{static}css/main.css" type="text/css" />

    <!--[if lt IE 9]>
    <script src="//html5shim.googlecode.com/svn/trunk/html5.js"></script>
    <![endif]-->

    <meta property="og:title" content="{og_title}"/>
    <meta property="og:description" content="{og_description}"/>
    <meta property="og:site_name" content="Bomb Sight"/>
    <meta property="og:image" content="{static}static/img/bombsight_social_logo_square.jpg" />

    <script type="text/javascript">
        var STATIC_PREFIX = '{static}static/';
        var VECTOR_URL = '{static}vector/';
        var BACKGROUND_URL = 'https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png';
        var BACKGROUND_ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

        var BOMB = {bomb_json};
        var NEARBY_LAYERS = {nearby_json};

        $(document).ready(function() {{
            //todo: this is a temporary fix for dropdown menu not working on android browser. see https://github.com/twitter/bootstrap/issues/4550#issuecomment-8525357 for more explanations. Waiting to see if Bootstrap 2.2.2 will fix this for good
            $('body').on('touchstart.dropdown', '.dropdown-menu', function(e) {{
                e.stopPropagation();
            }});
            //todo: fix for bootstrap modal on IE7
            $('.modal').modal({{
                show: false
            }}).on("shown", function() {{
                $(".modal-backdrop").insertAfter($(this))
            }});

            $('.footer-heading').click(function() {{
                $('html, body').animate({{
                    scrollTop: $(document).height()
                }}, 'slow');
                return false;
            }});
        }});
    </script>
</head>

<body>

<div id="header" class="navbar navbar-fixed-top">
    <div class="navbar-inner">
        <div class="container-fluid">
            <a class="btn btn-navbar" data-toggle="collapse" data-target=".nav-collapse">
                <span class="icon-bar"></span>
                <span class="icon-bar"></span>
                <span class="icon-bar"></span>
            </a>
            <a class="brand" href="../../">
                <img src="{static}static/img/bombsight_mappingww2.png" alt="Bomb Sight - Mapping the WW2 Bomb Census" class="hidden-phone">
                <img src="{static}static/img/bombsight_responsive.png" alt="Bomb Sight - Mapping the WW2 Bomb Census" class="visible-phone">
            </a>
            <div class="nav-collapse">
                <ul class="nav">
                    <li><a href="../../">Map</a></li>
                    <li><a href="../../explore/">Explore London</a></li>
                    <li><a href="../../about/">About</a></li>
                    <li><a href="../../faq/">FAQ</a></li>
                    <li><a href="../../data/">Data</a></li>
                    <li><a href="../../androidapp/">Android App</a></li>
                </ul>
            </div>
            <!--/.nav-collapse -->
        </div>
    </div>
</div>

<div id="content">

    <div class="container">
        <div class="row">
            <div class="span7">
                <h1 class="bombtitle">{title}</h1>

                <div id="top-bar" class="bombwards">

                    Explore statistics for the local area

                    <ul class="breadcrumb">
{breadcrumb}
                    </ul>
                </div>

                <div id="smallMap" style="height: 400px; width: 100%; margin-bottom: 20px;"></div>

                <div class="clearfix">
                    <div class="pull-left">
                        <a class="bs-btn" href="../../#16/{lat}/{lng}">
                            <i class="bs-icon-arrow-left"></i>
                            Explore Main Map
                        </a>
                    </div>
                </div>

                {description_phone}

            </div>
            <!-- end span 7 -->

            <!-- between main cols -->

            <div class="span5">
                {description_desktop}

                <!-- Google Ads placeholder: ads removed pending discussion with the original project team. See README ("Google Ads") to restore. -->

            </div>
            <!-- end span 5 -->
        </div>
        <!-- end main row -->
    </div>

</div>

<div id="footer">
    <div class="container-fluid">
        <div class="row-fluid">

            <div class="span2">
                <h3 class="footer-heading">Elsewhere Online</h3>
                <ul class="socialist">
                    <li>
                        <a href="http://twitter.com/BOMBSIGHTUK" target="_blank">
                            <img src="{static}static/img/social_twitter.png" alt="Twitter">
                        </a>
                    </li>
                    <li>
                        <a href="http://blitzbombcensusmaps.wordpress.com/" target="_blank">
                            <img src="{static}static/img/social_wpress.png" alt="Blog">
                        </a>
                    </li>
                    <li>
                        <a href="http://www.youtube.com/user/bombsightuk/" target="_blank">
                            <img src="{static}static/img/social_youtube.png" alt="YouTube">
                        </a>
                    </li>
                </ul>
            </div>

            <div class="span5">
                <h3 class="footer-heading">Disclaimer</h3>
                <p>
                    The Bomb Sight Project gives no warranty to the accuracy, completeness or fitness for purpose of the information provided. Commercial exploitation of the images, maps, datasets, and background material provided on this website is prohibited. Material should be used only for purposes of non-commercial research, private study or education.
                    <br>
                    The  Bomb Sight project was funded as part of JISC's Content Programme 2011-13
                </p>
            </div>

            <div class="span2">
                <h3 class="footer-heading">Browse Bomb Sight</h3>
                <ul>
                    <li><a href="../../data/">Data Sources</a></li>
                    <li><a href="../../data/terms_of_use/">Terms of Use</a></li>
                    <li><a href="../../data/citation/">Citation Guide</a></li>
                    <li><a href="../../about/cookies/">Privacy &amp; Cookie Policy</a></li>
                    <li><a href="../../about/team/">Project Team</a></li>
                </ul>
            </div>

            <div class="span3">
                <h3 class="footer-heading">Project Sponsors</h3>
                <ul class="logolist">
                    <li>
                        <a href="http://www.port.ac.uk/" target="_blank">
                            <img src="{static}static/img/logo_upo.png" alt="The University of Portsmouth">
                        </a>
                    </li>
                    <li>
                        <a href="http://www.nationalarchives.gov.uk/" target="_blank">
                            <img src="{static}static/img/logo_nationalarchive.png" alt="National Archive">
                        </a>
                    </li>
                    <li>
                        <a href="http://www.jisc.ac.uk/" target="_blank">
                            <img src="{static}static/img/logo_jisc.png" alt="JISC">
                        </a>
                    </li>
                </ul>
            </div>
        </div>
    </div>
</div>

<script type="text/javascript" src="{static}js/plugins.js"></script>
<script type="text/javascript" src="{static}js/bomb.js"></script>
</body>
</html>
'''

META_DESCRIPTION = ('Bomb Sight makes you discover London during WW2 Luftwaffe Blitz bombing raids, exploring maps, '
                    'images and memories. The Bomb Sight web map and mobile app reveals WW2 bomb census maps between '
                    '7/10/1940 and 06/06/1941, previously available only by viewing them in the Reading Room of The '
                    'National Archives.')


def render(feature, layer, ward, nearby_layers, static=STATIC):
    props = feature['properties']
    lng, lat = feature['geometry']['coordinates'][:2]
    type_name = BOMB_TYPES.get(props.get('type'), BOMB_TYPES['UNKNOWN'])
    title = title_for(type_name, props, ward)
    source = SOURCES.get(props.get('source_id'), '')
    fell = fell_text(props['start_date'], props['end_date'])
    address = (props.get('address') or '').strip()
    details = (props.get('description') or '').strip()
    og_title = '%s during the London Blitz' % title
    bomb = {'id': props['id'], 'lat': lat, 'lng': lng, 'type': props.get('type'), 'layer': layer}
    return PAGE.format(
        static=static,
        title=e(title),
        meta_description=e(META_DESCRIPTION),
        og_title=e(og_title),
        og_description=e('%s. %s' % (og_title, META_DESCRIPTION)),
        bomb_json=json.dumps(bomb),
        nearby_json=json.dumps(nearby_layers),
        breadcrumb=breadcrumb(ward),
        lat=lat,
        lng=lng,
        description_phone=description_block(type_name, source, fell, address, details, 'visible-phone',
                                            'responsive version to have right order in mobile view'),
        description_desktop=description_block(type_name, source, fell, address, details, 'hidden-phone',
                                              'desktop version'),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data-dir', default='data/geojson')
    parser.add_argument('--explore-dir', default='web/explore/greater-london')
    parser.add_argument('--out-dir', default='web/bombs')
    parser.add_argument('--static-url', default=STATIC,
                        help='where static/ is served from, e.g. http://localhost:8001/ for local testing')
    parser.add_argument('--include-day', action='store_true',
                        help='also generate First Night of the Blitz pages (hidden on the site for now)')
    args = parser.parse_args()

    datasets = ['agg_bomb', 'week_bomb'] + (['day_bomb'] if args.include_day else [])
    # Only link to nearby bombs that have pages
    nearby_layers = [DATASETS[d] for d in datasets]

    wards, _ = load_areas(args.explore_dir)
    tree = STRtree([w['geom'] for w in wards])
    print('loaded %d wards' % len(wards))

    if os.path.isdir(args.out_dir):
        shutil.rmtree(args.out_dir)

    for dataset in datasets:
        with open(os.path.join(args.data_dir, dataset + '.geojson'), encoding='utf-8') as f:
            features = json.load(f)['features']
        in_ward = 0
        for feature in features:
            lng, lat = feature['geometry']['coordinates'][:2]
            ward = find_ward(wards, tree, lng, lat)
            in_ward += ward is not None
            page_dir = os.path.join(args.out_dir, str(feature['properties']['id']))
            os.makedirs(page_dir, exist_ok=True)
            with open(os.path.join(page_dir, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(render(feature, DATASETS[dataset], ward, nearby_layers, args.static_url))
        print('%s: %d pages, %d in a ward' % (dataset, len(features), in_ward))


if __name__ == '__main__':
    sys.exit(main())
