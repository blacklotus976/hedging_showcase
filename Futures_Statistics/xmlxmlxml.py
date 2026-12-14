import sys
import os
from lxml import etree as ET
from tqdm import tqdm
import difflib
import re
# Namespace URIs
NS_UML = "http://www.eclipse.org/uml2/5.0.0/UML"
NS_XMI = "http://www.omg.org/spec/XMI/20131001"
NS_ECORE = "http://www.eclipse.org/emf/2002/Ecore"  # preserve if needed
# Namespace map for searches
NSMAP = {'uml': 'http://www.eclipse.org/uml2/5.0.0/UML', 'xmi': 'http://www.omg.org/spec/XMI/20131001'}
# Register namespaces for output so prefixes appear in saved XML
ET.register_namespace("uml", NS_UML)
ET.register_namespace("xmi", NS_XMI)
ET.register_namespace("ecore", NS_ECORE)

def get_local_name(tag: str) -> str:
    """Extract local name from namespaced tag."""
    if '}' in tag:
        return tag.split('}', 1)[1]
    return tag

def findall_ignore_ns(parent, local_tag):
    """Find all children with local tag name ignoring namespace."""
    return [c for c in parent.iter() if get_local_name(c.tag) == local_tag]

def find_child_ignore_ns(parent, local_tag):
    """Find first direct child with local tag name ignoring namespace."""
    for child in parent:
        if get_local_name(child.tag) == local_tag:
            return child
    return None

def qn_ns(prefix, tag):
    """Qualified name with namespace prefix."""
    return f"{{{NSMAP[prefix]}}}{tag}"

def generate_unique_xmi_id(existing_ids, prefix="id"):
    """Generate a unique xmi:id starting with prefix and a counter."""
    counter = 1
    while True:
        candidate = f"_{prefix}{counter:04d}"
        if candidate not in existing_ids:
            existing_ids.add(candidate)
            return candidate
        counter += 1

def find_all_xmi_ids(root):
    """Find all existing xmi:id values in the XML tree."""
    ids = set()
    for elem in root.iter():
        xmi_id = elem.attrib.get(qn_ns('xmi', 'id'))
        if xmi_id:
            ids.add(xmi_id)
    return ids

def pretty_xml(element, level=0):
    """Indent XML for pretty print (for saving)."""
    indent = "  "
    i = "\n" + level * indent
    if len(element):
        if not element.text or not element.text.strip():
            element.text = i + indent
        if not element.tail or not element.tail.strip():
            element.tail = i
        for e in element:
            pretty_xml(e, level + 1)
        if not element.tail or not element.tail.strip():
            element.tail = i
    else:
        if level and (not element.tail or not element.tail.strip()):
            element.tail = i


def add_nested_signal(effect_elem, existing_ids, base_name):
    # Check if nested signal already exists
    for nested in findall_ignore_ns(effect_elem, "nestedClassifier"):
        if nested.attrib.get(qn_ns("xmi", "type")) == "uml:Signal":
            return nested.attrib.get(qn_ns("xmi", "id")), nested.attrib.get("name")

    signal_id = generate_unique_xmi_id(existing_ids, "signal")
    signal_name = f"S_{base_name}"

    nested_signal = ET.Element(qn_ns("uml", "nestedClassifier"), {
        qn_ns("xmi", "type"): "uml:Signal",
        qn_ns("xmi", "id"): signal_id,
        "name": signal_name
    })

    # Try inserting nestedClassifier after <language> if it exists
    language_child = find_child_ignore_ns(effect_elem, "language")
    body_child = find_child_ignore_ns(effect_elem, "body")

    if language_child is not None:
        idx = list(effect_elem).index(language_child)
        effect_elem.insert(idx + 1, nested_signal)
    elif body_child is not None:
        idx = list(effect_elem).index(body_child)
        effect_elem.insert(idx, nested_signal)
    else:
        # No language/body found, insert at front
        effect_elem.insert(0, nested_signal)

    return signal_id, signal_name


def add_signal_event(root, existing_ids, signal_id, base_name):
    event_name = f"PE_{base_name}"
    for pe in root.findall("uml:packagedElement", NSMAP):
        if pe.attrib.get(qn_ns("xmi", "type")) == "uml:SignalEvent" and pe.attrib.get("name") == event_name:
            return pe.attrib.get(qn_ns("xmi", "id")), event_name

    signal_event_id = generate_unique_xmi_id(existing_ids, "signalevent")
    signal_event = ET.Element(qn_ns("uml", "packagedElement"), {
        qn_ns("xmi", "type"): "uml:SignalEvent",
        qn_ns("xmi", "id"): signal_event_id,
        "name": event_name,
        "signal": signal_id
    })

    # Insert before profileApplication or at end
    elems = list(root)
    insert_idx = len(elems)
    for i, elem in enumerate(elems):
        if get_local_name(elem.tag) == "profileApplication":
            insert_idx = i
            break
    root.insert(insert_idx, signal_event)

    return signal_event_id, event_name


