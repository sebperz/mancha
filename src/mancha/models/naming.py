"""Human-readable identifiers for individual masks."""


def cell_name(cell_type_name: str, mask_id: int) -> str:
    """Return the traceable name for a classified mask.

    The name combines the Cell Type name with the Mask ID, e.g. ``linf_5``.
    """
    return f"{cell_type_name}_{mask_id}"
