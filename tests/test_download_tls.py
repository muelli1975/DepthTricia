"""Downloads use Windows chain building with hostname and certificate checks enabled."""
import ssl
import sys
import urllib.error
from urllib.request import Request

import pytest

from depthtricia import downloads


@pytest.mark.skipif(sys.platform != "win32", reason="Windows certificate store")
def test_windows_download_uses_verified_native_context(monkeypatch):
    from truststore import SSLContext

    attempts = []
    error = urllib.error.URLError(ssl.SSLCertVerificationError("untrusted issuer"))

    def reject(request, *, context, timeout):
        attempts.append(context)
        assert isinstance(context, SSLContext)
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
        raise error

    monkeypatch.setattr(downloads, "urlopen", reject)
    with pytest.raises(urllib.error.URLError) as exc:
        downloads._open_download(Request("https://example.invalid/fixture"))
    assert exc.value is error and len(attempts) == 1
