"""A formula in plain characters, from its TeX or its MathML, or a refusal (v1-e09-t75).

`1.07^{10}` is "1.07^10" and `\\frac{5}{9}\\times 1.85\\%` is "5/9 × 1.85%": the page's own symbols on one
line, with `^` before what is raised, as the coach writes it, and `_` before what is lowered. A bracket is
added only where the line would otherwise say something else: "10^(n+1)".

**Nothing is guessed.** What one line cannot say raises :class:`CannotSay`: a sum or an integral, a
fraction whose parts are more than one term or that has a term beside it, a matrix, an accent, and any
command or element this module does not know. A caller then names the formula and never writes it.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum, auto
from typing import Final, cast

from debate_core.integrations.page_markup import HtmlElement

__all__ = ["CannotSay", "in_one_form", "label_in_plain_text", "mathml_in_plain_text", "tex_in_plain_text"]


class CannotSay(ValueError):
    """The formula has a part that plain characters on one line do not say."""


class _Is(Enum):
    NUMBER = auto()
    LETTER = auto()
    WORDS = auto()
    """A function's name, or text set in a formula. Text keeps its own spaces."""
    RELATION = auto()
    SIGN = auto()
    """An operator between two terms, or before one."""
    SLASH = auto()
    OPENS = auto()
    CLOSES = auto()
    COMMA = auto()
    AFTER = auto()
    """What belongs to the term before it: %, a degree sign, a prime."""
    OTHER = auto()
    UNSEEN = auto()
    """MathML's invisible multiplication sign or comma."""


@dataclass(frozen=True, slots=True)
class _Mark:
    text: str
    kind: _Is


@dataclass(frozen=True, slots=True)
class _Space:
    """A space the page shows inside a formula."""


@dataclass(frozen=True, slots=True)
class _Scripts:
    base: _Row
    lowered: _Row | None
    raised: _Row | None


@dataclass(frozen=True, slots=True)
class _Fraction:
    top: _Row
    bottom: _Row


@dataclass(frozen=True, slots=True)
class _Root:
    inside: _Row


type _Part = _Mark | _Space | _Scripts | _Fraction | _Root
type _Row = tuple[_Part, ...]

_RELATIONS: Final = (
    "=\u2248\u2260<>\u2264\u2265\u226a\u226b\u2261\u223c\u2243\u2245\u221d\u2208\u2209"
    "\u2192\u2190\u21d2\u21d4\u2194\u21a6\u2282\u2286"
)
_SIGNS: Final = "+-\u2212\u00b1\u2213\u00d7\u00b7\u22c5\u00f7*\u2217\u2227\u2228\u222a\u2229"
_AFTER: Final = "%\u2030\u00b0!\u2032\u2033'"
_OTHER: Final = (
    "$\u20ac\u00a3|\u2016\u221e\u2202\u2207\u2026\u22ef\u2200\u2203\u00ac\u2205\u210f\u2113"
    ".:#&\u2020\u2021\u2022"
)
_SAME: Final = {"\u22c5": "\u00b7", "\u2217": "*", "'": "\u2032", "\u22ef": "\u2026", "\u2215": "/"}
"""Characters that look alike, written one way."""
_NOTHING: Final = "\u200b\u2060\u2061\ufeff"
"""Zero-width characters, and the invisible sign that a function is applied."""