def add_trigger(transition_elem, existing_ids, event_id, base_name):
    """
    Add a <trigger> referencing the SignalEvent to the transition.
    """
    trigger_id = generate_unique_xmi_id(existing_ids, "trigger")
    trigger_name = f"T_{base_name}"
    trigger = ET.Element(qn_ns("uml", "trigger"), {
        qn_ns("xmi", "type"): "uml:Trigger",
        qn_ns("xmi", "id"): trigger_id,
        "name": trigger_name,
        "event": event_id
    })

    transition_elem.append(trigger)
    return trigger_id, trigger_name

def camel_case(s):
    parts = re.split(r'[\W_]+', s)
    return ''.join(p.capitalize() for p in parts if p)

def extract_action_name(effect_elem):
    body_elem = find_child_ignore_ns(effect_elem, "body")
    if body_elem is not None and body_elem.text:
        base_name = body_elem.text.strip()
        base_name = re.sub(r"Action$", "", base_name, flags=re.I)
        return camel_case(base_name)
    name_attr = effect_elem.attrib.get("name", "")
    if name_attr:
        base_name = re.sub(r"Action$", "", name_attr, flags=re.I)
        return camel_case(base_name)
    return "Signal"

def normalize_xml_line(line: str) -> str:
    line = line.replace("'", '"')
    line = line.lower()
    line = " ".join(line.strip().split())
    return line

def compare_xml_files(file1, file2):
    with open(file1, "r", encoding="utf-8") as f1, open(file2, "r", encoding="utf-8") as f2:
        lines1 = f1.readlines()
        lines2 = f2.readlines()

    max_lines = max(len(lines1), len(lines2))
    for i in range(max_lines):
        l1 = lines1[i] if i < len(lines1) else ""
        l2 = lines2[i] if i < len(lines2) else ""
        norm_l1 = normalize_xml_line(l1)
        norm_l2 = normalize_xml_line(l2)
        if norm_l1 != norm_l2:
            print(f"Difference at line {i + 1}:")
            print(f"  Produced: '{l1.strip()}'")
            print(f"  Reference: '{l2.strip()}'")
            s = difflib.SequenceMatcher(None, norm_l1, norm_l2)
            diffs = []
            for tag, i1, i2, j1, j2 in s.get_opcodes():
                if tag == 'equal':
                    diffs.append(norm_l1[i1:i2])
                elif tag in ('replace', 'delete'):
                    diffs.append(f"[{norm_l1[i1:i2]}]")
                elif tag == 'insert':
                    diffs.append(f"{{{norm_l2[j1:j2]}}}")
            print("  Highlighted Diff : " + "".join(diffs))
            print()

def process_uml(input_file, output_file):
    parser = ET.XMLParser(remove_blank_text=True)
    tree = ET.parse(input_file, parser)
    root = tree.getroot()
    existing_ids = find_all_xmi_ids(root)
    print(f"Found {len(existing_ids)} existing xmi:ids.")
    transitions = findall_ignore_ns(root, 'transition')
    print(f"Found {len(transitions)} transitions by ignoring namespaces")

    modified_count = 0
    for transition in tqdm(transitions, desc="Processing transitions"):
        print("Transition name:", transition.attrib.get("name"))
        effect = find_child_ignore_ns(transition, "effect")
        trigger = find_child_ignore_ns(transition, "trigger")
        print("Effect found:", effect is not None)
        print("Trigger found:", trigger is not None)

        if effect is not None and trigger is None:
            base_name = extract_action_name(effect)
            signal_id, signal_name = add_nested_signal(effect, existing_ids, base_name)
            print(f"Added nested Signal '{signal_name}' with id '{signal_id}' inside effect of transition '{transition.attrib.get('name', '')}'.")
            signal_event_id, event_name = add_signal_event(root, existing_ids, signal_id, base_name)
            print(f"Added SignalEvent '{event_name}' with id '{signal_event_id}' referencing Signal '{signal_id}'.")
            trigger_id, trigger_name = add_trigger(transition, existing_ids, signal_event_id, base_name)
            print(f"Added Trigger '{trigger_name}' with id '{trigger_id}' referencing SignalEvent '{signal_event_id}' to transition '{transition.attrib.get('name', '')}'.")
            modified_count += 1

    print(f"Modifications done: Added triggers/signals to {modified_count} transitions.")

    tree.write(output_file, encoding="UTF-8", xml_declaration=True, pretty_print=True)


def main():
    #for cmd calls
    # if len(sys.argv) < 2:
    #     print("Usage: python uml_modify.py <from.uml> [to.uml]")
    #     sys.exit(1)

    input_file = "C:/Users/james/Downloads/from.uml"
    output_file = os.path.splitext(input_file)[0] + "_modified.uml"
    # compare_file = sys.argv[2] if len(sys.argv) > 2 else None
    compare_file = "C:/Users/james/Downloads/to.uml"

    process_uml(input_file, output_file)
    print(f'saved modified UML to: {output_file}')
    if compare_file:
        print(f"\nComparing generated UML '{output_file}' with provided UML '{compare_file}':\n")
        compare_xml_files(output_file, compare_file)
    else:
        print("\nNo comparison file provided, skipping comparison.")

if __name__ == "__main__":
    main()
