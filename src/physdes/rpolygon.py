"""
RPolygon class and utilities for rectilinear polygons.

Rectilinear (axis-aligned) polygon with origin+vector representation. Includes
monotone creation, monotone/convex hull computation, point-in-polygon testing,
and convex decomposition.
"""

import logging
from collections import deque
from functools import cached_property
from itertools import filterfalse, tee
from typing import Any, Callable, Iterable, List, Tuple

from mywheel.dllist import Dllink  # type: ignore

from .point import Point
from .rdllist import RDllist
from .vector2 import Vector2

_logger = logging.getLogger(__name__)

PointSet = List[Point[int, int]]


class RPolygon:
    __slots__ = ("_origin", "_vecs", "__dict__")

    def __init__(self, origin: Point[int, int], vecs: List[Vector2[int, int]]) -> None:
        """
        Initializes an RPolygon object with an origin point and a list of vectors.

        Examples:
            >>> coords = [
            ...     (3, -3),
            ...     (5, 1),
            ...     (2, 2),
            ...     (3, 3),
            ...     (1, 4),
            ... ]
            ...
            >>> S = [Vector2(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> P = RPolygon(Point(400, 500), S)
            >>> print(P._origin)
            (400, 500)
        """
        self._origin = origin
        self._vecs = vecs

    @classmethod
    def from_pointset(cls, pointset: PointSet) -> "RPolygon":
        """
        The function initializes an object with a given point set, setting the origin to the first point and
        creating a list of vectors by displacing each point from the origin.

        :param pointset: The `pointset` parameter is of type `PointSet`. It represents a collection of
            points. The `__init__` method is a constructor that initializes an instance of a class. In this
            case, it takes a `PointSet` as an argument and assigns the first point in the `

        :type pointset: PointSet

        Examples:
            >>> coords = [
            ...     (3, -3),
            ...     (5, 1),
            ...     (2, 2),
            ...     (3, 3),
            ...     (1, 4),
            ... ]
            ...
            >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> P = RPolygon.from_pointset(S)
            >>> print(P._origin)
            (3, -3)
        """
        origin = pointset[0]
        vecs = list(vtx.displace(origin) for vtx in pointset[1:])
        return cls(origin, vecs)

    def __eq__(self, other: object) -> bool:
        """
        The `__eq__` method is a special method in Python that is used to compare two objects for equality.
        It takes two parameters, `self` and `other`, and returns a boolean value.

        :param other: The parameter `other` is of type `object`. It represents the object to be compared
            with the current object.

        :type other: object

        :return: The method is returning a boolean value, which indicates whether the two objects are equal.

        Examples:
            >>> coords = [
            ...     (3, -3),
            ...     (5, 1),
            ...     (2, 2),
            ...     (3, 3),
            ...     (1, 4),
            ... ]
            ...
            >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> P = RPolygon.from_pointset(S)
            >>> Q = RPolygon.from_pointset(S)
            >>> P == Q
            True
            >>> P == 1
            False
        """
        if not isinstance(other, RPolygon):
            return NotImplemented
        return self._origin == other._origin and self._vecs == other._vecs

    def __iadd__(self, rhs: Vector2[int, int]) -> "RPolygon":
        """
        The `__iadd__` method adds a `Vector2` to the `_origin` attribute of an `RPolygon` object and
        returns the modified object.

        :param rhs: The parameter `rhs` is of type `Vector2[int, int]`. It represents the right-hand side
            operand that is being added to the current object

        :type rhs: Vector2[int, int]

        :return: The method is returning `self`, which is an instance of the `RPolygon` class.

        Examples:
            >>> coords = [
            ...     (3, -3),
            ...     (5, 1),
            ...     (2, 2),
            ...     (3, 3),
            ...     (1, 4),
            ... ]
            ...
            >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> P = RPolygon.from_pointset(S)
            >>> P += Vector2(1, 1)
            >>> print(P._origin)
            (4, -2)
        """
        self._origin += rhs
        return self

    def __isub__(self, rhs: Vector2[int, int]) -> "RPolygon":
        """
        The `__isub__` method subtracts a `Vector2` from the `_origin` attribute of an `RPolygon` object
        and returns the modified object.

        :param rhs: The parameter `rhs` is of type `Vector2[int, int]`. It represents the right-hand side
            operand that is being subtracted from the current object

        :type rhs: Vector2[int, int]

        :return: The method is returning `self`, which is an instance of the `RPolygon` class.

        Examples:
            >>> coords = [
            ...     (3, -3),
            ...     (5, 1),
            ...     (2, 2),
            ...     (3, 3),
            ...     (1, 4),
            ... ]
            ...
            >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> P = RPolygon.from_pointset(S)
            >>> P -= Vector2(1, 1)
            >>> print(P._origin)
            (2, -4)
        """
        self._origin -= rhs
        return self

    @cached_property
    def signed_area(self) -> int:
        """
        The `signed_area` function calculates the signed area of a polygon using the Shoelace formula.

        :return: The `signed_area` method returns an integer value, which represents the signed area of a polygon.

        Examples:
            >>> coords = [
            ...     (3, -3),
            ...     (5, 1),
            ...     (2, 2),
            ...     (3, 3),
            ...     (1, 4),
            ... ]
            ...
            >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> P = RPolygon.from_pointset(S)
            >>> P.signed_area
            5
        """
        if len(self._vecs) < 1:
            return 0
        vec0 = self._vecs[0]
        return sum(
            [v1.x * (v1.y - v0.y) for v0, v1 in zip(self._vecs[:-1], self._vecs[1:])],
            vec0.x * vec0.y,
        )

    def is_anticlockwise(self) -> bool:
        """
        Check if the polygon is clockwise.

        :return: True if the polygon is clockwise, False otherwise.

        Examples:
            >>> from .point import Point
            >>> from .rpolygon import RPolygon
            >>> coords = [
            ...     (3, -3),
            ...     (5, 1),
            ...     (2, 2),
            ...     (3, 3),
            ...     (1, 4),
            ... ]
            >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> P = RPolygon.from_pointset(S)
            >>> P.is_anticlockwise()
            False
        """
        pointset: List[Vector2[int, int]] = [Vector2(0, 0)] + self._vecs

        if len(pointset) < 2:
            raise ValueError("RPolygon must have at least 2 points")

        # Find the point with minimum coordinates (bottom-left point)
        min_index, min_point = min(
            enumerate(pointset), key=lambda it: (it[1].x, it[1].y)
        )

        # Get the previous and next points in the polygon (with wrap-around)
        num_points = len(pointset)
        prev_point = pointset[(min_index - 1) % num_points]
        current_point = min_point

        # Calculate vectors and cross product
        return prev_point.y > current_point.y

    def is_canonical(self) -> bool:
        """
        Check whether the polygon is in canonical form.

        The polygon is stored in the x-first even-index representation.  A
        stored point is redundant when deleting it and re-expanding the
        remaining points preserves both the perimeter and the area.  For three
        or more stored points this happens exactly when the point lies strictly
        between its two neighbours on a shared axis; a spike, where the point
        shares an axis but is not between, is not redundant and is allowed.  A
        two-point list is canonical when its two points are distinct.

        :return: True if the polygon is canonical, False otherwise.

        Examples:
            >>> from .point import Point
            >>> from .rpolygon import RPolygon
            >>> coords = [(2, 1), (2, 0)]
            >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> RPolygon.from_pointset(S).is_canonical()
            True
            >>> coords = [(2, 1), (2, 0), (3, -3)]
            >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> RPolygon.from_pointset(S).is_canonical()
            True
            >>> coords = [(0, 0), (1, 0), (2, 1)]
            >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
            >>> RPolygon.from_pointset(S).is_canonical()
            False
        """
        stored_pointset = [Point(0, 0)] + [Point(vec.x, vec.y) for vec in self._vecs]
        return is_canonical(stored_pointset)


