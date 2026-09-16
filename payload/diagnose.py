"""Local-only by default. Never execute commands taken from client configuration."""
import asyncio
import json
import logging
import os
from pathlib import Path
import sys
import tomllib
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from contracts import PARAMETERS
from launch import command
from vault import Vault, site_id

HERE = Path(__file__).resolve().parent


def configuration(site, home=None):
    home = Path(home) if home is not None else Path.home()
    codex_home = Path(os.environ.get('CODEX_HOME', str(home / '.codex'))) if home == Path.home() else home / '.codex'
    result = {}
    for client, path, key, parse in (
        ('codex_config', codex_home / 'config.toml', 'mcp_servers', tomllib.loads),
        ('claude_config', home / '.claude.json', 'mcpServers', json.loads),
    ):
        try:
            if not path.exists():
                result[client] = 'missing'
                continue
            data = parse(path.read_text(encoding='utf-8-sig'))
            entry = data.get(key, {}).get('nwab-' + site)
            expected_command, expected_args = command(site, HERE)
            if entry is None:
                result[client] = 'missing'
            elif (entry.get('enabled', True) is not True or entry.get('disabled', False)
                  or entry.get('command') != expected_command
                  or entry.get('args') != expected_args or entry.get('env')
                  or entry.get('env_vars') or entry.get('cwd')
                  or entry.get('disabled_tools') or entry.get('enabled_tools')
                  or entry.get('type', 'stdio') != 'stdio'):
                result[client] = 'review'
            else:
                result[client] = 'present'
            # Project overrides are not applied or executed by this diagnostic.
            project_path = HERE.parents[1] / ('.codex/config.toml' if client == 'codex_config' else '.mcp.json')
            if home == Path.home() and project_path.exists():
                project = parse(project_path.read_text(encoding='utf-8-sig'))
                if 'nwab-' + site in project.get(key, {}):
                    result[client] = 'review'
            if client == 'claude_config':
                for folder, project in data.get('projects', {}).items():
                    if Path(folder).resolve() == HERE.parents[1] and 'nwab-' + site in project.get('mcpServers', {}):
                        result[client] = 'review'
        except Exception:
            result[client] = 'review'
    return result


async def protocol(site, live=False, params=None):
    result = dict(startup='not_run', initialize='not_run', tools='not_run', api='not_run')
    # Production callers never accept a command/URL override. params is an in-process test seam.
    executable, arguments = command(site, HERE)
    params = params or StdioServerParameters(command=executable, args=arguments)
    stage = 'startup'
    logging.disable(logging.CRITICAL)
    try:
        with open(os.devnull, 'w') as err:
            async with asyncio.timeout(25):
                async with stdio_client(params, errlog=err) as (read, write):
                    result['startup'] = 'pass'
                    stage = 'initialize'
                    async with ClientSession(read, write) as session:
                        await session.initialize()
                        result['initialize'] = 'pass'
                        stage = 'tools'
                        items = (await session.list_tools()).tools
                        if len(items) != 9 or {t.name for t in items} != set(PARAMETERS):
                            result['tools'] = 'fail'
                            return result
                        result['tools'] = 'pass'
                        if live:
                            stage = 'api'
                            response = await session.call_tool('health', {})
                            result['api'] = health_result(response)
    except Exception:
        result[stage] = 'fail'
    return result


def health_result(response):
    try:
        if response.isError or len(response.content) != 1:
            return 'fail'
        value = json.loads(response.content[0].text)
        return 'pass' if value.get('ok') is True and value.get('data', {}).get('status') == 'ok' else 'fail'
    except Exception:
        return 'fail'


def diagnose(site, live=False, vault=None, home=None):
    site_id(site)
    result = configuration(site, home)
    try:
        result['credential'] = 'present' if (vault or Vault()).exists(site) else 'missing'
    except Exception:
        result['credential'] = 'review'
    result.update(asyncio.run(protocol(site, live and result['credential'] == 'present')))
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--site', required=True, type=site_id)
    parser.add_argument('--live-health', action='store_true', help='Explicitly call health once. No retry.')
    args = parser.parse_args()
    try:
        result = diagnose(args.site, args.live_health)
        print(json.dumps(result))
        print('Standalone adapter diagnosis only; client conversation use is not verified.')
        raise SystemExit(0 if all(v in ('pass', 'present', 'not_run') for v in result.values()) else 1)
    except Exception:
        print('Diagnosis failed. No details or secrets are displayed.')
        raise SystemExit(1) from None
