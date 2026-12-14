# AGENTS.md - physdes-py

This file guides agentic coding agents working in the physdes-py repository.

## Build/Lint/Test Commands

### Testing
```bash
# Run all tests
pytest

# Run single test
pytest tests/test_module.py::test_function_name

# Run with coverage (already enabled by default)
pytest --cov physdes --cov-report term-missing

# Run tests in specific directory
pytest tests/test_point.py

# Run with verbose output (default)
pytest -v
```

### Linting/Formatting
```bash
# Run pre-commit hooks (includes isort, black, flake8)
pre-commit run --all-files

# Format code with black
black src/physdes tests/

# Sort imports with isort
isort src/physdes tests/

# Run flake8 linting
flake8 src/physdes tests/
```

### Build
```bash
# Build package
python -m build

# Or using tox
tox -e build
```

### Docs
```bash
# Build documentation
sphinx-build -b html docs/ docs/_build/html
```

## Code Style Guidelines

### Imports
- **Standard library imports first**, then third-party, then project imports
- Use explicit `from typing import` statements:
  ```python
  from typing import Any, Generic, TypeVar, Union, Optional, List, Tuple, Dict, Callable, TYPE_CHECKING
  ```
- Use relative imports for project modules:
  ```python
  from .generic import center, contain, displacement
  from .interval import enlarge, hull
  ```
- For Python version compatibility (supports 3.8+):
  ```python
  if sys.version_info[:2] >= (3, 8):
      from importlib.metadata import PackageNotFoundError, version
  else:
      from importlib_metadata import PackageNotFoundError, version
  ```
- Import debugging tools with `# type: ignore`:
  ```python
  from icecream import ic  # type: ignore
  ```

### Formatting
- **Line length**: 188 characters (configured in setup.cfg)
- **Formatter**: Black (version 23.7.0) with line length 188
- **Import sorter**: isort (version 5.12.0)
- **Linting**: flake8 with these exceptions: `E203, W503` (black-compatible)
- **Line endings**: Mixed line endings fixed automatically via pre-commit

### Type Hints
- **Required**: All functions and methods must have type hints
- **Generic types**: Use `TypeVar` and `Generic` for reusable classes:
  ```python
  T = TypeVar("T", int, float)
  class Interval(Generic[T]):
      def __init__(self, lb: T, ub: T) -> None: ...
  ```
- **Union types**: Use pipe syntax for Python 3.10+, `Union` for older:
  ```python
  def min_dist_with(self, obj: Union["Interval[T]", T]) -> T | int:
  ```
- **Forward references**: Use string quotes for types not yet defined:
  ```python
  def __lt__(self, other: "Point[T1, T2]") -> bool:
  ```
- **Ignore sparingly**: Use `# type: ignore` only when unavoidable (e.g., icecream, mywheel imports)

### Naming Conventions
- **Classes**: `PascalCase` (e.g., `Point`, `Interval`, `Vector2`)
- **Functions/Methods**: `snake_case` (e.g., `hull_with`, `min_dist_with`, `get_center`)
- **Variables**: `snake_case` (e.g., `xcoord`, `ycoord`, `lower_bound`)
- **Constants**: `UPPER_SNAKE_CASE` (less common in this codebase)
- **Properties**: Use `@property` for computed attributes:
  ```python
  @property
  def lb(self) -> T:
      return self._lb
  ```
- **Private attributes**: Prefix with underscore (e.g., `_lb`, `_ub`)

### Operator Overloading
- Implement dunder methods for mathematical operations:
  ```python
  def __add__(self, rhs: Union["Interval[T]", T]) -> "Interval[T]":
  def __iadd__(self, rhs: Union["Interval[T]", T]) -> "Interval[T]":
  def __lt__(self, other: Union["Interval[T]", T]) -> bool:
  ```
- Return `NotImplemented` for unsupported type comparisons:
  ```python
  def __eq__(self, other: object) -> bool:
      if not isinstance(other, Point):
          return NotImplemented
      return (self.xcoord, self.ycoord) == (other.xcoord, other.ycoord)
  ```

### Documentation
- **Docstrings required** for all public classes and methods
- **Style**: Google-style or similar (examples show detailed parameter descriptions)
- **Include**: Parameters, return types, and examples:
  ```python
  def hull_with(self, other: "Point[T1, T2]") -> "Point[Any, Any]":
      """
      The `hull_with` function takes another object and returns a new object
      with the hull of the x and y coordinates of both objects.

      :param other: The `other` parameter is an object of the same type as `self`.
      :return: an instance of the same class as `self`.
      """
  ```