def partition(
    pred: Callable[[Any], bool], iterable: Iterable[Any]
) -> Tuple[List[Any], List[Any]]:
    """Use a predicate to partition entries into true entries and false entries

    Examples:
        >>> is_odd = lambda x: x % 2 != 0
        >>> partition(is_odd, range(10))
        ([1, 3, 5, 7, 9], [0, 2, 4, 6, 8])
    """
    # partition(is_odd, range(10)) --> 1 9 3 7 5 and 4 0 8 2 6
    iter1, iter2 = tee(iterable)
    return list(filter(pred, iter1)), list(filterfalse(pred, iter2))


def create_mono_rpolygon(
    lst: PointSet,
    dir: Callable[[Point[int, int]], Tuple[int, int]],
    cmp: Callable[[int, int], bool],
) -> Tuple[PointSet, bool]:
    """
    The `create_mono_rpolygon` function creates a monotone rectilinear polygon for a given point set,
    where the direction of the polygon depends on the provided direction function.

    .. svgbob::
       :align: center

                                       ┌────0
                ┌──────────4           │    │
                │   lst2   │           │    │
           ┌────5          │ ┌────2    │    │
           │               │ │    │    │    │
           │               └─3    └────1    │
           │                                │
      ─ ─ ─0───────┬─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┼ ─ ─ leftmost.ycoord
                   │                        │
                   1────┐                   │
                        │   3────┐  lst1    │
                        2───┘    │          │
                                 │   5──────┘
                                 │   │
                                 4───┘

    :param lst: A list of points representing a point set
    :type lst: PointSet
    :param dir: The `dir` parameter is a callable function that determines the direction in which the
        points are sorted. It can be either an x-first or y-first function
    :type dir: Callable
    :return: The function `create_mono_rpolygon` returns a tuple containing two elements:
        1. `PointSet`: This is the list of points that make up the monotone rectilinear polygon.
        2. `bool`: This boolean value indicates whether the polygon is clockwise or anticlockwise, depending
        on the `dir` parameter passed to the function.

    Examples:
        >>> coords = [
        ...     (3, -3),
        ...     (5, 1),
        ...     (2, 2),
        ...     (3, 3),
        ...     (1, 4),
        ... ]
        ...
        >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
        >>> _, is_anticlockwise = create_mono_rpolygon(S, lambda pt: (pt.xcoord, pt.ycoord), lambda a, b: a < b)
        >>> is_anticlockwise
        False
    """
    assert len(lst) >= 2
    _logger.debug("creating_mono_rpolygon begin")

    # Use x-monotone as notation
    leftmost = min(lst, key=dir)
    rightmost = max(lst, key=dir)
    is_anticlockwise = cmp(dir(leftmost)[1], dir(rightmost)[1])

    def r2l(pt: Point[int, int]) -> bool:
        return dir(pt)[1] <= dir(leftmost)[1]

    def l2r(pt: Point[int, int]) -> bool:
        return dir(pt)[1] >= dir(leftmost)[1]

    [lst1, lst2] = partition(r2l if is_anticlockwise else l2r, lst)
    lst1 = sorted(lst1, key=dir)
    lst2 = sorted(lst2, key=dir, reverse=True)
    return lst1 + lst2, is_anticlockwise  # is_clockwise if y-monotone


