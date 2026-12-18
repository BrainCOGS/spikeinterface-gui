import spikeinterface.full as si

from spikeinterface_gui.controller import Controller


def test_controller(analyzer_folder):
    sorting_analyzer = si.load_sorting_analyzer(analyzer_folder / "sorting_analyzer")
    controller = Controller(sorting_analyzer, backend=None)

    # unit_ids mirror the analyzer
    assert list(controller.unit_ids) == list(controller.analyzer.unit_ids)

    # isi histograms were computed and are shaped consistently with the units
    isi_histograms, isi_bins = controller.get_isi_histograms()
    assert isi_histograms.shape[0] == controller.unit_ids.size
    assert isi_bins.shape[0] == isi_histograms.shape[1] + 1


def test_controllers_share_the_analyzer_spikes(analyzer_folder):
    """Opening one analyzer twice must not copy its per-spike arrays, which are large."""
    import numpy as np

    sorting_analyzer = si.load_sorting_analyzer(analyzer_folder / "sorting_analyzer")
    first = Controller(sorting_analyzer, backend=None)
    second = Controller(sorting_analyzer, backend=None)
    assert np.shares_memory(first.spike_amplitudes, second.spike_amplitudes)
    if sorting_analyzer.sorting.to_spike_vector().dtype.isalignedstruct:
        assert first.spikes is second.spikes
    for unit_index, unit_id in enumerate(sorting_analyzer.unit_ids):
        expected = np.flatnonzero(first.spikes["unit_index"] == unit_index)
        np.testing.assert_array_equal(first.get_spike_indices(unit_id, segment_index=None), expected)
        np.testing.assert_array_equal(first._spike_index_by_units[unit_id], expected)
