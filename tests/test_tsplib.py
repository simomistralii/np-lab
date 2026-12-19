"""Round trips and errors for the TSPLIB reader and writer."""
import io

import pytest

from nplab import (
    TSPLIBInstance,
    dumps_tsplib,
    read_tsplib,
    tour_cost,
    tsp_held_karp,
    write_tsplib,
)

MATRIX = [
    [0, 10, 15, 20],
    [10, 0, 35, 25],
    [15, 35, 0, 30],
    [20, 25, 30, 0],
]

EUC_2D = """NAME: square
TYPE: TSP
COMMENT: four points
DIMENSION: 4
EDGE_WEIGHT_TYPE: EUC_2D
NODE_COORD_SECTION
1 0 0
2 0 3
3 4 0
4 4 3
EOF
"""

LOWER_DIAG_ROW = """NAME: lower
TYPE: TSP
DIMENSION: 3
EDGE_WEIGHT_TYPE: EXPLICIT
EDGE_WEIGHT_FORMAT: LOWER_DIAG_ROW
EDGE_WEIGHT_SECTION
0
5 0
9 7 0
EOF
"""


def test_matrix_round_trip(tmp_path):
    instance = TSPLIBInstance.from_matrix(MATRIX, name="four")
    path = tmp_path / "four.tsp"
    write_tsplib(instance, path)
    back = read_tsplib(path)
    assert back.name == "four"
    assert back.dimension == 4
    assert back.problem_type == "TSP"
    assert back.edge_weight_type == "EXPLICIT"
    assert back.edge_weight_format == "FULL_MATRIX"
    assert back.distance_matrix() == MATRIX


def test_matrix_round_trip_through_text_is_stable():
    instance = TSPLIBInstance.from_matrix(MATRIX)
    once = dumps_tsplib(instance)
    twice = dumps_tsplib(read_tsplib(io.StringIO(once)))
    assert once == twice


def test_asymmetric_matrix_is_written_as_atsp():
    matrix = [[0, 1, 2], [3, 0, 4], [5, 6, 0]]
    instance = TSPLIBInstance.from_matrix(matrix, name="directed")
    assert instance.problem_type == "ATSP"
    assert read_tsplib(io.StringIO(dumps_tsplib(instance))).distance_matrix() == matrix


def test_coords_round_trip():
    coords = [(0, 0), (0, 3), (4, 0), (4, 3)]
    instance = TSPLIBInstance.from_coords(coords, name="square")
    text = dumps_tsplib(instance)
    assert "EDGE_WEIGHT_TYPE: EUC_2D" in text
    back = read_tsplib(io.StringIO(text))
    assert back.coords == [(0.0, 0.0), (0.0, 3.0), (4.0, 0.0), (4.0, 3.0)]
    assert back.edge_weight_type == "EUC_2D"


def test_reads_a_hand_written_euc_2d_file():
    instance = read_tsplib(io.StringIO(EUC_2D))
    assert instance.name == "square"
    assert instance.comment == "four points"
    assert instance.dimension == 4
    # TSPLIB distances: nint(sqrt(dx^2 + dy^2)).
    assert instance.distance_matrix() == [
        [0, 3, 4, 5],
        [3, 0, 5, 4],
        [4, 5, 0, 3],
        [5, 4, 3, 0],
    ]


def test_coordinate_distances_are_symmetric_and_feed_the_solver():
    instance = read_tsplib(io.StringIO(EUC_2D))
    matrix = instance.distance_matrix()
    assert matrix == [list(row) for row in zip(*matrix)]
    cost, tour = tsp_held_karp(matrix)
    assert cost == tour_cost(matrix, tour)


def test_reads_lower_diag_row():
    instance = read_tsplib(io.StringIO(LOWER_DIAG_ROW))
    assert instance.edge_weight_format == "LOWER_DIAG_ROW"
    assert instance.distance_matrix() == [[0, 5, 9], [5, 0, 7], [9, 7, 0]]


def test_reads_upper_row():
    text = (
        "NAME: upper\nDIMENSION: 3\nEDGE_WEIGHT_TYPE: EXPLICIT\n"
        "EDGE_WEIGHT_FORMAT: UPPER_ROW\nEDGE_WEIGHT_SECTION\n5 9 7\nEOF\n"
    )
    assert read_tsplib(io.StringIO(text)).distance_matrix() == [[0, 5, 9], [5, 0, 7], [9, 7, 0]]