_GREEK_NAMES: Final = (
    "alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi pi "
    "varpi rho varrho sigma varsigma tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda Xi "
    "Pi Sigma Upsilon Phi Psi Omega ell hbar"
)
_GREEK: Final = dict(
    zip(
        _GREEK_NAMES.split(),
        "\u03b1\u03b2\u03b3\u03b4\u03f5\u03b5\u03b6\u03b7\u03b8\u03d1\u03b9\u03ba\u03bb\u03bc\u03bd\u03be"
        "\u03c0\u03d6\u03c1\u03f1\u03c3\u03c2\u03c4\u03c5\u03d5\u03c6\u03c7\u03c8\u03c9\u0393\u0394\u0398"
        "\u039b\u039e\u03a0\u03a3\u03a5\u03a6\u03a8\u03a9\u2113\u210f",
        strict=True,
    )
)
_SYMBOLS: Final = {
    "times": "\u00d7", "cdot": "\u00b7", "div": "\u00f7", "pm": "\u00b1", "mp": "\u2213", "ast": "*",
    "approx": "\u2248", "neq": "\u2260", "ne": "\u2260", "le": "\u2264", "leq": "\u2264", "ge": "\u2265",
    "geq": "\u2265", "lt": "<", "gt": ">", "ll": "\u226a", "gg": "\u226b", "equiv": "\u2261",
    "sim": "\u223c", "simeq": "\u2243", "cong": "\u2245", "propto": "\u221d", "in": "\u2208",
    "notin": "\u2209", "to": "\u2192", "rightarrow": "\u2192", "leftarrow": "\u2190",
    "Rightarrow": "\u21d2", "implies": "\u21d2", "iff": "\u21d4", "Leftrightarrow": "\u21d4",
    "leftrightarrow": "\u2194", "mapsto": "\u21a6", "subset": "\u2282", "subseteq": "\u2286",
    "wedge": "\u2227", "vee": "\u2228", "cup": "\u222a", "cap": "\u2229", "infty": "\u221e",
    "partial": "\u2202", "nabla": "\u2207", "forall": "\u2200", "exists": "\u2203", "neg": "\u00ac",
    "emptyset": "\u2205", "ldots": "\u2026", "dots": "\u2026", "cdots": "\u2026", "circ": "\u00b0",
    "degree": "\u00b0", "prime": "\u2032", "dagger": "\u2020", "ddagger": "\u2021", "%": "%", "$": "$",
    "#": "#", "&": "&", "|": "\u2016", "vert": "|", "mid": "|", "lvert": "|", "rvert": "|",
    "lbrace": "{", "rbrace": "}", "{": "{", "}": "}", "lbrack": "[", "rbrack": "]", "langle": "\u27e8",
    "rangle": "\u27e9", "colon": ":", "bullet": "\u2022",
}  # fmt: skip
_FUNCTION_NAMES: Final = (
    "log ln lg exp sin cos tan cot sec csc sinh cosh tanh arcsin arccos arctan max min sup inf det dim "
    "gcd Pr arg deg ker"
)
_FUNCTIONS: Final = frozenset(_FUNCTION_NAMES.split())
_OPENS: Final = "([{\u27e8"
_CLOSES: Final = ")]}\u27e9"
_SPACES: Final = frozenset({" ", ",", ";", ":", ">", "quad", "qquad", "enspace", "thinspace"})
_NO_MARK: Final = frozenset({"!", "displaystyle", "textstyle", "scriptstyle", "negthinspace", "nolimits"})
_FRACTIONS: Final = frozenset({"frac", "dfrac", "tfrac", "cfrac"})
_TEXT: Final = frozenset({"text", "textrm", "textnormal", "mbox", "textbf", "textit"})
_UPRIGHT: Final = frozenset({"mathrm", "operatorname", "mathbf", "mathit", "boldsymbol", "bm", "mathsf"})
_SIZES: Final = re.compile(r"[Bb]igg?[lrm]?")

_DOUBLE_STRUCK: Final = {"C": "\u2102", "H": "\u210d", "N": "\u2115", "P": "\u2119", "Q": "\u211a",
                         "R": "\u211d", "Z": "\u2124"}  # fmt: skip


def _double_struck(letter: str) -> str:
    if len(letter) != 1 or not "A" <= letter <= "Z":
        raise CannotSay("a letter with no double-struck form")
    return _DOUBLE_STRUCK.get(letter) or chr(0x1D538 + ord(letter) - ord("A"))


def _mark(character: str) -> _Mark:
    """One character of a formula; a refusal for one whose place in it is not known."""
    character = _SAME.get(character, character)
    for characters, kind in (
        (_RELATIONS, _Is.RELATION),
        (_SIGNS, _Is.SIGN),
        (_OPENS, _Is.OPENS),
        (_CLOSES, _Is.CLOSES),
        (_AFTER, _Is.AFTER),
        (_OTHER, _Is.OTHER),
        ("/", _Is.SLASH),
        (",;", _Is.COMMA),
    ):
        if character in characters:
            return _Mark(character, kind)
    if character.isalpha():
        return _Mark(character, _Is.LETTER)
    raise CannotSay("a character this module does not know")


# --------------------------------------------------------------------------------------------
# TeX
# --------------------------------------------------------------------------------------------

