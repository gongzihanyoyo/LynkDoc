"""A tiny, dependency free syntax highlighter.

The output intentionally mirrors the structure produced by Shiki (the
highlighter used by VitePress): every token becomes a ``<span class="tok-*">``
so the colours can be themed with plain CSS.  Only the most common languages
are supported; anything unknown is rendered as escaped plain text.
"""

import re

# Aliases -> canonical language name.
ALIASES = {
    "js": "javascript",
    "jsx": "javascript",
    "mjs": "javascript",
    "cjs": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "tsx": "typescript",
    "typescript": "typescript",
    "py": "python",
    "python": "python",
    "sh": "bash",
    "shell": "bash",
    "zsh": "bash",
    "bash": "bash",
    "console": "bash",
    "bat": "bash",
    "cmd": "bash",
    "html": "html",
    "htm": "html",
    "xml": "html",
    "svg": "html",
    "vue": "html",
    "css": "css",
    "scss": "css",
    "sass": "css",
    "less": "css",
    "json": "json",
    "jsonc": "json",
    "yaml": "yaml",
    "yml": "yaml",
    "md": "markdown",
    "markdown": "markdown",
    "diff": "diff",
    "patch": "diff",
    "text": "plain",
    "txt": "plain",
    "plain": "plain",
    "plaintext": "plain",
    "go": "go",
    "rust": "rust",
    "java": "java",
    "c": "c",
    "cpp": "cpp",
    "c++": "cpp",
    "cs": "csharp",
    "csharp": "csharp",
    "php": "php",
    "rb": "ruby",
    "ruby": "ruby",
    "sql": "sql",
    "ini": "ini",
    "toml": "ini",
    "dockerfile": "bash",
    "makefile": "bash",
}

_JAVASCRIPT_KEYWORDS = """
await break case catch class const continue debugger default delete do else
enum export extends false finally for from function get if implements import in
instanceof interface let new null of package private protected public return set
static super switch this throw true try typeof undefined var void while with yield
""".split()

_TYPESCRIPT_KEYWORDS = _JAVASCRIPT_KEYWORDS + """
as async declare infer is keyof namespace readonly satisfies type unique unknown
any boolean number string never object symbol bigint
""".split()

_PYTHON_KEYWORDS = """
and as assert async await break class continue def del elif else except False
finally for from global if import in is lambda None nonlocal not or pass raise
return True try while with yield match case
""".split()

_GO_KEYWORDS = """
break case chan const continue default defer else fallthrough for func go goto
if import interface map package range return select struct switch type var
nil true false iota
""".split()

_RUST_KEYWORDS = """
as async await break const continue crate dyn else enum extern false fn for if
impl in let loop match mod move mut pub ref return self Self static struct super
trait true type unsafe use where while
""".split()

_JAVA_KEYWORDS = """
abstract assert boolean break byte case catch char class const continue default
do double else enum extends final finally float for if implements import
instanceof int interface long native new null package private protected public
return short static strictfp super switch synchronized this throw throws
transient true false try void volatile while var record
""".split()

_C_KEYWORDS = """
auto break case char const continue default do double else enum extern float for
goto if inline int long register return short signed sizeof static struct switch
typedef union unsigned void volatile while NULL true false
""".split()

_CPP_KEYWORDS = _C_KEYWORDS + """
class namespace new delete public private protected virtual override template
typename using try catch throw constexpr nullptr auto bool
""".split()

_CSHARP_KEYWORDS = """
abstract as base bool break byte case catch char class const continue decimal
default delegate do double else enum event explicit extern false finally fixed
float for foreach goto if implicit in int interface internal is lock long
namespace new null object operator out override params private protected public
readonly ref return sbyte sealed short sizeof static string struct switch this
throw true try typeof uint ulong unchecked unsafe ushort using virtual void
volatile while var async await
""".split()

_PHP_KEYWORDS = """
abstract and array as break case catch class clone const continue declare default
do echo else elseif empty enddeclare endfor endforeach endif endswitch endwhile
extends final finally fn for foreach function global goto if implements include
include_once instanceof insteadof interface isset list namespace new null or
print private protected public require require_once return static switch throw
trait true false try unset use var while yield
""".split()

_RUBY_KEYWORDS = """
alias and begin break case class def defined? do else elsif end ensure false for
if in module next nil not or redo rescue retry return self super then true undef
unless until when while yield require require_relative attr_accessor
""".split()

