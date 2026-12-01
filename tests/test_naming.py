from mancha.models.naming import cell_name


def test_cell_name_combines_type_name_and_mask_id():
    assert cell_name("linf", 5) == "linf_5"


def test_cell_name_preserves_spaces_in_type_name():
    assert cell_name("Cell Type 1", 3) == "Cell Type 1_3"
