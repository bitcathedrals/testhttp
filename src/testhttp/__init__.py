import json
import re
from datetime import datetime

class StructuralException(Exception):
    pass

def handle_date(s, p):
    pass

def handle_number(s, p):
    pass

def handle_string(s, p):
    pass

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$")

def _is_date(value):
    if not isinstance(value, str) or not _DATE_RE.match(value):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False

def _json_type(value):
    """Classify a parsed JSON value. JSON has no date type, so an ISO-8601
    date/datetime string is treated as a 'date'."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "date" if _is_date(value) else "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    raise StructuralException(f"Unsupported JSON value: {value!r}")


_POP = object()  # sentinel marking "return from this element"

def test_payload(spec: json, payload: json):
    """Iterative depth-first walk of spec and payload in lockstep.

    `stack`  holds (name, s, p) work items (plus pop markers).
    `paths`  holds the names of the elements currently being traversed.
    """
    paths = []
    stack = [("$", spec, payload)]

    while stack:
        name, s, p = stack.pop()

        # Returning from an element: pop the path stack.
        if name is _POP:
            paths.pop()
            continue

        # Entering an element: push its name onto the path stack.
        paths.append(str(name))
        stack.append((_POP, None, None))  # schedule the pop for when children finish

        where = ".".join(paths)

        s_type = _json_type(s)
        p_type = _json_type(p)
        if s_type != p_type:
            raise StructuralException(
                f"Type mismatch at {where}: spec is {s_type}, payload is {p_type}"
            )

        if s_type == "string":
            handle_string(s, p)
        elif s_type == "number":
            handle_number(s, p)
        elif s_type == "date":
            handle_date(s, p)
        elif s_type == "object":
            children = []
            for key, s_child in s.items():
                if key not in p:
                    raise StructuralException(
                        f"Missing element at {where}.{key}: present in spec, absent in payload"
                    )
                children.append((key, s_child, p[key]))
            # reversed so the first key is processed first (pop from the end)
            stack.extend(reversed(children))
        elif s_type == "array":
            children = []
            for i, s_child in enumerate(s):
                if i >= len(p):
                    raise StructuralException(
                        f"Missing element at {where}[{i}]: present in spec, absent in payload"
                    )
                children.append((f"[{i}]", s_child, p[i]))
            stack.extend(reversed(children))
        # boolean / null: types already matched, nothing more to do
