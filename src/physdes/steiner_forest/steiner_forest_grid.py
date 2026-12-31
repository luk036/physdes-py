"""
Steiner-forest construction on grid graphs using a primal-dual approximation.

Provides ``UnionFind`` (disjoint-set) and ``steiner_forest_grid`` which grows
paths from active terminal components until all required pairs are connected,
then prunes redundant edges via reverse delete.
"""

import collections
from heapq import heappop, heappush
from typing import Dict, List, Set, Tuple


class UnionFind:
    """
    A Union-Find (Disjoint Set Union) data structure with path compression and union by rank.

    This implementation supports efficient union and find operations for managing
    connected components, commonly used in graph algorithms like Kruskal's MST.

    Examples:
        >>> uf = UnionFind(10)
        >>> uf.union(1, 2)
        True
        >>> uf.union(2, 3)
        True
        >>> uf.find(1) == uf.find(3)
        True
        >>> uf.union(1, 3)
        False
    """

    def __init__(self, size: int):
        """
        Initialize the Union-Find structure.

        :param size: The number of elements in the set.
        :type size: int
        """
        self.parent: List[int] = list(range(size))
        self.rank: List[int] = [0] * size

    def find(self, idx: int) -> int:
        """
        Find the representative (root) of the set containing idx.

        Uses iterative path compression to flatten the tree structure for
        faster future lookups.

        :param idx: The index to find.
        :type idx: int
        :return: The representative (root) of the set.
        :rtype: int
        """
        parent = self.parent
        root = idx
        while parent[root] != root:
            root = parent[root]
        while parent[idx] != root:
            parent[idx], idx = root, parent[idx]
        return root

    def union(self, idx1: int, idx2: int) -> bool:
        """
        Unite the sets containing idx1 and idx2.

        Uses union by rank to keep the tree balanced.

        :param idx1: First index.
        :type idx1: int
        :param idx2: Second index.
        :type idx2: int
        :return: True if a union was performed, False if already in same set.
        :rtype: bool
        """
        pp = self.find(idx1)
        pq = self.find(idx2)
        if pp == pq:
            return False
        if self.rank[pp] < self.rank[pq]:
            self.parent[pp] = pq
        elif self.rank[pp] > self.rank[pq]:
            self.parent[pq] = pp
        else:
            self.parent[pq] = pp
            self.rank[pp] += 1
        return True


