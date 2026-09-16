"""Local, operator-only registration and configuration preview. Never connects."""
import argparse
import getpass
import json
import os
from pathlib import Path
import sys
import tempfile
import tomllib
from launch import command, installation_root
from vault import Credential, Vault, SafeError, base_url, site_id


def preview(site, output_root=None, home=None):
    site_id(site)
    home = Path(home or Path.home())
    here = Path(__file__).resolve().parent
    codex_home = Path(os.environ.get('CODEX_HOME', str(home / '.codex'))) if home == Path.home() else home / '.codex'
    codex = codex_home / 'config.toml'
    claude = home / '.claude.json'
    name = 'nwab-' + site
    try:
        c = tomllib.loads(codex.read_text(encoding='utf-8-sig')) if codex.exists() else {}
        a = json.loads(claude.read_text(encoding='utf-8-sig')) if claude.exists() else {}
        repo = here.parents[1]
        project_toml = repo / '.codex' / 'config.toml'
        project_json = repo / '.mcp.json'
        # Tests use an isolated home; never inspect real project settings in that case.
        project_c = tomllib.loads(project_toml.read_text(encoding='utf-8-sig')) if home == Path.home() and project_toml.exists() else {}
        project_a = json.loads(project_json.read_text(encoding='utf-8-sig')) if home == Path.home() and project_json.exists() else {}
        project_names = set()
        for path, value in a.get('projects', {}).items():
            if Path(path).resolve() == repo.resolve():
                project_names.update(value.get('mcpServers', {}))
        if (name in c.get('mcp_servers', {}) or name in a.get('mcpServers', {})
                or name in project_c.get('mcp_servers', {}) or name in project_a.get('mcpServers', {})
                or name in project_names):
            raise SafeError('config_entry_exists_no_overwrite')
    except (ValueError, OSError):
        raise SafeError('config_unreadable_no_changes') from None
    python = here / '.venv' / 'Scripts' / 'python.exe'
    if not python.is_file():
        raise SafeError('run_setup_first')
    executable, args = command(site, here)
    stanza = ('[mcp_servers.' + name + ']\ncommand = ' + json.dumps(executable)
              + '\nargs = ' + json.dumps(args) + '\nstartup_timeout_sec = 20\ntool_timeout_sec = 25\n')
    entry = {'type': 'stdio', 'command': executable, 'args': args}
    output_root = Path(output_root or (installation_root(here) / 'previews' if installation_root(here) else here / '.generated'))
    output_root.mkdir(parents=True, exist_ok=True)
    destination = Path(tempfile.mkdtemp(prefix='preview-', dir=output_root))
    (destination / 'codex-add.toml').write_text(stanza, encoding='utf-8')
    (destination / 'claude-add.json').write_text(json.dumps({'mcpServers': {name: entry}}, indent=2), encoding='utf-8')
    # Show only new keys, not the surrounding existing configuration (which may contain credentials).
    diff = ('Codex target: ' + str(codex) + '\nAppend one table; keep existing bytes/settings.\n'
            + ''.join('+' + line + '\n' for line in stanza.splitlines())
            + '\nClaude Code target: ' + str(claude) + '\nMerge only mcpServers.' + name
            + '; preserve every existing field. Do not replace the file with the snippet.\n+'
            + json.dumps(entry) + '\nNo client config applied. No token or URL stored in client settings.\n')
    (destination / 'planned-diff.txt').write_text(diff, encoding='utf-8')
    return destination


def main():
    parser = argparse.ArgumentParser(description='NWAB local setup; never sends HTTP.')
    parser.add_argument('action', choices=['register', 'update', 'delete', 'status', 'preview'])
    parser.add_argument('--site', required=True)
    parser.add_argument('--url')
    args = parser.parse_args()
    from setup_lock import single_instance
    try:
        with single_instance(args.site):
            return operate(args)
    except SafeError:
        print('Setup is already open or unavailable. Use the existing window; no new input started.')
        return 1


def operate(args):
    secret = None
    credential = None
    try:
        site_id(args.site)
        if args.action == 'preview':
            print('Preview only: ' + str(preview(args.site)))
            return 0
        vault = Vault()
        if args.action == 'delete':
            removed = vault.delete(args.site)
            print('Local credential removed.' if removed else 'No local credential.')
            print('Server token is NOT revoked. Revoke then Delete in WordPress when retiring access.')
            return 0
        if args.action == 'status':
            credential = vault.read(args.site)
            print('Credential available for this Windows user. No request sent.')
            return 0
        # Updates retain the previously registered destination; changing it requires delete/register.
        if args.action == 'update':
            if args.url is not None:
                raise SafeError('update_keeps_registered_url')
            credential = vault.read(args.site)
            url = credential.url
        else:
            url = base_url(args.url)
        if args.action == 'register' and vault.exists(args.site):
            print('Already registered. No input needed. Use update to renew, or revoke on the server before delete.')
            return 0
        if not sys.stdin.isatty():
            raise SafeError('interactive_hidden_input_required')
        secret = getpass.getpass('NWAB token (hidden, stored in Windows Credential Manager): ')
        vault.write(args.site, Credential(url, secret), replace=args.action == 'update')
        print('Credential stored. No request sent. Client configuration is a separate approval step.')
        return 0
    except SafeError as exc:
        print(str(exc))
        return 1
    except (Exception, KeyboardInterrupt):
        print('Local operation failed; details withheld.')
        return 1
    finally:
        secret = None
        if credential is not None:
            credential.token = ''


if __name__ == '__main__':
    raise SystemExit(main())
