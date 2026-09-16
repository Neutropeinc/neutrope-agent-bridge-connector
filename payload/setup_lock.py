"""One operator per site and Windows session; never stores credentials."""
import hashlib
from contextlib import contextmanager
from vault import site_id, SafeError

@contextmanager
def single_instance(site):
    import win32api
    import win32event
    import win32security
    token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32security.TOKEN_QUERY)
    try:
        sid = win32security.ConvertSidToStringSid(win32security.GetTokenInformation(token, win32security.TokenUser)[0])
    finally:
        token.Close()
    name = 'Local\\NWAB-setup-' + hashlib.sha256((sid + '/' + site_id(site)).encode()).hexdigest()
    handle = win32event.CreateMutex(None, False, name)
    acquired = False
    try:
        # A second handle in the same thread would be recursive; existence must also reject it.
        if win32api.GetLastError() == 183:
            raise SafeError('setup_already_open')
        acquired = win32event.WaitForSingleObject(handle, 0) in (0, 128)
        if not acquired:
            raise SafeError('setup_already_open')
        yield
    finally:
        if acquired:
            win32event.ReleaseMutex(handle)
        win32api.CloseHandle(handle)