def steiner_forest_grid(
    height: int, width: int, pairs: List[Tuple[Tuple[int, int], Tuple[int, int]]]
) -> Tuple[List[Tuple[int, int, float]], float, Set[int], Set[int], Set[int]]:
    """
    Computes an approximate Steiner forest on a grid graph.

    The algorithm is based on the primal-dual approach for the Steiner
    network problem. It iteratively pays for edges until all terminal
    pairs are connected.

    The following diagram illustrates the concept of a Steiner tree,
    where 'o' represents terminals and '*' represents Steiner points.

    .. svgbob::

         +--.----------o
         |   `.        |
         |     `.      |
         |       `.    |
         o---------`---+

    In our case, we are looking for a Steiner forest, which is a collection
    of Steiner trees connecting specified pairs of terminals.

    .. svgbob::

          Grid               Steiner Forest
        .---.---.---.        .---.---.---.
        | S |   | T |        | S o---*---o T |
        '---'---'---'        '---'---|---'---'
        |   |   |   |        |   |   |   |
        '---'---'---'        '---'---'---'---'
        | S |   | T |        | S o---*---o T |
        '---'---'---'        '---'---'---'---'

    The algorithm works by "growing" paths from terminals. Each active
    component (a connected component containing at least one terminal
    that needs to be connected to a terminal in another component)
    contributes to the cost of edges on its boundary. If several edges
    become tight together, the earliest in grid order is chosen first
    (row by row, horizontal before vertical at each node).

    .. svgbob::

                +--<---o
                |
                *-------->---o
                |
         o--->--+

    When the cost paid for an edge equals its weight, the edge is
    added to the forest.

    .. svgbob::

                     +-o
                     |
                     v       o
                     |       |
         o---<-------*--->---+

    The following diagrams illustrate the concept in 3D as well.

    .. svgbob::

        +z
          ^
          |
          |
          +-----> +x
         /
        v
      +y

    .. svgbob::

                              +
                             /|           b
                            * +----<------o
                           /|
                          + +---------->--------o c
              a           |
              o-----<-----+

    After the growing phase, a reverse-delete step is performed to
    remove redundant edges from the forest.

    >>> h = 2
    >>> w = 2
    >>> pairs = [((0, 0), (1, 1))]
    >>> F_pruned, total_cost, sources, terminals, steiner_nodes = steiner_forest_grid(h, w, pairs)
    >>> sorted(F_pruned)
    [(0, 1, 1.0), (1, 3, 1.0)]
    >>> total_cost
    2.0
    >>> sources
    {0}
    >>> terminals
    {3}
    >>> steiner_nodes
    {1}
    """
    n: int = height * width
    uf: UnionFind = UnionFind(n)
    sources: Set[int] = set()
    terminals: Set[int] = set()
    pair_dict: Dict[int, List[int]] = collections.defaultdict(list)
    # A component is active exactly when some pair has just one endpoint in it.
    # Pair IDs crossing both sides of a merge cancel by symmetric difference.
    pending: Dict[int, Set[int]] = collections.defaultdict(set)
    for pair_idx, ((sx, sy), (tx, ty)) in enumerate(pairs):
        source_idx = sx * width + sy
        target_idx = tx * width + ty
        sources.add(source_idx)
        terminals.add(target_idx)
        pair_dict[source_idx].append(target_idx)
        pair_dict[target_idx].append(source_idx)
        source_root, target_root = uf.find(source_idx), uf.find(target_idx)
        if source_root != target_root:
            pending[source_root].add(pair_idx)
            pending[target_root].add(pair_idx)

    all_term: Set[int] = sources | terminals

    # Generate all possible grid edges: horizontal and vertical
    edges: List[Tuple[int, int, float]] = []
    boundary: Dict[int, Set[int]] = {node: set() for node in range(n)}
    for row_idx in range(height):
        for col_idx in range(width):
            node = row_idx * width + col_idx
            # Horizontal
            if col_idx + 1 < width:
                boundary[node].add(len(edges))
                boundary[node + 1].add(len(edges))
                edges.append((node, node + 1, 1.0))
            # Vertical
            if row_idx + 1 < height:
                boundary[node].add(len(edges))
                boundary[node + width].add(len(edges))
                edges.append((node, node + width, 1.0))

    paid: List[float] = [0.0] * len(edges)
    F: List[Tuple[int, int, float]] = []  # list of (u, v, c) added in order

    # Only boundary edges of active components receive payments. The value is
    # the number of active sides (one or two). Keep fully paid edges in grid
    # order so zero-delta merges don't need another scan.
    frontier: Dict[int, int] = {}
    tight: List[int] = []

    def activate(indices: Set[int]) -> None:
        """Start paying from this side, including previously satisfied components."""
        for idx in indices:
            rate = frontier.get(idx, 0)
            frontier[idx] = rate + 1
            if rate == 0 and paid[idx] == edges[idx][2]:
                heappush(tight, idx)

    for root in pending:
        activate(boundary[root])

    while pending:
        # A queued edge can become internal or lose both active sides.
        while tight and tight[0] not in frontier:
            heappop(tight)
        if tight:
            chosen_idx = heappop(tight)
        else:
            min_delta = float("inf")
            chosen_idx = -1
            for edge_idx, rate in frontier.items():
                cost = edges[edge_idx][2]
                if paid[edge_idx] > cost:
                    continue
                delta = (cost - paid[edge_idx]) / rate
                if delta < min_delta or (delta == min_delta and edge_idx < chosen_idx):
                    min_delta, chosen_idx = delta, edge_idx

            if chosen_idx == -1:
                raise ValueError("Graph is not connected or cannot connect pairs")

            # Preserve the rounding of every payment. Only exact equality
            # gives a zero delta next time, even within the acceptance tolerance.
            for edge_idx, rate in frontier.items():
                cost = edges[edge_idx][2]
                new_paid = paid[edge_idx] + min_delta * rate
                if new_paid > cost + 1e-6:
                    new_paid = cost
                paid[edge_idx] = new_paid
                if new_paid == cost and edge_idx != chosen_idx:
                    heappush(tight, edge_idx)

        node_u, node_v, cost = edges[chosen_idx]
        if paid[chosen_idx] < cost - 1e-6:
            continue
        F.append(edges[chosen_idx])
        ru, rv = uf.find(node_u), uf.find(node_v)
        uf.union(node_u, node_v)
        merged_root = uf.find(node_u)

        left, right = boundary.pop(ru), boundary.pop(rv)
        pairs_u, pairs_v = pending.pop(ru, set()), pending.pop(rv, set())
        # Absorbing an inactive component makes its external edges active.
        # Shared edges become internal regardless of which sides were active.
        if not pairs_u:
            activate(left)
        elif not pairs_v:
            activate(right)
        if len(left) < len(right):
            left, right = right, left
        for edge_idx in left & right:
            del frontier[edge_idx]
        left.symmetric_difference_update(right)
        boundary[merged_root] = left

        if len(pairs_u) < len(pairs_v):
            pairs_u, pairs_v = pairs_v, pairs_u
        pairs_u.symmetric_difference_update(pairs_v)
        if pairs_u:
            pending[merged_root] = pairs_u
        else:
            # The merged component has satisfied all its pairs. Its neighbours
            # may still contribute to the same edges.
            for edge_idx in left:
                if frontier[edge_idx] == 1:
                    del frontier[edge_idx]
                else:
                    frontier[edge_idx] -= 1

    # ``F`` is a forest: every added edge merges two distinct components. The
    # minimal sub-forest preserving all required pair connections is therefore
    # the union of the unique paths between each pair, so mark those paths
    # directly instead of running O(|F|^2) reverse-delete passes that rebuild a
    # UnionFind per candidate edge.
    adjacency: Dict[int, List[Tuple[int, int]]] = collections.defaultdict(list)
    for edge_idx, (node_u, node_v, _cost) in enumerate(F):
        adjacency[node_u].append((node_v, edge_idx))
        adjacency[node_v].append((node_u, edge_idx))

    needed: List[bool] = [False] * len(F)
    for source in sources:
        parent_edge: Dict[int, int] = {}
        parent_node: Dict[int, int] = {}
        visited: Set[int] = {source}
        stack: List[int] = [source]
        while stack:
            node = stack.pop()
            for neighbor, edge_idx in adjacency[node]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    parent_edge[neighbor] = edge_idx
                    parent_node[neighbor] = node
                    stack.append(neighbor)
        for target in pair_dict[source]:
            current = target
            while current != source:
                edge_idx = parent_edge[current]
                needed[edge_idx] = True
                current = parent_node[current]

    F_pruned: List[Tuple[int, int, float]] = [
        edge for edge_idx, edge in enumerate(F) if needed[edge_idx]
    ]

    total_cost: float = sum(cost for _, _, cost in F_pruned)

    used_nodes: Set[int] = set()
    for node_u, node_v, _ in F_pruned:
        used_nodes.add(node_u)
        used_nodes.add(node_v)
    steiner_nodes: Set[int] = used_nodes - all_term

    return F_pruned, total_cost, sources, terminals, steiner_nodes


