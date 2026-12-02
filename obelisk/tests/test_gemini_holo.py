"""Pure-logic tests for the hologram sheet maker (no browser, no network)."""
import gemini_holo as g


def test_slug_is_filename_safe():
    assert g.slug("A Dragon!!  (red)") == "a-dragon-red"
    assert g.slug("???") == "hologram"
    assert len(g.slug("x" * 200)) == 60


def test_prompt_asks_for_one_15_cell_black_background_sheet():
    p = g.prompt_for("a dragon")
    assert "5 columns by 3 rows" in p and "a dragon" in p
    assert "24 degree" in p and "336" in p
    assert "black" in p and "no text" in p