_TOKEN: Final = re.compile(r"\\([A-Za-z]+)\s*|\\(.)|(\d+(?:[.,]\d+)*|\.\d+)|(\s+)|(.)", re.DOTALL)
_NUMBER_TOKEN: Final = re.compile(r"\d+(?:[.,]\d+)*|\.\d+")


@dataclass(frozen=True, slots=True)
class _Token:
    text: str
    command: bool
    end: int


class _Tex:
    def __init__(self, source: str) -> None:
        self._source = source
        self._tokens = [
            _Token(found[1] or found[2] or found[0], bool(found[1] or found[2]), found.end())
            for found in _TOKEN.finditer(source)
        ]
        self._at = 0

    def parse(self) -> _Row:
        row = self._row(until=None)
        if self._at < len(self._tokens):
            raise CannotSay("a bracket that nothing opened")
        return row

    def _peek(self) -> _Token | None:
        while self._at < len(self._tokens) and self._tokens[self._at].text.isspace():
            if self._tokens[self._at].command:
                break  # "\ ", a space that shows
            self._at += 1
        return self._tokens[self._at] if self._at < len(self._tokens) else None

    def _next(self) -> _Token:
        token = self._peek()
        if token is None:
            raise CannotSay("a formula that breaks off")
        self._at += 1
        return token

    def _row(self, until: str | None) -> _Row:
        parts: list[_Part] = []
        while (token := self._peek()) is not None:
            if token.text == until and (token.command == (until == "right")):
                self._at += 1
                return tuple(parts)
            if not token.command and token.text == "}":
                break
            if not token.command and token.text in {"^", "_"}:
                base = self._base(parts)
                lowered, raised = self._scripts()
                parts.append(_Scripts(base, lowered, raised))
            else:
                parts.extend(self._part())
        if until is not None:
            raise CannotSay("a bracket that nothing closes")
        return tuple(parts)

    @staticmethod
    def _base(parts: list[_Part]) -> _Row:
        if not parts or isinstance(parts[-1], _Space):
            return ()
        if isinstance(parts[-1], _Scripts):
            raise CannotSay("a script on a script")
        return (parts.pop(),)

    def _scripts(self) -> tuple[_Row | None, _Row | None]:
        found: dict[str, _Row] = {}
        while (token := self._peek()) is not None and not token.command and token.text in {"^", "_"}:
            if token.text in found:
                raise CannotSay("two scripts in one place")
            self._at += 1
            found[token.text] = self._argument()
        return found.get("_"), found.get("^")

    def _argument(self) -> _Row:
        """What a command or a script takes: a group in braces, or the one thing after it."""
        token = self._next()
        if not token.command and token.text == "{":
            return self._row(until="}")
        if not token.command and _NUMBER_TOKEN.fullmatch(token.text) and len(token.text) > 1:
            # TeX raises the 4 alone in "10^45", and its writer may have meant 45.
            raise CannotSay("a number that may be raised in part")
        self._at -= 1
        return self._part()

    def _part(self) -> _Row:
        token = self._next()
        if token.command:
            return self._command(token.text)
        if token.text == "{":
            return self._row(until="}")
        if _NUMBER_TOKEN.fullmatch(token.text):
            return (_Mark(token.text, _Is.NUMBER),)
        if token.text == "~":
            return (_Space(),)
        if token.text in {"%", "&", "}", "#"}:
            raise CannotSay("TeX that sets no formula")
        if token.text in _NOTHING:
            return ()
        return (_mark(token.text),)

    def _command(self, name: str) -> _Row:
        if name in _SPACES or name.isspace():
            return (_Space(),)
        if name in _NO_MARK or _SIZES.fullmatch(name):
            return ()
        if name in _GREEK:
            return (_Mark(_GREEK[name], _Is.LETTER),)
        if name in _SYMBOLS:
            return (_mark(_SYMBOLS[name]),)
        if name in _FUNCTIONS:
            return (_Mark(name, _Is.WORDS),)
        if name in _FRACTIONS:
            return (_Fraction(self._argument(), self._argument()),)
        if name == "sqrt":
            following = self._peek()
            if following is not None and following.text == "[" and not following.command:
                raise CannotSay("a root that is not a square root")
            return (_Root(self._argument()),)
        if name in _TEXT:
            return (_Mark(self._raw_group(), _Is.WORDS),)
        if name in _UPRIGHT:
            return _upright(self._argument())
        if name == "mathbb":
            return tuple(
                _Mark(_double_struck(part.text if isinstance(part, _Mark) else ""), _Is.LETTER)
                for part in self._argument()
            )
        if name == "left":
            opened = self._delimiter()
            inside = self._row(until="right")
            return (opened, *inside, self._delimiter())
        raise CannotSay("a command this module does not know")

    def _delimiter(self) -> _Mark:
        token = self._next()
        if token.command and token.text not in _SYMBOLS:
            raise CannotSay("a bracket this module does not know")
        mark = _mark(_SYMBOLS[token.text] if token.command else token.text)
        if mark.text == "." or mark.kind not in {_Is.OPENS, _Is.CLOSES, _Is.OTHER}:
            raise CannotSay("a bracket with no other side")
        return mark

    def _raw_group(self) -> str:
        if self._next().text != "{":
            raise CannotSay("text without its braces")
        start = self._tokens[self._at - 1].end
        while self._at < len(self._tokens):
            token = self._tokens[self._at]
            self._at += 1
            if token.command or token.text in {"{", "$"}:
                raise CannotSay("text with commands in it")
            if token.text == "}":
                return self._source[start : token.end - 1]
        raise CannotSay("text without its braces")