def generate_svg(
    height: int,
    width: int,
    F_pruned: List[Tuple[int, int, float]],
    sources: Set[int],
    terminals: Set[int],
    steiner_nodes: Set[int],
    cell_size: int,
    margin: int,
    filename: str,
) -> None:
    """
    Generate an SVG visualization of a Steiner forest on a grid.

    This function creates an SVG image showing the grid with nodes (sources in red,
    terminals in green, Steiner nodes in blue) and selected edges highlighted.

    :param height: Grid height.
    :type height: int
    :param width: Grid width.
    :type width: int
    :param F_pruned: List of edges in the Steiner forest as (u, v, cost) tuples.
    :type F_pruned: List[Tuple[int, int, float]]
    :param sources: Set of source node indices.
    :type sources: Set[int]
    :param terminals: Set of terminal node indices.
    :type terminals: Set[int]
    :param steiner_nodes: Set of Steiner node indices.
    :type steiner_nodes: Set[int]
    :param cell_size: Size of each grid cell in pixels.
    :type cell_size: int
    :param margin: Margin around the grid in pixels.
    :type margin: int
    :param filename: Output SVG filename.
    :type filename: str
    """
    svg_width = width * cell_size + 2 * margin
    svg_height = height * cell_size + 2 * margin
    svg = f'<svg width="{svg_width}" height="{svg_height}" xmlns="http://www.w3.org/2000/svg">'

    # Grid lines horizontal
    for row_idx in range(height + 1):
        y_pos = margin + row_idx * cell_size
        svg += f'<line x1="{margin}" y1="{y_pos}" x2="{svg_width - margin}" y2="{y_pos}" stroke="gray" stroke-width="1"/>'

    # Vertical
    for col_idx in range(width + 1):
        x_pos = margin + col_idx * cell_size
        svg += f'<line x1="{x_pos}" y1="{margin}" x2="{x_pos}" y2="{svg_height - margin}" stroke="gray" stroke-width="1"/>'

    # Nodes
    for row_idx in range(height):
        for col_idx in range(width):
            cx = margin + col_idx * cell_size + cell_size / 2
            cy = margin + row_idx * cell_size + cell_size / 2
            node = row_idx * width + col_idx
            if node in sources:
                radius = 10
                fill = "red"
            elif node in terminals:
                radius = 10
                fill = "green"
            elif node in steiner_nodes:
                radius = 7
                fill = "blue"
            else:
                radius = 5
                fill = "black"
            svg += f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="{fill}"/>'
            svg += f'<text x="{cx}" y="{cy + 4}" font-size="10" text-anchor="middle">{node}</text>'

    # Selected edges
    for node_u, node_v, _cost in F_pruned:
        ui, uj = divmod(node_u, width)
        vi, vj = divmod(node_v, width)
        ux = margin + uj * cell_size + cell_size / 2
        uy = margin + ui * cell_size + cell_size / 2
        vx = margin + vj * cell_size + cell_size / 2
        vy = margin + vi * cell_size + cell_size / 2
        svg += f'<line x1="{ux}" y1="{uy}" x2="{vx}" y2="{vy}" stroke="orange" stroke-width="5" opacity="0.5"/>'

    svg += "</svg>"

    # Write to SVG file
    with open(filename, "w") as f:
        f.write(svg)
    print(f"SVG file '{filename}' generated successfully.")


def main() -> None:
    """Main function to run the example."""
    # Example parameters (modify as needed)
    height: int = 8  # Height
    width: int = 8  # Width
    pairs: List[Tuple[Tuple[int, int], Tuple[int, int]]] = [
        ((0, 0), (3, 2)),
        ((0, 0), (0, 5)),
        ((4, 4), (7, 5)),
        ((4, 4), (5, 7)),
        ((0, 1), (4, 1)),
    ]  # Terminal pairs

    F_pruned, total_cost, sources, terminals, steiner_nodes = steiner_forest_grid(
        height, width, pairs
    )

    print(f"Total cost: {total_cost}")
    print(f"Edges: {F_pruned}")

    generate_svg(
        height,
        width,
        F_pruned,
        sources,
        terminals,
        steiner_nodes,
        cell_size=50,
        margin=20,
        filename="steiner_forest.svg",
    )


if __name__ == "__main__":
    main()
