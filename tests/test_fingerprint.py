import tempfile
from pathlib import Path

from kenya_rain import fingerprint as fp
from kenya_rain.make_lock import requirement_names, resolve


def test_object_fingerprint_ignores_key_order_but_sees_changes():
    a = fp.object_fingerprint({"x": 1, "y": [1, 2]})
    assert a == fp.object_fingerprint({"y": [1, 2], "x": 1})
    assert a != fp.object_fingerprint({"x": 2, "y": [1, 2]})


def test_raw_fingerprint_changes_when_files_change_and_respects_city_filter():
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp)
        (raw / "nairobi").mkdir()
        (raw / "mombasa").mkdir()
        (raw / "nairobi" / "a.json").write_text("{}")
        base = fp.raw_fingerprint(raw)
        nairobi_only = fp.raw_fingerprint(raw, ["nairobi"])
        (raw / "mombasa" / "b.json").write_text("{}")
        assert fp.raw_fingerprint(raw) != base
        assert fp.raw_fingerprint(raw, ["nairobi"]) == nairobi_only  # unaffected by other cities


def test_is_current_needs_matching_stamp_and_existing_outputs():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        out, stamp = tmp / "out.csv", tmp / ".stamp.json"
        assert not fp.is_current(stamp, "abc", [out])  # nothing yet
        out.write_text("x")
        fp.write_stamp(stamp, "abc")
        assert fp.is_current(stamp, "abc", [out])
        assert not fp.is_current(stamp, "different", [out])
        out.unlink()
        assert not fp.is_current(stamp, "abc", [out])  # output missing -> rebuild


def test_lock_resolves_installed_requirements():
    with tempfile.TemporaryDirectory() as tmp:
        req = Path(tmp) / "requirements.txt"
        req.write_text("# comment\nnumpy>=1.26\n-r other.txt\nPyYAML>=6.0\n")
        assert requirement_names(req) == ["numpy", "PyYAML"]
    pins = resolve(["numpy", "PyYAML"])
    assert "numpy" in pins and "pyyaml" in pins
