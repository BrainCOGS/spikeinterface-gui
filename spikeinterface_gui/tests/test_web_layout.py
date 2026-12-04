"""The web layout is a static grid that browsers cannot rewrite for each other."""
import pytest

import spikeinterface.full as si

from spikeinterface_gui import run_mainwindow


def test_web_layout_is_static(analyzer_folder):
    """The zones sit in a static grid that the browser cannot rewrite (it used to be a GridStack)."""
    pn = pytest.importorskip("panel")
    analyzer = si.load_sorting_analyzer(analyzer_folder / "sorting_analyzer", load_extensions=False)
    win = run_mainwindow(analyzer, mode="web", start_app=False, panel_window_servable=False)
    grid = win.main_layout[0]
    assert type(grid) is pn.GridSpec
    assert len(grid.objects) == len(win.all_tabs)
