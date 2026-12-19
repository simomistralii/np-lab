"""Read and write TSPLIB instances.

TSPLIB is the instance library and file format TSP solvers exchange. This
module covers the part np-lab's TSP solvers can use:

- ``EDGE_WEIGHT_TYPE: EUC_2D``, ``CEIL_2D``, ``GEO``, ``ATT``, ``MAN_2D`` or
  ``MAX_2D`` with a ``NODE_COORD_SECTION`` of ``<id> <x> <y>`` rows, or
  ``EUC_3D`` with ``<id> <x> <y> <z>`` rows;
- ``EDGE_WEIGHT_TYPE: EXPLICIT`` with ``EDGE_WEIGHT_FORMAT`` ``FULL_MATRIX``,
  ``UPPER_ROW``, ``LOWER_ROW``, ``UPPER_DIAG_ROW``, ``LOWER_DIAG_ROW``, ``UPPER_COL``,
  ``LOWER_COL``, ``UPPER_DIAG_COL`` or ``LOWER_DIAG_COL``.

Triangular inputs are expanded to a full symmetric matrix. Explicit matrices
are always written as ``FULL_MATRIX``, including those read from triangles.

Anything else (``XRAY1``, sparse explicit formats) raises a
``ValueError`` that names the supported set instead of guessing. Every read
produces a distance matrix through :meth:`TSPLIBInstance.distance_matrix`, so
the result feeds ``nplab``'s solvers directly::

    from nplab import read_tsplib, write_tsplib, tsp_held_karp

    instance = read_tsplib("berlin52.tsp")
    cost, tour = tsp_held_karp(instance.distance_matrix())
    write_tsplib(instance, "copy.tsp")
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, field
from typing import IO

__all__ = [
    "TSPLIBInstance",
    "dumps_tsplib",
    "read_tsplib",
    "write_tsplib",
]

COORD_TYPES = ("EUC_2D", "CEIL_2D", "GEO", "ATT", "EUC_3D", "MAN_2D", "MAX_2D")
EXPLICIT_FORMATS = (
    "FULL_MATRIX", "UPPER_ROW", "LOWER_ROW", "UPPER_DIAG_ROW", "LOWER_DIAG_ROW",
    "UPPER_COL", "LOWER_COL", "UPPER_DIAG_COL", "LOWER_DIAG_COL",
)
_SUPPORTED = (
    "EDGE_WEIGHT_TYPE EUC_2D, CEIL_2D, GEO, ATT, EUC_3D, MAN_2D or MAX_2D with "
    "NODE_COORD_SECTION, or EXPLICIT with EDGE_WEIGHT_FORMAT "
    + ", ".join(EXPLICIT_FORMATS)
)


def _nint(value: float) -> int:
    """TSPLIB's nint: round half up, not Python's round-half-to-even."""
    return math.floor(value + 0.5)


def _geo_radians(value: float) -> float:
    """Convert TSPLIB's signed degrees and minutes to radians."""
    if not math.isfinite(value):
        raise ValueError("GEO coordinates must be finite")
    degrees = int(value)
    minutes = value - degrees
    return 3.141592 * (degrees + 5.0 * minutes / 3.0) / 180.0


def _geo_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
    q1 = math.cos(lon1 - lon2)
    q2 = math.cos(lat1 - lat2)
    q3 = math.cos(lat1 + lat2)
    cosine = 0.5 * ((1.0 + q1) * q2 - (1.0 - q1) * q3)
    # Floating-point roundoff can move a cosine just outside the acos domain.
    return int(6378.388 * math.acos(max(-1.0, min(1.0, cosine))) + 1.0)


def _att_distance(x1: float, y1: float, x2: float, y2: float) -> int:
    """TSPLIB's pseudo-Euclidean ATT distance."""
    xd = x1 - x2
    yd = y1 - y2
    rij = math.sqrt((xd * xd + yd * yd) / 10.0)
    tij = _nint(rij)
    return tij + 1 if tij < rij else tij


