"""Optional HTTPS Basic gate credentials, independently bound to the same site."""
import json
from vault import SafeError, site_id, base_url

PREFIX = 'NWAB-MCP-Basic/v1/'

class BasicGateway:
    def __init__(self):
        import win32cred
        self.api = win32cred

    def read(self, site, url):
        try:
            record = self.api.CredRead(PREFIX + site_id(site), self.api.CRED_TYPE_GENERIC)
            raw = record['CredentialBlob']
            data = json.loads(raw.decode('utf-16-le') if isinstance(raw, bytes) else raw)
            if set(data) != {'url', 'username', 'password'} or base_url(data['url']) != url:
                raise ValueError()
            if not all(isinstance(data[k],str) and 0 < len(data[k]) <= 256 for k in ('username','password')) or ':' in data['username']:
                raise ValueError()
            return data['username'], data['password']
        except Exception:
            raise SafeError('basic_gateway_unavailable') from None


if __name__ == '__main__':
    import argparse
    import getpass
    import sys
    parser = argparse.ArgumentParser(description='Store existing Basic gate credentials privately; no HTTP request.')
    parser.add_argument('action', choices=('register', 'delete'))
    parser.add_argument('--site', required=True, type=site_id)
    args = parser.parse_args()
    try:
        gateway = BasicGateway()
        target = PREFIX + args.site
        if args.action == 'delete':
            gateway.api.CredDelete(target, gateway.api.CRED_TYPE_GENERIC, 0)
        else:
            if not sys.stdin.isatty():
                raise SafeError('interactive_hidden_input_required')
            try:
                gateway.api.CredRead(target, gateway.api.CRED_TYPE_GENERIC)
            except Exception as exc:
                if getattr(exc, 'winerror', None) != 1168: raise SafeError('credential_check_failed')
            else:
                raise SafeError('basic_credential_exists')
            # URL is taken from the registered NWAB credential, never from a separate arbitrary setting.
            from vault import Vault
            url = Vault().read(args.site).url
            username = getpass.getpass('Basic username (hidden): ')
            password = getpass.getpass('Basic password (hidden): ')
            if not username or not password or ':' in username or max(len(username),len(password)) > 256:
                raise SafeError('invalid_basic_credential')
            gateway.api.CredWrite({'Type': gateway.api.CRED_TYPE_GENERIC, 'TargetName': target,
                'UserName': 'NWAB site-bound Basic gate', 'Persist': gateway.api.CRED_PERSIST_LOCAL_MACHINE,
                'CredentialBlob': json.dumps({'url': url, 'username': username, 'password': password})}, 0)
        print('Basic gateway credential ' + ('registered.' if args.action == 'register' else 'deleted.'))
    except Exception:
        print('Basic gateway credential operation failed; existing credentials were not overwritten.')
        raise SystemExit(1) from None
