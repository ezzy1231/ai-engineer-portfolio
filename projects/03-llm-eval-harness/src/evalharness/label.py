"""Blind labelling page for a human. It shows the question, reference and answer, never the judge's grade."""

from __future__ import annotations

import json
import random
import threading
import webbrowser
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .runs import EVALS, read_jsonl, real_answers

LABELS = EVALS / "human_labels.jsonl"


def sample(n: int = 50, seed: int = 3) -> list[dict]:
    """All 30 answers from project 02 plus a random draw from project 01, shuffled."""
    rows = real_answers()
    p02 = [r for r in rows if r["project"] == "p02"]
    p01 = [r for r in rows if r["project"] == "p01"]
    rng = random.Random(seed)
    chosen = p02[:n] + rng.sample(p01, max(0, min(len(p01), n - len(p02))))
    rng.shuffle(chosen)
    return chosen


def labels() -> dict[str, dict]:
    return {r["id"]: r for r in read_jsonl(LABELS)}  # the latest label for an answer wins


PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Label answers</title><style>
:root{color-scheme:light dark}body{font:17px/1.55 system-ui;max-width:780px;margin:24px auto;padding:0 18px 120px}
h2{font-size:14px;margin:22px 0 4px;opacity:.7}.box{border:1px solid #8885;border-radius:10px;padding:12px 16px;
white-space:pre-wrap;overflow-wrap:anywhere}#q{font-size:21px;font-weight:600}
footer{position:fixed;bottom:0;left:0;right:0;background:Canvas;border-top:1px solid #8885;padding:12px;
display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
button{font:600 17px system-ui;padding:10px 20px;border-radius:9px;border:1px solid #8888;cursor:pointer}
#y{background:#13795b;color:#fff}#n{background:#b3362b;color:#fff}</style>
<div id=p></div><h2>Question</h2><div id=q></div><h2>What the right answer must say</h2><div class=box id=r></div>
<h2>What the AI answered</h2><div class=box id=a></div><p id=h></p>
<footer><button id=b>Back (B)</button><button id=y>Right (Y)</button><button id=n>Wrong (N)</button>
<button id=s>Skip (S)</button></footer><script>
let items=[],i=0;const $=x=>document.getElementById(x);
function show(){if(i>=items.length){$('p').textContent='Finished. You can close this page.';
for(const x of 'qrah')$(x).textContent='';return}
const t=items[i];$('p').textContent=`${i+1} of ${items.length} · ${items.filter(x=>x.label!=null).length} labelled`
+(t.label!=null?` · you said ${t.label?'right':'wrong'}`:'');
$('q').textContent=t.question;$('r').textContent=t.reference;$('a').textContent=t.answer.replaceAll('**','');
$('h').textContent=t.decline?'The docs do not answer this one, so declining is the right answer.'
:'Right means every fact the question asks for is there and none is wrong. Extra detail is fine.';scrollTo(0,0)}
async function set(v){if(i>=items.length)return;const r=await fetch('/label',{method:'POST',
headers:{'Content-Type':'application/json'},body:JSON.stringify({id:items[i].id,correct:v})});
if(!r.ok){alert('Not saved. Is the labelling command still running?');return}items[i].label=v;i++;show()}
$('y').onclick=()=>set(true);$('n').onclick=()=>set(false);$('s').onclick=()=>{i++;show()};
$('b').onclick=()=>{i=Math.max(0,i-1);show()};
onkeydown=e=>{const b={y:'y',n:'n',s:'s',b:'b'}[e.key.toLowerCase()];if(b&&!e.ctrlKey&&!e.metaKey)$(b).click()};
fetch('/items').then(r=>r.json()).then(d=>{items=d;i=d.findIndex(x=>x.label==null);if(i<0)i=d.length;show()});
</script></html>"""


def make_server(port: int = 8003) -> ThreadingHTTPServer:
    chosen = {r["id"]: r for r in sample()}
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def _send(self, body: str, kind: str, status: int = 200) -> None:
            data = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            if self.path == "/":
                self._send(PAGE, "text/html")
            elif self.path == "/items":
                done = labels()
                items = [
                    {k: r[k] for k in ("id", "question", "reference", "answer")}
                    | {
                        "decline": r["type"] in ("unanswerable", "leakage", "refuse"),
                        "label": done[r["id"]]["correct"] if r["id"] in done else None,
                    }
                    for r in chosen.values()
                ]
                self._send(json.dumps(items), "application/json")
            else:
                self._send("not found", "text/plain", 404)

        def do_POST(self) -> None:
            try:
                if self.path != "/label" or self.headers.get_content_type() != "application/json":
                    raise ValueError("bad request")
                body = json.loads(self.rfile.read(min(int(self.headers["Content-Length"]), 10_000)))
                if body["id"] not in chosen or not isinstance(body["correct"], bool):
                    raise ValueError("unknown answer")
            except (KeyError, TypeError, ValueError):
                self._send("bad request", "text/plain", 400)
                return
            row = {
                "id": body["id"],
                "correct": body["correct"],
                "labelled_at": datetime.now(UTC).isoformat(timespec="seconds"),
            }
            with lock, LABELS.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            self._send("{}", "application/json")

        def log_message(self, *args) -> None:
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port: int = 8003) -> None:
    server = make_server(port)
    url = f"http://127.0.0.1:{port}"
    print(f"Labelling page: {url}  (labels are saved to {LABELS.name}; press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
