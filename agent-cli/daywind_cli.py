#!/usr/bin/env python3
"""DayWind·青鸟 agent CLI: status / check / build the single-file edition."""
import argparse, hashlib, html, json, os, re, subprocess, sys, tempfile

BASE = os.path.expanduser('~/workspace/daywind')
SHELL = os.path.join(BASE, 'stage/index.html')
MAIN = os.path.join(BASE, 'stage/main.html')

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def version():
    m = re.search(r"DW\.version = '([\d.]+)'", open(MAIN, encoding='utf-8').read())
    return m.group(1) if m else None

def delivery_path():
    return os.path.join(BASE, 'delivery', 'DayWind-v%s-single.html' % version())

def status():
    main = open(MAIN, encoding='utf-8').read()
    shell = open(SHELL, encoding='utf-8').read()
    single = delivery_path()
    return {
        'app': 'DayWind·青鸟', 'version': version(),
        'shell_bytes': os.path.getsize(SHELL), 'main_bytes': os.path.getsize(MAIN),
        'single': single, 'single_bytes': os.path.getsize(single) if os.path.exists(single) else None,
        'modes': [{'id': a, 'label': b} for a, b in re.findall(r'data-m="([^"]+)">([^<]+)<', main)],
        'qingniao_features': len(re.findall(r"DW\.feature\(", main)),
        'qingniao_tests': len(re.findall(r"DW\.test\(", main)),
        'xmas_ring': all(k in main + shell for k in ('fx-open-xmas', 'fx-close-xmas')),
        'bg_entry': '?bg=1' in main,
        'sha256': {'shell': sha(SHELL), 'main': sha(MAIN)},
    }

def check():
    out = {}
    for name, path in (('shell', SHELL), ('main', MAIN)):
        text = open(path, encoding='utf-8').read()
        blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', text, re.S)
        fails = 0
        for b in blocks:
            with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
                f.write(b); tmp = f.name
            r = subprocess.run(['node', '--check', tmp], capture_output=True)
            fails += (r.returncode != 0)
            os.unlink(tmp)
        out[name] = {'scripts': len(blocks), 'failures': fails}
    out['ok'] = all(v['failures'] == 0 for v in out.values())
    return out

def build():
    shell = open(SHELL, encoding='utf-8').read()
    main = open(MAIN, encoding='utf-8').read()
    tag = '<iframe id="fxy-frame" title="风有信" src="si_ji_shu_v315.html"></iframe>'
    if tag not in shell:
        raise SystemExit('shell iframe anchor not found')
    single = shell.replace(tag, '<iframe id="fxy-frame" title="DayWind·青鸟" srcdoc="'
                           + html.escape(main, quote=True) + '"></iframe>')
    dest = delivery_path()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'w', encoding='utf-8').write(single)
    return {'built': dest, 'bytes': os.path.getsize(dest), 'sha256': sha(dest)}

def main():
    ap = argparse.ArgumentParser(prog='daywind', description='DayWind·青鸟 agent CLI（先 status 探，再 check/build）')
    ap.add_argument('--json', action='store_true', help='structured JSON output')
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name, helptext in (('status', 'probe version/sizes/features'), ('check', 'syntax-check all inline scripts'), ('build', 'build single-file edition')):
        p = sub.add_parser(name, help=helptext)
        p.add_argument('--json', action='store_true')
    args = ap.parse_args()
    result = {'status': status, 'check': check, 'build': build}[args.cmd]()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for k, v in result.items():
            print('%s: %s' % (k, v))
    if args.cmd == 'check' and not result.get('ok'):
        sys.exit(1)

if __name__ == '__main__':
    main()
