"""Readable previous/new code for customizations (views, reports, actions, rules).

Diffs are rendered GitHub style for the chatter: green added lines, red removed
lines, grey context, blue hunk headers, with old/new line numbers. Only inline
styles that Odoo's chatter sanitizer keeps are used.
"""
from difflib import unified_diff
import re

from lxml import etree
from markupsafe import Markup, escape

MAX_DIFF_LINES = 150
_HUNK = re.compile(r'^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@')

# GitHub light palette.
STYLE_BOX = ('border: 1px solid #d0d7de; border-radius: 6px; margin: 4px 0 8px 0; '
             'font-family: SFMono-Regular, Consolas, monospace; font-size: 12px; '
             'line-height: 20px; background-color: #ffffff; color: #1f2328')
STYLE_LINE = 'white-space: pre-wrap; padding: 0 8px; margin: 0'
STYLE_KIND = {
    'add': 'background-color: #e6ffec; color: #116329',
    'del': 'background-color: #ffebe9; color: #82071e',
    'ctx': 'background-color: #ffffff; color: #1f2328',
    'hunk': 'background-color: #ddf4ff; color: #57606a',
}
STYLE_NUMBER = 'color: #6e7781'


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
    """Plain unified diff (3 lines of context) and how many lines were cut."""
    lines = list(unified_diff(pretty(old).splitlines(), pretty(new).splitlines(),
                              'previous', 'new', n=3, lineterm=''))
    if len(lines) > max_lines:
        return '\n'.join(lines[:max_lines]), len(lines) - max_lines
    return '\n'.join(lines), 0


def diff_rows(old, new):
    """[(kind, old_no, new_no, text)] for a 3-line-context diff, plus (+added, -removed)."""
    rows, added, removed = [], 0, 0
    old_no = new_no = 0
    lines = unified_diff(pretty(old).splitlines(), pretty(new).splitlines(), n=3, lineterm='')
    for line in lines:
        if line.startswith(('---', '+++')):
            continue
        match = _HUNK.match(line)
        if match:
            old_no, new_no = int(match[1]), int(match[2])
            rows.append(('hunk', None, None, line))
        elif line.startswith('+'):
            rows.append(('add', None, new_no, line[1:]))
            new_no += 1
            added += 1
        elif line.startswith('-'):
            rows.append(('del', old_no, None, line[1:]))
            old_no += 1
            removed += 1
        else:
            rows.append(('ctx', old_no, new_no, line[1:]))
            old_no += 1
            new_no += 1
    return rows, added, removed


def diff_html(old, new, max_lines=MAX_DIFF_LINES):
    """GitHub-style coloured diff box, counts and number of rows cut."""
    rows, added, removed = diff_rows(old, new)
    if not rows:
        return Markup(''), 0, 0, 0
    cut = max(0, len(rows) - max_lines)
    width = max(len(str(number)) for row in rows for number in row[1:3] if number) if any(
        row[1] or row[2] for row in rows) else 1
    parts = []
    for kind, old_no, new_no, text in rows[:max_lines]:
        if kind == 'hunk':
            gutter = ' ' * (width * 2 + 3)
            sign = ''
        else:
            gutter = '%s %s ' % (str(old_no or '').rjust(width), str(new_no or '').rjust(width))
            sign = {'add': '+ ', 'del': '- ', 'ctx': '  '}[kind]
        parts.append(Markup('<div style="%s; %s"><span style="%s">%s</span>%s%s</div>') % (
            STYLE_LINE, STYLE_KIND[kind], STYLE_NUMBER, gutter, sign, text))
    box = Markup('<div style="%s">%s</div>') % (STYLE_BOX, Markup('').join(parts))
    return box, added, removed, cut


def counts_html(added, removed):
    """'+1 −1' badges in GitHub colours."""
    return Markup('<span style="color: #1a7f37; font-weight: bold">+%s</span> '
                  '<span style="color: #cf222e; font-weight: bold">−%s</span>') % (added, removed)


__all__ = ['pretty', 'diff', 'diff_rows', 'diff_html', 'counts_html', 'escape']
