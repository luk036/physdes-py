import pytest
from lds_gen.ilds import Halton

from physdes.point import Point
from physdes.rpolygon import (
    RPolygon,
    canonicalize,
    create_mono_rpolygon,
    create_test_rpolygon,
    create_xmono_rpolygon,
    create_ymono_rpolygon,
    is_canonical,
    point_in_rpolygon,
    rpolygon_is_convex,
    rpolygon_is_monotone,
    rpolygon_is_xmonotone,
    rpolygon_is_ymonotone,
    rpolygon_make_monotone_hull,
    rpolygon_make_xmonotone_hull,
    rpolygon_make_ymonotone_hull,
)
from physdes.vector2 import Vector2
from tests.conftest import get_circle_svg_elements, get_polygon_svg_elements


def test_rpolygon() -> None:
    coords = [
        (-2, 2),
        (0, -1),
        (-5, 1),
        (-2, 4),
        (0, -4),
        (-4, 3),
        (-6, -2),
        (5, 1),
        (2, 2),
        (3, -3),
        (-3, -4),
        (1, 4),
    ]
    S, is_cw = create_ymono_rpolygon(
        [Point(xcoord, ycoord) for xcoord, ycoord in coords]
    )
    assert is_canonical(canonicalize(S))
    for p1, p2 in zip(S, S[1:] + [S[0]]):
        print(f"{p1.xcoord}, {p1.ycoord} {p2.xcoord}, {p1.ycoord})", end=" ")
    P = RPolygon.from_pointset(S)
    assert not is_cw
    assert P.is_anticlockwise()
    assert P.signed_area > 0

    Q = RPolygon.from_pointset(S)
    Q += Vector2(4, 5)
    Q -= Vector2(4, 5)
    assert Q == P


def test_rpolygon2() -> None:
    hgen = Halton([3, 2], [7, 11])
    coords = [hgen.pop() for _ in range(40)]
    S, is_cw = create_ymono_rpolygon(
        [Point(xcoord, ycoord) for xcoord, ycoord in coords]
    )
    assert rpolygon_is_ymonotone(S)
    assert not rpolygon_is_xmonotone(S)
    assert not rpolygon_is_convex(S)
    assert is_canonical(canonicalize(S))

    for p1, p2 in zip(S, S[1:] + [S[0]]):
        print(f"{p1.xcoord},{p1.ycoord} {p2.xcoord},{p1.ycoord}", end=" ")
    P = RPolygon.from_pointset(S)
    assert P.signed_area < 0

    assert is_cw
    assert not P.is_anticlockwise()


def test_rpolygon3() -> None:
    coords = [
        (-2, 2),
        (0, -1),
        (-5, 1),
        (-2, 4),
        (0, -4),
        (-4, 3),
        (-6, -2),
        (5, 1),
        (2, 2),
        (3, -3),
        (-3, -4),
        (1, 4),
    ]
    S, is_anticw = create_xmono_rpolygon(
        [Point(xcoord, ycoord) for xcoord, ycoord in coords]
    )
    assert is_canonical(canonicalize(S))
    assert rpolygon_is_xmonotone(S)
    assert not rpolygon_is_ymonotone(S)
    assert not rpolygon_is_convex(S)

    for p1, p2 in zip(S, S[1:] + [S[0]]):
        print(f"{p1.xcoord},{p1.ycoord} {p2.xcoord},{p1.ycoord}", end=" ")
    P = RPolygon.from_pointset(S)
    assert is_anticw
    assert P.is_anticlockwise()


def test_rpolygon4() -> None:
    hgen = Halton([3, 2], [7, 11])
    coords = [hgen.pop() for _ in range(20)]
    S, is_anticw = create_xmono_rpolygon(
        [Point(xcoord, ycoord) for xcoord, ycoord in coords]
    )
    p0 = S[-1]
    for p1 in S:
        print(f"{p0.xcoord},{p0.ycoord} {p1.xcoord},{p0.ycoord}", end=" ")
        p0 = p1
    P = RPolygon.from_pointset(S)
    assert not is_anticw
    assert not P.is_anticlockwise()
    assert is_canonical(canonicalize(S))