def _upright(row: _Row) -> _Row:
    """Letters set in one upright word are a word: `\\mathrm{food}`."""
    if len(row) > 1 and all(isinstance(part, _Mark) and part.kind is _Is.LETTER for part in row):
        return (_Mark("".join(cast(_Mark, part).text for part in row), _Is.WORDS),)
    return row


# --------------------------------------------------------------------------------------------
# MathML
# --------------------------------------------------------------------------------------------

_ROWS: Final = frozenset({"math", "mrow", "mstyle", "mpadded"})
_PLAIN_VARIANTS: Final = frozenset({"", "normal", "bold", "italic", "bold-italic"})
_LEAVES: Final = frozenset({"mi", "mn", "mo", "mtext", "ms"})


def _name(element: HtmlElement) -> str | None:
    tag = cast(object, element.tag)
    return tag.rpartition("}")[2].lower() if isinstance(tag, str) else None


def _of_mathml(element: HtmlElement) -> _Row:
    name = _name(element)
    children = [child for child in element if _name(child) is not None]
    if name in _LEAVES:
        return _leaf(name, "".join(str(piece) for piece in element.itertext()), element)
    if name in _ROWS:
        return tuple(part for child in children for part in _of_mathml(child))
    if name == "semantics" and children:
        return _of_mathml(children[0])
    if name == "mspace":
        return (_Space(),)
    if name == "mfrac" and len(children) == 2 and _name_of_line(element) not in {"0", "0px", "0pt", "0em"}:
        return (_Fraction(_of_mathml(children[0]), _of_mathml(children[1])),)
    if name == "msqrt":
        return (_Root(tuple(part for child in children for part in _of_mathml(child))),)
    if name in {"msup", "msub"} and len(children) == 2:
        base, script = map(_of_mathml, children)
        return (_scripted(base, None, script) if name == "msup" else _scripted(base, script, None),)
    if name == "msubsup" and len(children) == 3:
        base, lowered, raised = map(_of_mathml, children)
        return (_scripted(base, lowered, raised),)
    raise CannotSay("an element this module does not know")


def _name_of_line(fraction: HtmlElement) -> str:
    return (fraction.get("linethickness") or "").strip().lower()


def _scripted(base: _Row, lowered: _Row | None, raised: _Row | None) -> _Scripts:
    if any(isinstance(part, _Scripts) for part in base):
        raise CannotSay("a script on a script")
    return _Scripts(base, lowered, raised)


def _leaf(name: str, text: str, element: HtmlElement) -> _Row:
    text = "".join(character for character in text if character not in _NOTHING)
    variant = (element.get("mathvariant") or "").strip().lower()
    shown = text.strip()
    if name in {"mtext", "ms"}:
        return (_Mark(text, _Is.WORDS),) if shown else (_Space(),)
    if variant == "double-struck":
        return (_Mark(_double_struck(shown), _Is.LETTER),)
    if variant not in _PLAIN_VARIANTS:
        raise CannotSay("a letter whose style means something")
    if not shown:
        return ()
    if shown in {"\u2062", "\u2063"}:
        return (_Mark("", _Is.UNSEEN),)
    if name == "mn":
        if not re.fullmatch(r"[-\u2212]?[\d.,\u00a0\u2009 ]*\d[\d.,]*", shown):
            raise CannotSay("a number this module does not know")
        return (_Mark(shown, _Is.NUMBER),)
    if shown.isascii() and shown.isalpha() and len(shown) > 1:
        return (_Mark(shown, _Is.WORDS),)
    return tuple(map(_mark, shown))


