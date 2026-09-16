"""Stable installed entry point; development checkouts retain their existing launch form."""
import os
from pathlib import Path
import re
from vault import site_id


def installation_root(here=None):
    here = Path(here or __file__).resolve()
    if here.is_file():
        here = here.parent
    if (here / '.connector-layout.json').is_file() and here.parent.name == 'releases' and re.fullmatch('[a-f0-9]{16}', here.name):
        return here.parent.parent
    return None


def command(site, here=None):
    site_id(site)
    here = Path(here or Path(__file__).parent).resolve()
    root = installation_root(here)
    if root is not None:
        exe = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
        return str(exe), ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(root / 'Run-Nwab.ps1'), '-Site', site]
    return str(here / '.venv/Scripts/python.exe'), ['-B', str(here / 'server.py'), '--site', site]