def create_xmono_rpolygon(lst: PointSet) -> Tuple[PointSet, bool]:
    """
    The function creates an x-monotone rectilinear polygon for a given point set.

    :param lst: A point set represented as a list of points. Each point has x and y coordinates
    :type lst: PointSet
    :return: The function `create_xmono_rpolygon` returns a tuple containing two elements: a `PointSet`
        and a boolean value is_anticlockwise <-- Note!!!

    Examples:
        >>> coords = [
        ...     (-2, 2),
        ...     (0, -1),
        ...     (-5, 1),
        ...     (-2, 4),
        ...     (0, -4),
        ...     (-4, 3),
        ...     (-6, -2),
        ...     (5, 1),
        ...     (2, 2),
        ...     (3, -3),
        ...     (-3, -3),
        ...     (3, 3),
        ...     (-3, -4),
        ...     (1, 4),
        ... ]
        ...
        >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
        >>> _, is_anticlockwise = create_xmono_rpolygon(S)
        >>> is_anticlockwise
        True
    """
    return create_mono_rpolygon(
        lst, lambda pt: (pt.xcoord, pt.ycoord), lambda a, b: a < b
    )


def create_ymono_rpolygon(lst: PointSet) -> Tuple[PointSet, bool]:
    """
    The function creates a y-monotone rectilinear polygon for a given point set.

    :param lst: A point set represented as a list of points. Each point has x and y coordinates
    :type lst: PointSet
    :return: The function `create_ymono_rpolygon` returns a tuple containing two elements: a `PointSet`
        and a boolean value is_clockwise <-- Note!!!

    Examples:
        >>> coords = [
        ...     (-2, 2),
        ...     (0, -1),
        ...     (-5, 1),
        ...     (-2, 4),
        ...     (0, -4),
        ...     (-4, 3),
        ...     (-6, -2),
        ...     (5, 1),
        ...     (2, 2),
        ...     (3, -3),
        ...     (-3, -3),
        ...     (3, 3),
        ...     (-3, -4),
        ...     (1, 4),
        ... ]
        ...
        >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
        >>> _, is_clockwise = create_ymono_rpolygon(S)
        >>> is_clockwise
        False
    """
    return create_mono_rpolygon(
        lst, lambda pt: (pt.ycoord, pt.xcoord), lambda a, b: a > b
    )


def create_test_rpolygon(lst: PointSet) -> PointSet:
    """Create a test rectilinear polygon for a given point set.

    The `create_test_rpolygon` function takes a point set as input and returns a test rectilinear polygon created
    from that point set.

    :param lst: The parameter `lst` is a `PointSet`, which is a collection of points. Each point in the
        `PointSet` has an `xcoord` and `ycoord` attribute, representing its coordinates

    :type lst: PointSet

    :return: The function `create_test_rpolygon` returns a `PointSet`, which is a list of `Point` objects.

    Examples:
        >>> from physdes.point import Point
        >>> coords = [(-10, 50), (-40, 40), (-60, -40), (-20, -50),
        ...           (90, -2), (60, 10), (50, 20), (10, 40), (80, 60)]
        >>> S = create_test_rpolygon([Point(x, y) for x, y in coords])
        >>> len(S)
        9
        >>> is_canonical(S)
        True
        >>> coords2 = [(10, 50), (40, 40), (60, -40), (20, -50),
        ...            (-90, -2), (-60, 10), (-50, 20), (-10, 40), (-80, 60)]
        >>> len(create_test_rpolygon([Point(x, y) for x, y in coords2]))
        9
    """

    def dir_x(pt: Point[int, int]) -> tuple[int, int]:
        return (pt.xcoord, pt.ycoord)

    def dir_y(pt: Point[int, int]) -> tuple[int, int]:
        return (pt.ycoord, pt.xcoord)

    max_pt = max(lst, key=dir_y)
    min_pt = min(lst, key=dir_y)
    vec = max_pt.displace(min_pt)

    lst1, lst2 = partition(lambda pt: vec.cross(pt.displace(min_pt)) < 0, lst)
    lst1 = list(lst1)
    lst2 = list(lst2)
    max_pt1 = max(lst1, key=dir_x)
    lst3, lst4 = partition(lambda pt: pt.ycoord < max_pt1.ycoord, lst1)
    min_pt2 = min(lst2, key=dir_x)
    lst5, lst6 = partition(lambda pt: pt.ycoord > min_pt2.ycoord, lst2)

    if vec.x < 0:
        lsta = sorted(lst6, key=dir_x, reverse=True)
        lstb = sorted(lst5, key=dir_y)
        lstc = sorted(lst4, key=dir_x)
        lstd = sorted(lst3, key=dir_y, reverse=True)
    else:
        lsta = sorted(lst3, key=dir_x)
        lstb = sorted(lst4, key=dir_y)
        lstc = sorted(lst5, key=dir_x, reverse=True)
        lstd = sorted(lst6, key=dir_y, reverse=True)
    return lsta + lstb + lstc + lstd


