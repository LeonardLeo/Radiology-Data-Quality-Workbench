"use strict";
const $ = id => document.getElementById(id);
let data, selected, history = [];
let invert = false, zoom = false, saving = false;
const drafts = new Map();
let shown;
function retainDraft(){if(!shown||saving)return;const form=new FormData($("review-form"));drafts.set(shown,{decision:form.get("decision"),note:form.get("note")});}
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = String(text);
  if (cls) node.className = cls;
  return node;
};
const clear = node => node.replaceChildren();
function kv(parent, key, value) {
  const row = el("div");
  row.append(el("dt", key), el("dd", Array.isArray(value) ? value.join(" / ") : typeof value === "object" ? JSON.stringify(value) : typeof value === "boolean" ? (value ? "Yes" : "No") : value));
  parent.append(row);
}
const words = s => s.replaceAll("_", " ");
const disposition = f => data.decisions[f.id]?.decision || "pending";
function filtered() {
  const term = $("search").value.trim().toLowerCase();
  return data.findings.filter(f =>
    ($("status").value === "all" || disposition(f) === $("status").value) &&
    ($("rule").value === "all" || f.rule === $("rule").value) &&
    ($("severity").value === "all" || f.severity >= Number($("severity").value)) &&
    (!term || [f.rule, f.label, ...f.records].join(" ").toLowerCase().includes(term)));
}
function metrics() {
  const count = data.findings.filter(f => ["confirmed","dismissed"].includes(disposition(f))).length;
  const statuses=["pending","defer","confirmed","dismissed"];
  const counts=Object.fromEntries(statuses.map(k=>[k,data.findings.filter(f=>disposition(f)===k).length]));
  $("review-progress").max=Math.max(1,data.findings.length);$("review-progress").value=count;
  $("progress-label").textContent=count+" of "+data.findings.length+" resolved";
  clear($("review-counts"));
  for(const [k,label] of [["pending","Awaiting"],["defer","Deferred"],["confirmed","Confirmed"],["dismissed","Dismissed"]]){
    const span=el("span");span.append(el("strong",counts[k]),document.createTextNode(" "+label));$("review-counts").append(span);
  }
  $("next-pending").disabled=!counts.pending||saving;
  const values = [["Records",data.summary.records],["Decoded",data.summary.decoded],["Flagged",data.summary.flagged_records],["Resolved",count]];
  clear($("metrics"));
  for(const [k,v] of values) {
    const box=el("div");box.append(el("dt",k),el("dd",v));$("metrics").append(box);
  }
}
function queue() {
  const list = filtered();
  $("queue-count").textContent = list.length + " / " + data.findings.length;
  clear($("queue-list"));
  if (!list.length) $("queue-list").append(el("p","No findings match these filters.","empty"));
  for (const f of list) {
    const b=el("button",undefined,"queue-item");b.type="button";b.dataset.finding=f.id;
    b.setAttribute("aria-current", String(f.id===selected));
    const desc=el("span");desc.append(el("span",f.label,"queue-name"),el("span",f.records.join(" / ")+" · "+disposition(f),"queue-meta"));
    b.append(el("span",f.severity,"severity"+(f.severity>=4?" high":"")),desc);
    b.addEventListener("click",()=>{if(saving)return;selected=f.id;render();document.querySelector('[data-finding="'+f.id+'"]')?.focus();});
    $("queue-list").append(b);
  }
  if (!list.some(f=>f.id===selected)) selected=list[0]?.id;
  for(const b of $("queue-list").querySelectorAll("button")) b.setAttribute("aria-current",String(b.dataset.finding===selected));
  $("position").textContent=selected?(list.findIndex(f=>f.id===selected)+1)+" of "+list.length:"No selection";
}
function render() {
  retainDraft();metrics();queue();
  const f=data.findings.find(x=>x.id===selected);
  shown=f?.id;
  for(const id of ["selection","film","features","evidence","history"])clear($(id));
  $("feedback").textContent="";
  $("cross-partition").hidden=true;$("cross-partition").textContent="";
  $("review-form").reset();
  for(const control of $("review-form").querySelectorAll("input,textarea,button")) control.disabled=!f||saving;
  if(!f){$("selection").append(el("h3","No finding selected"));$("rule-note").textContent="";return;}
  $("selection").append(el("p",f.records.join(" / ")+"  ·  SEVERITY "+f.severity+"/5 · "+disposition(f).toUpperCase()),el("h3",f.label));
  if(f.rule==="partition_overlap"||f.evidence.cross_partition){$("cross-partition").hidden=false;$("cross-partition").textContent="Cross-partition candidate · review before using these records in model evaluation.";}
  for(const rid of f.records) {
    const r=data.records.find(x=>x.id===rid);
    const frame=el("div",undefined,"frame"), label=el("div",undefined,"frame-label");
    label.append(el("span",rid),el("span",r.view||"View unknown"));frame.append(label);
    const canvas=el("div",undefined,"canvas");
    if(r.preview){const img=el("img");img.src="/preview/"+encodeURIComponent(r.preview);img.alt="Generated abstract test pattern "+rid;canvas.append(img);}
    else canvas.append(el("p","Image unavailable or not decoded","no-image"));
    frame.append(canvas);$("film").append(frame);
    const box=el("div",undefined,"feature");box.append(el("h4",rid));
    const dl=el("dl",undefined,"kv");
    kv(dl,"Manifest view",r.view||"Not declared");
    kv(dl,"View consistency",words(r.consistency?.status||"not_evaluated"));
    kv(dl,"Report linkage",r.report_link==="matched"?"Matched":r.report_link==="mismatch"?"Wrong study — excluded":"Missing");
    kv(dl,"Structured report view",r.view_evidence?.structured_report||"Not established");
    kv(dl,"Report technique",r.technique_views?.join(" / ")||"Not established");
    kv(dl,"Dataset partition",r.partition||"Not assigned");
    if(r.features){
      const a=r.features;
      for(const [k,v] of [["Format",a.format.toUpperCase()],["Dimensions",a.cols+" × "+a.rows],["Display std",a.display_std],["Edge response",a.display_edge],["SHA-256",a.sha256.slice(0,16)+"…"],["DICOM view",a.metadata.view||"Not available"]])kv(dl,k,v);
    } else kv(dl,"Decode","Unavailable");
    box.append(dl);$("features").append(box);
  }
  for(const [key,value] of Object.entries(f.evidence))kv($("evidence"),words(key),value);
  $("rule-note").textContent="Automated screening observation, not a confirmed discrepancy. Review the displayed evidence before assigning a disposition.";
  const decision=drafts.get(f.id)||data.decisions[f.id];
  if(decision){for(const r of $("review-form").elements.decision)r.checked=r.value===decision.decision;$("note").value=decision.note;}
  for(const row of history.filter(h=>h.finding===f.id).reverse()){
    const entry=el("div",undefined,"history-row");
    const time=el("time",row.recorded_at);time.dateTime=row.recorded_at;
    entry.append(el("strong","REV "+row.revision+" / "+row.decision),el("p",row.note),time);$("history").append(entry);
  }
  if(!$("history").children.length)$("history").append(el("p","No recorded decisions.","small"));
}
async function get(url) {
  const r=await fetch(url,{cache:"no-store"});if(!r.ok)throw Error("Unable to load local evidence");return r.json();
}
async function refresh(){const snapshot=await get("/api/snapshot");data=snapshot.audit;history=snapshot.history;}
async function start(){
  try{
    await refresh();$("version").textContent=data.rule_version;
    for(const rule of Object.keys(data.summary.by_rule)){
      const option=el("option",words(rule));option.value=rule;$("rule").append(option);
    }
    selected=data.findings[0]?.id;render();
  }catch(e){$("selection").textContent=e.message;$("save").disabled=true;}
}
for(const id of ["search","status","rule","severity"]){$(id).addEventListener(id==="search"?"input":"change",()=>{if(data&&!saving)render();});}
$("next-pending").addEventListener("click",()=>{
  if(!data||saving)return;
  const pending=data.findings.filter(f=>disposition(f)==="pending");
  if(!pending.length)return;
  const current=data.findings.findIndex(f=>f.id===selected);
  const next=pending.find(f=>data.findings.indexOf(f)>current)||pending[0];
  $("status").value="pending";$("rule").value="all";$("severity").value="all";$("search").value="";
  selected=next.id;render();document.querySelector('[data-finding="'+selected+'"]')?.focus();
});
$("invert").addEventListener("click",()=>{invert=!invert;$("film").classList.toggle("inverted",invert);$("invert").setAttribute("aria-pressed",String(invert));});
$("zoom").addEventListener("click",()=>{zoom=!zoom;$("film").classList.toggle("magnified",zoom);$("zoom").setAttribute("aria-pressed",String(zoom));});
$("review-form").addEventListener("submit",async e=>{
  e.preventDefault();if(!data||!selected||saving)return;
  const f=selected, value=new FormData(e.currentTarget);
  const payload={decision:value.get("decision"),note:value.get("note"),revision:data.decisions[f]?.revision||0};
  saving=true;for(const control of $("review-form").querySelectorAll("input,textarea,button"))control.disabled=true;$("next-pending").disabled=true;
  try{
    const r=await fetch("/api/decisions/"+encodeURIComponent(f),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    const result=await r.json();
    if(r.status===409){drafts.delete(f);await refresh();render();throw Error("A newer decision exists. Your unsaved note: "+payload.note+" — review the latest revision before saving.");}
    if(!r.ok)throw Error(result.error||"Save failed");
    const reviewed=data.findings.find(x=>x.id===f)?.records.join(" / ");
    drafts.delete(f);await refresh();render();$("feedback").textContent="Decision saved · "+reviewed+" · revision "+result.revision;
  }catch(error){$("feedback").textContent=error.message;}
  finally{saving=false;$("next-pending").disabled=!data.findings.some(x=>disposition(x)==="pending");$("save").disabled=!selected;for(const control of $("review-form").querySelectorAll("input,textarea"))control.disabled=!selected;}
});
$("export").addEventListener("click",()=>{
  if(!data)return;
  const out={mode:"synthetic",rule_version:data.rule_version,summary:data.summary,findings:data.findings,history};
  const url=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:"application/json"}));
  const link=el("a");link.href=url;link.download="synthetic-review.json";link.click();URL.revokeObjectURL(url);
});
start();
