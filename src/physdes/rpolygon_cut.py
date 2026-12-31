"""
Rectilinear Polygon Cutting Algorithms.

This module provides a set of functions for partitioning rectilinear polygons into convex
components. This is a common operation in computational geometry and is used in various
applications, such as VLSI physical design, computer graphics, and robotics.

The core functionality of this module is to take a rectilinear polygon, which may be
concave, and decompose it into a set of smaller, convex rectilinear polygons. This is
achieved by identifying concave vertices and introducing cuts to resolve the concavities.

The main functions provided are:

- `rpolygon_cut_convex()`: A recursive algorithm that cuts a rectilinear polygon into
  convex pieces.
- `rpolygon_cut_explicit()`: An alternative cutting algorithm that also produces convex
  partitions.

These functions are essential for simplifying complex polygon geometries, making them
easier to process in downstream applications. The algorithms are designed to be robust
and efficient, handling various polygon shapes and complexities.
"""

import math
from typing import Callable, List, Optional, Tuple

from mywheel.dllist import Dllink  # type: ignore

from .point import Point
from .rdllist import RDllist
from .rpolygon import (
    cleanup_collinear,
    expand_even_index,
    is_simple,
    rpolygon_is_convex,
)

PointSet = List[Point[int, int]]


def find_min_dist_point(lst: PointSet, vcurr: Dllink[int]) -> Tuple[Dllink[int], bool]:
    """Find the first boundary hit along either interior ray from a reflex vertex.

    In the x-first encoding the incoming edge is vertical and the outgoing
    edge is horizontal. Extend the former forwards and the latter backwards.

    Args:
        lst: The x-first even-index points, including earlier cuts.
        vcurr: A reflex vertex in the current cycle.

    Returns:
        The stored node of the nearest hit and whether its edge is vertical.

    Raises:
        ValueError: If neither ray meets the boundary.
    """
    x, y = lst[vcurr.data].xcoord, lst[vcurr.data].ycoord
    dx = x - lst[vcurr.next.data].xcoord
    dy = y - lst[vcurr.prev.data].ycoord
    min_value = math.inf
    vertical = True
    v_min = vcurr
    vi = vcurr.next
    while vi is not vcurr:
        px, py = lst[vi.data].xcoord, lst[vi.data].ycoord
        prev_y = lst[vi.prev.data].ycoord
        next_x = lst[vi.next.data].xcoord
        # Include both endpoints since a ray can hit an implicit corner first.
        if (px - x) * dx > 0 and (prev_y <= y <= py or py <= y <= prev_y):
            if abs(px - x) < min_value:
                min_value, v_min, vertical = abs(px - x), vi, True
        if (py - y) * dy > 0 and (next_x <= x <= px or px <= x <= next_x):
            if abs(py - y) < min_value:
                min_value, v_min, vertical = abs(py - y), vi, False
        vi = vi.next
    if v_min is vcurr:
        raise ValueError("no interior cut from reflex vertex")
    return v_min, vertical


def _split_at_cut(
    lst: PointSet,
    rdll: RDllist,
    vcurr: Dllink[int],
    target: Dllink[int],
    vertical: bool,
) -> Dllink[int]:
    """Split the cycle at the projection and return a node of the other piece."""
    # In either direction, a -> b goes through the cut point (b.x, a.y).
    a, b = (vcurr, target) if vertical else (target, vcurr)
    hit = Point(lst[b.data].xcoord, lst[a.data].ycoord)
    first, last = a.next, b.prev
    a.next, b.prev = b, a
    last.next, first.prev = first, last

    if hit == lst[target.data]:
        # The stored corner is now collinear in the cycle containing vcurr.
        # Move it to the other cycle instead of inserting a duplicate.
        target.detach()
        node = target
    elif hit.ycoord == lst[last.data].ycoord or hit.xcoord == lst[first.data].xcoord:
        # An implicit corner stays implicit. The other cycle closes directly.
        return first
    else:
        node = Dllink(len(lst))
        rdll.cycle.append(node)
        lst.append(hit)
    last.attach(node)
    return node