_SQL_KEYWORDS = """
ADD ALL ALTER AND ANY AS ASC BETWEEN BY CASE CHECK COLUMN CONSTRAINT CREATE
DATABASE DEFAULT DELETE DESC DISTINCT DROP ELSE END EXISTS FOREIGN FROM FULL
GROUP HAVING IN INDEX INNER INSERT INTO IS JOIN KEY LEFT LIKE LIMIT NOT NULL
OFFSET ON OR ORDER OUTER PRIMARY REFERENCES RIGHT ROW SELECT SET TABLE THEN
UNION UNIQUE UPDATE VALUES VIEW WHEN WHERE
""".split()

_BASH_KEYWORDS = """
if then else elif fi for while do done case esac function in return local export
readonly declare unset shift trap set source alias echo exit break continue
""".split()


def _word_list(words):
    """Build a ``\\b(?:a|b)\\b`` alternation from a list of words."""
    words = sorted(set(words), key=len, reverse=True)
    return r"\b(?:" + "|".join(re.escape(word) for word in words) + r")\b"


def _clike(keywords, extra=""):
    return [
        (r"//[^\n]*", "comment"),
        (r"/\*[\s\S]*?(?:\*/|$)", "comment"),
        (r"`(?:\\[\s\S]|[^`\\])*`?", "string"),
        (r'"(?:\\.|[^"\\\n])*"?', "string"),
        (r"'(?:\\.|[^'\\\n])*'?", "string"),
        (r"\b(?:0[xX][0-9a-fA-F]+|0[bB][01]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\b", "number"),
        (r"@[A-Za-z_][\w.]*", "decorator"),
        (_word_list(keywords), "keyword"),
        (extra, "builtin"),
        (r"\b[A-Za-z_$][\w$]*(?=\s*\()", "func"),
        (r"\b[A-Z][A-Za-z0-9_$]*\b", "class"),
        (r"[{}()[\];,.:?!<>=+\-*/%&|^~]+", "punct"),
    ]