@dataclass(frozen=True)
class TSPLIBInstance:
    """One TSPLIB instance: its header fields, and either coordinates or a matrix."""

    name: str
    dimension: int
    edge_weight_type: str
    problem_type: str = "TSP"
    comment: str | None = None
    edge_weight_format: str | None = None
    coords: list[tuple[float, ...]] | None = field(default=None, repr=False)
    matrix: list[list[float]] | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.dimension < 1:
            raise ValueError("dimension must be at least 1")
        if self.coords is not None and len(self.coords) != self.dimension:
            raise ValueError(f"{len(self.coords)} coordinates for dimension {self.dimension}")
        if self.matrix is not None:
            if len(self.matrix) != self.dimension:
                raise ValueError(f"{len(self.matrix)} matrix rows for dimension {self.dimension}")
            for row in self.matrix:
                if len(row) != self.dimension:
                    raise ValueError("distance matrix must be square")

    @classmethod
    def from_matrix(
        cls,
        matrix: list[list[float]],
        name: str = "instance",
        comment: str | None = None,
    ) -> TSPLIBInstance:
        """Build an EXPLICIT FULL_MATRIX instance from a distance matrix.

        A symmetric matrix is written as ``TYPE: TSP``, an asymmetric one as
        ``TYPE: ATSP``, so a reader knows whether it can assume symmetry.
        """
        n = len(matrix)
        if n == 0:
            raise ValueError("distance matrix must have at least one city")
        for row in matrix:
            if len(row) != n:
                raise ValueError("distance matrix must be square")
        symmetric = all(matrix[i][j] == matrix[j][i] for i in range(n) for j in range(n))
        return cls(
            name=name,
            dimension=n,
            edge_weight_type="EXPLICIT",
            problem_type="TSP" if symmetric else "ATSP",
            comment=comment,
            edge_weight_format="FULL_MATRIX",
            matrix=[[_number(value) for value in row] for row in matrix],
        )

    @classmethod
    def from_coords(
        cls,
        coords: list[tuple[float, float]],
        name: str = "instance",
        comment: str | None = None,
    ) -> TSPLIBInstance:
        """Build a two-dimensional EUC_2D instance from ``(x, y)`` points."""
        if not coords:
            raise ValueError("need at least one point")
        points: list[tuple[float, ...]] = [(float(x), float(y)) for x, y in coords]
        return cls(
            name=name,
            dimension=len(coords),
            edge_weight_type="EUC_2D",
            problem_type="TSP",
            comment=comment,
            coords=points,
        )

    def distance_matrix(self) -> list[list[float]]:
        """The instance as a full distance matrix, the form nplab's solvers take.

        An EXPLICIT instance returns its matrix; a coordinate instance computes
        distances the way TSPLIB does: ``nint(sqrt(dx^2 + dy^2))`` for EUC_2D,
        ``ceil(sqrt(dx^2 + dy^2))`` for CEIL_2D, spherical distances in
        integer kilometres for GEO, the pseudo-Euclidean ATT formula,
        ``nint(sqrt(dx^2 + dy^2 + dz^2))`` for EUC_3D, ``nint(|dx| + |dy|)``
        for MAN_2D, or ``max(nint(|dx|), nint(|dy|))`` for MAX_2D.
        """
        if self.matrix is not None:
            return [list(row) for row in self.matrix]
        assert self.coords is not None  # one of the two is always set
        n = self.dimension
        weight_type = self.edge_weight_type
        geographic = weight_type == "GEO"
        coords = self.coords
        if geographic:
            coords = [(_geo_radians(point[0]), _geo_radians(point[1])) for point in coords]
        round_fn = _nint if weight_type == "EUC_2D" else math.ceil
        out: list[list[float]] = [[0] * n for _ in range(n)]
        for i in range(n):
            first = coords[i]
            for j in range(i + 1, n):
                second = coords[j]
                xd = first[0] - second[0]
                yd = first[1] - second[1]
                if weight_type == "EUC_3D":
                    zd = first[2] - second[2]
                    d = _nint(math.sqrt(xd * xd + yd * yd + zd * zd))
                elif weight_type == "MAN_2D":
                    d = _nint(abs(xd) + abs(yd))
                elif weight_type == "MAX_2D":
                    d = max(_nint(abs(xd)), _nint(abs(yd)))
                elif weight_type == "ATT":
                    d = _att_distance(first[0], first[1], second[0], second[1])
                elif geographic:
                    d = _geo_distance(first[0], first[1], second[0], second[1])
                else:
                    d = round_fn(math.sqrt(xd * xd + yd * yd))
                out[i][j] = out[j][i] = d
        return out