def rpolygon_is_monotone(
    lst: PointSet, dir: Callable[[Point[int, int]], Tuple[int, int]]
) -> bool:
    """
    Check if a rectilinear polygon is monotone in a given direction.

    :param lst: A list of points representing the vertices of the polygon.
    :param dir: A function that extracts the coordinates for the desired direction.
    :return: True if the polygon is monotone, False otherwise.

    Examples:
        >>> from .point import Point
        >>> lst = [Point(0, 0), Point(0, 1), Point(1, 1), Point(1, 0)]
        >>> rpolygon_is_monotone(lst, lambda p: (p.xcoord, p.ycoord))
        True
        >>> lst = [Point(0, 0), Point(1, 1), Point(0, 1), Point(1, 0)]
        >>> rpolygon_is_monotone(lst, lambda p: (p.xcoord, p.ycoord))
        False
    """
    if len(lst) <= 3:
        return True

    min_index, _ = min(enumerate(lst), key=lambda it: dir(it[1]))
    max_index, _ = max(enumerate(lst), key=lambda it: dir(it[1]))
    rdll = RDllist(len(lst))
    v_min = rdll[min_index]
    v_max = rdll[max_index]

    def voilate(
        vi: Dllink[int], v_stop: Dllink[int], cmp: Callable[[int, int], bool]
    ) -> bool:
        while id(vi) != id(v_stop):
            vnext = vi.next
            if cmp(dir(lst[vi.data])[0], dir(lst[vnext.data])[0]):
                return True
            vi = vnext
        return False

    # Chain from min to max
    if voilate(v_min, v_max, lambda val1, val2: val1 > val2):
        return False

    # Chain from max to min
    return not voilate(v_max, v_min, lambda val1, val2: val1 < val2)


def rpolygon_is_xmonotone(lst: PointSet) -> bool:
    """
    Check if a rectilinear polygon is x-monotone.

    :param lst: A list of points representing the vertices of the polygon.
    :return: True if the polygon is x-monotone, False otherwise.

    Examples:
        >>> from .point import Point
        >>> lst = [Point(0, 0), Point(0, 1), Point(1, 1), Point(1, 0)]
        >>> rpolygon_is_xmonotone(lst)
        True
        >>> lst = [Point(0, 0), Point(1, 1), Point(0, 1), Point(1, 0)]
        >>> rpolygon_is_xmonotone(lst)
        False
    """
    return rpolygon_is_monotone(lst, lambda pt: (pt.xcoord, pt.ycoord))


def rpolygon_is_ymonotone(lst: PointSet) -> bool:
    """
    Check if a rectilinear polygon is y-monotone.

    :param lst: A list of points representing the vertices of the polygon.
    :return: True if the polygon is y-monotone, False otherwise.

    Examples:
        >>> from .point import Point
        >>> lst = [Point(0, 0), Point(0, 1), Point(1, 1), Point(1, 0)]
        >>> rpolygon_is_ymonotone(lst)
        True
        >>> lst = [Point(0, 0), Point(1, 1), Point(0, 1), Point(1, 0)]
        >>> rpolygon_is_ymonotone(lst)
        True
    """
    return rpolygon_is_monotone(lst, lambda pt: (pt.ycoord, pt.xcoord))


def rpolygon_is_convex(lst: PointSet) -> bool:
    """
    Check if a rectilinear polygon is convex.

    :param lst: A list of points representing the vertices of the polygon.
    :return: True if the polygon is convex, False otherwise.

    Examples:
        >>> from .point import Point
        >>> lst = [Point(0, 0), Point(0, 1), Point(1, 1), Point(1, 0)]
        >>> rpolygon_is_convex(lst)
        True
        >>> lst = [Point(0, 0), Point(0, 2), Point(1, 2), Point(1, 1), Point(2, 1), Point(2, 0)]
        >>> rpolygon_is_convex(lst)
        True
    """
    return rpolygon_is_xmonotone(lst) and rpolygon_is_ymonotone(lst)


