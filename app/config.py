import os


class Config:
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "10")) * 1024 * 1024
    MAX_FILES = int(os.getenv("MAX_FILES", "200"))
    MAX_FILE_BYTES = int(os.getenv("MAX_FILE_KB", "512")) * 1024
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:3b")
    OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "90"))
    JSON_SORT_KEYS = False
