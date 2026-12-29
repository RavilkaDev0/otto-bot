"""Replace the German fabric word "Stoff" with "Textil" in outgoing product data.

Used only for the /extermal/get_products response; nothing is written to OTTO.
"""

import re

_WORD = re.compile(r"[^\W\d_]+")
_STOFF = re.compile("stoff", re.IGNORECASE)

# "Textil-Stoff" or "Stoffsofa Textilsofa" would repeat itself after the replacement.
_SEPARATOR = r"(?:[ \t]*[-/][ \t]*|[ \t]+)"
_REPEATED_TEXTIL = re.compile(rf"\bTextil{_SEPARATOR}(?=Textil)", re.IGNORECASE)
_REPEATED_WORD = re.compile(rf"\b(Textil\w+){_SEPARATOR}\1\b", re.IGNORECASE)

# Words starting with "Stoff" that are not about fabric.
_NOT_FABRIC_STARTS = ("lich", "tier", "wechsel")

# A word is replaced only when the part before "stoff" is listed here, so that
# Kunststoff, Schaumstoff, Werkstoff, Schadstoffe, Lederfaserstoff and any
# unknown word stay as they are.
_FABRIC_PREFIXES = frozenset(
    {
        "",  # Stoff, Stoffbezug, Stoffsofa
        "baumwoll",
        "bezug",
        "bezugs",
        "chenille",
        "cord",
        "damast",
        "design",
        "designer",
        "designerpolster",
        "doppel",
        "einzel",
        "kamelhaar",
        "kamellhaar",
        "komfort",
        "lehn",
        "leinen",
        "luxus",
        "mesh",
        "microfaser",
        "mikrofaser",
        "misch",
        "muster",
        "multifunktions",
        "möbel",
        "nadelstreifen",
        "netz",
        "ober",
        "original",
        "plüsch",
        "poly",
        "polster",
        "polyester",
        "polyesterpolster",
        "premium",
        "relax",
        "samt",
        "samtpolster",
        "sitz",
        "stoffpolster",
        "strick",
        "strucktur",
        "struktur",
        "synthetik",
        "textil",
        "textilbezugs",
        "textilpolster",
        "velours",
        "web",
    }
)

# "Textilstoff" must become "Textil", not "Textiltextil".
_PREFIXES_WITH_TEXTIL = frozenset({"textil", "textilpolster"})

# Endings that belong to the noun itself: Stoffe(n) -> Textilien, Stoffs -> Textils.
_ENDINGS = {"e": "ien", "en": "ien", "es": "s", "s": "s"}


def _replace_word(match: re.Match[str]) -> str:
    word = match.group(0)
    found = _STOFF.search(word)
    if found is None:
        return word

    prefix = word[: found.start()]
    suffix = word[found.end() :]
    if prefix.lower() not in _FABRIC_PREFIXES:
        return word
    if not prefix and suffix.lower().startswith(_NOT_FABRIC_STARTS):
        return word
    # "Stofftextil" -> "Textil", "Stoffpolsterstoff" -> "Textilpolstertextil".
    if suffix.lower().startswith("textil"):
        suffix = suffix[len("textil") :]
    suffix = _STOFF.sub("textil", suffix)

    capitalized = found.group(0)[0].isupper()
    if prefix.lower() in _PREFIXES_WITH_TEXTIL:
        first = prefix[0]
        prefix = prefix[len("textil") :]
        if prefix:
            prefix = (prefix[0].upper() if first.isupper() else prefix[0]) + prefix[1:]
        else:
            capitalized = first.isupper()

    textil = "Textil" if capitalized else "textil"
    suffix = _ENDINGS.get(suffix.lower(), suffix)
    result = f"{prefix}{textil}{suffix}"
    return result.upper() if word.isupper() else result


# Grammar. "Stoff" is masculine and "Textil" is neuter, so words in front of a
# replaced noun have to change in the nominative and accusative singular:
# "der weiche Stoff" -> "das weiche Textil", "Hochwertiger Stoff" ->
# "Hochwertiges Textil". Dative and genitive forms are the same for both genders.
# Only known constructions are rewritten; anything else is left as it is.

# Article-like words in front of a masculine noun and their neuter form.
_WEAK_NOMINATIVE = {
    "der": "das",
    "dieser": "dieses",
    "jeder": "jedes",
    "jener": "jenes",
    "welcher": "welches",
}
_WEAK_ACCUSATIVE = {
    "den": "das",
    "diesen": "dieses",
    "jeden": "jedes",
    "jenen": "jenes",
    "welchen": "welches",
}
_MIXED_NOMINATIVE = {
    word: word
    for word in ("ein", "kein", "mein", "dein", "sein", "ihr", "unser", "euer")
}
_MIXED_ACCUSATIVE = {
    "einen": "ein",
    "keinen": "kein",
    "meinen": "mein",
    "deinen": "dein",
    "seinen": "sein",
    "ihren": "ihr",
    "unseren": "unser",
}
# Dative and genitive: nothing changes.
_OBLIQUE = frozenset(
    "am beim dem des diesem eines einem ihrem im jedem keinem seinem unserem vom "
    "welchem zum".split()
)
_DETERMINERS = frozenset(
    {
        *_WEAK_NOMINATIVE,
        *_WEAK_ACCUSATIVE,
        *_MIXED_NOMINATIVE,
        *_MIXED_ACCUSATIVE,
        *_OBLIQUE,
    }
)

