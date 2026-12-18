"""Correlograms of the visible units, computed on demand when the extension is missing."""
import numpy as np
import pytest

import spikeinterface.full as si

from spikeinterface_gui.controller import Controller


def test_correlograms_for_units_match_the_extension(analyzer_folder):
    analyzer = si.load_sorting_analyzer(analyzer_folder / "sorting_analyzer")
    controller = Controller(analyzer, backend=None)
    full, full_bins = controller.get_correlograms()
    unit_ids = list(controller.unit_ids)

    # a subset, out of order, so the rows follow the order asked for
    subset = [unit_ids[3], unit_ids[0], unit_ids[5]]
    window_ms = float(full_bins[-1] - full_bins[0])
    bin_ms = float(full_bins[1] - full_bins[0])
    ccg, bins = controller.compute_correlograms_for_units(subset, window_ms, bin_ms)

    np.testing.assert_array_equal(bins, full_bins)
    assert ccg.shape == (3, 3, full.shape[2])
    inds = [unit_ids.index(u) for u in subset]
    np.testing.assert_array_equal(ccg, full[np.ix_(inds, inds)])


def test_correlogram_view_without_the_extension(analyzer_folder):
    pytest.importorskip("panel")
    from spikeinterface_gui.correlogramview import CorrelogramView

    analyzer = si.load_sorting_analyzer(analyzer_folder / "sorting_analyzer")
    full, full_bins = Controller(analyzer, backend=None).get_correlograms()
    controller = Controller(analyzer, backend="panel", skip_extensions=["correlograms"])
    assert controller.get_correlograms() == (None, None)
    assert controller.check_is_view_possible("correlogram")

    view = CorrelogramView(controller=controller, parent=None, backend="panel")
    assert view.on_demand
    unit_ids = list(controller.unit_ids)
    visible = [unit_ids[1], unit_ids[2]]
    controller.set_visible_unit_ids(visible)
    view.refresh()

    # only the visible units are computed, with the same counts as the full extension
    assert view.ccg.shape[:2] == (2, 2)
    inds = [unit_ids.index(u) for u in visible]
    for a, ua in zip(inds, visible):
        for b, ub in zip(inds, visible):
            np.testing.assert_array_equal(view._get_count(ua, ub), full[a, b])

    # a new window computes the visible units again
    view.settings["window_ms"] = 20.0
    view.on_settings_changed()
    assert view.bins[-1] - view.bins[0] == pytest.approx(20.0)
    assert view.ccg.shape[:2] == (2, 2)

    # nothing visible draws an empty grid
    controller.set_visible_unit_ids([])
    view.refresh()


def test_comparison_keeps_needing_the_extension(comparison_folder):
    from spikeinterface_gui.tests.conftest import load_comparison_controller

    controller = load_comparison_controller(comparison_folder, None)
    assert not controller.can_compute_on_demand("correlograms")
