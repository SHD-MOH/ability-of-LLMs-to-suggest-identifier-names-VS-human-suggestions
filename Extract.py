## this script extracts variable names from Java and JavaScript source code files using the Tree-sitter library
import os
import tree_sitter_java as tsjava
import tree_sitter_javascript as tsjs
from tree_sitter import Language, Parser

PARSERS = {
    ".java": Parser(Language(tsjava.language())),
    ".js": Parser(Language(tsjs.language())),
}


def _walk(node):
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(reversed(n.children))


def _identifiers(node):
    if node is None:
        return []
    if node.type in ("identifier", "shorthand_property_identifier_pattern"):
        return [node]
    if node.type == "assignment_pattern":
        return _identifiers(node.child_by_field_name("left"))
    found = []
    for child in node.children:
        found.extend(_identifiers(child))
    return found


def _extract_java(root):
    out = []
    for n in _walk(root):
        if n.type == "variable_declarator":
            parent = n.parent
            if parent is None or parent.type != "local_variable_declaration":
                continue
            name = n.child_by_field_name("name")
            out.append(("variable", name.text.decode(), name.start_point[0] + 1))
    return out


def _extract_js(root):
    out = []
    for n in _walk(root):
        if n.type == "variable_declarator":
            parent = n.parent
            if parent is None or parent.type not in ("lexical_declaration", "variable_declaration"):
                continue
            for ident in _identifiers(n.child_by_field_name("name")):
                out.append(("variable", ident.text.decode(), ident.start_point[0] + 1))
    return out


def extract_variable_names(code, filename):
    ext = os.path.splitext(filename)[1].lower()
    if ext not in PARSERS:
        raise ValueError(f"Unsupported file type: {ext}")
    tree = PARSERS[ext].parse(code.encode("utf-8"))
    return _extract_java(tree.root_node) if ext == ".java" else _extract_js(tree.root_node)