# Adjective stems seen in the catalog. Without an article only these are
# inflected, because "-er" alone also ends "Polyester", "Sitzer" or "oder".
_ADJECTIVES = frozenset(
    """ander angenehm ansprechend anthrazitfarben atmungsaktiv ausgewählt
    barock beig bequem besonder blau braun cremefarben dekorativ dicht
    dunkelblau dunkelgrau dunkl edl einfarbig elastisch elegant erlesen
    erstklassig exklusiv exquisit farbenfroh fein flauschig gefleckt gefärbt
    gelb gemustert gemütlich gepolstert geschmackvoll gesteppt gestreift
    getuftet gewebt glatt golden goldfarben grau grob grün haltbar hell
    hellbeig hellblau hellgrau hochverdichtet hochwertig italienisch
    klassisch komfortabl komprimierbar kräftig kuschelig langlebig luxuriös
    marmoriert matt mehrfarbig mittelweich modern natürlich neu olivgrün
    orangefarben pflegeleicht pink plissiert plüschig praktisch premium
    robust rosafarben rot samtartig samtig sanft schick schlicht
    schmutzabweisend schwarz schön silberfarben stabil stilvoll
    strapazierfähig strukturiert textil texturiert trendig umweltfreundlich
    verarbeitet verwendet warm wasserabweisend wasserdicht wasserfest weich
    weiß wertig widerstandsfähig zart zeitgemäß zeitlos zweifarbig""".split()
)
# Nouns written separately in front of "Stoff": "Hochwertiger Polyester Stoff".
_OPEN_MODIFIERS = frozenset(
    """bouclé chenille chesterfield cord damast design designer leinen
    microfaser mikrofaser polster polyester premium samt velours velvet
    web""".split()
)
_ADVERBS = frozenset({"besonders", "extrem", "sehr", "und", "äußerst"})
_NOT_ADJECTIVES = frozenset(
    "aber gegen haben können neben ohne oder sowie unter werden zwischen über".split()
)
# A strong "-en" adjective is accusative only after these words or punctuation.
_BEFORE_ACCUSATIVE = frozenset(
    {"auf", "durch", "für", "in", "oder", "ohne", "sowie", "um", "und", "über"}
)
# A capitalized word right after "Stoff" is usually the head noun ("Stoff Sofa"),
# except when it starts the next sentence of a text without punctuation.
_SENTENCE_STARTS = frozenset(
    {"Das", "Der", "Die", "Diese", "Dieser", "Dieses", "Ihr", "Ihre", "Ihren", "Sie"}
)

_PHRASE_GAP = re.compile("[ \\t\\xa0]+|,[ \\t\\xa0]*")
_NEXT_WORD = re.compile("[ \\t\\xa0]+([^\\W\\d_]+)")
# "Stoff/Textil" is merged into one "Textil" later, so it takes neuter forms too.
_MERGED_TEXTIL = re.compile(rf"{_SEPARATOR}Textil\b")
# "Stoff, der sich ..." -> "Textil, das sich ..."
_RELATIVE = re.compile(
    r",[ \t]*(der|den)(?=[ \t]+(?:nicht|sowohl|sich|aus|für|mit|in|von|durch|zum|dem|"
    r"das|eine|jedem|jeden|wie|Sie|Ihr|Ihre|Ihrem|Komfort|perfekt|pflegeleicht)\b)"
)


def _is_adjective(word: str) -> bool:
    lower = word.lower()
    return any(
        lower.endswith(ending) and lower[: -len(ending)] in _ADJECTIVES
        for ending in ("e", "en", "er", "es")
    )


def _like(source: str, target: str) -> str:
    """Give target the capitalisation of source."""
    if source.isupper():
        return target.upper()
    return target[0].upper() + target[1:] if source[0].isupper() else target


def _is_masculine_stoff(text: str, noun: re.Match[str]) -> bool:
    word = noun.group(0)
    if not word.lower().endswith("stoff") or _replace_word(noun) == word:
        return False
    if _MERGED_TEXTIL.match(text, noun.end()):
        return True
    if text[noun.end() : noun.end() + 1] in ("-", "/"):
        return False  # "Stoff-Bezug": the gender comes from "Bezug"
    following = _NEXT_WORD.match(text, noun.end())
    if following is None:
        return True
    head = following.group(1)
    return not head[0].isupper() or head in _SENTENCE_STARTS


