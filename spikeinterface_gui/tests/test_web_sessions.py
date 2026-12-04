"""Web mode serves many browser sessions from one process: each must be released and laid out alike."""
import gc

import pytest

import spikeinterface.full as si

from spikeinterface_gui import run_mainwindow
from spikeinterface_gui.controller import Controller
from spikeinterface_gui.tests.testingtools import make_curation_dict


def _live_controllers():
    gc.collect()
    # type(), not isinstance(): isinstance() on a dead weakref proxy raises ReferenceError
    return sum(issubclass(type(obj), Controller) for obj in gc.get_objects())


def test_closed_web_windows_are_released(analyzer_folder):
    """A window that is no longer referenced must not keep its Controller alive.

    Shared module-level table formatters used to hold every Tabulator ever built, so a server that
    builds one window per browser session leaked a whole window (and its data) per session.
    """
    pytest.importorskip("panel")
    analyzer = si.load_sorting_analyzer(analyzer_folder / "sorting_analyzer", load_extensions=False)
    before = _live_controllers()
    for _ in range(3):
        # curation=True also builds the merge view's table
        win = run_mainwindow(
            analyzer, mode="web", start_app=False, panel_window_servable=False,
            curation=True, curation_dict=make_curation_dict(analyzer),
        )
        # views in tabs that were never opened are built on demand; build them all, so every table exists
        for name in list(win._deferred_views):
            win.get_view(name)
        assert "unitlist" in win.views and "spikelist" in win.views
        del win
    assert _live_controllers() == before


def _grid_state(grid, cells):
    return [
        {"id": str(id(obj)), "y0": y0, "x0": x0, "y1": y1, "x1": x1}
        for obj, (y0, x0, y1, x1) in zip(grid.objects.values(), cells)
    ]


def test_web_layout_keeps_every_zone(analyzer_folder):
    """A one-column layout from a narrow browser is ignored; a real move is applied."""
    pytest.importorskip("panel")
    from spikeinterface_gui.utils_panel import SafeGridStack

    analyzer = si.load_sorting_analyzer(analyzer_folder / "sorting_analyzer", load_extensions=False)
    win = run_mainwindow(analyzer, mode="web", start_app=False, panel_window_servable=False)
    grid = win.main_layout[0]
    assert isinstance(grid, SafeGridStack)
    assert grid.allow_drag and grid.allow_resize
    zones = list(grid.objects.values())
    assert len(zones) == len(win.all_tabs) > 1
    cells = list(grid.objects)

    # What gridstack.js sends after switching to one column: every zone in column 0.
    grid.state = _grid_state(grid, [(i, 0, i + 1, 1) for i in range(len(zones))])
    assert list(grid.objects) == cells

    # Zones on the same cell would overwrite each other.
    grid.state = _grid_state(grid, [cells[0]] * len(zones))
    assert list(grid.objects) == cells

    # A real move: swap the first two zones.
    moved = [cells[1], cells[0], *cells[2:]]
    grid.state = _grid_state(grid, moved)
    assert dict(zip(moved, zones)) == dict(grid.objects)


def test_hidden_tab_views_are_built_on_demand(analyzer_folder):
    """Only each zone's visible view is built at start; the others are built when first asked for."""
    pytest.importorskip("panel")
    analyzer = si.load_sorting_analyzer(analyzer_folder / "sorting_analyzer", load_extensions=False)
    win = run_mainwindow(analyzer, mode="web", start_app=False, panel_window_servable=False)
    assert win._deferred_views, "the default layout has views in background tabs"
    name = next(iter(win._deferred_views))
    assert name not in win.views
    built = []
    win.view_created_callbacks.append(lambda view_name, view: built.append(view_name))
    view = win.get_view(name)
    assert view is win.views[name] and built == [name]
    assert name not in win._deferred_views
    assert win.get_view(name) is view  # built once
