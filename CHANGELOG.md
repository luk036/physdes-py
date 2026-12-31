# Changelog

## Unreleased

### Bug Fixes
- `rpolygon_cut_convex` and `rpolygon_cut_explicit` now cut from a notch to the first boundary point along an interior ray, including implicit corners. Both accept x-first even-index points. (#5)

## Version 0.10 (2026-11-20)

### Features
- **Spikes in canonical form**: `RPolygon` canonical form now permits spikes, and a public `canonicalize` helper was added. (#dc3dcda)
- **Even-index predicate and hull cleanup**: Added the canonical even-index predicate with hull cleanup. (#8d80a1f)
- **Revised rpolygon decomposition**: Updated the decomposition pipeline and added literature-driven tests. (#0ce5cb5)

### Performance
- **True linear-time DME median selection**: `_build_merging_tree` found the partition median with `sorted(keys)[count // 2]`, making the recursion `O(n log²n)`. It now uses a median-of-medians `_select_kth` helper, restoring the `O(n log n)` construction the Rust/C++ ports achieve; the resulting tree stays bit-identical.
- **Cheaper Steiner-forest scans**: `steiner_forest_grid` caches every node's component root once per outer iteration (instead of calling `find` per edge, twice) and retires edges that become internal to a merged component, using small-to-large component member lists so the two per-iteration scans shrink as unions proceed. Output is bit-identical (verified against a differential corpus). The plain heap/event-clock reformulation was rejected because lazy `paid` materialisation changes float rounding and can flip choices.
- **Pruned global-router insertion search**: `GlobalRoutingTree._find_insertion_point` now maintains per-node subtree bounding boxes and prunes the depth-first scan with a path-length bound and a bounding-box lower bound once a valid candidate has been found (~5× on the query for an 800-terminal tree). DFS order and all arithmetic are unchanged, so the result is bit-identical.
- **Scale-sweep benchmarks**: `test_benchmarks.py` now parametrizes the DME and Steiner-forest benchmarks over input size, exposing the asymptotic growth curves that the fixed-size micro-benchmarks could not.

### Bug Fixes
- **Stale complexity claim**: Corrected the `_build_merging_tree` docstring and the 0.7 changelog entry, which claimed `sorted()` had been replaced by median selection when the implementation still sorted each partition.
- **`rpolygon_cut_explicit` infinite recursion**: The explicit decomposer's concave-vertex hook omitted the direction-reversal guard used by the convex variant, so concave polygons (such as a clockwise L-shape) drove the recursion unboundedly or produced degenerate pieces. Added the guard and replaced the skipped placeholder test with a real regression test.
- **Stale `ManhattanArc3D` "(Not working)" docstring**: The class is functional (all 14 doctests pass); the label was outdated.
- **Removed `tests/run_failing_tests.py`**: It pointed at `tests/test_geometric_hypothesis.py`, which does not exist.
- **Degenerate 2-node convex-cut piece**: When the cut point duplicates `v_min`, the existing 2-node piece is reused instead of appending a duplicate, keeping the remainder canonical and fixing the non-convex leftover for the shared twelve-point fixture. (#379911e)
- **Convex-cut parity with C++**: Restored the original half-open scan and zero-area filtering, and added the shared even-index fixture test. (#7cc64a9)
- **Flaky scalar-additivity Hypothesis test**: The fixed `1e-12` tolerance failed when nearly equal scalars cancel; it now scales with the operand magnitudes. (#bfc93c4)

### Refactoring
- **Raw convex-cut pieces**: `rpolygon_cut` now returns the raw recursion pieces instead of dropping zero-area entries, and the unused `even_index_signed_area` helper was removed. (#a16ef74)

### Testing & Code Quality
- **Keepout tests without `icecream`**: Replaced the `ic()` debug prints in the 3D router keepout tests with SVG/terminal/parent assertions. (#b2253c8)
- **Benchmarks**: Added size-sweep benchmarks for the DME and Steiner forest. (#c685f69)

### Build & CI
- **pytest-benchmark 5.3.1**: Requires `pytest-benchmark>=5.3.1` for pytest 9 compatibility, installs the PyPI wheel (the conda-forge build needs Python >=3.11) in the Python 3.10 environment, and drops the redundant conda pytest install. (#d6dd2c0, #071760f, #7b74e57)

### Documentation
- **rpolygon papers and talks**: Added and revised the rpolygon creation/decomposition paper, the linear-time DME talk, and the physical-design paper/Beamer deck, with regenerated figures. (#d91c392, #e8d1330, #d073ac4, #9b85653, #d2de2a3)
- **Canonical-form and decomposition figures**: Added the convex-decomposition, twelve-point, and generated polygon figures. (#825f30c, #28597b2, #8e4841c)
- **rpolygon even-index representation**: Documented the canonical representation. (#01df58e)

## Version 0.9 (2026-10-09)

### Performance
- **Hot-path allocation & debug-I/O cuts**: `manhattan_arc` drops live `ic()` calls from the DME embedding path (and removes `icecream` from the runtime deps); `congestion_map` guards its demo behind `__main__`; `steiner_forest_grid` uses an iterative `UnionFind.find`, hoists finds 4→2 per edge, indexes `paid` by edge, and replaces O(|F|²) reverse-delete with union-of-paths pruning (~1.7×); `routing_tree` gets a scalar 2D fast path in `_find_insertion_point` and list-join `get_tree_structure` (~4× insertion); `dme_algorithm` precomputes keys and does a single-pass stable partition in `_build_merging_tree` (1.2–1.5×). Output-identical, verified by differential tests. (#10a4e9f)

### Bug Fixes
- **Unbounded wirelength sentinel**: `insert_terminal_with_steiner` previously ignored the tree's `worst_wirelength` by passing a literal `10**12`; the default is now `float('inf')` and Steiner insertion passes it through, so the unconstrained variant honors any caller-set bound. (#0947827)

### Testing & Code Quality
- **Temp-cwd isolation for tests**: Added an autouse `_isolate_cwd` fixture so visualization tests' relative-path SVG writes land in pytest's temporary directory instead of the repository root. (#409d422)
- **New benchmarks**: Added `test_benchmarks.py` (5 benchmarks). (#10a4e9f)

### Code Cleanup
- **SVG EOF newlines**: Added trailing newlines to the example SVGs and formatted the sources. (#0c698e0)

### Build & CI
- **Dropped `icecream` runtime dep**: Removed it from `setup.cfg` and `requirements/default.txt`. (#10a4e9f)

## Version 0.8 (2026-09-04)

### Features
- **Builder pattern for ClockTreeVisualizer**: Added fluent `ClockTreeVisualizerBuilder` (`builder().margin(..).node_radius(..)...build()`) mirroring the C++/Rust siblings; `create_interactive_svg` and `create_comparison_visualization` now use it. (#311848a)

### Refactoring
- **Template Method in rpolygon cut decomposition**: Collapsed the duplicated convex/explicit recursive decomposers into one `rpolygon_cut_recur` Template Method plus shared `rpolygon_cut_impl`; public entry points unchanged. (#3666c82)
- **Factory Method in global routing tree**: Concentrated 5 duplicated ID-generation/registration sites behind a single `_create_node` factory, preserving the `insert_node_on_branch` ValueError contract and ordering constraints. (#2e03732)
- **Module-level logging**: Replaced `skeleton._logger` with standard module-level `logging`. (#6c863fd)

### Testing & Code Quality
- **Builder tests**: Added tests for builder output, default-equivalence and fluent reuse, plus a doctest on the builder class. (#311848a)
- **mypy fixes**: Resolved None checks and type annotations. (#2a5f7b2)

### Code Cleanup
- **Removed AI slop**: Stripped boilerplate from docstrings and comments. (#587ad95)
- **Deduped route3d legends**: Removed duplicated legend entries in example SVGs. (#678aa21)
- **Stripped empty `entry_points`**: Removed dead section from setup.cfg. (#fd06baf)
- **EOF newlines in example SVGs**: Added trailing newlines to 15 figures and formatted sources. (#23aaf16)

### Build & CI
- **RTD doc build**: Added matplotlib and numpy to `docs/requirements.txt`. (#41cad71)

## Version 0.7 (2026-07-16)

### Performance
- **`__slots__` on core geometry classes**: Added `__slots__` to `Point`, `ManhattanArc`, `Polygon`, `RPolygon`, `TreeNode`, `Sink` — saving ~176 bytes per instance. Most impactful on `Point` which is used everywhere in the codebase. (#64242a6)

### Bug Fixes
- **DME alignment with Rust**: Fixed elongation calculation with `raw_extend_left` to match Rust/C++. (#0267be3)
- **NodeType rename**: Changed `ALL_CAPS` enum values to `PascalCase` to align with Rust naming conventions. (#0267be3)

### Documentation
- **Doc build scripts**: Updated remark and slide build scripts. Updated example plot scripts for RPolygon, CTS, and global router. (#0a613b3)

### Code Cleanup
- **Removed PyScaffold boilerplate**: Deleted `skeleton.py`/`test_skeleton.py`, removed Python < 3.9 compat, unused mypy ignores, stale files. (#e594991)
