"""Small standard-library geometry helpers: point in polygon and polygon centroid.

Coordinates are (x, y) in the local km projection (or lon/lat; the tests are the
same either way). Polygons are lists of rings, outer ring first, then holes.
"""
from __future__ import annotations


def point_in_ring(pt: tuple[float, float], ring: list) -> bool:
    """Even-odd ray casting."""
    x, y = pt
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i][0], ring[i][1]
        x2, y2 = ring[i - 1][0], ring[i - 1][1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def point_in_polygons(pt: tuple[float, float], polygons: list) -> bool:
    """True if pt is inside any polygon's outer ring and not in one of its holes."""
    for poly in polygons:
        if point_in_ring(pt, poly[0]) and not any(point_in_ring(pt, h) for h in poly[1:]):
            return True
    return False


def ring_centroid(ring: list) -> tuple[float, float]:
    """Area centroid of a ring; falls back to the vertex average for degenerate rings."""
    a = cx = cy = 0.0
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i][0], ring[i][1]
        x2, y2 = ring[(i + 1) % n][0], ring[(i + 1) % n][1]
        cr = x1 * y2 - x2 * y1
        a += cr
        cx += (x1 + x2) * cr
        cy += (y1 + y2) * cr
    if abs(a) < 1e-12:
        return sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n
    return cx / (3 * a), cy / (3 * a)


def polygon_area(poly: list) -> float:
    from .census import ring_area
    return max(ring_area([tuple(p[:2]) for p in poly[0]]) - sum(ring_area([tuple(p[:2]) for p in h]) for h in poly[1:]), 0.0)


def representative_point(polygons: list) -> tuple[float, float]:
    """Centroid of the largest outer ring. May fall outside a very concave shape."""
    biggest = max(polygons, key=polygon_area)
    return ring_centroid(biggest[0])
