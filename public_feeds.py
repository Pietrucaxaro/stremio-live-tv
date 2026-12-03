"""Select plain public playlist addresses for the hosted edition."""
import hashlib
import re
from urllib.parse import urlsplit


def fingerprint(url):
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def shareable(url):
    """Publish any plain stream address; leave out only those carrying a signed pass or a login."""
    parsed = urlsplit(url)
    if parsed.scheme not in ("https", "http") or not parsed.hostname:
        return False
    if parsed.username or parsed.password:                      # user:pass@host
        return False
    signed = r"(^|[&?])(hdnts|hdnea|token|tok|sec|auth|signature|sig|policy|key-pair-id|expires|exp|st|e)="
    if re.search(signed, parsed.query, re.I):
        return False
    if re.search(r"token|passwd|password|signature|secret|credential|hdnts|hdnea|/tok_", parsed.path, re.I):
        return False
    public_players = ("smashmalta.com",)   # broadcaster web players whose paths only look like panel logins
    if not parsed.hostname.endswith(public_players) and re.search(r"/(live|movie|series)/[^/]+/[^/]+/\d+(\.\w+)?$", parsed.path):   # Xtream-style user/pass path
        return False
    return True