GRAMMARS = {
    "javascript": _clike(
        _JAVASCRIPT_KEYWORDS,
        r"\b(?:console|document|window|Math|JSON|Promise|Array|Object|String|Number|"
        r"Boolean|Date|RegExp|Error|Map|Set|Symbol|fetch|require|module|exports|"
        r"process|setTimeout|setInterval|localStorage)\b",
    ),
    "typescript": _clike(
        _TYPESCRIPT_KEYWORDS,
        r"\b(?:console|document|window|Math|JSON|Promise|Array|Object|String|Number|"
        r"Boolean|Date|RegExp|Error|Map|Set|Symbol|fetch|require|module|exports)\b",
    ),
    "python": [
        (r"#[^\n]*", "comment"),
        (r"(?:[rRbBuUfF]{1,2})?\"\"\"[\s\S]*?(?:\"\"\"|$)", "string"),
        (r"(?:[rRbBuUfF]{1,2})?'''[\s\S]*?(?:'''|$)", "string"),
        (r"(?:[rRbBuUfF]{1,2})?\"(?:\\.|[^\"\\\n])*\"?", "string"),
        (r"(?:[rRbBuUfF]{1,2})?'(?:\\.|[^'\\\n])*'?", "string"),
        (r"\b(?:0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?[jJ]?)\b", "number"),
        (r"@[A-Za-z_][\w.]*", "decorator"),
        (_word_list(_PYTHON_KEYWORDS), "keyword"),
        (
            r"\b(?:print|len|range|str|int|float|list|dict|set|tuple|bool|open|"
            r"isinstance|enumerate|zip|map|filter|sorted|sum|min|max|abs|type|"
            r"super|staticmethod|classmethod|property|Exception|ValueError|"
            r"KeyError|TypeError|self|cls)\b",
            "builtin",
        ),
        (r"\b[A-Za-z_][\w]*(?=\s*\()", "func"),
        (r"\b[A-Z][A-Za-z0-9_]*\b", "class"),
        (r"[{}()[\];,.:?!<>=+\-*/%&|^~]+", "punct"),
    ],
    "bash": [
        (r"(?<![$\\])#[^\n]*", "comment"),
        (r"'[^']*'", "string"),
        (r'"(?:\\.|[^"\\])*"', "string"),
        (r"\$\{[^}]*\}|\$[A-Za-z_]\w*|\$[0-9@*#?$!]", "variable"),
        (_word_list(_BASH_KEYWORDS), "keyword"),
        (r"(?:^|\s)--?[A-Za-z][\w-]*", "attr"),
        (r"\b\d+\b", "number"),
        (r"[|&;<>()\[\]{}=]+", "punct"),
    ],
    "html": [
        (r"<!--[\s\S]*?(?:-->|$)", "comment"),
        (r"<!DOCTYPE[^>]*>", "doctype"),
        (r"</?[A-Za-z][\w:.-]*", "tag"),
        (r"[A-Za-z_:][\w:.-]*(?=\s*=)", "attr"),
        (r'"[^"]*"|\'[^\']*\'', "string"),
        (r"(?:/>|/?>)", "punct"),
        (r"[{}()[\]<>=/]+", "punct"),
    ],
    "css": [
        (r"/\*[\s\S]*?(?:\*/|$)", "comment"),
        (r'"[^"]*"|\'[^\']*\'', "string"),
        (r"@[\w-]+", "keyword"),
        (r"!important\b", "keyword"),
        (r"--[\w-]+", "variable"),
        (r"#[0-9a-fA-F]{3,8}\b", "number"),
        (r"[\w-]+(?=\s*:)", "property"),
        (r"\b\d+(?:\.\d+)?(?:px|em|rem|%|vh|vw|vmin|vmax|s|ms|deg|fr|ch|ex|pt)?\b", "number"),
        (r"[{}();:,>+~*]+", "punct"),
    ],
    "json": [
        (r'"[^"\n]*"(?=\s*:)', "property"),
        (r'"[^"\n]*"', "string"),
        (r"\b(?:true|false|null)\b", "keyword"),
        (r"-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b", "number"),
        (r"[{}\[\],:]+", "punct"),
    ],
    "yaml": [
        (r"(?<![$\\])#[^\n]*", "comment"),
        (r"^\s*-?\s*[\w.$/-]+(?=\s*:)", "property"),
        (r'"[^"\n]*"|\'[^\']*\'', "string"),
        (r"\b(?:true|false|null|yes|no|on|off|~)\b", "keyword"),
        (r"&[\w-]+|\*[\w-]+", "variable"),
        (r"-?\b\d+(?:\.\d+)?\b", "number"),
        (r"[:\-\[\]{},|>]+", "punct"),
    ],
    "markdown": [
        (r"^ {0,3}#{1,6}(?=\s)", "keyword"),
        (r"```[^\n]*", "punct"),
        (r"`[^`\n]*`", "string"),
        (r"\*\*[^*\n]+\*\*|__[^_\n]+__", "strong"),
        (r"(?<!\*)\*[^*\n]+\*(?!\*)|(?<!_)_[^_\n]+_(?!_)", "em"),
        (r"^\s*[-*+] ", "punct"),
        (r"!?\[[^\]\n]*\]\([^)\n]*\)", "attr"),
        (r"^\s*>[^\n]*", "comment"),
    ],
    "go": _clike(_GO_KEYWORDS, r"\b(?:fmt|string|int|int64|error|make|len|append|nil|byte|rune|map|chan|range)\b"),
    "rust": _clike(_RUST_KEYWORDS, r"\b(?:String|Vec|Option|Result|Some|None|Ok|Err|println|format|vec)\b"),
    "java": _clike(_JAVA_KEYWORDS, r"\b(?:String|System|Object|Integer|List|Map|Set|Optional|Override)\b"),
    "c": _clike(_C_KEYWORDS),
    "cpp": _clike(_CPP_KEYWORDS, r"\b(?:std|string|vector|cout|cin|endl|size_t|auto)\b"),
    "csharp": _clike(_CSHARP_KEYWORDS, r"\b(?:Console|String|List|Dictionary|Task|var)\b"),
    "php": [
        (r"//[^\n]*|#[^\n]*", "comment"),
        (r"/\*[\s\S]*?(?:\*/|$)", "comment"),
        (r'"(?:\\.|[^"\\])*"?|\'(?:\\.|[^\'\\])*\'?', "string"),
        (r"\$[A-Za-z_]\w*", "variable"),
        (r"\b(?:0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?)\b", "number"),
        (_word_list(_PHP_KEYWORDS), "keyword"),
        (r"\b[A-Za-z_]\w*(?=\s*\()", "func"),
        (r"[{}()[\];,.:?!<>=+\-*/%&|^~$]+", "punct"),
    ],
    "ruby": [
        (r"#[^\n]*", "comment"),
        (r'"(?:\\.|[^"\\])*"?|\'(?:\\.|[^\'\\])*\'?', "string"),
        (r"\b(?:0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?)\b", "number"),
        (r"@@?[A-Za-z_]\w*", "variable"),
        (r":[A-Za-z_]\w*", "keyword"),
        (_word_list(_RUBY_KEYWORDS), "keyword"),
        (r"\b[A-Za-z_]\w*(?=\s*\()", "func"),
        (r"[{}()[\];,.:?!<>=+\-*/%&|^~]+", "punct"),
    ],
    "sql": [
        (r"--[^\n]*", "comment"),
        (r"/\*[\s\S]*?(?:\*/|$)", "comment"),
        (r"'[^']*'", "string"),
        (r"\b\d+(?:\.\d+)?\b", "number"),
        (r"\b(?:SELECT|FROM|WHERE|INSERT|UPDATE|DELETE|CREATE|TABLE|INDEX|JOIN|"
         r"GROUP|ORDER|BY|LIMIT|VALUES|SET|AND|OR|NOT|NULL|AS|ON|IN|IS|"
         r"PRIMARY|KEY|FOREIGN|REFERENCES|DEFAULT|UNIQUE|DATABASE|INTO|"
         r"select|from|where|insert|update|delete|create|table|join|group|order|by|limit)\b",
         "keyword"),
        (r"[(),;=<>*]+", "punct"),
    ],
    "ini": [
        (r"[;#][^\n]*", "comment"),
        (r"^\s*\[[^\]\n]*\]", "keyword"),
        (r"^[A-Za-z_][\w.-]*(?=\s*=)", "property"),
        (r'"[^"\n]*"|\'[^\'\n]*\'', "string"),
        (r"\b(?:true|false)\b", "keyword"),
        (r"-?\b\d+(?:\.\d+)?\b", "number"),
        (r"[=\[\]]", "punct"),
    ],
}

