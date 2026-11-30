"""Compare effective QWeb templates without exposing XML or expressions."""
from difflib import SequenceMatcher
from lxml import etree


def _tokens(arch):
    if not arch:
        return []
    root = etree.fromstring(arch.encode(), parser=etree.XMLParser(
        resolve_entities=False, no_network=True, load_dtd=False))
    result = []
    def visit(node):
        if not isinstance(node.tag, str) or node.tag in ('script', 'style'):
            return
        if node.get('t-field'):
            result.append(('field', node.get('t-field')))
        def add(text):
            text = ' '.join((text or '').split())
            if text:
                result.append(('label' if node.tag in ('th', 'label', 'strong', 'b') else 'text', text))
        add(node.text)
        for child in node:
            visit(child)
            add(child.tail)
    visit(root)
    return result


def report_changes(before, after, report_name):
    if before == after:
        return []
    fallback = [('Report Layout Changed', report_name)]
    try:
        old, new = _tokens(before), _tokens(after)
    except (ValueError, etree.XMLSyntaxError):
        return fallback
    notes = []
    def clean(value):
        return value[:100] + ('…' if len(value) > 100 else '')
    for op, i, j, k, l in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if op == 'equal':
            continue
        if op == 'replace' and j-i == l-k == 1:
            kind, a = old[i]
            kind2, b = new[k]
            if kind == kind2 and kind != 'field':
                title = 'Report Label Changed' if kind == 'label' else 'Report Text Changed'
                notes.append((title, '%s → %s' % (clean(a), clean(b))))
                continue
            if kind == kind2 == 'field':
                notes.append(('Report Field Changed', report_name))
                continue
        if op in ('insert', 'delete') and max(j-i, l-k) == 1:
            kind, value = (new[k] if op == 'insert' else old[i])
            title = 'Report %s %s' % (kind.title(), 'Added' if op == 'insert' else 'Removed')
            notes.append((title, report_name if kind == 'field' else clean(value)))
        else:
            notes.extend(fallback)
    notes = list(dict.fromkeys(notes))
    return notes[:4] or fallback