def _find_convex_concave_point(
    lst: PointSet, vstart: Dllink[int], cmp2: Callable[[int], bool]
) -> Optional[Dllink[int]]:
    """Concave-vertex hook for the convex variant: also requires a direction reversal."""
    vcurr = vstart
    vstop = vstart
    while True:
        vnext = vcurr.next
        vprev = vcurr.prev
        prev_point = lst[vprev.data]
        curr_point = lst[vcurr.data]
        next_point = lst[vnext.data]
        vec1 = curr_point.displace(prev_point)
        vec2 = next_point.displace(curr_point)
        if vec1.x_ * vec2.x_ < 0 or vec1.y_ * vec2.y_ < 0:
            area_diff = (curr_point.ycoord - prev_point.ycoord) * (
                next_point.xcoord - curr_point.xcoord
            )
            if cmp2(area_diff):
                return vcurr
        vcurr = vnext
        if id(vcurr) == id(vstop):
            break
    return None  # convex


def _find_explicit_concave_point(
    lst: PointSet, vstart: Dllink[int], cmp2: Callable[[int], bool]
) -> Optional[Dllink[int]]:
    """Concave-vertex hook for the explicit variant: direction reversal and area sign."""
    vcurr = vstart
    while True:
        vnext = vcurr.next
        vprev = vcurr.prev
        prev_point = lst[vprev.data]
        curr_point = lst[vcurr.data]
        next_point = lst[vnext.data]
        vec1 = curr_point.displace(prev_point)
        vec2 = next_point.displace(curr_point)
        if vec1.x_ * vec2.x_ < 0 or vec1.y_ * vec2.y_ < 0:
            area_diff = (curr_point.ycoord - prev_point.ycoord) * (
                next_point.xcoord - curr_point.xcoord
            )
            if cmp2(area_diff):
                return vcurr
        vcurr = vnext
        if id(vcurr) == id(vstart):
            break
    return None  # convex


def rpolygon_cut_recur(
    v1: Dllink[int],
    lst: PointSet,
    is_anticlockwise: bool,
    rdll: RDllist,
    find_concave_point: Callable[
        [PointSet, Dllink[int], Callable[[int], bool]], Optional[Dllink[int]]
    ],
    has_triangle_base_case: bool,
) -> List[List[int]]:
    r"""
    Template Method: shared recursive skeleton for the decomposition variants.

    .. svgbob::
       :align: center

                                            p0 (p_min, vertical = True)
                                       ┌────o
                ┌──────────o           │    │
                │          │      p2   │    │
           ┌────o          └──────o    │    │
           │                      │    │    │
           │                      └────o~~~~o p_new
           │                           p1   │
           o───────┐                        │
                   │                        │
                   o────┐                   │
                        +~~~o────┐          │
                        │   │    │          │
                        o───┘    │   o──────┘
                                 │   │
                                 o───┘

    The convex / explicit variants share this skeleton and differ only in the
    concave-vertex hook (`find_concave_point`) and whether a 3-node triangle
    short-circuits the recursion (`has_triangle_base_case`).
    """
    v2 = v1.next
    v3 = v2.next
    if id(v3) == id(v1):  # rectangle
        vertices = [v1.data, v2.data]
        return [vertices]
    if has_triangle_base_case and id(v3.next) == id(v1):  # monotone
        vertices = [v1.data, v2.data, v3.data]
        return [vertices]

    vcurr = (
        find_concave_point(lst, v1, lambda a: a > 0)
        if is_anticlockwise
        else find_concave_point(lst, v1, lambda a: a < 0)
    )

    if vcurr is None:  # convex
        vertices = [v1.data] + [vi.data for vi in rdll.from_node(v1.data)]
        return [vertices]

    v_min, vertical = find_min_dist_point(lst, vcurr)
    other = _split_at_cut(lst, rdll, vcurr, v_min, vertical)

    list1 = rpolygon_cut_recur(
        vcurr, lst, is_anticlockwise, rdll, find_concave_point, has_triangle_base_case
    )
    list2 = rpolygon_cut_recur(
        other,
        lst,
        is_anticlockwise,
        rdll,
        find_concave_point,
        has_triangle_base_case,
    )
    return list1 + list2