def _agreement_edits(
    text: str, words: list[re.Match[str]], index: int
) -> list[tuple[int, int, str]]:
    """Changes needed in front of the masculine noun words[index]."""

    def gap(position: int) -> str:
        return text[words[position].end() : words[position + 1].start()]

    position = index - 1
    while position >= 0 and (
        gap(position) == "-"
        or (
            _PHRASE_GAP.fullmatch(gap(position))
            and words[position].group(0).lower() in _OPEN_MODIFIERS
        )
    ):
        position -= 1

    # Collect adjectives back to the article, if there is one.
    phrase: list[str] = []
    positions: list[int] = []
    determiner = None
    while position >= 0 and _PHRASE_GAP.fullmatch(gap(position)):
        word = words[position].group(0)
        lower = word.lower()
        if lower in _DETERMINERS:
            determiner = position
            break
        if lower not in _ADVERBS:
            looks_like_adjective = _is_adjective(word) or (
                word.islower()
                and lower.endswith(("e", "en", "er", "es"))
                and lower not in _NOT_ADJECTIVES
            )
            if not looks_like_adjective and lower not in _ADJECTIVES:
                break
            phrase.append(word)
            positions.append(position)
        position -= 1

    edits: list[tuple[int, int, str]] = []

    def change(at: int, new: str) -> None:
        edits.append((words[at].start(), words[at].end(), new))

    if determiner is not None:
        word = words[determiner].group(0)
        lower = word.lower()
        if lower in _OBLIQUE:
            return []
        for table, old, new in (
            (_WEAK_NOMINATIVE, "", ""),
            (_WEAK_ACCUSATIVE, "en", "e"),
            (_MIXED_NOMINATIVE, "er", "es"),
            (_MIXED_ACCUSATIVE, "en", "es"),
        ):
            if lower not in table:
                continue
            if table[lower] != lower:
                change(determiner, _like(word, table[lower]))
            for at, adjective in zip(positions, phrase):
                if old and adjective.lower().endswith(old):
                    if adjective.lower() in _ADJECTIVES:
                        continue  # uninflected, for example "golden"
                    # Drop the last letter: "-en" -> "-e"; for "-es" add "s".
                    tail = _like(adjective[-1], "s") if new == "es" else ""
                    change(at, adjective[:-1] + tail)
        return edits

    # No article: inflect only known adjectives next to the noun.
    before_phrase = position
    for at, adjective in zip(positions, phrase):
        if not _is_adjective(adjective) or adjective.lower() in _ADJECTIVES:
            break
        lower = adjective.lower()
        if lower.endswith("en"):
            previous = words[before_phrase] if before_phrase >= 0 else None
            starts_clause = previous is None or not _PHRASE_GAP.fullmatch(
                gap(before_phrase)
            )
            if not starts_clause and previous.group(0).lower() not in _BEFORE_ACCUSATIVE:
                continue
        if lower.endswith(("er", "en")):
            change(at, adjective[:-1] + _like(adjective[-1], "s"))
    return edits


def _agree_with_textil(text: str) -> str:
    words = list(_WORD.finditer(text))
    edits: list[tuple[int, int, str]] = []
    for index, noun in enumerate(words):
        if not _is_masculine_stoff(text, noun):
            continue
        edits.extend(_agreement_edits(text, words, index))
        relative = _RELATIVE.match(text, noun.end())
        if relative:
            edits.append((*relative.span(1), "das"))

    for start, end, new in sorted(set(edits), reverse=True):
        text = text[:start] + new + text[end:]
    return text


def replace_stoff_in_text(text: str) -> str:
    if not _STOFF.search(text):
        return text
    result = _WORD.sub(_replace_word, _agree_with_textil(text))
    if result == text:
        return text
    return _REPEATED_WORD.sub(r"\1", _REPEATED_TEXTIL.sub("", result))


def _replace_item(item: object) -> object:
    return replace_stoff_in_text(item) if isinstance(item, str) else item


def _replace_values(values: list) -> list:
    """Replace attribute values and drop duplicates created by the replacement."""
    replaced = [_replace_item(value) for value in values]
    changed = {new for old, new in zip(values, replaced) if new != old}

    result: list = []
    for value in replaced:
        if isinstance(value, str) and value in changed and value in result:
            continue
        result.append(value)
    return result


def replace_stoff_in_variation(variation: dict) -> None:
    """Rewrite attribute values, description and bullet points in place."""
    description = variation.get("productDescription")
    if not isinstance(description, dict):
        return

    if isinstance(description.get("description"), str):
        description["description"] = replace_stoff_in_text(description["description"])

    if isinstance(description.get("bulletPoints"), list):
        description["bulletPoints"] = [
            _replace_item(point) for point in description["bulletPoints"]
        ]

    attributes = description.get("attributes")
    if not isinstance(attributes, list):
        return
    for attribute in attributes:
        if isinstance(attribute, dict) and isinstance(attribute.get("values"), list):
            attribute["values"] = _replace_values(attribute["values"])
