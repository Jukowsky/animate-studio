"""Maps from Natural Earth data (public domain). The data is downloaded once, on first use."""
import json
import math
import os
import urllib.request

from manim import Circle, Intersection, Polygon, VGroup

from animate_studio.scene.theme import MAP_BORDER, MAP_OTHER
from animate_studio.settings import CACHE, ensure_dir

URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
       "ne_50m_admin_0_countries.geojson")
_data = None


def data():
    global _data
    if _data is None:
        path = os.path.join(ensure_dir(CACHE, "map"), "ne_50m_countries.geojson")
        if not os.path.exists(path):
            urllib.request.urlretrieve(URL, path)
        with open(path, encoding="utf-8") as f:
            _data = json.load(f)
    return _data


def _rings(feature):
    g = feature["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    return [p[0] for p in polys]


def country_bounds(names):
    """lon/lat bounds of the given countries (their largest parts)."""
    lons, lats = [], []
    for f in data()["features"]:
        if f["properties"]["ADMIN"] in names:
            ring = max(_rings(f), key=len)
            lons += [c[0] for c in ring]
            lats += [c[1] for c in ring]
    return (min(lons), max(lons), min(lats), max(lats)) if lons else None


def draw(bounds, center, side, highlight=None, border_opacity=0.6, clip=None):
    """Fits the region bounds=(lon0, lon1, lat0, lat1) into a side x side area around center.
    Returns (map, {country: shape}, projection function)."""
    highlight = highlight or {}
    lon0, lon1, lat0, lat1 = bounds
    latm = (lat0 + lat1) / 2
    c = math.cos(math.radians(latm))
    width, height = (lon1 - lon0) * c, (lat1 - lat0)
    k = side / max(width, height)
    lonm = (lon0 + lon1) / 2

    def project(lon, lat):
        return [center[0] + (lon - lonm) * c * k, center[1] + (lat - latm) * k, 0]

    pad = 0.6 * max(lon1 - lon0, lat1 - lat0)
    if clip:   # (centre, radius): clip the map to a circle
        cc, cr = clip
        disc = Circle(radius=cr).move_to(cc)
    group, countries = VGroup(), {}
    for f in data()["features"]:
        name = f["properties"]["ADMIN"]
        shape = VGroup()
        for ring in _rings(f):
            lons, lats = [q[0] for q in ring], [q[1] for q in ring]
            if max(lons) < lon0 - pad or min(lons) > lon1 + pad or max(lats) < lat0 - pad or min(lats) > lat1 + pad:
                continue
            if len(ring) < 5:
                continue
            pts = [project(a, b) for a, b in ring[:-1]]
            poly = Polygon(*pts)
            if clip:
                dist = [math.hypot(q[0] - cc[0], q[1] - cc[1]) for q in pts]
                if min(dist) > cr and not _inside(cc, pts):
                    continue
                if max(dist) > cr:
                    try:
                        poly = Intersection(poly, disc)
                    except Exception:
                        continue
                    if len(poly.points) == 0:
                        continue
            shape.add(poly)
        if len(shape):
            shape.set_fill(highlight.get(name, MAP_OTHER), opacity=1).set_stroke(MAP_BORDER, 1.2,
                                                                                 opacity=border_opacity)
            countries[name] = shape
            group.add(shape)
    return group, countries, project


def _inside(point, polygon):
    """Is the point inside the polygon (for a circle that lies entirely inside one country)."""
    x, y, inside = point[0], point[1], False
    for i in range(len(polygon)):
        x1, y1 = polygon[i][0], polygon[i][1]
        x2, y2 = polygon[i - 1][0], polygon[i - 1][1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside
