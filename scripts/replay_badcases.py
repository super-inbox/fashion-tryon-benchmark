#!/usr/bin/env python3
"""Network-free verification and replay of recorded fashion try-on revision evidence."""
import argparse
import hashlib
import html
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
CATALOG = 'badcases/catalog.json'
STATUSES = {'rejected', 'rejected_on_rereview', 'known_defect', 'unresolved_candidate', 'corrected_candidate'}


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def safe_path(root, name):
    if not isinstance(name, str) or not name or '\\' in name:
        raise ValueError('Invalid artifact path')
    p = PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or ':' in name:
        raise ValueError(f'Unsafe artifact path: {name}')
    target = (root / name).resolve()
    if root.resolve() not in target.parents:
        raise ValueError(f'Artifact escapes root: {name}')
    return target


def load_catalog(root):
    data = json.loads(safe_path(root, CATALOG).read_text(encoding='utf-8'))
    if data.get('schema_version') != 1 or data.get('replay_mode') != 'recorded_artifacts':
        raise ValueError('Unsupported catalog schema or replay mode')
    assets = data['assets']
    for name, meta in assets.items():
        safe_path(root, name)
        if not re.fullmatch(r'[a-f0-9]{64}', meta['sha256']) or type(meta['bytes']) is not int or meta['bytes'] < 0:
            raise ValueError(f'Invalid artifact metadata: {name}')
    ids = set()
    for case in data['cases']:
        if not re.fullmatch(r'[a-z0-9-]+', case['id']) or case['id'] in ids:
            raise ValueError('Invalid or duplicate case ID')
        ids.add(case['id'])
        seen = {}
        for run in case['runs']:
            if run['id'] in seen or not re.fullmatch(r'[a-z0-9-]+', run['id']):
                raise ValueError('Invalid or duplicate run ID')
            if run['status'] not in STATUSES or not run['reason'] or not run['judged_by'] or not run['evidence']:
                raise ValueError('Missing failure attribution or evidence')
            for field in ['prompt', 'model', 'seed', 'parameters', 'engine', 'unknowns']:
                if field not in run:
                    raise ValueError(f'Missing run field: {field}')
            for parent in run['parent_ids']:
                if parent not in seen or seen[parent]['output'] not in run['inputs']:
                    raise ValueError('Parent must precede run and its output must be a recorded input')
            # Reject undeclared generated-input dependencies, including future runs/cycles.
            generated = {r['output']: r['id'] for r in case['runs']}
            for path in run['inputs']:
                if path in generated and generated[path] not in run['parent_ids']:
                    raise ValueError('Generated input has no explicit parent edge')
            seen[run['id']] = run
        for name in required_assets(case):
            if name not in assets:
                raise ValueError(f'Unregistered artifact: {name}')
    return data


def required_assets(case):
    names = {case['brief'], *case['reference_assets']}
    for run in case['runs']:
        names.update([run['output'], *run['inputs'], *run['evidence']])
    return names


def select_cases(data, case_id):
    cases = data['cases'] if case_id == 'all' else [c for c in data['cases'] if c['id'] == case_id]
    if not cases:
        raise ValueError(f'Unknown case: {case_id}')
    return cases


def verify(root, data, cases):
    names = sorted(set().union(*(required_assets(c) for c in cases)))
    for name in names:
        path = safe_path(root, name)
        if not path.is_file():
            raise ValueError(f'Missing artifact: {name}; run git lfs pull if needed')
        with path.open('rb') as stream:
            if stream.read(43).startswith(b'version https://git-lfs.github.com/spec/v1'):
                raise ValueError(f'Unhydrated Git LFS pointer: {name}; run git lfs pull')
        meta = data['assets'][name]
        if path.stat().st_size != meta['bytes'] or sha256(path) != meta['sha256']:
            raise ValueError(f'Integrity mismatch: {name}')
    return names