# --------------------------------------------------------------------------------------------
# One line
# --------------------------------------------------------------------------------------------


def _line(row: _Row, *, tight: bool = False) -> str:
    """The row on one line. `tight` leaves out the spaces around its signs, as a power is written."""
    parts = _with_numbers_joined(row)
    written = ""
    for at, part in enumerate(parts):
        before = parts[at - 1] if at else None
        after = parts[at + 1] if at + 1 < len(parts) else None
        written += _written(part, before, after, written, tight=tight)
    return " ".join(written.split())


def _with_numbers_joined(row: _Row) -> list[_Part]:
    """The row without a space at its edge or beside another, and with a number's digits in one mark."""
    parts: list[_Part] = []
    for at, part in enumerate(row):
        before = parts[-1] if parts else None
        if isinstance(part, _Space) and (before is None or isinstance(before, _Space)):
            continue
        if _is(part, _Is.UNSEEN):
            continue
        if _is(part, _Is.NUMBER) and _is(row[at - 1] if at else None, _Is.UNSEEN) and _is(before, _Is.NUMBER):
            raise CannotSay("two numbers side by side")
        if _is(part, _Is.NUMBER) and _is(before, _Is.NUMBER):
            parts[-1] = _Mark(cast(_Mark, before).text + cast(_Mark, part).text, _Is.NUMBER)
            continue
        if _is(part, _Is.NUMBER) and _is(before, _Is.COMMA) and len(parts) > 1 and _is(parts[-2], _Is.NUMBER):
            comma, number = cast(_Mark, parts.pop()), cast(_Mark, parts.pop())
            text = cast(_Mark, part).text
            if comma.text != "," or not re.match(r"\d{3}(?!\d)", text):
                parts += [number, comma, part]
            else:
                parts.append(_Mark(f"{number.text},{text}", _Is.NUMBER))
            continue
        parts.append(part)
    while parts and isinstance(parts[-1], _Space):
        parts.pop()
    return parts


def _is(part: _Part | None, *kinds: _Is) -> bool:
    return isinstance(part, _Mark) and part.kind in kinds


def _written(part: _Part, before: _Part | None, after: _Part | None, so_far: str, *, tight: bool) -> str:
    match part:
        case _Space():
            return " "
        case _Fraction(top, bottom):
            for beside in (before, after):
                # "2 1/2" and "1/2 x" on one line may be read two ways.
                if not (
                    beside is None
                    or _is(beside, _Is.RELATION, _Is.SIGN, _Is.COMMA)
                    or (_is(beside, _Is.OPENS) and beside is before)
                    or (_is(beside, _Is.CLOSES) and beside is after)
                ):
                    raise CannotSay("a fraction beside a term")
            if _is(before, _Is.SIGN) and cast(_Mark, before).text == "\u00f7":
                raise CannotSay("a fraction that something is divided by")
            return f"{_one_term(top, signed=True)}/{_one_term(bottom)}"
        case _Root(inside):
            return _apart(so_far, "\u221a" + _one_number_or_letter(inside))
        case _Scripts():
            return _with_scripts(part, before, so_far)
        case _Mark(text, kind):
            is_between = before is not None and after is not None
            if kind is _Is.RELATION and is_between and not tight and not _is(before, _Is.OPENS):
                return f" {text} "
            if (
                kind is _Is.SIGN
                and is_between
                and not tight
                and _ends_a_term(before)
                and _opens_a_term(after)
            ):
                return f" {text} "
            if kind is _Is.COMMA and after is not None and not tight:
                return f"{text} "
            if kind in {_Is.NUMBER, _Is.LETTER, _Is.WORDS}:
                if kind is _Is.WORDS and _is(before, _Is.LETTER, _Is.NUMBER, _Is.CLOSES):
                    return f" {text}"
                if _is(before, _Is.WORDS):
                    return f" {text}"
                if isinstance(before, _Scripts | _Root):
                    if kind is _Is.NUMBER and so_far[-1:].isdigit():
                        raise CannotSay("two numbers side by side")
                    return _apart(so_far, text)
                return text
            return text


