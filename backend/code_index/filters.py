from pathlib import Path

MAX_FILE_SIZE = 1 * 1024 * 1024
IGNORED_DIRECTORIES = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "coverage",
    "vendor",
    ".cache",
}


SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".c",
    ".h",
    ".cpp",
    ".cc",
    ".cxx",
    ".hpp",
    ".go",
    ".rs",
    ".php",
    ".rb",
    ".swift",
    ".kt",
    ".kts",
    ".cs",
    ".html",
    ".css",
    ".scss",
    ".sql",
    ".sh",
    ".bash",
    ".md",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".xml",
}

def should_index_file(path):
    path = Path(path)

    if any(
        part in IGNORED_DIRECTORIES
        for part in path.parts
    ):
        return False

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        return False

    if not path.is_file():
        return False

    if path.stat().st_size > MAX_FILE_SIZE:
        return False

    return True