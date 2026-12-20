"""Large request bodies are read only for callers the view serves (F-1)."""

import io

import pytest


def _count_spool(monkeypatch):
    from bananachat import app as app_mod

    spooled = {"bytes": 0, "files": 0}
    original = app_mod._Request._get_file_stream

    def counting(self, total_content_length, content_type, filename=None, content_length=None):
        stream = original(self, total_content_length, content_type, filename, content_length)
        spooled["files"] += 1
        write = stream.write

        def counted(data):
            spooled["bytes"] += len(data)
            return write(data)

        stream.write = counted
        return stream

    monkeypatch.setattr(app_mod._Request, "_get_file_stream", counting)
    return spooled


@pytest.mark.parametrize("url,field,size", [
    ("/admin/music/tracks", "track", 45 * 1024 * 1024),     # MAX_TRACK_BYTES 50 MiB
    ("/agents", "files", 18 * 1024 * 1024),                  # agents_max_upload_bytes 20 MiB (up to 200)
])
def test_f_1_anonymous_bodies_are_refused_before_they_are_read(app, monkeypatch, url, field, size):
    spooled = _count_spool(monkeypatch)
    anonymous = app.test_client()
    anonymous.post(url, data={field: (io.BytesIO(b"\0" * size), "x.bin")}, content_type="multipart/form-data")
    assert spooled["bytes"] < 2 * 1024 * 1024, "anonymous body spooled to a temporary file before CSRF refused it"


def test_g_1_a_user_without_cloud_sessions_gets_no_large_body_on_their_views(app, make_user, monkeypatch):
    from tests.app.fixtures import Browser

    make_user("dave")
    browser = Browser(app)
    browser.login("dave")
    spooled = _count_spool(monkeypatch)
    for url in ("/agents", "/agents/" + "0" * 32 + "/workspace/upload"):
        response = browser.client.post(url, data={"files": (io.BytesIO(b"\0" * (18 * 1024 * 1024)), "x.bin")},
                                       content_type="multipart/form-data")
        assert response.status_code == 413
    assert spooled["bytes"] < 2 * 1024 * 1024