def _ends_a_term(part: _Part | None) -> bool:
    return isinstance(part, _Scripts | _Fraction | _Root) or _is(
        part, _Is.NUMBER, _Is.LETTER, _Is.WORDS, _Is.CLOSES, _Is.AFTER, _Is.OTHER
    )


def _opens_a_term(part: _Part | None) -> bool:
    return isinstance(part, _Scripts | _Fraction | _Root) or _is(
        part, _Is.NUMBER, _Is.LETTER, _Is.WORDS, _Is.OPENS, _Is.OTHER, _Is.SIGN
    )


def _apart(so_far: str, text: str) -> str:
    """`text` with a space before it when it would run into the letters or digits written so far."""
    return f" {text}" if so_far[-1:].isalnum() and text[:1].isalnum() else text


def _with_scripts(part: _Scripts, before: _Part | None, so_far: str) -> str:
    if any(isinstance(inside, _Fraction | _Root) for inside in part.base):
        raise CannotSay("a power of a fraction with no bracket")
    base = _line(part.base)
    if base[:1].isdigit() and so_far[-1:].isdigit():
        raise CannotSay("two numbers side by side")
    beside = isinstance(before, _Scripts | _Fraction | _Root) or _is(before, _Is.WORDS)
    written = _apart(so_far, base) if beside else base
    if part.lowered is not None:
        written += "_" + _script(part.lowered)
    if part.raised is not None:
        raised = _line(part.raised, tight=True)
        if not raised:
            raise CannotSay("an empty power")
        if raised in {"\u00b0", "\u2032", "\u2032\u2032", "st", "nd", "rd", "th"}:
            return written + raised  # "140°", "x′" and "1st" are no powers
        written += "^" + _script(part.raised)
    return written


def _script(row: _Row) -> str:
    text = _line(row, tight=True)
    if not text:
        raise CannotSay("an empty script")
    parts = _with_numbers_joined(row)
    if len(parts) > 1 and _is(parts[0], _Is.SIGN):
        parts = parts[1:]
    alone = len(parts) == 1 and _is(parts[0], _Is.NUMBER, _Is.LETTER, _Is.WORDS, _Is.SIGN, _Is.OTHER)
    return text if alone and " " not in text else f"({text})"


def _one_term(row: _Row, *, signed: bool = False) -> str:
    """A fraction's top or bottom: one number, letter, word, power or bracket."""
    parts = _with_numbers_joined(row)
    sign = ""
    if signed and len(parts) > 1 and _is(parts[0], _Is.SIGN) and cast(_Mark, parts[0]).text in "-\u2212":
        sign = cast(_Mark, parts[0]).text
        parts = parts[1:]
    if len(parts) == 1 and (
        isinstance(parts[0], _Scripts) or _is(parts[0], _Is.NUMBER, _Is.LETTER, _Is.WORDS)
    ):
        return sign + _line(tuple(parts))
    if len(parts) == 2 and _is(parts[0], _Is.OTHER) and _is(parts[1], _Is.NUMBER):
        return sign + _line(tuple(parts))  # "$5,000"
    if len(parts) > 2 and _is(parts[0], _Is.OPENS) and _closes_at_the_end(parts):
        return sign + _line(tuple(parts))
    raise CannotSay("a fraction of more than one term")


def _closes_at_the_end(parts: Sequence[_Part]) -> bool:
    depth = 0
    for at, part in enumerate(parts):
        depth += _is(part, _Is.OPENS) - _is(part, _Is.CLOSES)
        if depth == 0:
            return at == len(parts) - 1
    return False


def _one_number_or_letter(row: _Row) -> str:
    parts = _with_numbers_joined(row)
    if len(parts) == 1 and _is(parts[0], _Is.NUMBER, _Is.LETTER):
        return cast(_Mark, parts[0]).text
    raise CannotSay("a root of more than one term")


# --------------------------------------------------------------------------------------------
# What a caller asks
# --------------------------------------------------------------------------------------------


def tex_in_plain_text(source: str) -> str:
    """A formula's TeX on one line of plain characters; raises :class:`CannotSay`."""
    return _said(lambda: _Tex(_without_the_shell(source)).parse())


