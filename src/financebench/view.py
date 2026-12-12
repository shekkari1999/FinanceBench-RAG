"""Build reports/viewer.html: the gold answer next to every graded run, one question at a time.
Run: python -m financebench.view   (then open the file in a browser)"""
import json

from financebench.data import ROOT, RUNS, load_questions, read_jsonl

PAGE = r"""<!doctype html><meta charset=utf-8><title>FinanceBench answers</title>
<style>
body{margin:0;display:flex;height:100vh;font:14px system-ui;background:#111;color:#ddd}
#side{width:300px;overflow:auto;border-right:1px solid #333}
#search{width:100%;box-sizing:border-box;padding:8px;background:#222;color:#ddd;border:0}
.item{padding:8px;border-bottom:1px solid #222;cursor:pointer}.item:hover,.sel{background:#243040}
#main{flex:1;overflow:auto;padding:16px}.cols{display:flex;gap:10px}
.box{flex:1;min-width:0;padding:10px;border:1px solid #333;border-radius:6px;white-space:pre-wrap;overflow-wrap:anywhere}
.correct{color:#4c8}.incorrect{color:#e66}.refused{color:#ea4}small{color:#999}
</style>
<div id=side><input id=search placeholder="search"><div id=list></div></div><div id=main></div>
<script>
const DATA=__DATA__, $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';');
let selected=0;
function runBox(name,r){
  const cites=r.evidence.map(e=>`\n<small>p${e.page}: "${esc(e.quote)}"</small>`).join('');
  return `<div class=box><b>${esc(name)}</b> <b class=${r.label}>${r.label}</b> <small>by ${r.method}, judge: ${r.judge_label}</small>\n\n${esc(r.answer)}\n${cites}\n\n<small>${esc(r.reason)}\n$${r.cost.toFixed(4)}, ${r.latency_s.toFixed(1)}s</small></div>`;
}
function show(){
  const q=DATA[selected];
  $('main').innerHTML=`<small>${q.id} | ${q.split} | ${esc(q.doc_name)} | ${q.question_type} | gold pages ${q.gold_pages}</small>
    <h3>${esc(q.question)}</h3>
    <div class=cols><div class=box><b>gold</b>\n\n${esc(q.gold)}\n\n<small>${esc(q.justification)}</small></div>${Object.entries(q.runs).map(([n,r])=>runBox(n,r)).join('')}</div>`;
}
function list(){
  const term=$('search').value.toLowerCase();
  $('list').innerHTML=DATA.map((q,i)=>(q.question+q.doc_name+q.id).toLowerCase().includes(term)
    ?`<div class="item ${i===selected?'sel':''}" data-i=${i}><small>${esc(q.doc_name)}</small><br>${esc(q.question.slice(0,100))}</div>`:'').join('');
}
$('search').oninput=list;
$('list').onclick=e=>{const item=e.target.closest('.item');if(item){selected=+item.dataset.i;list();show()}};
list();show();
</script>"""


def main():
    runs = {}
    for path in sorted((RUNS / "grades").glob("*.jsonl")):
        grades = {g["id"]: g for g in read_jsonl(path)}
        runs[path.stem] = {r["id"]: {k: r[k] for k in ("answer", "evidence", "cost", "latency_s")} | grades[r["id"]]
                           for r in read_jsonl(RUNS / path.name) if r["id"] in grades}
    rows = [{"id": q["id"], "split": q["split"], "doc_name": q["doc_name"], "question_type": q["question_type"],
             "gold_pages": sorted(q["gold_pages"]), "question": q["question"], "gold": q["answer"],
             "justification": q.get("justification"), "runs": {name: run[q["id"]] for name, run in runs.items() if q["id"] in run}}
            for q in load_questions()]
    out = ROOT / "reports/viewer.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(PAGE.replace("__DATA__", json.dumps(rows).replace("</", "<\\/")))
    print(f"wrote {out}: {len(rows)} questions, runs: {', '.join(runs)}")


if __name__ == "__main__":
    main()
