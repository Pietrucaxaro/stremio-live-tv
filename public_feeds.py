"""Select plain public playlist addresses for the hosted edition."""
import hashlib
import re
from urllib.parse import urlsplit


def fingerprint(url):
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def shareable(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.netloc != parsed.hostname:
        return False
    if parsed.query or parsed.fragment or not parsed.path.lower().endswith((".m3u8", ".mpd")):
        return False
    parts = parsed.path.strip("/").split("/")
    if not all(re.fullmatch(r"[a-zA-Z0-9._-]{1,48}", part) for part in parts):
        return False
    if re.search(r"token|passwd|password|signature|secret|credential|hdnts|hdnea|/user/|/auth/", parsed.path, re.I):
        return False
    if any(re.search(r"[a-f0-9]{16,}|[A-Za-z0-9]{25,}", part, re.I) for part in parts):
        return False
    # Only conventional playlist paths on these known public video hosts.
    domains = ("rtve.es", "streamlock.net", "streamhoster.com", "akamaized.net",
               "streamshow.it", "cdnmedia.tv", "3catdirectes.cat", "etbon.eus",
               "cdn-redge.media", "antik.sk", "streamingconnect.tv", "msvdn.net")
    return any(parsed.hostname == d or parsed.hostname.endswith("." + d) for d in domains)
