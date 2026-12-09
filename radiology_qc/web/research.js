"use strict";
const $=id=>document.getElementById(id);
const el=(tag,value,cls)=>{const n=document.createElement(tag);if(value!==undefined)n.textContent=String(value);if(cls)n.className=cls;return n};
const number=n=>Number(n).toLocaleString("en-GB");
const pct=n=>(100*n).toFixed(2)+"%";
const f1=n=>Number(n).toFixed(4);
function metrics(id,values){for(const [label,value] of values){const dl=el("div");dl.append(el("dt",label),el("dd",value));$(id).append(dl)}}
function kv(id,label,value){const d=el("div");d.append(el("dt",label),el("dd",value));$(id).append(d)}
function bar(id,label,value,max,display,cls=""){const row=el("div",undefined,"research-bar "+cls);const line=el("div",undefined,"bar-label");line.append(el("span",label),el("strong",display));const p=el("progress");p.max=max;p.value=value;p.setAttribute("aria-label",label);row.append(line,p);$(id).append(row)}
function source(id,run){$(id).href="https://github.com/LeonardLeo/Radiology-Data-Quality-Workbench/actions/runs/"+Number(run)}
const NS="http://www.w3.org/2000/svg";
function svg(tag,attrs={},value){const n=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(value!==undefined)n.textContent=value;return n}
function curve(rows){
 const plot=$("annotation-curve"),x=i=>52+i*(484/(rows.length-1)),y=v=>18+(1-v)/.2*154;
 for(const v of [.8,.85,.9,.95,1]){plot.append(svg("line",{x1:52,x2:536,y1:y(v),y2:y(v),stroke:"#444950"}),svg("text",{x:43,y:y(v)+4,"text-anchor":"end",fill:"#b6bbc2","font-size":11},v.toFixed(2)))}
 for(const [i,r] of rows.entries()){plot.append(svg("text",{x:x(i),y:192,"text-anchor":"middle",fill:"#b6bbc2","font-size":11},String(r.total_labels)));const tr=el("tr");for(const v of [r.total_labels,f1(r.margin.mean),f1(r.random.mean)])tr.append(el("td",v));$("annotation-table").querySelector("tbody").append(tr)}
 for(const [key,color] of [["random","#9eafc2"],["margin","#efbb72"]]){plot.append(svg("polyline",{points:rows.map((r,i)=>x(i)+","+y(r[key].mean)).join(" "),fill:"none",stroke:color,"stroke-width":2.4}));for(const [i,r] of rows.entries())plot.append(svg("circle",{cx:x(i),cy:y(r[key].mean),r:3.2,fill:color}))}
}
async function start(){
 try{
  const response=await fetch("/static/research-results.json");if(!response.ok)throw Error("Snapshot unavailable");
  const d=await response.json();$("snapshot-date").textContent=d.as_of;
  const m=d.metadata.aggregate.reconciliation,s=d.similarity.aggregate,a=d.annotation.aggregate,c=d.capacity.aggregate;
  metrics("cohort-metrics",[["XML reports",number(m.reports)],["Unique labelled links",number(m.unique_labelled_report_links)],["Comparable caption sets",number(m.comparable_caption_view_sets)]]);
  for(const [label,key,cls] of [["Exact agreement","exact_caption_view_set_agreement",""],["Partial agreement","partial_caption_view_set_agreement","secondary-bar"],["Disjoint sets","disjoint_caption_view_sets","warning-bar"]])bar("caption-results",label,m[key],m.comparable_caption_view_sets,number(m[key])+" · "+pct(m[key]/m.comparable_caption_view_sets),cls);
  for(const [label,key] of [["Reports without image link","reports_without_image_link"],["No populated findings","reports_without_findings"],["No populated impression","reports_without_impression"],["Labels without report link","labelled_without_report_link"],["Conflicting view labels","contradictory_label_ids"]])kv("metadata-observations",label,number(m[key]));
  source("metadata-run",d.metadata.run_id);
  for(const [label,score] of [["Default hash · 8",s.fixed_threshold_8_test],["Hash · 16",s.fixed_threshold_16_test],["Calibrated hash · "+s.selected_hash_threshold,s.hash_test]]){const correct=score.confusion[0][0]+score.confusion[1][1];bar("similarity-results",label,correct,score.pairs,pct(correct/score.pairs),"secondary-bar")}
  bar("similarity-results","BuildML classifier",s.buildml_test.accuracy,1,pct(s.buildml_test.accuracy));
  for(const [i,label] of ["Training","Validation","Test"].entries())kv("similarity-split",label,s.source_split_counts[i]+" images / "+s.pair_counts[i]+" pairs");source("similarity-run",d.similarity.run_id);
  const pr=d.projection.aggregate;
  metrics("projection-metrics",[["Selected images",number(pr.inventory.selected_images)],["Decoded images",number(pr.inventory.decoded_selected)],["Held-out report groups",number(pr.inventory.retained_report_groups.test)]]);
  for(const [label,key,cls] of [["Aspect only","aspect_only","secondary-bar"],["Pixels and edges","pixels_and_edges",""],["Combined features","combined",""]])bar("projection-results",label,pr.models[key].test.accuracy,1,pct(pr.models[key].test.accuracy),cls);
  for(const [label,key] of [["Training","train"],["Validation","validation"],["Test","test"]])kv("projection-split",label,pr.inventory.retained_images[key]+" images / "+pr.inventory.retained_report_groups[key]+" reports");
  source("projection-run",d.projection.run_id);
  const fusion=d.fusion.aggregate, cases=fusion.controlled_scenarios;
  metrics("fusion-metrics",[["Additional images",number(fusion.inventory.decoded_selected)],["Held-out accuracy",pct(fusion.test_accuracy)],["Eligible control records",number(cases.unchanged.cases)]]);
  const labels={unchanged:"Unchanged control",flipped_declaration:"Flipped declaration",corrupted_caption:"Corrupted caption",wrong_study_link:"Wrong study link",missing_declaration:"Missing declaration"};
  for(const [key,label] of Object.entries(labels)){const r=cases[key],tr=el("tr");const th=el("th",label);th.scope="row";tr.append(th);for(const policy of ["metadata","image","fused"]){const cell=el("td",r[policy+"_attention"]+"/"+r.cases,policy==="fused"?"fusion-combined":"");tr.append(cell)}$("fusion-table").querySelector("tbody").append(tr)}
  $("fusion-insight").textContent=cases.flipped_declaration.caption_supports_both+" of "+cases.flipped_declaration.cases+" flipped declarations were compatible with both views in the report caption. Combined evidence flagged all "+cases.flipped_declaration.fused_attention+".";
  for(const [label,key,cls] of [["No observed conflict","no_observed_conflict","secondary-bar"],["Review conflict","review_conflict","warning-bar"]])bar("fusion-natural",label,fusion.natural_observation_counts[key]||0,fusion.inventory.retained_images.test,number(fusion.natural_observation_counts[key]||0),cls);
  kv("fusion-policy","Selected threshold",fusion.selected_threshold.toFixed(2));kv("fusion-policy","Held-out coverage",pct(fusion.accepted_coverage));kv("fusion-policy","Held-out accepted accuracy",pct(fusion.accepted_accuracy));source("fusion-run",d.fusion.run_id);
  metrics("annotation-metrics",[["Margin test macro-F1",f1(a.final_test_macro_f1.margin.mean)],["Random test macro-F1",f1(a.final_test_macro_f1.random.mean)],["Margin wins",a.margin_wins+" / "+a.split_seeds.length]]);
  curve(a.validation_curve);source("annotation-run",d.annotation.run_id);
  metrics("scale-metrics",[["Decoded files",number(c.decoded)],["Possible pairs",number(c.possible_pairs)],["Full audit",c.full_audit_seconds.toFixed(3)+" s"]]);
  bar("scale-results","Brute-force reference",c.brute_force_seconds,c.brute_force_seconds,c.brute_force_seconds.toFixed(3)+" s","secondary-bar");
  bar("scale-results","Vectorised search",c.vectorised_search_seconds,c.brute_force_seconds,c.vectorised_search_seconds.toFixed(3)+" s");
  source("capacity-run",d.capacity.run_id);
  $("research-content").hidden=false;
 }catch(error){$("research-error").textContent="Research snapshot unavailable. No results have been substituted."}
}
start();
