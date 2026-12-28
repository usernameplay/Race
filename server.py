#!/usr/bin/env python3
"""Night Rider WiFi server. Run: python server.py  (needs only Python 3)"""
import json, os, socket, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = {'/': ('index.html', 'text/html; charset=utf-8'),
         '/three.min.js': ('three.min.js', 'text/javascript')}
players, race, lock = {}, {'id': 0, 'at': 0.0}, threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def send(self, body, kind='application/json', code=200):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/ping':
            return self.send(b'night-rider', 'text/plain')
        if path not in FILES:
            return self.send(b'not found', 'text/plain', 404)
        name, kind = FILES[path]
        with open(os.path.join(HERE, name), 'rb') as f:
            self.send(f.read(), kind)

    def do_POST(self):
        now = time.time()
        if self.path == '/race':
            with lock:
                race['id'] += 1
                race['at'] = now + 4
                for p in players.values():
                    p.update(s=0, f=0, t=0)
            return self.send(b'{}')
        try:
            size = int(self.headers.get('Content-Length', 0))
            if self.path != '/sync' or not 0 < size < 2000:
                raise ValueError
            d = json.loads(self.rfile.read(size))
            pid = str(d['id'])[:12]
            p = {k: float(d[k]) for k in ('s', 'v', 'x', 'l')}
            p.update(n=str(d['n'])[:12], c=int(d['c']), f=int(d['f']), t=0, seen=now)
        except (ValueError, KeyError, TypeError):
            return self.send(b'{}', code=400)
        with lock:
            old = players.get(pid)
            if p['f']:
                p['t'] = old['t'] if old and old['f'] else now
            if pid in players or len(players) < 8:
                players[pid] = p
            for k in [k for k, q in players.items() if now - q['seen'] > 3]:
                del players[k]
            out = {'players': players,
                   'race': {'id': race['id'], 'left': race['at'] - now} if race['id'] else None}
            body = json.dumps(out).encode()
        self.send(body)

    def log_message(self, *args):
        pass

def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        return s.getsockname()[0]
    except OSError:
        return '<this-device-ip>'
    finally:
        s.close()

if __name__ == '__main__':
    print(f'Same WiFi-yile browser-il thurakkoo:  http://{lan_ip()}:8080', flush=True)
    ThreadingHTTPServer(('0.0.0.0', 8080), Handler).serve_forever()
