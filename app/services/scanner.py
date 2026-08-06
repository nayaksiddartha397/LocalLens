import io
import posixpath
import zipfile
from pathlib import PurePosixPath

from werkzeug.datastructures import FileStorage

from app.models import SourceFile


LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
}

IGNORED_PARTS = {
    ".git",
    ".idea",
    ".vscode",
    "__pycache__",
    "dist",
    "build",
    "node_modules",
    "venv",
    ".venv",
}


class UploadError(ValueError):
    pass


def _safe_path(name: str) -> str | None:
    normalized = posixpath.normpath(name.replace("\\", "/"))
    path = PurePosixPath(normalized)
    if path.is_absolute() or ".." in path.parts or any(part in IGNORED_PARTS for part in path.parts):
        return None
    return str(path)


def _decode(data: bytes, path: str, max_file_bytes: int) -> str:
    if len(data) > max_file_bytes:
        raise UploadError(f"{path} exceeds the per-file size limit")
    if b"\x00" in data:
        raise UploadError(f"{path} appears to be a binary file")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise UploadError(f"{path} is not valid UTF-8") from exc


def _source(path: str, data: bytes, max_file_bytes: int) -> SourceFile | None:
    suffix = PurePosixPath(path).suffix.lower()
    language = LANGUAGES.get(suffix)
    if not language:
        return None
    return SourceFile(path=path, content=_decode(data, path, max_file_bytes), language=language)


def collect_sources(
    uploads: list[FileStorage], max_files: int = 200, max_file_bytes: int = 512 * 1024
) -> tuple[list[SourceFile], list[str]]:
    sources: list[SourceFile] = []
    skipped: list[str] = []

    for upload in uploads:
        filename = _safe_path(upload.filename or "")
        if not filename:
            skipped.append(upload.filename or "unnamed file")
            continue
        data = upload.read()

        if filename.lower().endswith(".zip"):
            try:
                archive = zipfile.ZipFile(io.BytesIO(data))
            except zipfile.BadZipFile as exc:
                raise UploadError(f"{filename} is not a valid ZIP archive") from exc

            members = [item for item in archive.infolist() if not item.is_dir()]
            if len(members) > max_files:
                raise UploadError(f"ZIP archive contains more than {max_files} files")

            total_uncompressed = sum(item.file_size for item in members)
            if total_uncompressed > max_files * max_file_bytes:
                raise UploadError("ZIP archive expands beyond the allowed size")

            for member in members:
                member_path = _safe_path(member.filename)
                if not member_path:
                    skipped.append(member.filename)
                    continue
                try:
                    candidate = _source(member_path, archive.read(member), max_file_bytes)
                except UploadError:
                    skipped.append(member_path)
                    continue
                if candidate:
                    sources.append(candidate)
                else:
                    skipped.append(member_path)
        else:
            candidate = _source(filename, data, max_file_bytes)
            if candidate:
                sources.append(candidate)
            else:
                skipped.append(filename)

        if len(sources) > max_files:
            raise UploadError(f"Upload contains more than {max_files} supported source files")

    deduplicated = {source.path: source for source in sources}
    return list(deduplicated.values()), skipped
