"""Network access of all scripts."""

import socket
import urllib.request

# For every connection of the process, so that no caller has to think of it.
socket.setdefaulttimeout(15)


def open_url(url, start=0):
    """The response, from byte start on if the server can do that."""
    headers = {"Range": f"bytes={start}-"} if start else {}
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers))
