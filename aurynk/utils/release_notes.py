"""Turn an AppStream release <description> into markup the About window accepts."""

import xml.etree.ElementTree as ET

_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def _localize(parent, languages):
    """Keep one version of each element: the user's language, else the original."""
    groups = []  # [original, translation, translation, ...]
    for child in parent:
        if child.get(_LANG) is None or not groups:
            groups.append([child])
        else:
            groups[-1].append(child)

    chosen = []
    for group in groups:
        translations = {e.get(_LANG): e for e in group[1:]}
        element = next((translations[lang] for lang in languages if lang in translations), group[0])
        element.attrib.pop(_LANG, None)
        _localize(element, languages)
        chosen.append(element)
    parent[:] = chosen


def release_notes_markup(description, languages):
    """Return the contents of description without any xml:lang attributes."""
    _localize(description, languages)
    return "".join(ET.tostring(child, encoding="unicode") for child in description).strip()
