from __future__ import annotations

import json
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .config import ROOT
from .stage351_finalize import validate_review
from .storage import read_jsonl, write_jsonl

OUT = ROOT / "data/review/stage_3_5_1"
LOCK = threading.Lock()
OPTIONS = {
 "question_validity":["valid","invalid","unsure"], "reference_label_correctness":["correct","incorrect","unsure"],
 "suggested_label":["fraud","normal","insufficient","unsure"],
 "suggested_fraud_type":["impersonated_customer_service","loan_or_credit","fake_investment","impersonated_acquaintance_or_leader","task_rebate","impersonated_law_enforcement","phishing_or_account_takeover","ticket_game_virtual_goods","other_fraud","normal","insufficient","not_applicable","unsure"],
 "suggested_risk_level":["low","medium","high","unsure"], "solver_really_wrong":["yes","no","unsure"],
 "evidence_sufficiency":["sufficient","insufficient","partly_sufficient","unsure"],
 "cluster_assignment":["ERR-CLUSTER-001","ERR-CLUSTER-002","ERR-CLUSTER-003","new_cluster_candidate","no_model_error","unsure"],
 "skill_discovery_usable":["yes","no","unsure"], "change_required":["no_change","revise_label","revise_fraud_type","revise_risk_level","revise_question","exclude_case","unsure"],
}
ERRORS=["false_positive","false_negative","false_normal","false_insufficient","wrong_fraud_type","wrong_risk_level","evidence_grounding_error","missed_late_risk","overreacted_to_risk_word","ignored_verified_normal_evidence","identity_verification_failure","insufficient_boundary_failure","no_error","question_invalid","label_problem","other"]

