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
LIBRARIES = {'lihfolk': 'LihFolk/skills', 'ash': 'Ash'}
BLENDER = {'map': 'roblox-map-builder', 'voxel': 'lihfolk-stud-voxel'}
PACKS = [*LIBRARIES, 'vault', *BLENDER]
# Upgrade only pristine entry points from the original Lite installer.
LEGACY = {
    'roblox-pipeline': ('f265793fd3fffae449aa0b699d3ba21cdcf3ab00b1adff5d86e2030cfe6aa3ad', '50a9cd2203d7d6f3c5fb866394d08d9ca76b2e75c7dddf90e22f0167cf240f3f'),
    'roblox-setup': ('a3c2d9437d9e00bc5853330ff9222d50adae715cc6e269710ca9acb93b4cd70a', '658c85c9264340a92aa9876c0f020e6b612cfacd78e6a1e9785b7c0e7403faf5', '0edd3e296d03e6de213c154b809ac0eadb4965851349ef113afc964229238a29'),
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


def display_path(path):
    return '~/' + path.relative_to(HOME).as_posix() if path.is_relative_to(HOME) else path.as_posix()


def update_rules(path, kit, folders, vault_target, project):
    old = path.read_bytes().decode() if path.exists() else ''
    if path.name == 'AGENTS.md' and BEGIN in old:
        for client in ('codex', 'opencode'):
            folder = CLIENTS[client][1]
            if f'{client}: `{folder}/roblox-pipeline/SKILL.md`' in old and (path.parent/folder/'roblox-pipeline/SKILL.md').is_file():
                folders.setdefault(client, folder)
    entries = '\n'.join(
        f'{client}: `{folder}/roblox-pipeline/SKILL.md` и `{folder}/roblox-setup/SKILL.md`.'
        for client, folder in sorted(folders.items())
    )
    vault_label = (vault_target.relative_to(project).as_posix()
                   if project and vault_target.is_relative_to(project) else display_path(vault_target))
    block = f"""{BEGIN}
Для разработки Roblox открой roblox-pipeline, для настройки — roblox-setup. Выбери путь своего CLI от корня игры.
{entries}
Остальные навыки ищи рядом с roblox-pipeline. Пути skills/ из инструкций LihFolk относятся к этому каталогу.
Общая папка ресурсов — `{display_path(kit)}`. В ней ищи ассеты в `Assets` (LIHFOLK_ASSETS).
Путь Vault — `{vault_label}`. При необходимости ищи `_tools/vault.py` от корня Vault. Если папка недоступна, сообщи об этом и продолжи доступную работу.
Пути examples/ и references/ в навыках Blender разрешай от `Blender/<имя-навыка>` в общей папке. Скрипты бери из навыка проекта.
{END}"""
    if BEGIN in old or END in old:
        if old.count(BEGIN)!=1 or old.count(END)!=1 or old.index(END)<old.index(BEGIN):
            raise ValueError(f'Check Robloxset markers in {path}')
        return old[:old.index(BEGIN)] + block + old[old.index(END)+len(END):]
    return old + ('\n\n' if old else '') + block + '\n'


def plan_files(kit, destinations, selected, vault_target, install_vault, personal):
    shared = ['ROADMAP.md'] if personal else []
    if install_vault and personal:
        shared.extend(['LihFolk/AGENTS.md', 'LihFolk/LICENSE.md',
                       'LihFolk/agents', 'LihFolk/commands'])
    copies = {kit/name: SOURCE/name for name in shared}
    if install_vault:
        copies[vault_target] = SOURCE/VAULT
        if not personal:
            copies[vault_target/'LihFolk-LICENSE.md'] = SOURCE/'LihFolk/LICENSE.md'
    skills = [SOURCE/SKILLS/name for name in LEGACY]
    for key, directory in LIBRARIES.items():
        if key in selected:
            entries = sorted((SOURCE/directory).glob('*/SKILL.md'))
            if not entries:
                raise ValueError(f'Missing library: {directory}. Run from the full source checkout.')
            skills.extend(entry.parent for entry in entries)
    for key, name in BLENDER.items():
        if key in selected:
            source = SOURCE/SKILLS/name
            skills.append(source)
            # Keep a runnable example tree with its original relative imports.
            copies[kit/'Blender'/name] = source
    for folder in destinations:
        for source in skills:
            if not (source/'SKILL.md').is_file():
                raise ValueError(f'Missing skill: {source}')
            copies[folder/source.name] = source
        if 'ash' in selected:
            copies[folder/'Ash-LICENSE.txt'] = SOURCE/'Ash/LICENSE'
        if 'lihfolk' in selected:
            copies[folder/'LihFolk-LICENSE.md'] = SOURCE/'LihFolk/LICENSE.md'
    return copies


def previous_paths(rules, project):
    for path in dict.fromkeys(rules):
        if not path.is_file():
            continue
        body = path.read_text(encoding='utf-8')
        if BEGIN not in body or END not in body:
            continue
        lines = body.split(BEGIN, 1)[1].split(END, 1)[0].splitlines()
        paths = []
        for label in ('Общая папка ресурсов — `', 'Путь Vault — `'):
            value = next((line[len(label):].split('`', 1)[0]
                          for line in lines if line.startswith(label)), None)
            paths.append((project / Path(value).expanduser()).resolve() if value else None)
        if paths[0]:
            return paths
    return None, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent', nargs='+', choices=[*CLIENTS, 'all'], required=True)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--project', type=Path, default=Path.cwd(), help='Game folder (default: current directory)')
    scope.add_argument('--global', dest='personal', action='store_true')
    parser.add_argument('--dest', type=Path, help='Shared resource folder (default: ~/Robloxset)')
    parser.add_argument('--vault-path', type=Path, help='Use an existing Vault in place')
    parser.add_argument('--preset', choices=PRESETS, default=None)
    parser.add_argument('--add', nargs='+', choices=[*PACKS,*ASSETS,'assets'])
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    project = None if args.personal else args.project.expanduser().resolve()
    clients = [key for key in CLIENTS if 'all' in args.agent or key in args.agent]
    previous_kit, previous_vault = previous_paths(
        [project/CLIENTS[client][0] for client in clients] +
        [project/client[0] for client in CLIENTS.values()], project
    ) if project else (None, None)
    kit = (args.dest or previous_kit or HOME/'Robloxset').expanduser().resolve()
    if SOURCE in kit.parents or project == SOURCE or kit == project:
        parser.error('Choose distinct source, project and resource folders')
    vault = args.vault_path.expanduser().resolve() if args.vault_path else None
    default_vault = project/Path(VAULT).name if project else kit/VAULT
    if (vault is None and previous_vault and previous_kit
            and previous_vault not in (default_vault, previous_kit/VAULT)):
        vault = previous_vault
    preset = args.preset or ('custom' if args.add else 'minimal')
    selected = set(PRESETS[preset]).union(args.add or [])
    vault_target = vault or default_vault
    install_vault = 'vault' in selected and vault is None
    if vault or (install_vault and vault_target.exists()):
        try:
            with (vault_target/'_tools/vault.py').open('rb') as script:
                script.read(1)
        except OSError as error:
            raise ValueError(f'Cannot read LihFolk Vault at {vault_target}: {error}. '
                             'Use --vault-path with the readable, existing vault folder.') from error
    if 'assets' in selected:
        selected.update(ASSETS)
    archive = args.archive.expanduser() if args.archive else HOME/'RobloxStudioKit/full.zip'
    if not args.archive and not archive.is_file():
        archive = None
    print('Robloxset Lite  →', kit)
    if vault or install_vault:
        print('Vault:', vault_target)
    print('CLI:', ', '.join(clients), '| Pipeline + Setup +', ', '.join(sorted(selected)) or 'ROADMAP')
    routes, destinations = {}, set()
    for client in clients:
        rule, skills, global_rule, global_skills = CLIENTS[client]
        path = project/rule if project else global_rule
        if path.is_symlink():
            raise ValueError(f'Existing link: {path}')
        folder = project/skills if project else global_skills
        routes.setdefault(path, {})[client] = skills if project else display_path(folder)
        destinations.add(folder)
    rules = {path: update_rules(path, kit, folders, vault_target, project) for path, folders in routes.items()}
    copies = plan_files(kit, destinations, selected, vault_target, install_vault, args.personal)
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
            if (src/'SKILL.md').is_file():
                current = dest/'SKILL.md'
                if current.is_symlink():
                    raise ValueError(f'Existing link: {current}')
                if hashlib.sha256(current.read_bytes()).hexdigest() in LEGACY.get(dest.name, ()):
                    pending[current] = src/'SKILL.md'
                    print('Upgrade:', current)
                elif current.read_bytes() != (src/'SKILL.md').read_bytes():
                    print('Keep local skill:', dest)
            else:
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
    if parts or any(dest.is_relative_to(kit) for dest in pending):
        try:
            kit.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=kit) as scratch:
                stage = Path(scratch)
                for key in parts:
                    print('Extract:', key, flush=True)
                    unpack(download(key, archive), stage)
                for item in stage.iterdir():
                    dest = assets/item.name
                    if not dest.exists():
                        assets.mkdir(exist_ok=True)
                        item.rename(dest)
        except PermissionError as error:
            raise ValueError(f'Shared resources are inaccessible at {kit}: {error}. '
                             'Choose a folder writable by this session with --dest.') from error
    for dest, src in pending.items():
        dest.parent.mkdir(parents=True,exist_ok=True)
        if src.is_dir():
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                exclude = ['.DS_Store', '__pycache__']
                if dest.parent in destinations and dest.name in BLENDER.values():
                    exclude.extend(['examples', 'references'])
                shutil.copytree(src, Path(tmp)/'copy', ignore=shutil.ignore_patterns(*exclude))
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
    print('Ready:', project or kit)


if __name__=='__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
