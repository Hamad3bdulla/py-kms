#!/usr/bin/env python3
"""Read-only offline inventory audit. Does not validate license entitlement."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ID_FORMAT = re.compile(r'(?:[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})\Z')
RECORD_TYPES = ('WinBuild', 'CsvlkItem', 'AppItem', 'KmsItem', 'SkuItem')
MODERN_RELEASES = ('Windows 11 24H2', 'Windows 11 25H2', 'Windows 11 26H1', 'Windows 11 26H2')
# Read-only inventory labels, from Microsoft's Windows client and Server release tables.
# A build number alone cannot establish an edition or an activation state.
WINDOWS_BUILD_LABELS = {
    14393: 'Windows 10 1607 / Windows Server 2016',
    17763: 'Windows 10 1809 / Windows Server 2019',
    20348: 'Windows Server 2022',
    22631: 'Windows 11 23H2',
    26100: 'Windows 11 24H2 (including LTSC 2024) / Windows Server 2025',
    26200: 'Windows 11 25H2',
    26300: 'Windows 11 26H2',
    28000: 'Windows 11 26H1',
}


def identify_windows_build(build):
    """Return a base-build label; accept a feature build with revision suffix."""
    if not re.fullmatch(r'[0-9]{1,9}(?:\.[0-9]{1,9})?', build):
        raise ValueError('Enter a base build such as 26200 or 26200.1000.')
    return WINDOWS_BUILD_LABELS.get(int(build.split('.')[0]))
DEFAULT_PATH = Path(__file__).resolve().parents[1] / 'py-kms' / 'KmsDataBase.xml'


def audit(path):
    """Return counts and warnings without reading or printing product keys."""
    root = ET.parse(path).getroot()
    if root.tag != 'KmsData':
        raise ValueError('Unexpected XML root; expected KmsData.')
    counts = Counter()
    malformed = []
    duplicates = defaultdict(list)
    builds = []
    for node in root.iter():
        if node.tag not in RECORD_TYPES:
            continue
        counts[node.tag] += 1
        name = node.get('DisplayName', '(unnamed)')
        if node.tag == 'WinBuild':
            builds.append(name)
            continue
        raw_id = node.get('Id', '')
        identifier = raw_id[1:-1] if raw_id.startswith('{') and raw_id.endswith('}') else raw_id
        if not ID_FORMAT.fullmatch(identifier):
            malformed.append((node.tag, name))
        else:
            duplicates[(node.tag, identifier.lower())].append(name)
    return {
        'counts': dict(counts),
        'malformed': malformed,
        'duplicate_groups': [(tag, names) for (tag, _), names in duplicates.items() if len(names) > 1],
        'missing_release_labels': [label for label in MODERN_RELEASES if not any(label in b for b in builds)],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', nargs='?', type=Path, default=DEFAULT_PATH)
    parser.add_argument('--windows-build', help='Identify an OS build for inventory only')
    args = parser.parse_args(argv)
    if args.windows_build is not None:
        try:
            label = identify_windows_build(args.windows_build)
        except ValueError as error:
            print(error, file=sys.stderr)
            return 2
        if label is None:
            print('Unknown build; no identification is claimed.')
            return 1
        print(label)
        print('Inventory label only; edition and entitlement are not established.')
        return 0
    try:
        result = audit(args.catalog)
    except (OSError, ValueError, ET.ParseError) as error:
        print('Catalog could not be read: {}'.format(error), file=sys.stderr)
        return 2
    print('Offline inventory audit (metadata only; not proof of activation or entitlement)')
    for tag in RECORD_TYPES:
        print('{}: {}'.format(tag, result['counts'].get(tag, 0)))
    for tag, name in result['malformed']:
        print('Malformed identifier: {}: {}'.format(tag, name))
    for tag, names in result['duplicate_groups']:
        print('Repeated identifier within {}: {}'.format(tag, '; '.join(names)))
    for name in result['missing_release_labels']:
        print('Missing release label: {}'.format(name))
    if result['malformed'] or result['duplicate_groups'] or result['missing_release_labels']:
        print('Review required. The catalog was not modified.')
        return 1
    print('No issues detected by this limited metadata audit.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