def is_canonical(pointset: PointSet) -> bool:
    """
    Check whether an even-index rectilinear polygon is canonical.

    The input uses the x-first even-index representation.  A stored point is
    redundant when removing it leaves the represented boundary unchanged, so
    both the perimeter and the area are preserved.  Consecutive duplicate
    points are checked first.  For three or more stored points a point is
    redundant exactly when it lies strictly between its two neighbours on a
    shared axis: the two neighbours share a ``y`` coordinate and the point's
    ``x`` lies between theirs, or they share an ``x`` coordinate and its ``y``
    lies between theirs.  A spike, where the point shares an axis but is not
    between its neighbours, is not redundant and is allowed.  A two-point list
    is canonical when its two points are distinct; they may share an axis.

    Each stored point only needs its two neighbours, so the check is a single
    O(m) pass.  It is not a certificate of simplicity: a canonical list can
    still expand to a self-intersecting chain.

    :param pointset: The x-first even-index vertices of the polygon.
    :return: True if the polygon is canonical, False otherwise.

    Examples:
        >>> from .point import Point
        >>> pointset = [Point(2, 1), Point(2, 0)]
        >>> is_canonical(pointset)
        True
        >>> pointset = [Point(0, 0), Point(2, 0), Point(1, 1)]
        >>> is_canonical(pointset)
        True
        >>> pointset = [Point(0, 0), Point(1, 0), Point(2, 1)]
        >>> is_canonical(pointset)
        False
    """
    num_points = len(pointset)
    if num_points < 2:
        return False

    cyclic = pointset[1:] + pointset[:1]
    if any(p0 == p1 for p0, p1 in zip(pointset, cyclic)):
        return False

    if num_points == 2:
        return True

    for i in range(num_points):
        prev_pt = pointset[i - 1]
        curr_pt = pointset[i]
        next_pt = pointset[(i + 1) % num_points]
        if prev_pt.ycoord == curr_pt.ycoord and _is_between(
            prev_pt.xcoord, curr_pt.xcoord, next_pt.xcoord
        ):
            return False
        if curr_pt.xcoord == next_pt.xcoord and _is_between(
            prev_pt.ycoord, curr_pt.ycoord, next_pt.ycoord
        ):
            return False
    return True


def canonicalize(pointset: PointSet) -> PointSet:
    """
    Remove redundant stored points until the polygon is canonical.

    A stored point is redundant when removing it leaves the represented
    boundary unchanged, so both the perimeter and the area are preserved.
    Consecutive duplicate points are removed first, then redundant collinear
    points.  Each point is removed at most once and only the neighbours of a
    removed point are revisited, so the reduction is O(m).  A final
    canonicality check is a safety net; spikes are kept because removing them
    would change the perimeter or the area.

    :param pointset: The x-first even-index vertices of the polygon.
    :return: A canonical stored sequence.

    Examples:
        >>> from .point import Point
        >>> canonicalize([Point(0, 0), Point(1, 0), Point(2, 1)])
        [Point(0, 0), Point(2, 1)]
        >>> canonicalize([Point(2, 1), Point(2, 0)])
        [Point(2, 1), Point(2, 0)]
        >>> canonicalize([Point(0, 0), Point(2, 0), Point(1, 1)])
        [Point(0, 0), Point(2, 0), Point(1, 1)]
    """
    result = []
    for pt in pointset:
        if result and result[-1] == pt:
            continue
        result.append(pt)

    if len(result) > 1 and result[0] == result[-1]:
        result.pop()

    num_points = len(result)
    if num_points <= 2:
        return result

    prev_index = [(i - 1) % num_points for i in range(num_points)]
    next_index = [(i + 1) % num_points for i in range(num_points)]
    alive = [True] * num_points
    queue = deque(range(num_points))
    remaining = num_points

    while queue and remaining > 2:
        index = queue.popleft()
        if not alive[index]:
            continue
        before = prev_index[index]
        after = next_index[index]
        removable = (
            result[before].ycoord == result[index].ycoord
            and _is_between(
                result[before].xcoord, result[index].xcoord, result[after].xcoord
            )
        ) or (
            result[index].xcoord == result[after].xcoord
            and _is_between(
                result[before].ycoord, result[index].ycoord, result[after].ycoord
            )
        )
        if not removable:
            continue
        alive[index] = False
        next_index[before] = after
        prev_index[after] = before
        remaining -= 1
        queue.append(before)
        queue.append(after)

    result = [result[i] for i in range(num_points) if alive[i]]
    if len(result) >= 2 and not is_canonical(result):
        raise ValueError("input cannot be canonicalized")
    return result


