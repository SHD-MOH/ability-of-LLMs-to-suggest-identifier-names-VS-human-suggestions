### this script defines rules for checking variable names in Java and JavaScript source code files
import os
import re

# Generic names shared by Java and JavaScript
GENERIC_COMMON = {
    "temp", "tmp", "data", "var", "val", "value", "foo", "bar", "baz",
    "thing", "stuff", "res", "result", "ret", "num", "number", "test",
    "x", "y", "z",
}

# Common list + extra generic names for each language
GENERIC = {
    ".java": GENERIC_COMMON | {"str", "string", "lst", "list", "obj", "item"},
    ".js": GENERIC_COMMON | {"obj", "arr", "item", "cb", "fn", "el"},
}


# Rule 1 (Java + JS): name is in the generic list 
def is_generic(name, ext):
    return len(name) == 1 or name.lower() in GENERIC[ext]


# Rule 2 (Java + JS, same): name ends with a number
def has_numbered_suffix(name, ext):
    return re.search(r"\d+$", name) is not None


# Rule 3 (Java + JS) : name breaks the language's naming convention
def violates_convention(name, ext):
    if ext == ".java":
        # Java: camelCase only
        return re.fullmatch(r"[a-z][a-zA-Z0-9]*", name) is None
    # JavaScript: camelCase or UPPER_SNAKE_CASE
    is_camel = re.fullmatch(r"[a-z$][a-zA-Z0-9$]*", name) is not None
    is_upper = re.fullmatch(r"[A-Z][A-Z0-9_]*", name) is not None
    return not (is_camel or is_upper)


RULES = {
    "generic": is_generic,
    "numbered_suffix": has_numbered_suffix,
    "bad_convention": violates_convention,
}



def check_name(name, filename):
    ext = os.path.splitext(filename)[1].lower()
    if ext not in GENERIC:
        raise ValueError(f"Unsupported file type: {ext}")
    res = {rule: fn(name, ext) for rule, fn in RULES.items()}
    res["any_violation"] = any(res.values())
    return res