CODE_UNIT_TYPES = {
    "class_definition",
    "function_definition",
}


def find_code_units(node):
    code_units = []

    if node.type in CODE_UNIT_TYPES:
        code_units.append(node)

    for child in node.children:
        code_units.extend(find_code_units(child))

    return code_units


def node_to_chunk(node, source_code, file_path, language):
    name_node = node.child_by_field_name("name")

    symbol = None

    if name_node:
        symbol = source_code[
            name_node.start_byte:name_node.end_byte
        ].decode(errors="replace")

    content = source_code[
        node.start_byte:node.end_byte
    ].decode(errors="replace")

    return {
        "file_path": file_path,
        "language": language,
        "symbol": symbol,
        "chunk_type": node.type,
        "start_line": node.start_point.row + 1,
        "end_line": node.end_point.row + 1,
        "content": content,
    }