def report(cases):
    e = html.escape
    def image(path, caption):
        # Artifact names can contain spaces or Unicode; URL-encode each path.
        from urllib.parse import quote
        url = quote(path, safe='/')
        return f'<figure><a href="{url}" target="_blank"><img loading="lazy" src="{url}" alt="{e(caption)}"></a><figcaption>{e(caption)}</figcaption></figure>'
    sections = []
    for c in cases:
        runs = []
        for r in c['runs']:
            refs = ''.join(image(p, f'Input {i+1}: {Path(p).name}') for i, p in enumerate(r['inputs']))
            evidence = ' · '.join(f'<a href="{html.escape(p, quote=True)}">{e(Path(p).name)}</a>' for p in r['evidence'])
            runs.append(f'''<article id="{c['id']}-{r['id']}"><h3>{e(r['id'])} — {e(r['status'])}</h3>
<p>Parent runs: {e(', '.join(r['parent_ids']) or 'none (independent take)')}</p>
<p><b>Historical finding ({e(r['judged_by'])}):</b> {e(r['reason'])}</p>
<div class="comparison"><div><h4>Recorded inputs, in order</h4><div class="refs">{refs}</div></div>
<div><h4>Recorded output</h4>{image(r['output'], r['id'])}</div></div>
<p>Evidence: {evidence}</p><details><summary>Exact recorded prompt / runtime gaps</summary><pre>{e(r['prompt'] or 'UNKNOWN — no per-run prompt captured')}</pre><p>{e('; '.join(r['unknowns']))}</p><pre>{e(json.dumps({k:r[k] for k in ['engine','model','seed','parameters']},ensure_ascii=False,indent=2))}</pre></details></article>''')
        sections.append(f'<section><h2>{e(c["id"])}</h2><p>{e(c["scope_note"])}</p>'+''.join(runs)+'</section>')
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fashion bad-case offline replay</title><style>
body{font:16px/1.6 system-ui;background:#f4f5f1;color:#22332d;max-width:1400px;margin:auto;padding:24px}article{background:white;border:1px solid #d4dbd5;border-radius:12px;padding:20px;margin:20px 0}.comparison{display:grid;grid-template-columns:1fr 1fr;gap:20px}.refs{display:grid;grid-template-columns:1fr 1fr;gap:8px}figure{margin:0}img{width:100%;height:450px;object-fit:contain;background:#f3f3f0}.refs img{height:240px}figcaption{overflow-wrap:anywhere;font-size:12px}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:#146151}h4{margin:10px 0}@media(max-width:700px){.comparison{grid-template-columns:1fr}body{padding:10px}}</style><h1>Fashion bad-case offline replay</h1>
<p>Recorded-artifact replay only. No model execution, API calls or new visual acceptance. Historical findings are not freshly computed quality scores. Click images for original pixels. Corrections do not imply client approval.</p>
<p>离线查看历史中间结果及修订链；不重新生图，不把历史 QA 当成本次验收。输入中出现历史输出，仅用于还原当时的修订请求，不作为首轮 benchmark 的参考。</p>'''+''.join(sections)+'</html>'


def replay(root, data, cases, destination):
    names = verify(root, data, cases)  # Fail before writing anything.
    dest = destination.resolve()
    dest.mkdir(parents=True, exist_ok=False)  # Never overwrite a prior replay/review.
    for name in names:
        target = safe_path(dest, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(safe_path(root, name), target)
        if sha256(target) != data['assets'][name]['sha256']:
            raise ValueError(f'Copy verification failed: {name}')
    snapshot = {**data, 'cases': cases, 'assets': {name:data['assets'][name] for name in names}}
    (dest / 'badcases').mkdir(exist_ok=True)
    (dest / CATALOG).write_text(json.dumps(snapshot, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    requests = [{'case_id':c['id'], 'run_id':r['id'], 'parent_ids':r['parent_ids'],
                 'inputs':[{'path':p,'sha256':data['assets'][p]['sha256']} for p in r['inputs']],
                 'prompt':r['prompt'],'engine':r['engine'],'model':r['model'],'seed':r['seed'],
                 'parameters':r['parameters'],'inference_supported':False,'unknowns':r['unknowns']}
                for c in cases for r in c['runs']]
    (dest / 'requests.json').write_text(json.dumps(requests, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    result = {'mode':'recorded_artifacts','network_used':False,'inference_performed':False,
              'catalog_sha256':sha256(safe_path(root,CATALOG)), 'verified_assets':len(names),
              'cases':len(cases),'runs':len(requests),
              'visual_acceptance':'not_reassessed','schema_version':1}
    (dest / 'replay-result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    (dest / 'index.html').write_text(report(cases), encoding='utf-8')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['list','verify','replay'])
    parser.add_argument('--case', default='all', help='Case ID or all')
    parser.add_argument('--root', type=Path, default=ROOT, help='Repository or exported replay bundle root')
    parser.add_argument('--out', type=Path, help='New, nonexisting output directory (required for replay)')
    args = parser.parse_args(argv)
    try:
        data = load_catalog(args.root)
        cases = select_cases(data,args.case)
        if args.command == 'list':
            for c in cases:
                print(f"{c['id']}\t{len(c['runs'])} runs\t{c['scope_note']}")
        elif args.command == 'verify':
            print(f'Verified {len(verify(args.root,data,cases))} artifacts across {len(cases)} cases.')
        else:
            if not args.out:
                parser.error('--out is required for replay')
            print(json.dumps(replay(args.root,data,cases,args.out),ensure_ascii=False,indent=2))
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