HTML=r'''<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>3.5.1人工复核</title><style>
*{box-sizing:border-box}body{margin:0;font-family:system-ui,"Microsoft YaHei";background:#f5f7fb;color:#182033}header{padding:14px 22px;background:#173b66;color:white;display:flex;gap:18px;align-items:center}select,textarea,input,button{font:inherit}main{display:grid;grid-template-columns:220px 1fr 380px;height:calc(100vh - 58px);gap:1px;background:#d9e0ea}.panel{background:white;overflow:auto;padding:18px}.case{padding:10px;border-radius:8px;cursor:pointer;margin-bottom:6px}.case.active{background:#dcecff}.case.done{border-left:5px solid #24a36a}.box{background:#f5f7fb;border-radius:8px;padding:12px;margin:10px 0;white-space:pre-wrap}.row{margin:10px 0}.row label{display:block;font-weight:600;margin-bottom:4px}.row select,.row textarea,.row input{width:100%;padding:8px;border:1px solid #b9c4d2;border-radius:6px}.checks{display:grid;grid-template-columns:1fr 1fr;font-size:13px}.warn{color:#b42318}.ok{color:#087443}button{padding:9px 14px;border:0;border-radius:7px;background:#1769aa;color:white;cursor:pointer}.nav{display:flex;justify-content:space-between;margin-top:14px}h2,h3{margin-top:0}</style></head><body>
<header><b>阶段3.5.1 人工独立复核</b><label>我的角色 <select id="role"><option value="a">Reviewer A</option><option value="b">Reviewer B</option></select></label><span id="progress"></span><span>完全离线，不调用大模型</span></header>
<main><section class="panel" id="list"></section><section class="panel"><h2 id="title"></h2><div id="case"></div></section><section class="panel"><h3>人工填写</h3><div id="form"></div><div id="message"></div><button onclick="save()">保存本条</button><div class="nav"><button onclick="move(-1)">上一条</button><button onclick="move(1)">下一条</button></div></section></main>
<script>let cases=[],results={},idx=0,options={},errors=[];const esc=x=>String(x??'').replace(/[&<>]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[m]));
async function load(){let role=document.querySelector('#role').value;let d=await(await fetch('/api/data?role='+role)).json();cases=d.cases;results=Object.fromEntries(d.results.map(x=>[x.case_id,x]));options=d.options;errors=d.error_types;render()}
function render(){let c=cases[idx],r=results[c.case_id]||{};document.querySelector('#progress').textContent=`已保存 ${Object.keys(results).length}/${cases.length}`;document.querySelector('#list').innerHTML=cases.map((x,i)=>`<div class="case ${i==idx?'active':''} ${results[x.case_id]?'done':''}" onclick="idx=${i};render()">${i+1}. ${x.case_id}<br><small>${esc(x.direction)} · ${esc(x.difficulty)}</small></div>`).join('');document.querySelector('#title').textContent=`${idx+1}. ${c.case_id}`;
document.querySelector('#case').innerHTML=`<div class=box><b>完整题面</b>\n${esc(c.text)}</div><div class=box><b>参考答案</b>\n标签：${esc(c.reference_label)}　类型：${esc(c.reference_fraud_type)}　风险：${esc(c.reference_risk_level)}\n决定证据：${esc(JSON.stringify(c.decisive_evidence))}\n反向证据：${esc(JSON.stringify(c.counter_evidence))}\n缺失信息：${esc(JSON.stringify(c.missing_information))}</div><div class=box><b>Solver答案</b>\n${esc(JSON.stringify(c.solver_prediction,null,2))}</div><div class=box><b>模型Judge A（仅供参考）</b>\n${esc(JSON.stringify(c.primary_model_judgment,null,2))}</div><div class=box><b>模型Judge B（仅供参考）</b>\n${esc(JSON.stringify(c.secondary_model_judgment,null,2))}</div><div class=box>自动簇匹配：${esc(c.automatic_cluster_match)}</div>`;
let fields=Object.keys(options).map(k=>`<div class=row><label>${k}</label><select id="${k}"><option value="">请选择</option>${options[k].map(v=>`<option ${r[k]==v?'selected':''}>${v}</option>`).join('')}</select></div>`).join('');let checks=errors.map(v=>`<label><input type=checkbox name=err value="${v}" ${(r.error_types||[]).includes(v)?'checked':''}>${v}</label>`).join('');document.querySelector('#form').innerHTML=fields+`<div class=row><label>错误类型（可多选）</label><div class=checks>${checks}</div></div><div class=row><label>复核理由（必须引用题面证据）</label><textarea id=review_reason rows=5>${esc(r.review_reason||'')}</textarea></div><div class=row><label>Reviewer姓名或代号</label><input id=reviewer_id value="${esc(r.reviewer_id||'')}"></div>`;document.querySelector('#message').textContent=''}
async function save(){let c=cases[idx],body={case_id:c.case_id,review_id:c.review_id,reviewer_role:'reviewer_'+document.querySelector('#role').value,error_types:[...document.querySelectorAll('[name=err]:checked')].map(x=>x.value),review_reason:document.querySelector('#review_reason').value,reviewer_id:document.querySelector('#reviewer_id').value,review_time:new Date().toISOString(),completed:true};Object.keys(options).forEach(k=>body[k]=document.querySelector('#'+k).value);let res=await fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});let d=await res.json();document.querySelector('#message').className=d.ok?'ok':'warn';document.querySelector('#message').textContent=d.ok?'保存成功':d.errors.join('；');if(d.ok){results[c.case_id]=body;render()}}
function move(n){idx=Math.max(0,Math.min(cases.length-1,idx+n));render()}document.querySelector('#role').onchange=load;load();</script></body></html>'''

class Handler(BaseHTTPRequestHandler):
    def _json(self, value, status=200):
        raw=json.dumps(value,ensure_ascii=False).encode();self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        if self.path.startswith("/api/data"):
            role="a" if "role=a" in self.path else "b";self._json({"cases":read_jsonl(OUT/"review_cases.jsonl"),"results":read_jsonl(OUT/f"reviewer_{role}_results.jsonl"),"options":OPTIONS,"error_types":ERRORS});return
        raw=HTML.encode();self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        if self.path!="/api/save":self._json({"error":"not_found"},404);return
        row=json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))).decode());errs=validate_review(row)
        if errs:self._json({"ok":False,"errors":errs},400);return
        role=row.get("reviewer_role","").replace("reviewer_","")
        if role not in {"a","b"}:self._json({"ok":False,"errors":["bad_reviewer_role"]},400);return
        with LOCK:
            path=OUT/f"reviewer_{role}_results.jsonl";rows=[x for x in read_jsonl(path) if x["case_id"]!=row["case_id"]];write_jsonl(path,rows+[row])
        self._json({"ok":True})
    def log_message(self,*_): pass

def main():
    server=ThreadingHTTPServer(("127.0.0.1",8011),Handler);url="http://127.0.0.1:8011";print(f"人工复核页面：{url}");threading.Timer(1,lambda:webbrowser.open(url)).start();server.serve_forever()
if __name__=="__main__":main()
