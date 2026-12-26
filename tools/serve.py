#!/usr/bin/env python3
"""Solgrave's own small web server.

Serves this folder to this Mac only (127.0.0.1), opens the game in the default browser, and stops by itself
a few minutes after the last Solgrave window is closed. Started by Solgrave.app; can also be run by hand:

    python3 tools/serve.py            start (or reuse) the server and open the game
    python3 tools/serve.py --no-open  start the server only and print its address

A running server is reused only if it serves this same folder. A second copy of the game elsewhere on this Mac
gets its own server on the next free port, so each copy always shows, and tests, its own files.
"""
import hashlib
import http.server
import os
import socketserver
import sys
import threading
import time
import urllib.request
import webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTS = range(8770, 8790)
# The answer to /__solgrave?where: the word and a fingerprint of the folder this server serves. (Plain /__solgrave
# still answers just the word: that is the sign of life a game window sends.)
MARK = b'solgrave ' + hashlib.sha256(os.path.realpath(ROOT).encode()).hexdigest()[:16].encode()
IDLE = int(os.environ.get('SOLGRAVE_IDLE', 150))      # seconds without a sign of life from a game window before the server stops
last = time.time() + int(os.environ.get('SOLGRAVE_GRACE', 90))     # a window gets time to load before the first sign of life is expected


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def do_GET(self):
        global last
        if self.path.startswith('/__solgrave'):
            last = time.time()
            body = MARK if self.path.endswith('?where') else b'solgrave'
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        last = max(last, time.time())
        super().do_GET()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')     # the browser always asks for the newest files
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404)
        return None

    def log_message(self, *a):
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def running(port):
    """True if a Solgrave server for this same folder answers on the port."""
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/__solgrave?where' % port, timeout=0.4) as r:
            return r.read() == MARK
    except Exception:
        return False


def main():
    show = '--no-open' not in sys.argv and not os.environ.get('SOLGRAVE_NO_OPEN')
    for port in PORTS:                       # already serving this folder: only open another window
        if running(port):
            url = 'http://127.0.0.1:%d/?app=1' % port
            print(url)
            if show:
                webbrowser.open(url)
            return
    server = None
    for port in PORTS:
        try:
            server = Server(('127.0.0.1', port), Handler)
            break
        except OSError:
            continue
    if server is None:
        sys.exit('Solgrave: no free port between %d and %d' % (PORTS[0], PORTS[-1]))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = 'http://127.0.0.1:%d/?app=1' % port
    print(url, flush=True)
    if show:
        webbrowser.open(url)
    while time.time() - last < IDLE:
        time.sleep(5)
    server.shutdown()


if __name__ == '__main__':
    main()
