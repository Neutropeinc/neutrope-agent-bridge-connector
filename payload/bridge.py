"""A single GET to the Windows-vault-bound HTTPS site per tool call."""
import asyncio
import hashlib
import json
import re
import httpx
from contracts import NAMESPACE, plan, envelope, valid
from vault import SafeError

MAX_BYTES = 256 * 1024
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


class Bridge:
    def __init__(self, vault, site, transport=None):
        self.vault, self.site, self.transport = vault, site, transport

    async def call(self, name, arguments):
        credential = None
        try:
            try:
                path, query = plan(name, arguments)
            except (ValueError, TypeError):
                return error('invalid_arguments')
            credential = self.vault.read(self.site)
            async with asyncio.timeout(TIMEOUT_SECONDS):
                async with httpx.AsyncClient(verify=True, trust_env=False, follow_redirects=False,
                                             timeout=httpx.Timeout(10), transport=self.transport) as client:
                    url = credential.url + '/wp-json/' + NAMESPACE + '/' + path
                    async with client.stream('GET', url, params=query, headers={
                        'Authorization': 'Bearer ' + credential.token, 'Accept': 'application/json',
                        'Accept-Encoding': 'identity', 'User-Agent': 'NWAB-Local-MCP/0.1.0'}) as response:
                        status = response.status_code
                        if 300 <= status < 400:
                            return error('redirect_refused')
                        if status != 200:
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
                        if not valid(value, envelope(name, arguments)) or not secret_absent(value, credential.token):
                            return error('invalid_response')
                        if name == 'health' and value['data']['token']['id'] != credential.token.split('_')[1]:
                            return error('invalid_response')
                        return value
        except (TimeoutError, httpx.TimeoutException):
            return error('timeout')
        except httpx.HTTPError:
            return error('transport_error')
        except SafeError:
            return error('credential_unavailable')
        except (ValueError, TypeError, RecursionError):
            return error('invalid_response')
        except Exception:
            return error('local_error')
        finally:
            if credential is not None:
                credential.token = ''
