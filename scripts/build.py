"""Draws every picture on the profile page. Usage: python3 scripts/build.py
Needs Google Chrome, and img2webp and cwebp from Google's webp tools.
The ring, the logos and the words live in ring.html; Chrome draws them and sends each frame back here.
"""
import subprocess, tempfile, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
FRAMES, MS = 180, 80  # the ring, five logos and the ring again in 14 seconds, then it repeats without a seam

# ---------- Ring ----------
def frames(view, n):
    got, done = {}, threading.Event()
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a): super().__init__(*a, directory=ROOT)
        def log_message(self, *a): pass
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            if self.path == '/done': done.set()
            else: got[int(self.path.split('/')[-1])] = body
            self.send_response(204); self.end_headers()
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        url = f'http://127.0.0.1:{server.server_port}/scripts/ring.html?v={view}&frames={n}&save'
        chrome = subprocess.Popen([CHROME, '--headless=new', f'--user-data-dir={profile}', '--remote-debugging-port=0', url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            if not done.wait(100): raise SystemExit(f'{view}: only {len(got)} of {n} frames arrived')
        finally: chrome.terminate(); chrome.wait(); server.shutdown()
    return [got[i] for i in range(n)]

def ring(view, name):
    with tempfile.TemporaryDirectory() as folder:
        files = [Path(folder) / f'{i:03d}.png' for i in range(FRAMES)]
        for file, png in zip(files, frames(view, FRAMES)): file.write_bytes(png)
        subprocess.run(['cwebp', '-quiet', '-lossless', files[0], '-o', OUT / f'{name}-still.webp'], check=True)
        subprocess.run(['img2webp', '-loop', '0', '-lossy', '-q', '60', '-m', '2', '-d', str(MS), *files, '-o', OUT / f'{name}.webp'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(name, round((OUT / f'{name}.webp').stat().st_size / 1e6, 2), 'MB')

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    jobs = [threading.Thread(target=ring, args=a) for a in (('banner', 'banner'), ('phone', 'banner-phone'))]
    for j in jobs: j.start()
    for j in jobs: j.join()
