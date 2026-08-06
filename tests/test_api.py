import io
import zipfile


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_analyze_python_upload(client):
    source = b"def append_item(item, items=[]):\n    items.append(item)\n    return items\n"
    response = client.post(
        "/api/analyze",
        data={"files": (io.BytesIO(source), "sample.py")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    report = response.get_json()
    assert report["summary"]["files"] == 1
    assert any(finding["rule"] == "PY001" for finding in report["findings"])
    assert "sample.py" in report["documentation"]


def test_analyze_zip(client):
    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("src/app.js", "const render = (name) => console.log(name);\n")
        archive.writestr("README.md", "ignored")
    archive_bytes.seek(0)

    response = client.post(
        "/api/analyze",
        data={"files": (archive_bytes, "project.zip")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    report = response.get_json()
    assert report["summary"]["files"] == 1
    assert report["metrics"][0]["file"] == "src/app.js"
    assert "README.md" in report["skipped_files"]


def test_rejects_unsupported_upload(client):
    response = client.post(
        "/api/analyze",
        data={"files": (io.BytesIO(b"hello"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert "No supported" in response.get_json()["error"]


def test_requires_file(client):
    response = client.post("/api/analyze")
    assert response.status_code == 400
