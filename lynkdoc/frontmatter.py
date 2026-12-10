"""Front matter parsing.

LynkDoc ships a small YAML subset parser so that the builder works with a bare
Python installation.  When ``PyYAML`` happens to be installed it is used
instead, which adds support for every exotic YAML construct.

Supported subset (enough for front matter in practice):

* nested maps and lists, indented with spaces
* ``- key: value`` list entries that expand into objects
* single / double quoted strings, inline ``[a, b]`` lists, inline maps
* ``true``/``false``, ``null``, integers and floats
* literal ``|`` and folded ``>`` block scalars
"""

import re


def split_frontmatter(text):
    """Return ``(meta, body)`` where ``meta`` is the parsed front matter."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("\ufeff"):
        text = text[1:]
    if not text.startswith("---"):
        return {}, text

    lines = text.split("\n")
    if lines[0].strip() != "---":
        return {}, text

    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() in ("---", "..."):
            end = index
            break
    if end is None:
        return {}, text

    meta_text = "\n".join(lines[1:end])
    body = "\n".join(lines[end + 1:])
    return parse(meta_text), body


def parse(text):
    """Parse a YAML document (subset) into Python objects."""
    try:  # pragma: no cover - optional dependency
        import yaml

        loaded = yaml.safe_load(text)
        if loaded is None:
            return {}
        return loaded if isinstance(loaded, dict) else {}
    except ImportError:
        pass
    except Exception:
        # Malformed YAML: fall through to the tolerant built-in parser.
        pass
    return _Parser(text).parse()


# ---------------------------------------------------------------------------
# Minimal YAML implementation
# ---------------------------------------------------------------------------

_INT_RE = re.compile(r"^[+-]?\d+$")
_FLOAT_RE = re.compile(r"^[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?$")


class _Parser(object):
    def __init__(self, text):
        self.items = _tokenize(text)

    def parse(self):
        if not self.items:
            return {}
        value, _ = _parse_block(self.items, 0, self.items[0][0])
        return value if isinstance(value, dict) else {}


def _tokenize(text):
    """Flatten the document into ``(indent, content)`` tuples."""
    items = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        if raw.strip().startswith("#"):
            continue
        stripped = raw.lstrip(" ")
        if "\t" in raw[: len(raw) - len(stripped)]:
            # Tabs are illegal in YAML indentation; expand them defensively.
            raw = raw.replace("\t", "  ")
            stripped = raw.lstrip(" ")
        items.append((len(raw) - len(stripped), stripped.rstrip()))
    return items


def _parse_block(items, start, indent):
    if start >= len(items):
        return None, start
    if _is_list_item(items[start][1]):
        return _parse_list(items, start, indent)
    return _parse_map(items, start, indent)


def _parse_map(items, start, indent):
    result = {}
    index = start
    while index < len(items):
        level, content = items[index]
        if level < indent:
            break
        if level > indent:
            index += 1
            continue
        if _is_list_item(content):
            break

        key, separator, rest = _split_key(content)
        if not separator:
            index += 1
            continue
        rest = rest.strip()

        if rest in ("|", ">", "|-", ">-", "|+", ">+"):
            value, index = _parse_block_scalar(items, index + 1, indent, rest)
            result[key] = value
        elif rest:
            result[key] = _parse_scalar(rest)
            index += 1
        else:
            index += 1
            if index < len(items) and items[index][0] > indent:
                value, index = _parse_block(items, index, items[index][0])
                result[key] = value
            elif index < len(items) and items[index][0] == indent and _is_list_item(
                items[index][1]
            ):
                value, index = _parse_list(items, index, indent)
                result[key] = value
            else:
                result[key] = None
    return result, index


def _parse_list(items, start, indent):
    result = []
    index = start
    while index < len(items):
        level, content = items[index]
        if level != indent or not _is_list_item(content):
            break

        rest = content[2:].strip() if content != "-" else ""
        if not rest:
            index += 1
            if index < len(items) and items[index][0] > indent:
                value, index = _parse_block(items, index, items[index][0])
                result.append(value)
            else:
                result.append(None)
            continue

        if _looks_like_key(rest):
            key, _, value_text = _split_key(rest)
            entry = {}
            value_text = value_text.strip()
            entry[key] = _parse_scalar(value_text) if value_text else None
            index += 1
            if index < len(items) and items[index][0] > indent:
                extra, index = _parse_map(items, index, items[index][0])
                if isinstance(extra, dict):
                    entry.update(extra)
            result.append(entry)
        else:
            result.append(_parse_scalar(rest))
            index += 1
    return result, index


def _parse_block_scalar(items, start, indent, marker):
    lines = []
    index = start
    block_indent = None
    while index < len(items):
        level, content = items[index]
        if level <= indent:
            break
        if block_indent is None:
            block_indent = level
        lines.append(" " * max(0, level - block_indent) + content)
        index += 1
    if marker.startswith(">"):
        return " ".join(line.strip() for line in lines).strip(), index
    return "\n".join(lines), index


def _is_list_item(content):
    return content == "-" or content.startswith("- ")


def _looks_like_key(content):
    _, separator, _ = _split_key(content)
    return bool(separator)


def _split_key(content):
    in_single = in_double = False
    for index, char in enumerate(content):
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif char == ":" and not in_single and not in_double:
            if index + 1 >= len(content) or content[index + 1] in " \t":
                return _unquote(content[:index].strip()), ":", content[index + 1:]
    return content, "", ""


def _strip_comment(value):
    in_single = in_double = False
    for index, char in enumerate(value):
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif char == "#" and not in_single and not in_double:
            if index == 0 or value[index - 1] in " \t":
                return value[:index].rstrip()
    return value


def _unquote(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        inner = value[1:-1]
        if value[0] == '"':
            inner = (
                inner.replace("\\n", "\n")
                .replace("\\t", "\t")
                .replace('\\"', '"')
                .replace("\\\\", "\\")
            )
        else:
            inner = inner.replace("''", "'")
        return inner
    return value


def _parse_scalar(value):
    value = _strip_comment(value).strip()
    if not value:
        return ""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return _unquote(value)
    if value[0] == "[" and value[-1] == "]":
        return [_parse_scalar(part) for part in _split_inline(value[1:-1]) if part.strip()]
    if value[0] == "{" and value[-1] == "}":
        result = {}
        for part in _split_inline(value[1:-1]):
            key, separator, rest = _split_key(part.strip())
            if separator:
                result[key] = _parse_scalar(rest)
        return result
    lowered = value.lower()
    if lowered in ("true", "yes", "on"):
        return True
    if lowered in ("false", "no", "off"):
        return False
    if lowered in ("null", "~"):
        return None
    if _INT_RE.match(value):
        try:
            return int(value)
        except ValueError:
            return value
    if _FLOAT_RE.match(value):
        try:
            return float(value)
        except ValueError:
            return value
    return value


def _split_inline(value):
    parts = []
    depth = 0
    in_single = in_double = False
    current = ""
    for char in value:
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            if char in "[{":
                depth += 1
            elif char in "]}":
                depth -= 1
            elif char == "," and depth == 0:
                parts.append(current)
                current = ""
                continue
        current += char
    parts.append(current)
    return parts
