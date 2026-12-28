"""Open the hub on your own computer, with the projects saved in this repository.

    python3 start.py          then open http://localhost:8800

Changes are written to data/, so commit that folder to share them.
Only this computer can reach the page."""
import hashlib, http.server, json, os, re, sys

HUB = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HUB, 'data')
PHOTOS = os.path.join(DATA, 'photos')
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8800
TYPES = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/gif': 'gif'}
DOC = re.compile(r'/_data/(projects|finds)/([A-Za-z0-9_-]+)')
PHOTO = re.compile(r'/_blob/([A-Za-z0-9_-]+)')

# Stands in for the database, photo store and downloads the page has on claude.ai.
STUB = r"""<script>(()=>{
const copy=x=>JSON.parse(JSON.stringify(x)),seeds=__SEED__,C={};
const ok=r=>{if(!r.ok)throw new Error('Not saved. Is start.py still running?');return r};
const col=c=>{if(C[c])return C[c];const data=seeds[c]||{},subs=[];
const snap=()=>({docs:Object.keys(data).map(id=>({id,exists:true,data:()=>copy(data[id])})),metadata:{fromCache:false}});
const put=async(id,v)=>{v=copy(v);ok(await fetch('/_data/'+c+'/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(v)}));data[id]=v;subs.forEach(f=>f(snap()))};
return C[c]={doc:id=>({id,
 get:async()=>({id,exists:id in data,data:()=>data[id]&&copy(data[id])}),
 set:(v,o)=>put(id,o&&o.merge?{...data[id],...v}:v),
 update:v=>put(id,{...data[id],...v}),
 delete:async()=>{ok(await fetch('/_data/'+c+'/'+id,{method:'DELETE'}));delete data[id];subs.forEach(f=>f(snap()))}}),
 onSnapshot:f=>{subs.push(f);setTimeout(()=>f(snap()),0);return()=>subs.splice(subs.indexOf(f),1)}}};
const db={doc:p=>{const[c,id]=p.split('/');return col(c).doc(id)},collection:col};
const assets={upload:async b=>{const id=await ok(await fetch('/_blob/',{method:'POST',headers:{'Content-Type':b.type},body:b})).text();return{id,url:'/_blob/'+id}},
 delete:async id=>{ok(await fetch('/_blob/'+id,{method:'DELETE'}))}};
const downloads={save:async({filename,data})=>{const a=document.createElement('a'),u=URL.createObjectURL(data instanceof Blob?data:new Blob([data]));a.href=u;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(u),60000)}};
window.claude={use:async n=>({db,assets,downloads})[n]||null};
})()</script>"""


def load(kind):
    folder = os.path.join(DATA, kind)
    names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    out = {}
    for n in names:
        if n.endswith('.json'):
            with open(os.path.join(folder, n), encoding='utf-8') as f:
                out[n[:-5]] = json.load(f)
    return out


def photo(pid):
    for ext in TYPES.values():
        path = os.path.join(PHOTOS, pid + '.' + ext)
        if os.path.isfile(path):
            return path


def write(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'wb') as f:
        f.write(body)
    os.replace(path + '.tmp', path)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=HUB, **k)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a):
        pass

    def reply(self, code, body=b'', kind='text/plain; charset=utf-8'):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def ours(self):
        """Only the hub's own page may read or change anything, not other websites."""
        hosts = ('localhost:%d' % PORT, '127.0.0.1:%d' % PORT)
        origin = self.headers.get('Origin')
        if self.headers.get('Host') in hosts and (not origin or origin in ['http://' + h for h in hosts]):
            return True
        self.send_error(403)
        return False

    def body(self):
        n = int(self.headers.get('Content-Length', 0))
        if n > 32 << 20:
            self.send_error(413)
            return None
        return self.rfile.read(n)

    def do_GET(self):
        if not self.ours():
            return
        path = self.path.split('?')[0]
        m = PHOTO.fullmatch(path)
        if m:
            found = photo(m[1])
            if not found:
                return self.send_error(404)
            with open(found, 'rb') as f:
                return self.reply(200, f.read(), self.guess_type(found))
        if path not in ('/', '/index.html'):
            return super().do_GET()
        with open(os.path.join(HUB, 'index.html'), encoding='utf-8') as f:
            page = f.read()
        seed = json.dumps({k: load(k) for k in ('projects', 'finds')}).replace('<', '\\u003c')
        self.reply(200, page.replace('<head>', '<head>' + STUB.replace('__SEED__', seed), 1).encode(),
                   'text/html; charset=utf-8')

    def do_PUT(self):
        m = DOC.fullmatch(self.path)
        if not self.ours():
            return
        if not m:
            return self.send_error(404)
        raw = self.body()
        if raw is None:
            return
        try:
            doc = json.loads(raw)
        except ValueError:
            return self.send_error(400)
        text = json.dumps(doc, ensure_ascii=False, indent=1) + '\n'
        write(os.path.join(DATA, m[1], m[2] + '.json'), text.encode())
        self.reply(200)

    def do_POST(self):
        if not self.ours():
            return
        ext = TYPES.get(self.headers.get('Content-Type', ''))
        if self.path != '/_blob/' or not ext:
            return self.send_error(404)
        raw = self.body()
        if raw is None:
            return
        # a new id each time, so deleting one photo never removes another
        pid = hashlib.sha256(raw + os.urandom(8)).hexdigest()[:20]
        write(os.path.join(PHOTOS, pid + '.' + ext), raw)
        self.reply(200, pid.encode())

    def do_DELETE(self):
        if not self.ours():
            return
        m, p = DOC.fullmatch(self.path), PHOTO.fullmatch(self.path)
        path = os.path.join(DATA, m[1], m[2] + '.json') if m else photo(p[1]) if p else None
        if path and os.path.isfile(path):
            os.remove(path)
        self.reply(200)


if __name__ == '__main__':
    server = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    print('The hub is open at http://localhost:%d  (Ctrl+C stops it)' % PORT, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
