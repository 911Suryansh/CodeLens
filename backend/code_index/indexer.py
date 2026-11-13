from pathlib import Path

from .languages import detect_language
from .parser import parse_code
from .chunker import find_code_units, node_to_chunk

def read_source_file(path):
    path = Path(path)

    return path.read_bytes()


def index_file(path, repository_root):
    path = Path(path)
    repository_root = Path(repository_root)

    source_code = path.read_bytes()

    language = detect_language(path)

    if language is None:
        return []

    tree = parse_code(source_code, language)

    units = find_code_units(tree.root_node)

    relative_path = path.relative_to(repository_root)

    chunks = []

    if units:
        for unit in units:
            chunk = node_to_chunk(
                unit,
                source_code,
                str(relative_path),
                language,
            )

            chunks.append(chunk)

    else:
        chunks.append(
            {
                "file_path": str(relative_path),
                "language": language,
                "symbol": None,
                "chunk_type": "module",
                "start_line": 1,
                "end_line": len(source_code.splitlines()),
                "content": source_code.decode(errors="replace"),
            }
        )


    return chunks

