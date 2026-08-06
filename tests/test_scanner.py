import io
import zipfile

from werkzeug.datastructures import FileStorage

from app.services.scanner import collect_sources


def test_zip_path_traversal_is_skipped():
    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("../../outside.py", "print('unsafe')")
        archive.writestr("safe.py", "print('safe')")
    archive_bytes.seek(0)
    upload = FileStorage(stream=archive_bytes, filename="code.zip")

    sources, skipped = collect_sources([upload])

    assert [source.path for source in sources] == ["safe.py"]
    assert "../../outside.py" in skipped


def test_dependencies_are_ignored():
    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("node_modules/library/index.js", "eval('x')")
        archive.writestr("src/index.js", "const ok = true;")
    archive_bytes.seek(0)

    sources, _ = collect_sources([FileStorage(stream=archive_bytes, filename="code.zip")])
    assert [source.path for source in sources] == ["src/index.js"]
