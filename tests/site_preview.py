"""Serve the site at http://localhost:3000 with extensionless page URLs."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class PageHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        filename = Path(super().translate_path(path))
        if not filename.suffix and not filename.exists():
            page = filename.with_suffix('.html')
            if page.is_file():
                return str(page)
        return str(filename)


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(('127.0.0.1', 3000), partial(PageHandler, directory=root)) as server:
        print('Serving http://localhost:3000', flush=True)
        server.serve_forever()