def expand_even_index(pointset: PointSet) -> PointSet:
    """Expand a stored even-index sequence into the full boundary.

    The omitted vertex between ``curr`` and ``nxt`` is ``(nxt.x, curr.y)``,
    following the x-first convention.

    :param pointset: Stored even-index vertices.
    :return: The reconstructed boundary, or an empty list for fewer than two
        stored points.
    """
    if len(pointset) < 2:
        return []
    boundary: PointSet = []
    for curr, nxt in zip(pointset, pointset[1:] + pointset[:1]):
        boundary.append(curr)
        boundary.append(Point(nxt.xcoord, curr.ycoord))
    return boundary


def _is_between(low: int, value: int, high: int) -> bool:
    return min(low, high) < value < max(low, high)


def _axis_aligned_edges_intersect(
    a0: Point[int, int], a1: Point[int, int], b0: Point[int, int], b1: Point[int, int]
) -> bool:
    a_horizontal = a0.ycoord == a1.ycoord
    b_horizontal = b0.ycoord == b1.ycoord
    if a_horizontal and b_horizontal:
        if a0.ycoord != b0.ycoord:
            return False
        return max(min(a0.xcoord, a1.xcoord), min(b0.xcoord, b1.xcoord)) <= min(
            max(a0.xcoord, a1.xcoord), max(b0.xcoord, b1.xcoord)
        )
    if not a_horizontal and not b_horizontal:
        if a0.xcoord != b0.xcoord:
            return False
        return max(min(a0.ycoord, a1.ycoord), min(b0.ycoord, b1.ycoord)) <= min(
            max(a0.ycoord, a1.ycoord), max(b0.ycoord, b1.ycoord)
        )
    if a_horizontal:
        horizontal0, horizontal1, vertical0, vertical1 = a0, a1, b0, b1
    else:
        horizontal0, horizontal1, vertical0, vertical1 = b0, b1, a0, a1
    if horizontal0.ycoord < min(
        vertical0.ycoord, vertical1.ycoord
    ) or horizontal0.ycoord > max(vertical0.ycoord, vertical1.ycoord):
        return False
    return (
        min(horizontal0.xcoord, horizontal1.xcoord)
        <= vertical0.xcoord
        <= max(horizontal0.xcoord, horizontal1.xcoord)
    )


def is_simple(pointset: PointSet) -> bool:
    """Check whether the expanded even-index boundary is a simple polygon.

    This is a global check, separate from the local canonicality predicate.
    The quadratic scan is intended for the small polygons of the domain.

    :param pointset: Stored even-index vertices.
    :return: True if the expanded boundary is simple, False otherwise.
    """
    boundary = expand_even_index(pointset)
    num_points = len(boundary)
    if num_points < 4:
        return False
    for i in range(num_points):
        curr = boundary[i]
        nxt = boundary[(i + 1) % num_points]
        if curr.xcoord == nxt.xcoord and curr.ycoord == nxt.ycoord:
            return False
        if curr.xcoord != nxt.xcoord and curr.ycoord != nxt.ycoord:
            return False
    for i in range(num_points):
        a0 = boundary[i]
        a1 = boundary[(i + 1) % num_points]
        for j in range(i + 1, num_points):
            if j == (i + 1) % num_points or i == (j + 1) % num_points:
                continue
            b0 = boundary[j]
            b1 = boundary[(j + 1) % num_points]
            if _axis_aligned_edges_intersect(a0, a1, b0, b1):
                return False
    return True


def rpolygon_is_orthogonally_convex(pointset: PointSet) -> bool:
    """Check orthogonal convexity of the represented polygon.

    The stored sequence is expanded first; checking the stored points alone can
    miss a violation at an implicit vertex.

    :param pointset: Stored even-index vertices.
    :return: True if the expanded boundary is x- and y-monotone.
    """
    return rpolygon_is_convex(expand_even_index(pointset))


def point_in_rpolygon(pointset: PointSet, ptq: Point[int, int]) -> bool:
    """
    The function `point_in_rpolygon` determines if a given point is within a given RPolygon.

    The code below is from Wm. Randolph Franklin <wrf@ecse.rpi.edu>
    (see URL below) with some minor modifications for rectilinear. It returns
    true for strictly interior points, false for strictly exterior, and ub
    for points on the boundary.  The boundary behavior is complex but
    determined; in particular, for a partition of a region into polygons,
    each Point is "in" exactly one Polygon.
    (See p.243 of [O'Rourke (C)] for a discussion of boundary behavior.)

    See http://www.faqs.org/faqs/graphics/algorithms-faq/ Subject 2.03

    .. svgbob::
       :align: center

       │     │                │    │    │       │
       │     │  o────────┐    │    │    │       │
       │     │  │        │    │    │    │       │
       │     │  │    q───T────F────T────F───────T──────►
       │     │  └──o     │    │    │    │       │
       │     │     │     │    │    │    │       │
       │     │     │     o────┘    │    │       │
       │     │     │               │    │       │

    :param pointset: The `pointset` parameter is a list of points that define the vertices of the
        RPolygon. Each point in the list is represented as a `Point` object, which has `xcoord` and `ycoord`
        attributes representing the x and y coordinates of the point, respectively

    :type pointset: PointSet

    :param ptq: ptq is a Point object representing the query point. It has two attributes: xcoord and
        ycoord, which represent the x and y coordinates of the point, respectively

    :type ptq: Point[int, int]

    :return: a boolean value indicating whether the given point `ptq` is within the given RPolygon
        defined by the `pointset`.

    Examples:
        >>> coords = [
        ...     (0, -4),
        ...     (0, -1),
        ...     (3, -3),
        ...     (5, 1),
        ...     (2, 2),
        ...     (3, 3),
        ...     (1, 4),
        ...     (-2, 4),
        ...     (-2, 2),
        ...     (-4, 3),
        ...     (-5, 1),
        ...     (-6, -2),
        ...     (-3, -3),
        ...     (-3, -4),
        ... ]
        ...
        >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
        >>> point_in_rpolygon(S, Point(0, 1))
        False
        >>> point_in_rpolygon(S, Point(0, -4))
        True
        >>> point_in_rpolygon(S, Point(-6, -2))
        False
        >>> point_in_rpolygon(S, Point(0, 0))
        False
        >>> point_in_rpolygon(S, Point(10, 10))
        False
    """
    res = False
    pt0 = pointset[-1]
    for pt1 in pointset:
        if (
            (pt1.ycoord <= ptq.ycoord < pt0.ycoord)
            or (pt0.ycoord <= ptq.ycoord < pt1.ycoord)
            and pt1.xcoord > ptq.xcoord
        ):
            res = not res
        pt0 = pt1
    return res