def _explicit_text(fmt, values):
    return (
        "NAME: triangle\nTYPE: TSP\nDIMENSION: 3\nEDGE_WEIGHT_TYPE: EXPLICIT\n"
        f"EDGE_WEIGHT_FORMAT: {fmt}\nEDGE_WEIGHT_SECTION\n{values}\nEOF\n"
    )


@pytest.mark.parametrize(
    ("fmt", "values", "diagonal"),
    [
        ("UPPER_ROW", "5 9\n7", (0, 0, 0)),
        ("UPPER_DIAG_ROW", "1 5 9\n2 7\n3", (1, 2, 3)),
        ("LOWER_DIAG_ROW", "1\n5 2\n9 7 3", (1, 2, 3)),
        ("LOWER_ROW", "5\n9 7", (0, 0, 0)),
        ("UPPER_COL", "5\n9 7", (0, 0, 0)),
        ("LOWER_COL", "5 9\n7", (0, 0, 0)),
        ("UPPER_DIAG_COL", "1\n5 2\n9 7 3", (1, 2, 3)),
        ("LOWER_DIAG_COL", "1 5 9\n2 7\n3", (1, 2, 3)),
    ],
)
def test_explicit_triangles_match_full_matrix_and_reserialize(fmt, values, diagonal):
    a, b, c = diagonal
    full_values = f"{a} 5 9\n5 {b} 7\n9 7 {c}"
    full = read_tsplib(io.StringIO(_explicit_text("FULL_MATRIX", full_values)))
    instance = read_tsplib(io.StringIO(_explicit_text(fmt, values)))
    assert instance.edge_weight_format == fmt
    assert instance.distance_matrix() == full.distance_matrix()

    saved = read_tsplib(io.StringIO(dumps_tsplib(instance)))
    assert saved.edge_weight_format == "FULL_MATRIX"
    assert saved.distance_matrix() == full.distance_matrix()


@pytest.mark.parametrize(
    ("fmt", "values", "expected", "count"),
    [
        ("UPPER_COL", "5 9", 3, 2),
        ("UPPER_COL", "5 9 7 0", 3, 4),
        ("UPPER_DIAG_ROW", "1 5 9\n2 7", 6, 5),
    ],
)
def test_explicit_triangle_wrong_weight_count_names_file_format_and_line(
    tmp_path, fmt, values, expected, count
):
    path = tmp_path / "bad.tsp"
    path.write_text(_explicit_text(fmt, values), encoding="utf-8")
    with pytest.raises(
        ValueError, match=rf"bad\.tsp: line 6: {fmt} needs {expected} values, found {count}"
    ):
        read_tsplib(path)


def test_ceiling_distances_are_available():
    text = (
        "NAME: ceil\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: CEIL_2D\n"
        "NODE_COORD_SECTION\n1 0 0\n2 1 1\nEOF\n"
    )
    assert read_tsplib(io.StringIO(text)).distance_matrix()[0][1] == 2


def test_nint_rounds_half_up_not_to_even():
    # Distance sqrt(2.5^2) = 2.5: TSPLIB's nint gives 3, Python's round gives 2.
    text = (
        "NAME: half\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: EUC_2D\n"
        "NODE_COORD_SECTION\n1 0 0\n2 2.5 0\nEOF\n"
    )
    assert read_tsplib(io.StringIO(text)).distance_matrix()[0][1] == 3


def test_file_round_trip(tmp_path):
    path = tmp_path / "grid.tsp"
    write_tsplib(TSPLIBInstance.from_coords([(0, 0), (1, 0), (1, 1), (0, 1)]), path)
    instance = read_tsplib(path)
    assert instance.dimension == 4
    with open(path) as handle:
        assert read_tsplib(handle).name == instance.name


