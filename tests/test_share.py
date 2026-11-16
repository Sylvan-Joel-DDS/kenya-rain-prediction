import json
import tempfile
import zipfile
from pathlib import Path

from kenya_rain import share


def _make_raw(root: Path):
    for city in ("nairobi", "mombasa"):
        d = root / city
        d.mkdir(parents=True)
        (d / f"{city}_20160101_20161231.json").write_text(json.dumps({"city": city, "x": [1, 2, 3]}))
    (root / "manifest.jsonl").write_text('{"params": {"models": "era5"}}\n')


def test_pack_then_unpack_reproduces_files_and_fingerprint():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        src, dst = tmp / "src", tmp / "dst"
        _make_raw(src)
        info = share.pack_raw(src, tmp / "out" / "pack.zip")
        assert info["files"] == 2 and info["cities"] == ["mombasa", "nairobi"]
        res = share.unpack_raw(tmp / "out" / "pack.zip", dst)
        assert res["extracted"] == 2 and res["matches_pack"] is True
        assert (dst / "nairobi" / "nairobi_20160101_20161231.json").read_text() == \
            (src / "nairobi" / "nairobi_20160101_20161231.json").read_text()
        assert not (dst / "manifest.jsonl").exists()  # machine-specific, never extracted
        again = share.unpack_raw(tmp / "out" / "pack.zip", dst)
        assert again["extracted"] == 0 and again["skipped_existing"] == 2


def test_unpack_handles_wrapper_folder_and_ignores_unsafe_or_foreign_entries():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        zpath = tmp / "drive_download.zip"
        with zipfile.ZipFile(zpath, "w") as zf:
            zf.writestr("open_meteo/nairobi/nairobi_a.json", "{}")   # wrapper folder from a manual zip
            zf.writestr("../evil.json", "{}")                         # path traversal attempt
            zf.writestr("readme.txt", "hello")
            zf.writestr("nakuru/notes.csv", "a,b")
        raw = tmp / "raw"
        res = share.unpack_raw(zpath, raw)
        assert res["extracted"] == 1 and res["matches_pack"] is None
        assert (raw / "nairobi" / "nairobi_a.json").exists()
        assert not (tmp / "evil.json").exists() and not (raw.parent / "evil.json").exists()
        assert [p.name for p in raw.rglob("*") if p.is_file()] == ["nairobi_a.json"]
