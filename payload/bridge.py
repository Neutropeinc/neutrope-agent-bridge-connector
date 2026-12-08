"""One bounded request to the Windows-vault-bound HTTPS site per tool call; no automatic retries."""
import asyncio
import hashlib
import json
import re
import socket
import ssl
import httpx
from contracts import NAMESPACE, plan, envelope, valid, WRITE_PARAMETERS, write_plan, write_envelope
from vault import SafeError

MAX_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 15


def error(code, **fields):
    return {"error": code, **fields}


def unique_object(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError()
        result[k] = v
    return result


def secret_absent(value, token):
    text = json.dumps(value, ensure_ascii=False)
    secret = token.split('_', 2)[2]
    return not (token in text or secret in text or hashlib.sha256(secret.encode()).hexdigest() in text
                or hashlib.sha256(token.encode()).hexdigest() in text
                or re.search(r"nwab_[a-z0-9]{12}_[A-Za-z0-9_-]{43}", text))


def transport_reason(exc):
    """Classify typed evidence only; never inspect or return exception messages."""
    seen = set()
    current = exc
    for _ in range(12):
        if current is None or id(current) in seen:
            break
        seen.add(id(current))
        if isinstance(current, ssl.SSLCertVerificationError):
            return 'tls_verification_failed'
        if isinstance(current, socket.gaierror):
            return 'dns_error'
        if isinstance(current, ConnectionRefusedError):
            return 'connection_refused'
        current = current.__cause__ or current.__context__
    return 'connection_failed' if isinstance(exc, httpx.ConnectError) else 'transport_error'


class Bridge:
    def __init__(self, vault, site, transport=None, enable_page_writes=False, basic_gateway=None):
        self.vault, self.site, self.transport = vault, site, transport
        self.enable_page_writes = enable_page_writes
        self.basic_gateway = basic_gateway

    async def call(self, name, arguments):
        credential = None
        basic = None
        try:
            try:
                writing = name in WRITE_PARAMETERS
                if writing and not self.enable_page_writes:
                    return error('writes_disabled')
                path, query = write_plan(name, arguments) if writing else plan(name, arguments)
            except (ValueError, TypeError):
                return error('invalid_arguments')
            credential = self.vault.read(self.site)
            basic = self.basic_gateway.read(self.site, credential.url) if self.basic_gateway else None
            auth_headers = {'X-NWAB-Token' if basic else 'Authorization': credential.token if basic else 'Bearer ' + credential.token}
            async with asyncio.timeout(TIMEOUT_SECONDS):
                async with httpx.AsyncClient(verify=True, trust_env=False, follow_redirects=False,
                                             timeout=httpx.Timeout(10), transport=self.transport) as client:
                    url = credential.url + '/wp-json/' + NAMESPACE + '/' + path
                    async with client.stream('POST' if writing else 'GET', url, **({'json': query} if writing else {'params': query}), auth=httpx.BasicAuth(*basic) if basic else None, headers={
                        **auth_headers, 'Accept': 'application/json',
                        'Accept-Encoding': 'identity', 'User-Agent': 'NWAB-Local-MCP/0.2.0'}) as response:
                        status = response.status_code
                        if status == 401 and response.headers.get('www-authenticate','').lower().startswith('basic'):
                            return error('basic_gateway_required')
                        if 300 <= status < 400:
                            return error('redirect_refused')
                        if status != 200:
                            if writing and status in (400, 403, 409, 410, 503):
                                bounded = bytearray()
                                async for chunk in response.aiter_raw():
                                    if len(bounded) + len(chunk) > 8192:
                                        return error('upstream_error')
                                    bounded.extend(chunk)
                                try:
                                    code = json.loads(bounded).get('code')
                                except (ValueError, AttributeError):
                                    return error('upstream_error')
                                allowed = {'slug_conflict', 'idempotency_conflict', 'review_required', 'confirmation_required',
                                    'write_forbidden', 'capability_denied', 'draft_required', 'parent_not_public', 'invalid_parent',
                                    'invalid_arguments', 'write_busy', 'page_unavailable', 'pretty_permalinks_required',
                                    'transactional_storage_required', 'audit_failed', 'commit_failed', 'write_failed',
                                    'publish_mismatch', 'unexpected_page_change', 'request_storage_failed', 'create_failed'}
                                if isinstance(code, str) and code.startswith('nwab_') and code[5:] in allowed:
                                    return error(code[5:])
                                return error('upstream_error')
                            if status == 429:
                                retry = response.headers.get('retry-after', '')
                                return error('rate_limited', **({'retry_after_seconds': int(retry)} if re.fullmatch(r'[0-9]{1,5}', retry) else {}))
                            return error({401: 'unauthorized', 403: 'forbidden', 404: 'not_found'}.get(status, 'upstream_error'))
                        if (response.headers.get('content-type', '').split(';')[0].strip().lower() != 'application/json'
                                or response.headers.get('content-encoding', 'identity').lower() != 'identity'):
                            return error('invalid_response')
                        if not any(v.strip() == 'no-store' for v in response.headers.get('cache-control', '').lower().split(',')):
                            return error('unsafe_response_headers')
                        if (response.headers.get('pragma', '').lower() != 'no-cache'
                                or not {'noindex', 'nofollow'} <= {v.strip().lower() for v in response.headers.get('x-robots-tag', '').split(',')}):
                            return error('unsafe_response_headers')
                        size = response.headers.get('content-length')
                        if size is not None and (not size.isdigit() or int(size) > MAX_BYTES):
                            return error('response_too_large')
                        body = bytearray()
                        async for chunk in response.aiter_raw():
                            if len(body) + len(chunk) > MAX_BYTES:
                                return error('response_too_large')
                            body.extend(chunk)
                        try:
                            value = json.loads(body.decode('utf-8'), object_pairs_hook=unique_object)
                        finally:
                            body[:] = b'\0' * len(body)
                        if not valid(value, (write_envelope(name, arguments) if writing else envelope(name, arguments))) or not secret_absent(value, credential.token):
                            return error('invalid_response')
                        if basic and any(secret in json.dumps(value) for secret in basic if secret):
                            return error('invalid_response')
                        if name == 'health' and value['data']['token']['id'] != credential.token.split('_')[1]:
                            return error('invalid_response')
                        return value
        except (TimeoutError, httpx.TimeoutException):
            return error('timeout')
        except httpx.HTTPError as exc:
            return error(transport_reason(exc))
        except SafeError:
            return error('credential_unavailable')
        except (ValueError, TypeError, RecursionError):
            return error('invalid_response')
        except Exception:
            return error('local_error')
        finally:
            basic = None
            if credential is not None:
                credential.token = ''
