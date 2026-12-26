"""Locate the installed Codex CLI, including Windows paths missed by Spyder."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import sys

WINDOWS = sys.platform == 'win32'
OVERRIDE = 'P4_CODEX_PATH'


class ClientError(RuntimeError):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


def registry_paths():
    if not WINDOWS:
        return []
    import winreg
    result = []
    for hive, key in (
        (winreg.HKEY_CURRENT_USER, r'Environment'),
        (winreg.HKEY_LOCAL_MACHINE,
         r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'),
    ):
        try:
            with winreg.OpenKey(hive, key) as handle:
                value, _ = winreg.QueryValueEx(handle, 'Path')
            if isinstance(value, str):
                result.extend(value.split(os.pathsep))
        except OSError:
            pass
    return result


def refresh_process_path():
    folders = os.environ.get('PATH', '').split(os.pathsep)
    if WINDOWS:
        folders.extend(registry_paths())
        home = Path.home()
        appdata = Path(os.environ.get('APPDATA') or home / 'AppData/Roaming')
        folders.extend([str(appdata / 'npm'), str(home / 'AppData/Roaming/npm')])
        for key in ('ProgramFiles', 'ProgramFiles(x86)'):
            if os.environ.get(key):
                folders.append(str(Path(os.environ[key]) / 'nodejs'))
    unique = []
    seen = set()
    for folder in folders:
        folder = os.path.expandvars(folder.strip().strip('"'))
        key = os.path.normcase(folder)
        if folder and key not in seen:
            unique.append(folder)
            seen.add(key)
    os.environ['PATH'] = os.pathsep.join(unique)


def locate_codex():
    refresh_process_path()
    override = os.environ.get(OVERRIDE, '').strip().strip('"')
    if override:
        p = Path(os.path.expandvars(override)).expanduser()
        if p.is_file() and (WINDOWS or os.access(p, os.X_OK)):
            return str(p.resolve())
        raise ClientError('CLIENT_PATH_INVALID',
                          f'{OVERRIDE} does not name an executable file: {p}')
    names = ('codex.cmd', 'codex.exe', 'codex') if WINDOWS else ('codex',)
    return next((found for name in names if (found := shutil.which(name))), None)


def choose_codex(input_fn=input):
    print('Select an installed Codex executable, or its containing folder.')
    for _ in range(3):
        try:
            answer = input_fn('Codex path (Enter cancels): ').strip().strip('"')
        except (EOFError, KeyboardInterrupt):
            return None
        if not answer:
            return None
        p = Path(os.path.expandvars(answer)).expanduser()
        names = ('codex.cmd', 'codex.exe', 'codex') if WINDOWS else ('codex',)
        if p.is_dir():
            p = next((p / name for name in names if (p / name).is_file()), p)
        if not p.is_file() or p.name.lower() not in names:
            print('Choose codex.cmd, codex.exe or codex, as appropriate for this system.')
            continue
        if not WINDOWS and not os.access(p, os.X_OK):
            print('That file is not executable.')
            continue
        os.environ[OVERRIDE] = str(p.resolve())
        os.environ['PATH'] = str(p.parent.resolve()) + os.pathsep + os.environ.get('PATH', '')
        return locate_codex()
    return None