def _number(value: float) -> float:
    """Keep integral values as ints, so a written matrix reads back unchanged."""
    return int(value) if float(value).is_integer() else float(value)


def _format_number(value: float) -> str:
    number = _number(value)
    return str(number) if isinstance(number, int) else repr(number)


def parse_tsplib(text: str) -> TSPLIBInstance:
    """Parse TSPLIB text. See the module docstring for the supported subset."""
    name = "instance"
    problem_type = "TSP"
    comment: str | None = None
    dimension = 0
    edge_weight_type = ""
    edge_weight_format: str | None = None
    coord_rows: list[tuple[int, int, list[str]]] = []
    weight_tokens: list[str] = []
    weight_section_line: int | None = None
    section: str | None = None

    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("EOF"):
            break
        if section == "NODE_COORD_SECTION":
            parts = line.split()
            if len(parts) < 3:
                raise ValueError(f"line {number}: expected '<id> <x> <y>' in NODE_COORD_SECTION")
            try:
                node_id = int(parts[0])
            except ValueError:
                raise ValueError(f"line {number}: expected '<id> <x> <y>' in NODE_COORD_SECTION") from None
            coord_rows.append((node_id, number, parts[1:]))
            continue
        if section == "EDGE_WEIGHT_SECTION":
            weight_tokens.extend(line.split())
            continue
        if line.endswith("_SECTION"):
            section = line
            if section == "EDGE_WEIGHT_SECTION":
                weight_section_line = number
            continue
        if ":" not in line:
            raise ValueError(f"line {number}: expected 'KEY: value'")
        key, _, value = line.partition(":")
        key = key.strip().upper()
        value = value.strip()
        if key == "NAME":
            name = value
        elif key == "TYPE":
            problem_type = value.upper()
        elif key == "COMMENT":
            comment = value
        elif key == "DIMENSION":
            try:
                dimension = int(value)
            except ValueError:
                raise ValueError(f"line {number}: DIMENSION must be an integer") from None
        elif key == "EDGE_WEIGHT_TYPE":
            edge_weight_type = value.upper()
        elif key == "EDGE_WEIGHT_FORMAT":
            edge_weight_format = value.upper()

    if dimension < 1:
        raise ValueError("missing DIMENSION")
    if edge_weight_type in COORD_TYPES:
        if not coord_rows:
            raise ValueError(f"EDGE_WEIGHT_TYPE {edge_weight_type} needs a NODE_COORD_SECTION")
        if len(coord_rows) != dimension:
            raise ValueError(f"declared dimension {dimension}, found {len(coord_rows)} coordinates")
        coord_rows.sort(key=lambda row: row[0])
        if [row[0] for row in coord_rows] != list(range(1, dimension + 1)):
            raise ValueError("node ids must run from 1 to DIMENSION")
        width = 3 if edge_weight_type == "EUC_3D" else 2
        expected = "<id> <x> <y> <z>" if width == 3 else "<id> <x> <y>"
        coords: list[tuple[float, ...]] = []
        for _, number, parts in coord_rows:
            if len(parts) < width:
                raise ValueError(f"line {number}: expected '{expected}' in NODE_COORD_SECTION")
            try:
                coords.append(tuple(float(part) for part in parts[:width]))
            except ValueError:
                raise ValueError(f"line {number}: expected '{expected}' in NODE_COORD_SECTION") from None
        return TSPLIBInstance(
            name=name,
            dimension=dimension,
            edge_weight_type=edge_weight_type,
            problem_type=problem_type,
            comment=comment,
            coords=coords,
        )
    if edge_weight_type == "EXPLICIT":
        fmt = edge_weight_format or "FULL_MATRIX"
        if fmt not in EXPLICIT_FORMATS:
            raise ValueError(f"unsupported EDGE_WEIGHT_FORMAT {fmt}; supported: {_SUPPORTED}")
        try:
            weights = [float(tok) for tok in weight_tokens]
        except ValueError:
            raise ValueError("EDGE_WEIGHT_SECTION contains a non-numeric value") from None
        try:
            matrix = _matrix_from_weights(weights, dimension, fmt)
        except ValueError as exc:
            if weight_section_line is not None:
                raise ValueError(f"line {weight_section_line}: {exc}") from None
            raise
        return TSPLIBInstance(
            name=name,
            dimension=dimension,
            edge_weight_type="EXPLICIT",
            problem_type=problem_type,
            comment=comment,
            edge_weight_format=fmt,
            matrix=matrix,
        )
    raise ValueError(f"unsupported EDGE_WEIGHT_TYPE {edge_weight_type or '(missing)'}; supported: {_SUPPORTED}")