- **Examples**: Use doctest format when appropriate:
  ```python
  Examples:
      >>> a = Point(3, 5)
      >>> print(a.hull_with(b))
      ([3, 5], [4, 6])
  ```
- **ASCII art**: Use `svgbob` for geometric diagrams:
  ```python
  .. svgbob::
     :align: center

      .-----------.------.
      | self      |      |
      '-----------'      |
  ```

### Error Handling
- **Minimal explicit error handling** - rely on Python's natural exceptions
- **Use assertions** for preconditions:
  ```python
  assert lhs == rhs
  ```
- **Return invalid objects** when appropriate (e.g., `Interval` with `lb > ub`):
  ```python
  def is_invalid(self) -> bool:
      return self.lb > self.ub
  ```
- Avoid empty catch blocks (`except: pass`)

### Testing
- **Framework**: pytest with doctest support enabled
- **Coverage**: Required (--cov physdes --cov-report term-missing)
- **Property-based testing**: Use hypothesis for complex algorithms
- **Test naming**: `test_` prefix with descriptive names:
  ```python
  def test_point() -> None:
  def test_displacement() -> None:
  def test_hull() -> None:
  ```
- **Assertions**: Use plain `assert` statements
- **Fixtures**: Use `conftest.py` for shared test data (random point generation)

### Code Organization
- **Structure**: `src/physdes/` for source, `tests/` for tests
- **Namespace package**: Use `__init__.py` for version info
- **Separation of concerns**: Core algorithms in dedicated modules (e.g., `dme_algorithm.py`, `global_router.py`)
- **Utility functions**: Generic operations in `generic.py` that work with multiple types via `hasattr()` checks:
  ```python
  def overlap(lhs: Any, rhs: Any) -> bool:
      if hasattr(lhs, "overlaps"):
          result = lhs.overlaps(rhs)
      elif hasattr(rhs, "overlaps"):
          result = rhs.overlaps(lhs)
      else:  # assume scalar
          result = lhs == rhs
      return bool(result)
  ```

### Pre-commit Hooks
- **Required**: All code must pass pre-commit checks before committing
- **Hooks configured**:
  - `trailing-whitespace`
  - `check-added-large-files`
  - `check-ast`
  - `check-merge-conflict`
  - `isort`
  - `black`
  - `flake8`

### Development Guidelines
- **Python version**: Support 3.8+ (based on version checks in `__init__.py`)
- **Dependencies**: Minimal external deps (mywheel, icecream, lds_gen for testing)
- **Backward compatibility**: Use conditional imports for Python < 3.9
- **Documentation**: Docstrings with parameter descriptions and examples
- **Type safety**: Use type hints throughout, avoid `as any` or `@ts-ignore` equivalent

### Rectilinear Direction Templates

Whenever a rectilinear operation has an x-direction variant and a y-direction
variant, implement it **once** as a shared template whose model is the
x-direction, then expose `*_x*` / `*_y*` wrappers that only supply the direction
key (and, where needed, the comparator). Never duplicate the x and y bodies.

Existing pairs that follow this rule:

| Template | x wrapper | y wrapper |
| --- | --- | --- |
| `create_mono_rpolygon` | `create_xmono_rpolygon` | `create_ymono_rpolygon` |
| `rpolygon_is_monotone` | `rpolygon_is_xmonotone` | `rpolygon_is_ymonotone` |
| `rpolygon_make_monotone_hull` | `rpolygon_make_xmonotone_hull` | `rpolygon_make_ymonotone_hull` |
| `create_mono_polygon` | `create_xmono_polygon` | `create_ymono_polygon` |
| `polygon_is_monotone` | `polygon_is_xmonotone` | `polygon_is_ymonotone` |

The x-direction is the model: template docstring examples use the x key, and
the x wrapper is defined before the y wrapper.

**Exception — tiny bodies.** If the shared body would be only one or two lines,
duplicating the x and y terms is usually simpler and clearer. The rule targets
non-trivial algorithms, not a single arithmetic expression or accessor.

```python
def create_mono_rpolygon(lst, dir, cmp):
    ...  # single implementation, x-direction is the model


def create_xmono_rpolygon(lst):
    return create_mono_rpolygon(
        lst, lambda pt: (pt.xcoord, pt.ycoord), lambda a, b: a < b
    )


def create_ymono_rpolygon(lst):
    return create_mono_rpolygon(
        lst, lambda pt: (pt.ycoord, pt.xcoord), lambda a, b: a > b
    )
```

