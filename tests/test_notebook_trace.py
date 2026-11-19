import tempfile
from pathlib import Path

from helpers import small_hourly
from kenya_rain import notebook_trace as nt
from kenya_rain import seasons, share
from kenya_rain.data.clean import aggregate_daily


def _trace(fn, deep=False):
    t = nt.Tracer(deep=deep)
    t.start()
    try:
        fn()
    finally:
        calls = t.stop()
    return calls


def test_entry_points_only_by_default_and_nested_calls_when_deep():
    with tempfile.TemporaryDirectory() as tmp:
        shallow = _trace(lambda: share.data_fingerprint(Path(tmp)))
        deep = _trace(lambda: share.data_fingerprint(Path(tmp)), deep=True)
    assert [c.name for c in shallow] == ["data_fingerprint"]
    names = [c.name for c in deep]
    assert names[0] == "data_fingerprint" and "raw_fingerprint" in names
    assert deep[names.index("raw_fingerprint")].depth == 1


def test_repeated_calls_are_aggregated_with_arguments():
    calls = _trace(lambda: [seasons.season_of_month(m) for m in (3, 4, 5)])
    assert len(calls) == 1 and calls[0].count == 3
    assert "month=3" in calls[0].args and calls[0].label == "kenya_rain.seasons.season_of_month"


def test_lambdas_called_by_pandas_inside_a_pipeline_function_are_not_listed():
    hourly = small_hourly(end="2016-01-10")
    calls = _trace(lambda: aggregate_daily(hourly), deep=True)
    assert [c.name for c in calls].count("aggregate_daily") == 1
    assert not any(c.name.startswith("<") for c in calls)


def test_profiler_is_restored_after_stop():
    import sys
    before = sys.getprofile()
    _trace(lambda: seasons.season_of_month(1))
    assert sys.getprofile() is before


def test_render_html_lists_functions_escapes_text_and_includes_source():
    calls = _trace(lambda: seasons.season_of_month(3))
    page = nt.render_html(calls)
    assert "kenya_rain.seasons.season_of_month" in page and "def season_of_month" in page
    assert "<script" not in page
    assert "no kenya_rain functions called" in nt.render_html([])
    assert "season_of_month" in nt.render_text(calls)


class FakeEvents:
    def __init__(self):
        self.hooks = {}

    def register(self, name, fn):
        self.hooks.setdefault(name, []).append(fn)

    def unregister(self, name, fn):
        self.hooks[name].remove(fn)


class FakeIP:
    def __init__(self):
        self.events = FakeEvents()


def test_enable_hooks_run_around_a_cell_and_disable_removes_them():
    ip, shown = FakeIP(), []
    assert nt.enable(ip=ip, display_fn=lambda calls, src: shown.append([c.name for c in calls])) is True
    (pre,), (post,) = ip.events.hooks["pre_run_cell"], ip.events.hooks["post_run_cell"]
    post()                                   # the enabling cell itself: nothing was traced, nothing shown
    assert shown == []
    pre()
    seasons.season_of_month(10)
    post()
    assert shown == [["season_of_month"]]
    nt.disable(ip)
    assert ip.events.hooks["pre_run_cell"] == [] and ip.events.hooks["post_run_cell"] == []


def test_enable_outside_ipython_is_a_harmless_no_op():
    assert nt.enable() is False
