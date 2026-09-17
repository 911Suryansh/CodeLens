from pathlib import Path

from .filters import should_index_file


def scan_repository(repository_path):
    repository_path = Path(repository_path)

    indexed_files = []

    for path in repository_path.rglob("*"):
        if should_index_file(path):
            indexed_files.append(path)

    return indexed_files