def _is_locally_admissible(pointset: PointSet) -> bool:
    """Check the structural local condition used by the cleanup routines.

    The list needs at least two distinct points, and every cyclic consecutive
    pair must differ in both coordinates.  This is the admissibility check from
    the representation, independent of the redundant-vertex predicate.
    """
    num_points = len(pointset)
    if num_points < 2:
        return False

    coords = [(pt.xcoord, pt.ycoord) for pt in pointset]
    if len(set(coords)) != num_points:
        return False

    return all(
        p0.xcoord != p1.xcoord and p0.ycoord != p1.ycoord
        for p0, p1 in zip(pointset, pointset[1:] + pointset[:1])
    )


def cleanup_collinear(pointset: PointSet) -> Tuple[PointSet, bool]:
    """Remove stored points that lie strictly between their neighbours.

    In the x-first representation, two consecutive points with the same ``y``
    make the second point collinear, while the same ``x`` makes the first point
    collinear.  A point is removed only when it lies strictly between the
    neighbours that define the straight edge; otherwise removing it would
    change the represented boundary.  The boolean result reports whether the
    cleaned list passes the structural local condition.

    :param pointset: Stored even-index vertices.
    :return: The cleaned list and its admissibility flag.

    Examples:
        >>> from physdes.point import Point
        >>> pts = [Point(0, 0), Point(5, 0), Point(10, 0), Point(10, 10), Point(0, 10)]
        >>> cleaned, ok = cleanup_collinear(pts)
        >>> len(cleaned)
        4
    """
    result = list(pointset)
    changed = True
    while changed and len(result) > 2:
        changed = False
        num_points = len(result)
        for i in range(num_points):
            j = (i + 1) % num_points
            curr, nxt = result[i], result[j]
            if curr.ycoord == nxt.ycoord:
                after = result[(j + 1) % num_points]
                if _is_between(curr.xcoord, nxt.xcoord, after.xcoord):
                    del result[j]
                    changed = True
                    break
            elif curr.xcoord == nxt.xcoord:
                before = result[(i - 1) % num_points]
                if _is_between(before.ycoord, curr.ycoord, nxt.ycoord):
                    del result[i]
                    changed = True
                    break
    return result, _is_locally_admissible(result)


def _drop_collinear_points(pointset: PointSet) -> PointSet:
    """Remove collinear stored points and reject a non-simple result.

    Examples:
        >>> from physdes.point import Point
        >>> pts = [Point(0, 0), Point(5, 0), Point(10, 0), Point(10, 10), Point(0, 10)]
        >>> _drop_collinear_points(pts)
        Traceback (most recent call last):
        ...
        ValueError: input does not describe a simple even-index rectilinear polygon
    """
    result, admissible = cleanup_collinear(pointset)
    if not admissible or not is_simple(result):
        raise ValueError(
            "input does not describe a simple even-index rectilinear polygon"
        )
    return result


