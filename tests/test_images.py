"""Picture download logic, tested without internet (network calls are faked)."""

from robo_guess import images


def fake_api(license_name, missing=False):
    def api(host, **params):
        if "wikipedia" in host:
            return {"query": {"pages": [{"title": params["titles"], "pageimage": "Test.jpg"}]}}
        if missing:
            return {"query": {"pages": [{"missing": True}]}}
        return {"query": {"pages": [{"imageinfo": [{
            "url": "https://upload.example/Test.jpg", "thumburl": "https://upload.example/300px-Test.jpg",
            "descriptionurl": "https://commons.example/File:Test.jpg",
            "extmetadata": {"LicenseShortName": {"value": license_name},
                            "Artist": {"value": '<a href="x">Jane Photographer</a>'}}}]}]}}
    return api


def test_free_license_is_accepted(monkeypatch, tmp_path):
    monkeypatch.setattr(images, "IMAGE_DIR", tmp_path)
    monkeypatch.setattr(images, "CREDITS_FILE", tmp_path / "credits.json")
    monkeypatch.setattr(images, "_api", fake_api("CC BY-SA 4.0"))
    monkeypatch.setattr(images, "_get", lambda url, timeout=10: b"jpegdata")
    assert images.download("Test Person")
    assert images.image_path("Test Person").read_bytes() == b"jpegdata"
    credit = images.load_credits()["Test Person"]
    assert credit["author"] == "Jane Photographer" and credit["license"] == "CC BY-SA 4.0"


def test_non_free_or_missing_is_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(images, "IMAGE_DIR", tmp_path)
    monkeypatch.setattr(images, "_api", fake_api("Fair use"))
    assert images.find_image("X") is None
    monkeypatch.setattr(images, "_api", fake_api("CC0", missing=True))
    assert images.find_image("X") is None


def test_429_is_retried(monkeypatch):
    import io
    import urllib.error

    calls = []

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout, context):
        calls.append(1)
        if len(calls) < 3:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {"Retry-After": "0"}, None)
        return Resp(b"ok")

    monkeypatch.setattr(images.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(images.time, "sleep", lambda s: None)
    assert images._get("https://example.org/x") == b"ok"
    assert len(calls) == 3