def _matrix_from_weights(weights: list[float], n: int, fmt: str) -> list[list[float]]:
    diagonal = "_DIAG_" in fmt
    expected = n * n if fmt == "FULL_MATRIX" else n * (n + 1 if diagonal else n - 1) // 2
    if len(weights) != expected:
        raise ValueError(f"{fmt} needs {expected} values, found {len(weights)}")
    if fmt == "FULL_MATRIX":
        return [[_number(value) for value in weights[start:start + n]] for start in range(0, expected, n)]

    # A column traversal is the row traversal of the transposed triangle.
    # Since entries are mirrored, which side is visited first does not matter.
    upper = fmt.startswith("UPPER_") != fmt.endswith("_COL")
    matrix: list[list[float]] = [[0] * n for _ in range(n)]
    values = iter(weights)
    for i in range(n):
        columns = range(i + (not diagonal), n) if upper else range(i + diagonal)
        for j in columns:
            matrix[i][j] = matrix[j][i] = _number(next(values))
    return matrix


def dumps_tsplib(instance: TSPLIBInstance) -> str:
    """Serialize an instance to TSPLIB text."""
    lines = [f"NAME: {instance.name}", f"TYPE: {instance.problem_type}"]
    if instance.comment:
        lines.append(f"COMMENT: {instance.comment}")
    lines.append(f"DIMENSION: {instance.dimension}")
    lines.append(f"EDGE_WEIGHT_TYPE: {instance.edge_weight_type}")
    if instance.coords is not None:
        lines.append("NODE_COORD_SECTION")
        for index, point in enumerate(instance.coords, 1):
            values = " ".join(_format_number(value) for value in point)
            lines.append(f"{index} {values}")
    else:
        assert instance.matrix is not None  # one of the two is always set
        lines.append("EDGE_WEIGHT_FORMAT: FULL_MATRIX")
        lines.append("EDGE_WEIGHT_SECTION")
        for row in instance.matrix:
            lines.append(" ".join(_format_number(value) for value in row))
    lines.append("EOF")
    return "\n".join(lines) + "\n"


def read_tsplib(source: str | os.PathLike[str] | IO[str]) -> TSPLIBInstance:
    """Read a TSPLIB file. A parse error is a ``ValueError`` prefixed with the file name."""
    if isinstance(source, (str, os.PathLike)):
        path = os.fspath(source)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        try:
            return parse_tsplib(text)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from None
    return parse_tsplib(source.read())


def write_tsplib(instance: TSPLIBInstance, target: str | os.PathLike[str] | IO[str]) -> None:
    """Write an instance as TSPLIB: a path or an open text file."""
    text = dumps_tsplib(instance)
    if isinstance(target, (str, os.PathLike)):
        with open(os.fspath(target), "w", encoding="utf-8") as handle:
            handle.write(text)
    else:
        target.write(text)
