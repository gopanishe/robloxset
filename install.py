"""Robloxset Lite • Python 3.10+"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
import zlib

SOURCE = Path(__file__).resolve().parent
HOME = Path.home()
VAULT = 'LihFolk/LihFolk Vault V2'
SKILLS = '.agents/skills'
CLIENTS = {
    # Project instructions, project skills, personal instructions, personal skills
    'codex': ('AGENTS.md', SKILLS, Path(os.getenv('CODEX_HOME') or HOME/'.codex')/'AGENTS.md', HOME/SKILLS),
    'claude': ('CLAUDE.md', '.claude/skills', HOME/'.claude/CLAUDE.md', HOME/'.claude/skills'),
    'opencode': ('AGENTS.md', '.opencode/skills', HOME/'.config/opencode/AGENTS.md', HOME/'.config/opencode/skills'),
    'antigravity': ('GEMINI.md', SKILLS, HOME/'.gemini/GEMINI.md', HOME/'.gemini/config/skills'),
}
PACKS = {
    'lihfolk': ['LihFolk/skills', 'LihFolk/LICENSE.md', 'LihFolk/agents', 'LihFolk/commands'],
    'ash': ['Ash'],
    'vault': [VAULT, 'LihFolk/LICENSE.md', 'LihFolk/AGENTS.md'],
    'map': [SKILLS+'/roblox-map-builder'],
    'voxel': [SKILLS+'/lihfolk-stud-voxel'],
}
PARTS = json.loads((SOURCE/'assets.json').read_text())
ASSETS = list(PARTS)[1:]
PRESETS = {'minimal': ['lihfolk','ash'], 'standard': ['lihfolk','ash','vault'],
           'full': list(PACKS)+ASSETS, 'custom': []}
URL = 'https://github.com/lihfolk-cy/v2-vault/releases/download/v2.5.0/LIH.FOLK.VAULT.V2.FULL.zip'
BEGIN, END = '<!-- Robloxset Lite -->', '<!-- /Robloxset Lite -->'


def download(name, archive):
    start, stop, digest = PARTS[name]
    if archive:
        with archive.open('rb') as stream:
            stream.seek(start)
            data = stream.read(stop-start)
    elif shutil.which('curl'):
        result = subprocess.run([
            'curl', '-q', '-fsSL', '--proto', '=https', '--retry', '2',
            '--connect-timeout', '20', '--max-time', '600',
            '--max-filesize', str(stop-start), '--range', f'{start}-{stop-1}', URL
        ], stdout=subprocess.PIPE)
        if result.returncode:
            raise ValueError(f'Asset download failed ({name}, curl {result.returncode}). Use --archive full.zip')
        data = result.stdout
    else:
        request = urllib.request.Request(URL, headers={'Range': f'bytes={start}-{stop-1}'})
        with urllib.request.urlopen(request, timeout=120) as stream:
            if stream.status != 206:
                raise ValueError('Server does not support ranges. Use --archive full.zip')
            data = stream.read(stop-start)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Unexpected asset data: '+name)
    return data


def unpack(data, target):
    # Verified contiguous local ZIP records from LihFolk v2.5.0, stored or deflated.
    offset = 0
    while offset < len(data):
        magic, _, flags, method, _, _, _, size, raw, length, extra = struct.unpack_from(
            '<4s5H3I2H', data, offset)
        offset += 30
        path = Path(data[offset:offset+length].decode()).relative_to('LihFolk Asset Pack')
        if magic != b'PK\x03\x04' or flags or method not in (0,8) or '..' in path.parts or path.drive:
            raise ValueError('Unsupported ZIP entry')
        offset += length + extra
        body = data[offset:offset+size]
        offset += size
        if method == 8:
            body = zlib.decompress(body, -15)
        if len(body) != raw:
            raise ValueError(str(path))
        dest = target/path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)


def update_rules(path, kit):
    old = path.read_bytes().decode() if path.exists() else ''
    block = f"""{BEGIN}
