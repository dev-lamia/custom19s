"""Conservative semantic comparison of Studio inheritance instructions."""
import re
from lxml import etree

_ATTRS = ('string', 'invisible', 'required', 'readonly')
_TARGET = re.compile(r"(field|page|button|group)\s*\[\s*@(?:name|id)\s*=\s*['\"]([^'\"]+)['\"]\s*\]")


def instructions(arch):
    result = {}
    root = _parse(arch)
    if root is None:
        return result
    for node in root.iter():
        if not isinstance(node.tag, str):
            continue
        kind, name = node.tag, node.get('name')
        if kind == 'xpath':
            matches = _TARGET.findall(node.get('expr', ''))
            if not matches:
                continue
            kind, name = matches[-1]
        if kind not in ('field', 'page', 'button', 'group') or not name:
            continue
        if node.get('position') == 'attributes':
            for child in node.findall('attribute'):
                attr = child.get('name')
                if attr in _ATTRS and not child.get('add') and not child.get('remove'):
                    result[(kind, name, attr)] = child.text or ''
        elif not node.get('position'):
            for attr in _ATTRS:
                if attr in node.attrib:
                    result[(kind, name, attr)] = node.get(attr)
    return result


def _parse(arch):
    if not arch:
        return None
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    try:
        return etree.fromstring(arch.encode(), parser=parser)
    except (ValueError, etree.XMLSyntaxError, AttributeError):
        return None


def _target_field(node):
    """Field name an inheritance node points at, if it is a simple field target."""
    if node.tag == 'field':
        return node.get('name')
    if node.tag == 'xpath':
        matches = _TARGET.findall(node.get('expr', ''))
        if matches and matches[-1][0] == 'field':
            return matches[-1][1]
    return None


def structure(arch):
    """Fields added, removed (replace with nothing) and moved by a Studio arch."""
    added, removed, moved = set(), set(), set()
    root = _parse(arch)
    if root is None:
        return added, removed, moved
    for node in root.iter():
        if not isinstance(node.tag, str):
            continue
        position = node.get('position')
        if position == 'move':
            name = _target_field(node)
            if name:
                moved.add(name)
            continue
        if position in ('after', 'before', 'inside', 'replace'):
            if position == 'replace' and not len(node):
                name = _target_field(node)
                if name:
                    removed.add(name)
                continue
            for child in node.iter('field'):
                if child is not node and child.get('name') and not child.get('position'):
                    added.add(child.get('name'))
    return added, removed, moved


def semantic_changes(before, after, labels):
    old, new = instructions(before), instructions(after)
    added_a, removed_a, moved_a = structure(before)
    added_b, removed_b, moved_b = structure(after)
    newly_added = added_b - added_a
    notes = []

    def field_label(name):
        return labels.get(name, name)

    for name in sorted(newly_added):
        notes.append(('Field Added', field_label(name)))
    dropped = added_a - added_b - moved_b
    for name in sorted((removed_b - removed_a) | dropped):
        notes.append(('Field Removed', field_label(name)))
    for name in sorted((moved_b - moved_a) - newly_added):
        notes.append(('Field Moved', field_label(name)))
    for key in sorted(set(old) | set(new)):
        kind, name, attr = key
        if kind == 'field' and ((name in newly_added and key not in old)
                                or (name in dropped and key not in new)):
            continue  # attributes of a field that was just added or dropped
        label = labels.get(name, name) if kind == 'field' else name
        a = old.get(key, label if attr == 'string' and kind == 'field' else None)
        b = new.get(key)
        if old.get(key) == b:
            continue
        if attr == 'string':
            title = {'field': 'Field', 'page': 'Tab', 'button': 'Button',
                     'group': 'Group'}[kind] + ' Label Changed'
            notes.append((title, '%s → %s' % (a or name, b or 'Default label')))
        else:
            title = {'invisible': 'Visibility Changed', 'required': 'Required Changed',
                     'readonly': 'Readonly Changed'}[attr]
            # Do not publish arbitrary expressions, which can contain confidential values.
            def state(value):
                return {'1': 'Yes', 'True': 'Yes', '0': 'No', 'False': 'No',
                        None: 'Default'}.get(value, 'Conditional')
            notes.append((title, '%s: %s → %s' % (label, state(a), state(b))))
    notes = list(dict.fromkeys(notes))
    if len(notes) > 8:
        notes = notes[:8] + [('More Changes', '%s more' % (len(notes) - 8))]
    return notes
