import argparse
import json
import shutil
import time
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np

from clingframe.render import render_project
from clingframe.surface import solve_surface


def refit_saved_project(directory: Path, output: Path, artwork: Path | None = None):
    if output.exists():
        raise FileExistsError(f'Output already exists: {output}. Choose a new directory.')
    with np.load(directory / 'tracks.npz', allow_pickle=False) as saved:
        reference = saved['reference'].copy()
        tracks = saved['tracks'].copy()
        confidence = saved['confidence'].copy()
        triangles = saved['triangles'].copy()
        uv = saved['uv'].copy()
    started = time.perf_counter()
    solution = solve_surface(reference, triangles, tracks, confidence)
    fitting_seconds = time.perf_counter() - started
    with ZipFile(directory / 'template.clingframe') as original:
        if sum(member.file_size for member in original.infolist()) > 768 * 1024 * 1024:
            raise ValueError('The unpacked project exceeds 768 MB.')
        if any(member in original.namelist() for member in ['motion.json', 'editor.json', 'surface.original.json']):
            raise ValueError('Refitting requires the prepared project before browser edits.')
        manifest = json.loads(original.read('manifest.json'))
        if manifest['version'] != 1 or manifest['surface'] != 'surface.json' or manifest['source'] != 'source.mp4':
            raise ValueError('Refitting requires a standard version 1 prepared project.')
        if 'occlusion' in manifest and manifest['occlusion'] != 'occlusion.mp4':
            raise ValueError('The prepared project must use occlusion.mp4 for its mask.')
        surface = json.loads(original.read('surface.json'))
        if not np.array_equal(surface['confidence'], confidence) or not np.array_equal(surface['uv'], uv):
            raise ValueError('Stored tracks and project confidence or UV coordinates disagree.')
        if not np.array_equal(surface['triangles'], triangles) or manifest['frame_count'] != len(tracks):
            raise ValueError('Stored tracks and project topology or timeline disagree.')
        surface['vertices'] = solution.vertices.tolist()
        surface['triangles'] = solution.triangles.tolist()
        output.mkdir(parents=True)
        with ZipFile(output / 'template.clingframe', 'x', compression=ZIP_DEFLATED) as packed:
            for member in original.namelist():
                data = json.dumps(surface, allow_nan=False).encode('utf-8') if member == 'surface.json' else original.read(member)
                packed.writestr(member, data)
            for member in ['source.mp4', *(['occlusion.mp4'] if 'occlusion' in manifest else [])]:
                (output / member).write_bytes(original.read(member))
    shutil.copy2(directory / 'tracks.npz', output / 'tracks.npz')
    report = {
        'input_directory': str(directory.resolve()),
        'project': str((output / 'template.clingframe').resolve()),
        'surface_method': 'Visible observations preserved; PCHIP for bounded gaps; fixed affine support at sequence endpoints.',
        'fitting_seconds': fitting_seconds,
        'model_inference': False,
        'frames': len(solution.vertices),
    }
    if artwork is not None:
        started = time.perf_counter()
        render_project(output / 'template.clingframe', artwork, output / 'design.mp4')
        report['render_seconds'] = time.perf_counter() - started
    (output / 'refit.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--art', type=Path)
    args = parser.parse_args()
    print(json.dumps(refit_saved_project(args.directory, args.output, args.art), indent=2))
