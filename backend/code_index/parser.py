from tree_sitter import Language, Parser
import tree_sitter_python as tspython


PYTHON_LANGUAGE = Language(tspython.language())


def parse_code(source_code, language):
    if language == "python":
        parser = Parser(PYTHON_LANGUAGE)
        return parser.parse(source_code)

    raise ValueError(f"Unsupported language: {language}")