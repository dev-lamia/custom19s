"""Readable previous/new code for customizations (views, reports, actions, rules)."""
from difflib import unified_diff

from lxml import etree

MAX_DIFF_LINES = 150


def pretty(text):
    """Pretty-print XML so diffs are line based; other text is returned as is."""
    text = text or ''
    stripped = text.strip()
    if not stripped.startswith('<'):
        return text
    parser = etree.XMLParser(remove_blank_text=True, resolve_entities=False,
                             no_network=True, load_dtd=False)
    try:
        root = etree.fromstring(stripped.encode(), parser=parser)
    except (ValueError, etree.XMLSyntaxError):
        return text
    return etree.tostring(root, encoding='unicode', pretty_print=True)


def diff(old, new, max_lines=MAX_DIFF_LINES):
    """Unified diff (3 lines of context) and whether it was cut at ``max_lines``."""
    old_lines = pretty(old).splitlines()
    new_lines = pretty(new).splitlines()
    lines = list(unified_diff(old_lines, new_lines, 'previous', 'new', n=3, lineterm=''))
    if len(lines) > max_lines:
        return '\n'.join(lines[:max_lines]), len(lines) - max_lines
    return '\n'.join(lines), 0
