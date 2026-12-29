"""Consume the two immutable synthetic releases. No generator fallback."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

from accepted_scale_metrics import verify_population
from decision_archive1931 import twins
from incremental_p5_measure import require

TAG = 'dados-sinteticos-1931-41709-v1'
URL = 'https://github.com/lucianox777/Jornada/releases/download/' + TAG
PINS = {
    4: 'c2a44cc9628195b2bf016b6e98befc3228887acf212f0e1d103b5d0e25c36e3b',
    10: 'b8a5f91c607dcd83f861435c5a2d4e7fbbbcb9227fd725d6c19e6fedb2aad34c',
}


def asset(blocks):
    return f'decades-41709-B-{blocks*10}k.zip'


def unpack_inputs(path, root, blocks):
    with path.open('rb') as stream:
        require(hashlib.file_digest(stream, 'sha256').hexdigest() == PINS[blocks], 'CHAIN_INPUT_DIGEST')
    with zipfile.ZipFile(path) as archive:
        sealed = archive.read('sealed.json')
        plan = json.loads(sealed)
        cuts, proof = plan['cuts'], plan['proof']
        verify_population(cuts, proof, blocks)
        files = [c['file'] for c in cuts]
        require(len(set(files)) == len(files) and all(Path(f).name == f and f.endswith('.zip') for f in files)
                and archive.namelist() == ['sealed.json','fixture-v1/twins1931.txt',
                                          *('packages/'+f for f in files)], 'CHAIN_INPUT_MEMBERS')
        for folder in ('packages','fixture-v1'):
            (root/folder).mkdir()
        (root/'sealed.json').write_bytes(sealed)
        family = root/'fixture-v1/twins1931.txt'
        family.write_bytes(archive.read('fixture-v1/twins1931.txt'))
        twins(family, {b for c in cuts for b in c['origins'].values()})
        for c in cuts:
            raw = archive.read('packages/'+c['file'])
            require(len(raw) == c['bytes'] and hashlib.sha256(raw).hexdigest() == c['sha'], 'CHAIN_PACKAGE')
            (root/'packages'/c['file']).write_bytes(raw)
    return cuts, proof


def load_inputs(root, blocks, resume, receipt):
    pin = PINS[blocks]
    if resume:
        require(receipt['inputSha256'] == pin, 'CHAIN_INPUT_DIGEST')
        plan = json.loads((root/'sealed.json').read_bytes())
        return plan['cuts'], plan['proof']
    path = root/asset(blocks)
    subprocess.run(['curl','--fail','--silent','--show-error','--location','--proto','=https',
                    '--retry','3','--max-time','180','--output',str(path),URL+'/'+path.name],check=True)
    result = unpack_inputs(path,root,blocks)
    receipt.update(inputRelease=TAG,inputSha256=pin)
    return result