_CACHE = {}


def canonical(lang):
    """Return the canonical language name for ``lang`` (or ``None``)."""
    if not lang:
        return None
    key = lang.strip().lower()
    return ALIASES.get(key, key if key in GRAMMARS else None)


def _compile(lang):
    if lang in _CACHE:
        return _CACHE[lang]
    patterns, classes = [], {}
    for index, (pattern, cls) in enumerate(GRAMMARS[lang]):
        if not pattern:
            continue
        patterns.append("(?P<g%d>%s)" % (index, pattern))
        classes["g%d" % index] = cls
    combined = re.compile("|".join(patterns), re.MULTILINE) if patterns else None
    _CACHE[lang] = (combined, classes)
    return _CACHE[lang]


def escape(text):
    """HTML-escape a code snippet."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def highlight_lines(code, lang):
    """Highlight ``code`` and return a list of HTML strings, one per line."""
    canonical_lang = canonical(lang)
    code = code.replace("\r\n", "\n").replace("\r", "\n")

    if canonical_lang == "diff":
        return _highlight_diff(code)
    if not canonical_lang or canonical_lang == "plain":
        return [escape(line) for line in code.split("\n")]

    regex, classes = _compile(canonical_lang)
    if regex is None:
        return [escape(line) for line in code.split("\n")]

    segments = []
    position = 0
    for match in regex.finditer(code):
        if match.start() > position:
            segments.append((code[position:match.start()], None))
        cls = classes.get(match.lastgroup) if match.lastgroup else None
        segments.append((match.group(0), cls))
        position = match.end()
    if position < len(code):
        segments.append((code[position:], None))
    if not segments:
        segments = [("", None)]

    lines = [[]]
    for text, cls in segments:
        parts = text.split("\n")
        for index, part in enumerate(parts):
            if index:
                lines.append([])
            if part:
                lines[-1].append((part, cls))

    output = []
    for line in lines:
        buffer = []
        for text, cls in line:
            escaped = escape(text)
            if cls:
                buffer.append('<span class="tok-%s">%s</span>' % (cls, escaped))
            else:
                buffer.append(escaped)
        output.append("".join(buffer))
    return output


def _highlight_diff(code):
    output = []
    for line in code.split("\n"):
        escaped = escape(line)
        if line.startswith("+") and not line.startswith("+++"):
            output.append('<span class="tok-insert">%s</span>' % escaped)
        elif line.startswith("-") and not line.startswith("---"):
            output.append('<span class="tok-delete">%s</span>' % escaped)
        elif line.startswith("@@"):
            output.append('<span class="tok-meta">%s</span>' % escaped)
        else:
            output.append(escaped)
    return output
