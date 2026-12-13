from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import mount_frontend


def make_app():
    app = FastAPI()

    @app.get("/api/ping")
    def ping():
        return {"ok": True}

    return app


def test_built_frontend_is_served_at_the_root(tmp_path):
    (tmp_path / "index.html").write_text("<h1>AI Library</h1>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('hi')")
    app = make_app()

    assert mount_frontend(app, tmp_path) is True
    client = TestClient(app)
    assert "AI Library" in client.get("/").text
    assert client.get("/assets/app.js").status_code == 200
    assert client.get("/api/ping").json() == {"ok": True}  # the API is not hidden by the files
    assert client.get("/api/nope").status_code == 404


def test_nothing_is_mounted_without_a_build(tmp_path):
    app = make_app()
    assert mount_frontend(app, tmp_path) is False
    assert TestClient(app).get("/").status_code == 404
