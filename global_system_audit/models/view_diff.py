"""Conservative semantic comparison of Studio inheritance instructions."""
import re
from lxml import etree

_ATTRS = ('string', 'invisible', 'required', 'readonly')
_TARGET = re.compile(r"(field|page|button|group)\s*\[\s*@(?:name|id)\s*=\s*['\"]([^'\"]+)['\"]\s*\]")


def instructions(arch):
    result = {}
    if not arch:
        return result
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    try:
        root = etree.fromstring(arch.encode(), parser=parser)
    except (ValueError, etree.XMLSyntaxError, AttributeError):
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


def semantic_changes(before, after, labels):
    old, new = instructions(before), instructions(after)
    notes = []
    for key in sorted(set(old) | set(new)):
        kind, name, attr = key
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
    return notes