def test_missing_file_raises_oserror(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_tsplib(tmp_path / "nope.tsp")


def test_parse_error_names_the_file(tmp_path):
    path = tmp_path / "bad.tsp"
    path.write_text("NAME: x\nEDGE_WEIGHT_TYPE: EXPLICIT\nEDGE_WEIGHT_SECTION\n1 2 3\n")
    with pytest.raises(ValueError, match=r"bad\.tsp"):
        read_tsplib(path)


def test_geographic_distances_use_degrees_and_minutes(tmp_path):
    text = (
        "NAME: geo\nDIMENSION: 3\nEDGE_WEIGHT_TYPE: GEO\n"
        "NODE_COORD_SECTION\n1 0 0\n2 -0.30 0\n3 0 0.30\nEOF\n"
    )
    instance = read_tsplib(io.StringIO(text))
    # 0.30 represents thirty minutes, or 0.5 degrees. The equatorial
    # and meridional edges both have length floor(6378.388 * pi / 360 + 1).
    matrix = [[0, 56, 56], [56, 0, 79], [56, 79, 0]]
    assert instance.edge_weight_type == "GEO"
    assert instance.distance_matrix() == matrix
    assert tsp_held_karp(matrix)[0] == 191

    target = tmp_path / "geo.tsp"
    write_tsplib(instance, target)
    reread = read_tsplib(target)
    assert reread == instance
    assert reread.distance_matrix() == matrix


def test_geographic_distances_reject_nonfinite_coordinates():
    text = (
        "NAME: geo\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: GEO\n"
        "NODE_COORD_SECTION\n1 0 nan\n2 1 1\nEOF\n"
    )
    with pytest.raises(ValueError, match="GEO coordinates must be finite"):
        read_tsplib(io.StringIO(text)).distance_matrix()


def test_att_distances_use_the_pseudo_euclidean_formula(tmp_path):
    text = (
        "NAME: att\nDIMENSION: 4\nEDGE_WEIGHT_TYPE: ATT\n"
        "NODE_COORD_SECTION\n1 0 0\n2 10 0\n3 0 10\n4 6 2\nEOF\n"
    )
    instance = read_tsplib(io.StringIO(text))
    # rij = sqrt((xd^2 + yd^2) / 10); tij = nint(rij); dij = tij + 1 if tij < rij.
    # (0,0)-(10,0): sqrt(10) = 3.162 -> 4
    # (0,0)-(6,2): sqrt(4) = 2.0 exact -> 2
    # (10,0)-(0,10): sqrt(20) = 4.472 -> 5
    # (10,0)-(6,2): sqrt(2) = 1.414 -> 2
    # (0,10)-(6,2): sqrt(10) = 3.162 -> 4
    matrix = [[0, 4, 4, 2], [4, 0, 5, 2], [4, 5, 0, 4], [2, 2, 4, 0]]
    assert instance.edge_weight_type == "ATT"
    assert instance.distance_matrix() == matrix

    target = tmp_path / "att.tsp"
    write_tsplib(instance, target)
    reread = read_tsplib(target)
    assert reread == instance
    assert reread.distance_matrix() == matrix


def test_euc_3d_distances_use_the_euclidean_formula(tmp_path):
    text = (
        "NAME: euc3d\nDIMENSION: 4\nEDGE_WEIGHT_TYPE: EUC_3D\n"
        "NODE_COORD_SECTION\n1 0 0 0\n2 1 2 2\n3 3 0 4\n4 2 2 1\nEOF\n"
    )
    instance = read_tsplib(io.StringIO(text))
    # nint(sqrt(xd^2 + yd^2 + zd^2)):
    # (0,0,0)-(1,2,2): sqrt(9) = 3
    # (0,0,0)-(3,0,4): sqrt(25) = 5
    # (0,0,0)-(2,2,1): sqrt(9) = 3
    # (1,2,2)-(3,0,4): sqrt(12) = 3.464 -> 3
    # (1,2,2)-(2,2,1): sqrt(2) = 1.414 -> 1
    # (3,0,4)-(2,2,1): sqrt(14) = 3.742 -> 4
    matrix = [[0, 3, 5, 3], [3, 0, 3, 1], [5, 3, 0, 4], [3, 1, 4, 0]]
    assert instance.edge_weight_type == "EUC_3D"
    assert instance.coords == [(0.0, 0.0, 0.0), (1.0, 2.0, 2.0), (3.0, 0.0, 4.0), (2.0, 2.0, 1.0)]
    assert instance.distance_matrix() == matrix

    target = tmp_path / "euc3d.tsp"
    write_tsplib(instance, target)
    assert "1 0 0 0" in target.read_text()
    reread = read_tsplib(target)
    assert reread == instance
    assert reread.coords == instance.coords
    assert reread.distance_matrix() == matrix


def test_euc_3d_nint_rounds_half_up_not_to_even():
    # sqrt(1.5^2 + 2^2) = 2.5: TSPLIB's nint gives 3, Python's round gives 2.
    text = (
        "NAME: half3d\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: EUC_3D\n"
        "NODE_COORD_SECTION\n1 0 0 0\n2 1.5 2 0\nEOF\n"
    )
    assert read_tsplib(io.StringIO(text)).distance_matrix()[0][1] == 3


def test_man_2d_distances_use_the_manhattan_formula(tmp_path):
    text = (
        "NAME: man2d\nDIMENSION: 4\nEDGE_WEIGHT_TYPE: MAN_2D\n"
        "NODE_COORD_SECTION\n1 0 0\n2 3 4\n3 -2 1\n4 5 -2\nEOF\n"
    )
    instance = read_tsplib(io.StringIO(text))
    # nint(|xd| + |yd|) for each pair.
    matrix = [[0, 7, 3, 7], [7, 0, 8, 8], [3, 8, 0, 10], [7, 8, 10, 0]]
    assert instance.edge_weight_type == "MAN_2D"
    assert instance.distance_matrix() == matrix

    target = tmp_path / "man2d.tsp"
    write_tsplib(instance, target)
    reread = read_tsplib(target)
    assert reread == instance
    assert reread.distance_matrix() == matrix


def test_max_2d_distances_use_the_maximum_formula(tmp_path):
    text = (
        "NAME: max2d\nDIMENSION: 4\nEDGE_WEIGHT_TYPE: MAX_2D\n"
        "NODE_COORD_SECTION\n1 0 0\n2 3 4\n3 -2 1\n4 5 -2\nEOF\n"
    )
    instance = read_tsplib(io.StringIO(text))
    # max(nint(|xd|), nint(|yd|)) for each pair.
    matrix = [[0, 4, 2, 5], [4, 0, 5, 6], [2, 5, 0, 7], [5, 6, 7, 0]]
    assert instance.edge_weight_type == "MAX_2D"
    assert instance.distance_matrix() == matrix

    target = tmp_path / "max2d.tsp"
    write_tsplib(instance, target)
    reread = read_tsplib(target)
    assert reread == instance
    assert reread.distance_matrix() == matrix


def test_euc_3d_coordinate_rows_need_three_values():
    text = "NAME: x\nDIMENSION: 1\nEDGE_WEIGHT_TYPE: EUC_3D\nNODE_COORD_SECTION\n1 0 0\n"
    with pytest.raises(ValueError, match=r"expected '<id> <x> <y> <z>'"):
        read_tsplib(io.StringIO(text))


@pytest.mark.parametrize("weight_type", ["XRAY1", "SPECIAL"])
def test_unsupported_edge_weight_type_is_rejected(weight_type):
    text = (
        f"NAME: unsupported\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: {weight_type}\n"
        "NODE_COORD_SECTION\n1 0 0\n2 1 1\n"
    )
    with pytest.raises(ValueError, match=f"unsupported EDGE_WEIGHT_TYPE {weight_type}"):
        read_tsplib(io.StringIO(text))


def test_unsupported_explicit_formats_are_rejected_naming_what_is_supported():
    text = _explicit_text("SPARSE_WEIGHT_MATRIX", "0 1 0")
    with pytest.raises(ValueError, match=r"supported: .*FULL_MATRIX"):
        read_tsplib(io.StringIO(text))


def test_missing_dimension_is_rejected():
    with pytest.raises(ValueError, match="missing DIMENSION"):
        read_tsplib(io.StringIO("NAME: x\nEDGE_WEIGHT_TYPE: EXPLICIT\nEDGE_WEIGHT_SECTION\n0\n"))


def test_wrong_weight_count_is_rejected():
    text = "NAME: x\nDIMENSION: 3\nEDGE_WEIGHT_TYPE: EXPLICIT\nEDGE_WEIGHT_SECTION\n0 1 0 1 0\n"
    with pytest.raises(ValueError, match="FULL_MATRIX needs 9 values"):
        read_tsplib(io.StringIO(text))


def test_coordinate_count_must_match_dimension():
    text = "NAME: x\nDIMENSION: 3\nEDGE_WEIGHT_TYPE: EUC_2D\nNODE_COORD_SECTION\n1 0 0\n2 1 1\n"
    with pytest.raises(ValueError, match="declared dimension 3, found 2"):
        read_tsplib(io.StringIO(text))


def test_non_numeric_weight_is_rejected():
    text = "NAME: x\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: EXPLICIT\nEDGE_WEIGHT_SECTION\n0 one\n1 0\n"
    with pytest.raises(ValueError, match="non-numeric"):
        read_tsplib(io.StringIO(text))


def test_bad_coordinate_line_is_rejected():
    text = "NAME: x\nDIMENSION: 1\nEDGE_WEIGHT_TYPE: EUC_2D\nNODE_COORD_SECTION\n1 zero\n"
    with pytest.raises(ValueError, match="expected '<id> <x> <y>'"):
        read_tsplib(io.StringIO(text))


def test_instance_rejects_a_ragged_matrix():
    with pytest.raises(ValueError, match="square"):
        TSPLIBInstance(name="x", dimension=2, edge_weight_type="EXPLICIT", matrix=[[0, 1], [1]])


def test_instance_rejects_a_bad_dimension():
    with pytest.raises(ValueError, match="dimension"):
        TSPLIBInstance(name="x", dimension=0, edge_weight_type="EXPLICIT", matrix=[])


def test_from_matrix_rejects_empty_and_ragged_input():
    with pytest.raises(ValueError, match="at least one city"):
        TSPLIBInstance.from_matrix([])
    with pytest.raises(ValueError, match="square"):
        TSPLIBInstance.from_matrix([[0, 1], [1]])


def test_from_coords_rejects_empty_input():
    with pytest.raises(ValueError, match="at least one point"):
        TSPLIBInstance.from_coords([])


def test_instance_rejects_coordinate_count_mismatch():
    with pytest.raises(ValueError, match="1 coordinates for dimension 2"):
        TSPLIBInstance(name="x", dimension=2, edge_weight_type="EUC_2D", coords=[(0.0, 0.0)])


def test_instance_rejects_matrix_row_count_mismatch():
    with pytest.raises(ValueError, match="1 matrix rows for dimension 2"):
        TSPLIBInstance(name="x", dimension=2, edge_weight_type="EXPLICIT", matrix=[[0, 1]])


def test_blank_lines_inside_a_section_are_ignored():
    text = (
        "NAME: spaced\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: EUC_2D\nNODE_COORD_SECTION\n"
        "\n1 0 0\n\n2 3 4\n\nEOF\n"
    )
    assert read_tsplib(io.StringIO(text)).coords == [(0.0, 0.0), (3.0, 4.0)]


def test_non_numeric_coordinate_is_rejected():
    text = "NAME: x\nDIMENSION: 1\nEDGE_WEIGHT_TYPE: EUC_2D\nNODE_COORD_SECTION\n1 zero 0\n"
    with pytest.raises(ValueError, match="expected '<id> <x> <y>'"):
        read_tsplib(io.StringIO(text))


def test_a_line_without_a_colon_is_rejected():
    with pytest.raises(ValueError, match="expected 'KEY: value'"):
        read_tsplib(io.StringIO("NAME: x\nGARBAGE\nDIMENSION: 1\n"))


def test_non_integer_dimension_is_rejected():
    with pytest.raises(ValueError, match="DIMENSION must be an integer"):
        read_tsplib(io.StringIO("NAME: x\nDIMENSION: four\n"))


def test_coordinate_type_without_a_coord_section_is_rejected():
    with pytest.raises(ValueError, match="needs a NODE_COORD_SECTION"):
        read_tsplib(io.StringIO("NAME: x\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: EUC_2D\n"))


def test_node_ids_must_be_one_to_dimension():
    text = "NAME: x\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: EUC_2D\nNODE_COORD_SECTION\n1 0 0\n3 1 1\n"
    with pytest.raises(ValueError, match="node ids must run from 1 to DIMENSION"):
        read_tsplib(io.StringIO(text))


def test_lower_diag_row_with_the_wrong_count_is_rejected():
    text = (
        "NAME: x\nDIMENSION: 3\nEDGE_WEIGHT_TYPE: EXPLICIT\n"
        "EDGE_WEIGHT_FORMAT: LOWER_DIAG_ROW\nEDGE_WEIGHT_SECTION\n0 5 0\n"
    )
    with pytest.raises(ValueError, match="LOWER_DIAG_ROW needs 6 values"):
        read_tsplib(io.StringIO(text))


def test_upper_row_with_the_wrong_count_is_rejected():
    text = (
        "NAME: x\nDIMENSION: 3\nEDGE_WEIGHT_TYPE: EXPLICIT\n"
        "EDGE_WEIGHT_FORMAT: UPPER_ROW\nEDGE_WEIGHT_SECTION\n5 9\n"
    )
    with pytest.raises(ValueError, match="UPPER_ROW needs 3 values"):
        read_tsplib(io.StringIO(text))


def test_comment_is_written_and_read_back():
    instance = TSPLIBInstance.from_matrix(MATRIX, name="four", comment="from a matrix")
    text = dumps_tsplib(instance)
    assert "COMMENT: from a matrix" in text
    assert read_tsplib(io.StringIO(text)).comment == "from a matrix"


def test_write_to_an_open_text_file():
    buffer = io.StringIO()
    write_tsplib(TSPLIBInstance.from_matrix(MATRIX), buffer)
    assert buffer.getvalue().startswith("NAME: instance")
