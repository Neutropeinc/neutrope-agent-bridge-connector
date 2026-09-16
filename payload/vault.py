"""Windows Credential Manager only. No plaintext fallback or credential enumeration."""
import json
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

PREFIX = "NWAB-MCP/v1/"
TOKEN = re.compile(r"nwab_[a-z0-9]{12}_[A-Za-z0-9_-]{43}\Z")


class SafeError(Exception):
    """Only fixed codes may leave the private boundary."""


def site_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,47}", value):
        raise SafeError("invalid_site_id")
    return value


def base_url(value):
    if not isinstance(value, str) or len(value) > 512:
        raise SafeError("invalid_https_site")
    try:
        p = urlsplit(value)
        if (p.scheme != "https" or not p.hostname or p.username is not None or p.password is not None
                or p.query or p.fragment or p.port not in (None, 443)
                or not re.fullmatch(r"[A-Za-z0-9.-]+", p.hostname)
                or any(not part or part in (".", "..") for part in p.path.strip('/').split('/') if p.path.strip('/'))
                or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)*/?", p.path)):
            raise ValueError()
        host = p.hostname.lower()
        if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label) for label in host.split('.')):
            raise ValueError()
        return "https://" + host + p.path.rstrip('/')
    except (ValueError, TypeError):
        raise SafeError("invalid_https_site") from None


@dataclass(repr=False)
class Credential:
    url: str
    token: str = field(repr=False)

    def __post_init__(self):
        self.url = base_url(self.url)
        if not isinstance(self.token, str) or not TOKEN.fullmatch(self.token):
            raise SafeError("invalid_token")


class Vault:
    def __init__(self):
        try:
            import win32cred
            import pywintypes
            self.api = win32cred
            self.error_type = pywintypes.error
        except ImportError:
            raise SafeError("windows_vault_unavailable") from None

    def exists(self, site):
        """Distinguish missing from unreadable, without parsing or returning secrets."""
        try:
            self.api.CredRead(PREFIX + site_id(site), self.api.CRED_TYPE_GENERIC)
            return True
        except self.error_type as exc:
            if exc.winerror == 1168:
                return False
            raise SafeError("credential_check_failed") from None

    def read(self, site):
        try:
            c = self.api.CredRead(PREFIX + site_id(site), self.api.CRED_TYPE_GENERIC)
            raw = c['CredentialBlob']
            data = json.loads(raw.decode('utf-16-le') if isinstance(raw, bytes) else raw)
            if set(data) != {'url', 'token'}:
                raise ValueError()
            return Credential(**data)
        except Exception:
            raise SafeError("credential_unavailable") from None

    def write(self, site, credential, replace=False):
        target = PREFIX + site_id(site)
        # Existence is checked separately from decrypt/validation; never overwrite damaged entries by default.
        try:
            self.api.CredRead(target, self.api.CRED_TYPE_GENERIC)
        except self.error_type as exc:
            if exc.winerror != 1168:
                raise SafeError("vault_write_failed") from None
        else:
            if not replace:
                raise SafeError("credential_exists_use_update")
        blob = json.dumps({'url': credential.url, 'token': credential.token}, ensure_ascii=True)
        try:
            self.api.CredWrite({'Type': self.api.CRED_TYPE_GENERIC, 'TargetName': target,
                                'CredentialBlob': blob, 'Persist': self.api.CRED_PERSIST_LOCAL_MACHINE,
                                'UserName': 'NWAB read-only adapter'}, 0)
        except Exception:
            raise SafeError("vault_write_failed") from None
        finally:
            blob = None

    def delete(self, site):
        try:
            self.api.CredDelete(PREFIX + site_id(site), self.api.CRED_TYPE_GENERIC, 0)
            return True
        except self.error_type as exc:
            if exc.winerror == 1168:
                return False
            raise SafeError("vault_delete_failed") from None