def test_rpolygon5() -> None:
    hgen = Halton([3, 2], [7, 11])
    coords = [hgen.pop() for _ in range(50)]
    S = create_test_rpolygon([Point(xcoord, ycoord) for xcoord, ycoord in coords])
    assert is_canonical(S)

    qx, qy = hgen.pop()

    svg_parts = []
    svg_parts.append('<svg viewBox="0 0 2187 2048" xmlns="http://www.w3.org/2000/svg">')
    svg_parts.append(
        get_polygon_svg_elements(
            S, fill_color="#88C0D0", stroke_color="black", opacity=1.0
        )
    )
    svg_parts.append(get_circle_svg_elements(S, circle_radius=10))
    svg_parts.append(f'  <circle cx="{qx}" cy="{qy}" r="10" fill="#BF616A" />')
    svg_parts.append("</svg>")

    print("\n".join(svg_parts))

    P = RPolygon.from_pointset(S)
    assert P.signed_area == -2176416
    assert not P.is_anticlockwise()
    assert point_in_rpolygon(S, Point(qx, qy))


def test_rpolygon_eq_different_type() -> None:
    coords = [(0, 0), (0, 1), (1, 1), (1, 0)]
    points = [Point(x, y) for x, y in coords]
    rpolygon = RPolygon.from_pointset(points)
    assert (rpolygon == 1) is False


def test_is_anticlockwise_less_than_2_points() -> None:
    with pytest.raises(ValueError):
        coords = [(0, 0)]
        points = [Point(x, y) for x, y in coords]
        rpolygon = RPolygon.from_pointset(points)
        rpolygon.is_anticlockwise()


def test_create_test_rpolygon_vec_lt_0() -> None:
    coords = [(0, 10), (10, 0), (5, 6)]
    points = [Point(x, y) for x, y in coords]
    create_test_rpolygon(points)


def test_rpolygon_is_monotone_small_list() -> None:
    coords = [(0, 0), (1, 1)]
    points = [Point(x, y) for x, y in coords]
    assert rpolygon_is_monotone(points, lambda p: (p.xcoord, p.ycoord)) is True


def test_rpolygon_is_monotone_break() -> None:
    coords = [(0, 0), (3, 1), (1, 2), (2, 3)]
    points = [Point(x, y) for x, y in coords]
    assert rpolygon_is_monotone(points, lambda p: (p.xcoord, p.ycoord)) is False


def test_rpolygon_make_xmonotone_hull() -> None:
    coords = [
        (-10, 50),
        (-40, 40),
        (-60, -40),
        (-20, -50),
        (90, -2),
        (60, 10),
        (50, 20),
        (10, 40),
        (80, 60),
    ]
    S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
    assert not rpolygon_is_xmonotone(S)

    svg_parts = []
    svg_parts.append(
        '<svg viewBox="-100 -100 200 200" xmlns="http://www.w3.org/2000/svg">'
    )
    svg_parts.append(
        get_polygon_svg_elements(
            S, fill_color="#88C0D0", stroke_color="black", opacity=0.5
        )
    )
    svg_parts.append(get_circle_svg_elements(S, circle_radius=1, fill_color="black"))

    C = rpolygon_make_xmonotone_hull(S, True)
    svg_parts.append(
        get_polygon_svg_elements(
            C, fill_color="#D088C0", stroke_color="black", opacity=0.3
        )
    )
    svg_parts.append("</svg>")
    print("\n".join(svg_parts))

    assert rpolygon_is_xmonotone(C)
    assert is_canonical(C)