Для задач Roblox используй комплект в `{kit}`.
Для разработки открой `{kit}/{SKILLS}/roblox-pipeline/SKILL.md`.
Для установки и проверки компонентов открой `{kit}/{SKILLS}/roblox-setup/SKILL.md`.
{END}"""
    if BEGIN in old or END in old:
        if old.count(BEGIN)!=1 or old.count(END)!=1 or old.index(END)<old.index(BEGIN):
            raise ValueError(f'Check Robloxset markers in {path}')
        return old[:old.index(BEGIN)] + block + old[old.index(END)+len(END):]
    return old + ('\n\n' if old else '') + block + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent', nargs='+', choices=[*CLIENTS, 'all'], required=True)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument('--project', type=Path)
    scope.add_argument('--global', dest='personal', action='store_true')
    parser.add_argument('--dest', type=Path)
    parser.add_argument('--preset', choices=PRESETS, default='custom')
    parser.add_argument('--add', nargs='+', choices=[*PACKS,*ASSETS,'assets'])
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    project = args.project.expanduser().resolve() if args.project else None
    kit = (args.dest or (project/'.robloxset' if project else HOME/'Robloxset')).expanduser().resolve()
    if SOURCE in kit.parents or project == SOURCE or kit == project:
        parser.error('Choose a separate installation folder and game')
    selected = set(PRESETS[args.preset]).union(args.add or [])
    if 'assets' in selected:
        selected.update(ASSETS)
    clients = CLIENTS if 'all' in args.agent else args.agent
    archive = args.archive.expanduser() if args.archive else HOME/'RobloxStudioKit/full.zip'
    if not args.archive and not archive.is_file():
        archive = None
    print('Robloxset Lite  →', kit)
    print('CLI:', ', '.join(clients), '| Pipeline + Setup +', ', '.join(sorted(selected)) or 'ROADMAP')
    rules, destinations = {}, set()
    for client in clients:
        rule, skills, global_rule, global_skills = CLIENTS[client]
        path = project/rule if project else global_rule
        if path.is_symlink():
            raise ValueError(f'Existing link: {path}')
        rules[path] = update_rules(path, kit)
        destinations.add(project/skills if project else global_skills)
    files = ['ROADMAP.md','INSTALL.md','assets.json','install.py']
    entrypoints = ['roblox-pipeline','roblox-setup']
    files.extend(SKILLS+'/'+name for name in entrypoints)
    for key, paths in PACKS.items():
        if key in selected:
            files.extend(paths)
    copies = {kit/f: SOURCE/f for f in files}
    for folder in destinations:
        for name in entrypoints:
            copies[folder/name] = SOURCE/SKILLS/name
    pending = {}
    for dest, src in copies.items():
        if dest == src:
            continue
        if not src.exists():
            raise ValueError(f'Missing source: {src}')
        if dest.is_symlink():
            raise ValueError(f'Existing link: {dest}')
        if dest.exists():
            if dest.is_dir()!=src.is_dir() or (src.is_dir() and not (dest/'SKILL.md').exists() and (src/'SKILL.md').exists()):
                raise ValueError(f'Conflict: {dest}')
            if (src/'SKILL.md').exists() and (src/'SKILL.md').read_bytes()!=(dest/'SKILL.md').read_bytes():
                raise ValueError(f'Skill already exists with different content: {dest}')
            print('Keep:', dest)
        else:
            pending[dest] = src
    assets = kit/'Assets'
    parts = [key for key in ASSETS if key in selected and not (assets/('VFX' if key=='vfx' else key.title())).exists()]
    if parts:
        parts.insert(0,'index')
        print('Assets:', archive or URL, sum(PARTS[k][1]-PARTS[k][0] for k in parts)//1048576,'MiB')
    for path in [*rules,*destinations]:
        print('Connect:', path)
    if not args.apply:
        print('Preview only. Add --apply to install.')
        return
    kit.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=kit) as scratch:
        stage = Path(scratch)
        for key in parts:
            print('Extract:', key, flush=True)
            unpack(download(key,archive), stage)
        for item in stage.iterdir():
            dest = assets/item.name
            if not dest.exists():
                assets.mkdir(exist_ok=True)
                item.rename(dest)
        for dest, src in pending.items():
            dest.parent.mkdir(parents=True,exist_ok=True)
            if src.is_dir():
                with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                    shutil.copytree(src, Path(tmp)/'copy', ignore=shutil.ignore_patterns('.DS_Store','__pycache__'))
                    (Path(tmp)/'copy').rename(dest)
            else:
                shutil.copy2(src,dest)
    if project and not (project/'ROADMAP.md').exists():
        project.mkdir(parents=True,exist_ok=True)
        shutil.copy2(SOURCE/'ROADMAP.md',project/'ROADMAP.md')
    for path, body in rules.items():
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and path.read_bytes()==body.encode():
            continue
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
            tmp.write(body.encode())
        if path.exists():
            shutil.copymode(path, tmp.name)
        Path(tmp.name).replace(path)
    print('Ready:', kit)


if __name__=='__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