def rpolygon_make_monotone_hull(
    lst: PointSet,
    is_anticlockwise: bool,
    dir: Callable[[Point[int, int]], Tuple[int, int]],
) -> PointSet:
    """
    Create a monotone hull of a rectilinear polygon.

    :param lst: A list of points representing the vertices of the polygon.
    :param is_anticlockwise: True if the polygon is anticlockwise, False otherwise.
    :param dir: A key function returning the monotone direction and a tie-breaker.
    :return: A list of points representing the monotone hull.

    Examples:
        >>> from .point import Point
        >>> coords = [(-10, 50), (-40, 40), (-60, -40), (-20, -50),
        ...           (90, -2), (60, 10), (50, 20), (10, 40), (80, 60)]
        >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
        >>> hull = rpolygon_make_monotone_hull(S, True, lambda p: (p.xcoord, p.ycoord))
        >>> rpolygon_is_xmonotone(hull)
        True
    """
    if len(lst) <= 3:
        return _drop_collinear_points(lst)

    min_index, min_point = min(enumerate(lst), key=lambda it: dir(it[1]))
    max_index, _ = max(enumerate(lst), key=lambda it: dir(it[1]))

    # Get the previous and next points in the polygon (with wrap-around)
    rdll = RDllist(len(lst))
    v_min = rdll[min_index]
    v_max = rdll[max_index]

    def process(
        vcurr: Dllink[int],
        vstop: Dllink[int],
        cmp: Callable[[Any, Any], bool],
        cmp2: Callable[[Any], bool],
        dir: Callable[[Point[int, int]], Tuple[int, int]],
    ) -> None:
        while id(vcurr) != id(vstop):
            vnext = vcurr.next
            vprev = vcurr.prev
            prev_point = lst[vprev.data]
            curr_point = lst[vcurr.data]
            next_point = lst[vnext.data]
            if cmp(dir(curr_point)[0], dir(next_point)[0]) or cmp(
                dir(prev_point)[0], dir(curr_point)[0]
            ):
                area_diff = (curr_point.ycoord - prev_point.ycoord) * (
                    next_point.xcoord - curr_point.xcoord
                )
                if cmp2(area_diff):
                    vcurr.detach()
                    vcurr = vprev
                else:
                    vcurr = vnext
            else:
                vcurr = vnext

    if is_anticlockwise:
        # Chain from min to max
        process(
            v_min, v_max, lambda val1, val2: val1 >= val2, lambda area: area >= 0, dir
        )
        # Chain from max to min
        process(
            v_max, v_min, lambda val1, val2: val1 <= val2, lambda area: area >= 0, dir
        )
    else:
        # Chain from min to max
        process(
            v_min, v_max, lambda val1, val2: val1 >= val2, lambda area: area <= 0, dir
        )
        # Chain from max to min
        process(
            v_max, v_min, lambda val1, val2: val1 <= val2, lambda area: area <= 0, dir
        )

    return _drop_collinear_points(
        [min_point] + [lst[v.data] for v in rdll.from_node(min_index)]
    )


def rpolygon_make_xmonotone_hull(lst: PointSet, is_anticlockwise: bool) -> PointSet:
    """
    Create the x-monotone hull of a rectilinear polygon.

    :param lst: A list of points representing the vertices of the polygon.
    :param is_anticlockwise: True if the polygon is anticlockwise, False otherwise.
    :return: A list of points representing the x-monotone hull.

    Examples:
        >>> from .point import Point
        >>> coords = [(-10, 50), (-40, 40), (-60, -40), (-20, -50),
        ...           (90, -2), (60, 10), (50, 20), (10, 40), (80, 60)]
        >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
        >>> hull = rpolygon_make_xmonotone_hull(S, True)
        >>> rpolygon_is_xmonotone(hull)
        True
    """
    return rpolygon_make_monotone_hull(
        lst, is_anticlockwise, lambda p: (p.xcoord, p.ycoord)
    )


def rpolygon_make_ymonotone_hull(lst: PointSet, is_anticlockwise: bool) -> PointSet:
    """
    Create the y-monotone hull of a rectilinear polygon.

    :param lst: A list of points representing the vertices of the polygon.
    :param is_anticlockwise: True if the polygon is anticlockwise, False otherwise.
    :return: A list of points representing the y-monotone hull.

    Examples:
        >>> from .point import Point
        >>> coords = [(-10, 50), (-40, 40), (-60, -40), (-20, -50),
        ...           (90, -2), (60, 10), (50, 20), (10, 40), (80, 60)]
        >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
        >>> hull = rpolygon_make_ymonotone_hull(S, True)
        >>> rpolygon_is_ymonotone(hull)
        True
    """
    return rpolygon_make_monotone_hull(
        lst, is_anticlockwise, lambda p: (p.ycoord, p.xcoord)
    )


def rpolygon_make_convex_hull(pointset: PointSet, is_anticlockwise: bool) -> PointSet:
    """
    Create the convex hull of a rectilinear polygon.

    :param pointset: A list of points representing the vertices of the polygon.
    :param is_anticlockwise: True if the polygon is anticlockwise, False otherwise.
    :return: A list of points representing the convex hull.

    Examples:
        >>> from .point import Point
        >>> coords = [(-10, 50), (-40, 40), (-60, -40), (-20, -50),
        ...           (90, -2), (60, 10), (50, 20), (10, 40), (80, 60)]
        >>> S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
        >>> hull = rpolygon_make_convex_hull(S, True)
        >>> rpolygon_is_xmonotone(hull) and rpolygon_is_ymonotone(hull)
        True
    """
    S = rpolygon_make_xmonotone_hull(pointset, is_anticlockwise)
    return rpolygon_make_ymonotone_hull(S, is_anticlockwise)