def test_rpolygon_make_ymonotone_hull() -> None:
    coords = [
        (90, -10),
        (40, -40),
        (-40, -60),
        (-50, -20),
        (-20, 90),
        (10, 60),
        (20, 50),
        (30, 10),
        (60, 80),
    ]
    S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
    assert not rpolygon_is_ymonotone(S)

    svg_parts = []
    svg_parts.append(
        '<svg viewBox="-100 -100 200 200" xmlns="http://www.w3.org/2000/svg">'
    )
    svg_parts.append(
        get_polygon_svg_elements(
            S, fill_color="#88C0D0", stroke_color="black", opacity=0.5
        )
    )
    svg_parts.append(get_circle_svg_elements(S, circle_radius=1, fill_color="black"))

    C = rpolygon_make_ymonotone_hull(S, False)
    svg_parts.append(
        get_polygon_svg_elements(
            C, fill_color="#D088C0", stroke_color="black", opacity=0.3
        )
    )
    svg_parts.append("</svg>")
    print("\n".join(svg_parts))

    assert rpolygon_is_ymonotone(C)
    assert is_canonical(C)


def test_rpolygon_make_convex_hull() -> None:
    hgen = Halton([3, 2], [7, 11])
    coords = [hgen.pop() for _ in range(100)]
    S, is_anticlockwise = create_xmono_rpolygon(
        [Point(xcoord, ycoord) for xcoord, ycoord in coords]
    )
    assert rpolygon_is_xmonotone(S)
    assert not is_anticlockwise

    svg_parts = []
    svg_parts.append('<svg viewBox="0 0 2187 2048" xmlns="http://www.w3.org/2000/svg">')
    svg_parts.append(
        get_polygon_svg_elements(
            S, fill_color="#88C0D0", stroke_color="black", opacity=0.5
        )
    )
    svg_parts.append(get_circle_svg_elements(S, circle_radius=10, fill_color="black"))

    C = rpolygon_make_ymonotone_hull(S, is_anticlockwise)
    svg_parts.append(
        get_polygon_svg_elements(
            C, fill_color="#D088C0", stroke_color="black", opacity=0.3
        )
    )
    svg_parts.append("</svg>")
    print("\n".join(svg_parts))
    assert rpolygon_is_convex(C)
    assert is_canonical(C)


def test_create_mono_rpolygon_is_direction_template() -> None:
    """The x/y creators are thin wrappers over the x-direction template."""
    coords = [
        (-2, 2),
        (0, -1),
        (-5, 1),
        (-2, 4),
        (0, -4),
        (-4, 3),
        (-6, -2),
        (5, 1),
        (2, 2),
        (3, -3),
        (-3, -3),
        (3, 3),
        (-3, -4),
        (1, 4),
    ]
    S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
    assert create_xmono_rpolygon(S) == create_mono_rpolygon(
        S, lambda pt: (pt.xcoord, pt.ycoord), lambda a, b: a < b
    )
    assert create_ymono_rpolygon(S) == create_mono_rpolygon(
        S, lambda pt: (pt.ycoord, pt.xcoord), lambda a, b: a > b
    )


def test_rpolygon_is_monotone_is_direction_template() -> None:
    """The x/y monotone checks are thin wrappers over the direction template."""
    coords = [(-2, 2), (0, -1), (-5, 1), (-2, 4), (0, -4), (-4, 3)]
    S = [Point(xcoord, ycoord) for xcoord, ycoord in coords]
    assert rpolygon_is_xmonotone(S) == rpolygon_is_monotone(
        S, lambda pt: (pt.xcoord, pt.ycoord)
    )
    assert rpolygon_is_ymonotone(S) == rpolygon_is_monotone(
        S, lambda pt: (pt.ycoord, pt.xcoord)
    )


def test_rpolygon_make_monotone_hull_is_direction_template() -> None:
    """The x/y hulls are thin wrappers over the direction template."""
    full = [
        Point(0, 0),
        Point(3, 0),
        Point(3, 3),
        Point(2, 3),
        Point(2, 1),
        Point(1, 1),
        Point(1, 3),
        Point(0, 3),
    ]
    S = full[::2]
    assert rpolygon_make_xmonotone_hull(S, True) == rpolygon_make_monotone_hull(
        S, True, lambda pt: (pt.xcoord, pt.ycoord)
    )
    assert rpolygon_make_ymonotone_hull(S, True) == rpolygon_make_monotone_hull(
        S, True, lambda pt: (pt.ycoord, pt.xcoord)
    )