def _without_the_shell(source: str) -> str:
    """The TeX inside its delimiters, and inside the `{\\displaystyle ...}` a wiki puts around it."""
    source = source.strip()
    for opening, closing in (("\\(", "\\)"), ("\\[", "\\]"), ("$$", "$$"), ("$", "$")):
        if source.startswith(opening) and source.endswith(closing) and len(source) > len(opening + closing):
            return source[len(opening) : -len(closing)]
    return source


def mathml_in_plain_text(math: HtmlElement) -> str:
    """A `math` element on one line of plain characters; raises :class:`CannotSay`."""
    return _said(lambda: _of_mathml(math))


_ENGLISH: Final = re.compile(r"(?<!\\)(?<![A-Za-z])[A-Za-z]{3,}")


def label_in_plain_text(label: str) -> str:
    """A formula's label or alt text on one line; refuses one in words, such as "ten to the fourth".

    A label is TeX on the pages that were read, and never says so.
    """
    words = set(_ENGLISH.findall(re.sub(r"\\[A-Za-z]+(?:\s*\{[^{}]*\})?", " ", label)))
    if words - _FUNCTIONS:
        raise CannotSay("a label in words")
    label = _ENGLISH.sub(lambda name: f"\\{name.group()} ", label)
    return tex_in_plain_text(label if "\\" in label else label.replace("%", "\\%"))


def _said(read: Callable[[], _Row]) -> str:
    try:
        text = _line(read())
    except RecursionError as error:
        raise CannotSay("a formula too deep to read") from error
    if not text:
        raise CannotSay("nothing in it")
    return text


# --------------------------------------------------------------------------------------------
# One form to compare by
# --------------------------------------------------------------------------------------------

_RAISED_DIGITS: Final = str.maketrans(
    "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207a\u207b\u207f", "0123456789+-n"
)
_RAISED_RUN: Final = re.compile("[\u2070\u00b9\u00b2\u00b3\u2074-\u2079\u207a\u207b\u207f]+")
_COMMAND: Final = re.compile(r"\\([A-Za-z]+|.)", re.DOTALL)
_SIMPLE_GROUP: Final = re.compile(r"\{([-+]?[\d.,]*\d|[-+]?[^\W\d_]+)\}")
_ALIKE: Final = str.maketrans(
    {**dict.fromkeys("\u2212\u2013\u2010\u2011", "-"), **dict.fromkeys("'\u2019", "\u2032"),
     "\u22c5": "\u00b7", "\u2217": "*", "{": "(", "}": ")"}
)  # fmt: skip


_SLASHES: Final = str.maketrans("\u2044\u2215", "//")
_VULGAR: Final = re.compile(r"(?<=\d)\s?([\u00bc-\u00be\u2150-\u215e])")
_MIXED: Final = re.compile(r"(?<=\d)\s+(?=\d+\s?[/\u2044\u2215]\s?\d)")


def in_one_form(text: str) -> str:
    """`text` as formulas are compared: "10⁴", "10^{4}", "\\(10^4\\)" and "10^4" are one.

    So are "5¾" and "5 3/4", which keep the fraction apart from the 5: "53/4" is another number.

    It is never shown and never stored. A formula's TeX left in a page's text reads as the formula does.
    """

    def of_command(found: re.Match[str]) -> str:
        name = found[1]
        if name in "()[]" or name in _SPACES or name.isspace() or name in _NO_MARK:
            return ""
        if name in _GREEK:
            return _GREEK[name]
        if name in "{}":
            return name
        if name in _SYMBOLS:
            return _SYMBOLS[name]
        return "" if name in _TEXT | _UPRIGHT | {"left", "right"} else name

    text = _VULGAR.sub(lambda found: "+" + unicodedata.normalize("NFKC", found[1]), text)
    text = _MIXED.sub("+", text).translate(_SLASHES)
    text = _COMMAND.sub(of_command, text)
    text = _RAISED_RUN.sub(lambda run: "^" + run.group().translate(_RAISED_DIGITS), text)
    text = "".join(character for character in text if not character.isspace() and character not in _NOTHING)
    text = _SIMPLE_GROUP.sub(r"\1", text.replace("\u2212", "-"))
    text = text.translate(_ALIKE).replace("^\u00b0", "\u00b0").replace("^\u2032", "\u2032")
    return re.sub(r"\^(st|nd|rd|th)(?![a-z])", r"\1", text)