def rpolygon_cut_convex_recur(
    v1: Dllink[int], lst: PointSet, is_anticlockwise: bool, rdll: RDllist
) -> List[List[int]]:
    """Convex decomposition variant (direction-reversal concave test, triangle base case)."""
    return rpolygon_cut_recur(
        v1,
        lst,
        is_anticlockwise,
        rdll,
        _find_convex_concave_point,
        has_triangle_base_case=True,
    )


def rpolygon_cut_explicit_recur(
    v1: Dllink[int], lst: PointSet, is_anticlockwise: bool, rdll: RDllist
) -> List[List[int]]:
    """Explicit decomposition variant without the three-node base case."""
    return rpolygon_cut_recur(
        v1,
        lst,
        is_anticlockwise,
        rdll,
        _find_explicit_concave_point,
        has_triangle_base_case=False,
    )


def rpolygon_cut_impl(
    lst: PointSet,
    is_anticlockwise: bool,
    recur: Callable[[Dllink[int], PointSet, bool, RDllist], List[List[int]]],
) -> List[PointSet]:
    """
    Shared wrapper: runs the given recursive decomposer, cleans each piece,
    and rejects a piece that is not a simple locally admissible convex polygon.
    """
    lst = list(lst)
    rdll = RDllist(len(lst))
    vertices_list = recur(rdll[0], lst, is_anticlockwise, rdll)
    res = []
    for item in vertices_list:
        points, admissible = cleanup_collinear([lst[i] for i in item])
        if not admissible or not is_simple(points):
            if len(points) == 2 and (
                points[0].xcoord == points[1].xcoord
                or points[0].ycoord == points[1].ycoord
            ):
                continue
            raise ValueError("cut produced a non-admissible or non-simple piece")
        if not rpolygon_is_convex(expand_even_index(points)):
            raise ValueError("cut produced a non-convex piece")
        res.append(points)
    return res


def rpolygon_cut_convex(lst: PointSet, is_anticlockwise: bool) -> List[PointSet]:
    """
    Partition a rectilinear polygon into orthogonally convex pieces.

    To encode a simple boundary, omit the repeated closing vertex and remove
    collinear vertices. Start at any corner with a horizontal outgoing edge
    and take every other corner in boundary order. Between stored points
    ``p`` and ``q`` the implicit corner is ``(q.xcoord, p.ycoord)``.
    To change winding, reverse the full boundary before encoding it.

    Args:
        lst: The x-first even-index points of the polygon.
        is_anticlockwise: True for an anticlockwise boundary, False for clockwise.

    Returns:
        Pieces in the same even-index representation and winding.

    Examples:
        >>> from physdes.point import Point
        >>> from physdes.rpolygon import rpolygon_is_orthogonally_convex
        >>> from physdes.rpolygon_cut import rpolygon_cut_convex
        >>> full = [Point(0, 0), Point(3, 0), Point(3, 3), Point(2, 3),
        ...         Point(2, 1), Point(1, 1), Point(1, 3), Point(0, 3)]
        >>> pieces = rpolygon_cut_convex(full[::2], True)
        >>> len(pieces)
        2
        >>> all(rpolygon_is_orthogonally_convex(p) for p in pieces)
        True
    """
    return rpolygon_cut_impl(lst, is_anticlockwise, rpolygon_cut_convex_recur)


def rpolygon_cut_explicit(lst: PointSet, is_anticlockwise: bool) -> List[PointSet]:
    """
    Cut at explicit (stored) corners using the same encoding as
    :func:`rpolygon_cut_convex`. Both functions take every other corner
    of a boundary starting with a horizontal edge.

    Args:
        lst: The x-first even-index points of the polygon.
        is_anticlockwise: True for an anticlockwise boundary, False for clockwise.

    Returns:
        Orthogonally convex pieces in the same representation and winding.
    """
    return rpolygon_cut_impl(lst, is_anticlockwise, rpolygon_cut_explicit_recur)