Regression tests in `tests/test_rpolygon.py` and `tests/test_polygon.py`
assert that each wrapper matches its template for the documented direction.

### Example Class Template
```python
from typing import Any, Generic, TypeVar, Union

T = TypeVar("T", int, float)


class ClassName(Generic[T]):
    """
    Brief description of the class.

    This code defines...
    """

    __slots__ = ("_attr1", "_attr2")

    def __init__(self, attr1: T, attr2: T) -> None:
        """
        Initialize the object.

        :param attr1: Description of attr1
        :param attr2: Description of attr2
        """
        self._attr1: T = attr1
        self._attr2: T = attr2

    @property
    def attr1(self) -> T:
        """Return attr1 value."""
        return self._attr1

    def method_name(self, other: Any) -> Any:
        """
        Method description.

        :param other: Description of parameter
        :return: Description of return value
        """
        # Implementation
        pass
```

## Key Project Context

physdes-py implements VLSI physical design algorithms:
- **Rectilinear polygons**: 2D/3D geometric operations
- **Clock tree synthesis**: DME (Deferred Merge Embedding) algorithm
- **Global routing**: Multiple strategies with constraints
- **Steiner forests**: Grid-based routing algorithms
- **Key dependencies**: `mywheel` (dllist), `lds_gen` (Halton sequences), `icecream` (debugging)

### RPolygon Even-Index Representation

The canonical point-sequence representation of a rectilinear polygon is the
**even-index representation**, not a full vertex list.

The `RPolygon` class is a separate explicit representation. It stores
`origin + edge vectors`; `RPolygon.from_pointset` treats the input as a full
vertex list.

#### Canonical encoding

Start from a simple rectilinear polygon with `n` corner vertices (remove
collinear vertices first). Rotate the full vertex list so that its first edge
is horizontal. Store every other vertex:

```python
S[i] = full[(start + 2 * i) % n]  # i = 0 .. n // 2 - 1
```

The omitted vertex between two stored vertices is recovered by moving
**x first, then y**:

```text
S[i]   = (x0, y0)
S[i+1] = (x1, y1)
implicit vertex = (x1, y0)
```

Therefore the full boundary is:

```text
S0, (S1.x, S0.y), S1, (S2.x, S1.y), S2, ...
```

Example:

```python
stored = [(0, 0), (3, 3), (2, 1), (1, 3)]
full = [(0, 0), (3, 0), (3, 3), (2, 3), (2, 1), (1, 1), (1, 3), (0, 3)]
```

Do **not** use the y-first form `(x0, y1)`; that reconstructs a different
polygon.

#### Invariants

- The list has at least **2** stored points.
- Consecutive stored points differ in **both** `x` and `y`. If they share an
  axis, the list is not a canonical even-index representation.
- The stored order follows the boundary order; do not reverse it.
- Start on a vertex whose outgoing edge is horizontal. Starting on a vertical
  edge makes the x-first rule reconstruct a different polygon.
- A rectangle is stored as **2** opposite corners. A 2-point representation
  whose points share `x` or `y` is invalid, not a thin rectangle.
- A monotone/L-shaped (orthogonally convex) polygon is stored as **3** points.
- More stored points describe a larger orthogonally convex polygon.
- The full boundary is reconstructed on demand; it is not the stored form.

#### Representation forms

- 2 stored points: rectangle, stored as opposite corners.
- 3 stored points: L-shaped / orthogonally convex polygon.
- More stored points: larger orthogonally convex polygon.
- A 2-point or 3-point representation is valid, not degenerate.

#### Deriving test fixtures

Build fixtures from the canonical full vertex list for every RPolygon test. Do
not hand-write stored points or pass a raw full boundary.

```python
full = [
    Point(0, 0), Point(3, 0), Point(3, 3), Point(2, 3),
    Point(2, 1), Point(1, 1), Point(1, 3), Point(0, 3),
]

# full[0] -> full[1] is horizontal, so start = 0
stored = full[::2]
# [Point(0, 0), Point(3, 3), Point(2, 1), Point(1, 3)]
```

If the full list starts with a vertical edge, rotate it until the first edge is
horizontal before taking every other vertex. `create_test_rpolygon` returns a
full boundary; convert its output with the same procedure before using it as an
even-index fixture.
