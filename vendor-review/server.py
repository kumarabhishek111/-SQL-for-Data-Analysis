"""Local demonstration only, bound to loopback with synthetic records."""
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from connector import fixture, sync

FILES = {'/':'index.html', '/react.js':'node_modules/react/umd/react.production.min.js',
         '/dom.js':'node_modules/react-dom/umd/react-dom.production.min.js'}


def resolve(db, key, rev, note):
    if not isinstance(note,str) or not 4 <= len(note.strip()) <= 160:
        raise ValueError('Write a note of 4 to 160 characters.')
    with db:
        cur = db.execute("""INSERT OR IGNORE INTO decisions(id,revision,note)
          SELECT id,revision,? FROM queue WHERE id=? AND revision=? AND note IS NULL""",
                         (note.strip(),key,rev))
        return cur.rowcount == 1


class Handler(BaseHTTPRequestHandler):
    def send(self, data, status=200, kind='application/json'):
        if isinstance(data,bytes):
            body = data
        else:
            body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in FILES:
            path = Path(FILES[self.path])
            if not path.exists():
                return self.send('Run npm ci first',503)
            return self.send(path.read_bytes(),200,'text/html' if self.path=='/' else 'text/javascript')
        if self.path in ('/feed/1','/feed/2','/feed/3'):
            return self.send(fixture(int(self.path[-1])))
        if self.path=='/queue':
            with sqlite3.connect('demo.sqlite') as db:
                db.row_factory=sqlite3.Row
                rows=db.execute('SELECT * FROM queue ORDER BY abs(variance) DESC,id')
                return self.send([dict(r) for r in rows])
        self.send('Unknown path',404)

    def do_POST(self):
        if self.path!='/review' or self.headers.get('Content-Type')!='application/json':
            return self.send('Invalid request',400)
        try:
            length=int(self.headers.get('Content-Length',0))
            if not 1<=length<=4096:
                raise ValueError()
            item=json.loads(self.rfile.read(length))
            if any(type(item[k]) is not int for k in ('id','revision')):
                raise ValueError()
            with sqlite3.connect('demo.sqlite') as db:
                ok=resolve(db,item['id'],item['revision'],item['note'])
            self.send('Saved' if ok else 'Record changed. Reload the queue.',200 if ok else 409)
        except (ValueError,KeyError,TypeError):
            self.send('Check the record and note length.',400)


if __name__=='__main__':
    with sqlite3.connect('demo.sqlite') as db:
        sync(db, fixture)
    ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
