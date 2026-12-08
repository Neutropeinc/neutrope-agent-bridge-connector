"""Local-only by default. Never execute commands taken from client configuration."""
import asyncio
import json
import logging
import os
from pathlib import Path
import sys
import tomllib
from datetime import datetime, timezone
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from contracts import PARAMETERS, envelope, valid
from bridge import MAX_BYTES, unique_object
from launch import command
from vault import Vault, site_id, base_url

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
                            result.update(health_details(response))
                            result['api_observed_at'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    except Exception:
        result[stage] = 'fail'
    return result


# Only these local adapter codes can become user-visible diagnostic reasons.
API_REASONS = frozenset(('unauthorized', 'forbidden', 'not_found', 'rate_limited',
    'upstream_error', 'redirect_refused', 'invalid_response', 'unsafe_response_headers',
    'response_too_large', 'timeout', 'tls_verification_failed', 'dns_error',
    'connection_refused', 'connection_failed', 'transport_error',
    'credential_unavailable', 'local_error'))


def health_details(response):
    failed = dict(api='fail', api_reason='invalid_response')
    try:
        if len(response.content) != 1 or len(response.content[0].text) > MAX_BYTES:
            return failed
        value = json.loads(response.content[0].text, object_pairs_hook=unique_object)
        if not isinstance(value, dict):
            return failed
        reason = value.get('error')
        if response.isError:
            return dict(api='fail', api_reason=reason) if isinstance(reason, str) and reason in API_REASONS else failed
        if valid(value, envelope('health', {})):
            # Only a schema-checked expiry leaves the boundary; no token ID/label.
            return dict(api='pass', api_reason='authenticated',
                        token_expiry=value['data']['token']['expires_at'])
    except Exception:
        pass
    return failed


def health_result(response):
    return health_details(response)['api']


def diagnose(site, live=False, vault=None, home=None, expected_url=None):
    site_id(site)
    result = configuration(site, home)
    result.update(target='not_run', credential_read='not_run')
    credential = None
    try:
        store = vault or Vault()
        result['credential'] = 'present' if store.exists(site) else 'missing'
        if result['credential'] == 'present':
            try:
                credential = store.read(site)
                result.update(credential_read='pass', target='present', target_url=credential.url)
                if expected_url is not None and credential.url != base_url(expected_url):
                    result.update(target='review', api_reason='destination_changed')
            except Exception:
                result.update(credential_read='review', target='review')
    except Exception:
        result['credential'] = 'review'
    finally:
        if credential is not None:
            credential.token = ''
    result.update(asyncio.run(protocol(site, live and result['credential_read'] == 'pass' and result['target'] == 'present')))
    return result


def diagnostic_ok(result, client=None):
    keys = ('startup', 'initialize', 'tools', 'credential_read')
    configured = (result.get(client + '_config') == 'present' if client else
                  any(result.get(c + '_config') == 'present' for c in ('codex', 'claude')))
    return configured and result.get('target') == 'present' and all(result.get(k) == 'pass' for k in keys) and result.get('api') in ('pass', 'not_run')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--site', required=True, type=site_id)
    parser.add_argument('--language', choices=('ja', 'en'))
    parser.add_argument('--client', choices=('codex', 'claude'))
    parser.add_argument('--live-health', action='store_true', help='Explicitly call health once. No retry.')
    args = parser.parse_args()
    try:
        result = diagnose(args.site, args.live_health)
        print(json.dumps(result))
        from i18n import diagnostic_report, preferred_language
        print(diagnostic_report(result, args.language or preferred_language()))
        raise SystemExit(0 if diagnostic_ok(result, args.client) else 1)
    except Exception:
        from i18n import translator
        print(translator(args.language)('診断できませんでした。設定・依存環境を確認してください。'))
        raise SystemExit(1) from None
