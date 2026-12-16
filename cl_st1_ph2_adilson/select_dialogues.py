"""Select the phase 2 corpus using seed 20261216 and sorted source paths.

Run from the repository root: python cl_st1_ph2_adilson/select_dialogues.py
The JSON manifest records all eligible files, including unselected files.
Source and destination paths are POSIX paths relative to the repository root.
"""

import hashlib
import json
import os
from pathlib import Path
import random


SEED = 20261216
COUNT = 1953
GROUPS = {'dialogos_didacticos': ('didactic_1', 'didactic_2'),
          'dialogos_espontaneos': ('spontaneous',)}
CORPUS = Path(__file__).resolve().parent / 'corpus'
REPO_ROOT = CORPUS.parent.parent
DEFAULT_SOURCES = REPO_ROOT / 'cl_st1_ph1_adilson' / 'corpus' / '00_sources'
DEFAULT_OUTPUT = CORPUS / '01_dialogues'


def reject_symlink_components(path):
    path = Path(os.path.abspath(path))
    for component in (path, *path.parents):
        if component.is_symlink():
            raise ValueError(f'Symlink not allowed: {component}')


def source_files(directory):
    reject_symlink_components(directory)
    if not directory.is_dir():
        raise ValueError(f'Missing source directory: {directory}')
    files = []
    def raise_error(error):
        raise error
    for root, dirs, names in os.walk(directory, followlinks=False, onerror=raise_error):
        for name in dirs + names:
            path = Path(root) / name
            if path.is_symlink():
                raise ValueError(f'Symlink not allowed: {path}')
        for name in names:
            path = Path(root) / name
            if not path.is_file() or path.suffix.lower() != '.txt':
                raise ValueError(f'Unexpected source file: {path}')
            files.append(path.relative_to(directory))
    return sorted(files, key=lambda path: path.as_posix())


def select(sources, output, count=COUNT, seed=SEED):
    sources, output = Path(os.path.abspath(sources)), Path(os.path.abspath(output))
    if count <= 0:
        raise ValueError('Count must be positive')
    if not sources.is_relative_to(REPO_ROOT) or not output.is_relative_to(REPO_ROOT):
        raise ValueError('Source and output must be inside the repository')
    reject_symlink_components(sources)
    reject_symlink_components(output)
    if not sources.is_dir():
        raise ValueError(f'Missing source directory: {sources}')
    if sources in output.parents or output in sources.parents or sources == output:
        raise ValueError('Source and output directories must not overlap')
    if output.exists():
        raise FileExistsError(f'Output already exists: {output}')
    if {p.name for p in sources.iterdir()} != set(GROUPS):
        raise ValueError('Source directory must contain exactly the expected groups')

    files = {group: source_files(sources / group) for group in GROUPS}
    for group, targets in GROUPS.items():
        if len(files[group]) < count * len(targets):
            raise ValueError(f'Insufficient files in {group}: {len(files[group])}')

    rng = random.Random(seed)
    assignments = {}
    for group, targets in GROUPS.items():
        chosen = rng.sample(files[group], count * len(targets))
        for index, target in enumerate(targets):
            assignments.update({(group, p): target for p in chosen[index * count:(index + 1) * count]})

    output.mkdir(parents=False, exist_ok=False)
    records = []
    for group in GROUPS:
        for relative in files[group]:
            source = sources / group / relative
            reject_symlink_components(source)
            data = source.read_bytes()
            target = assignments.get((group, relative))
            destination = Path(target) / relative if target else None
            if destination:
                dest = output / destination
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open('xb') as stream:
                    stream.write(data)
            records.append({'source': source.relative_to(REPO_ROOT).as_posix(),
                            'destination': dest.relative_to(REPO_ROOT).as_posix() if destination else None,
                            'sha256': hashlib.sha256(data).hexdigest()})
    manifest = {'seed': seed, 'count_per_partition': count,
                'algorithm': 'Python random.Random.sample over sorted POSIX relative paths; didactic then spontaneous',
                'records': records}
    with (output / 'manifest.json').open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    return manifest


if __name__ == '__main__':
    select(DEFAULT_SOURCES, DEFAULT_OUTPUT)