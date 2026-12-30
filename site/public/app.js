"use strict";
const data = window.WDA_DEMO;
const paths = document.querySelector("#paths");
const matrix = document.querySelector("#matrix-rows");
let activePath = "/private", policy = "current";
function make(tag, className, value) { const el = document.createElement(tag); if(className) el.className=className; if(value!==undefined) el.textContent=value; return el; }
function renderMatrix() {
  const selected=data.current.rows.find(r=>r.path===activePath);
  const shown=data[policy].rows.find(r=>r.path===activePath);
  document.querySelector("#demo-url").textContent="example.org"+activePath;
  matrix.replaceChildren();
  for(const [group,bots] of Object.entries(data.current.groups)) {
    matrix.append(make("div","matrix-group",group));
    for(const bot of bots) {
      const r=make("div","matrix-row"), ok=shown.access[bot];
      r.append(make("span","",bot),make("span","state "+(ok?"allowed":"blocked"),ok?"Allowed":"Blocked"));
      matrix.append(r);
    }
  }
  const n=Object.keys(selected.changed||{}).length;
  document.querySelector("#demo-summary").textContent=Object.values(shown.access).filter(Boolean).length+" of 7 agents allowed by this sample policy · "+n+" changed decision"+(n===1?"":"s")+" between versions.";
  for(const b of paths.querySelectorAll("button")){ const selected=b.dataset.path===activePath; b.classList.toggle("selected",selected); b.setAttribute("aria-pressed",String(selected)); }
  for(const b of document.querySelectorAll("[data-policy]")){ const selected=b.dataset.policy===policy;b.classList.toggle("selected",selected);b.setAttribute("aria-pressed",String(selected)); }
}
for(const r of data.current.rows){const b=make("button","",r.path);b.type="button";b.dataset.path=r.path;b.addEventListener("click",()=>{activePath=r.path;renderMatrix()});paths.append(b)}
for(const b of document.querySelectorAll("[data-policy]")){b.addEventListener("click",()=>{policy=b.dataset.policy;renderMatrix()})}
renderMatrix();
const categories={document:"Document",canonical:"Canonical",international:"International SEO",crawl:"Crawler directives",social:"Social sharing",structured_data:"Structured data",html_quality:"HTML quality"};
const category=document.querySelector("#category"),search=document.querySelector("#search"),grid=document.querySelector("#check-grid");
for(const [id,name] of Object.entries(categories)){const opt=make("option","",name);opt.value=id;category.append(opt)}
function renderChecks(){ const q=search.value.trim().toLowerCase();const filtered=data.checks.filter(c=>(category.value==="all"||c.category===category.value)&&(!q||(c.check+" "+c.basis+" "+categories[c.category]).replaceAll("_"," ").toLowerCase().includes(q)));
grid.replaceChildren();document.querySelector("#result-count").textContent=filtered.length+" check"+(filtered.length===1?"":"s");
for(const c of filtered){const entry=make("article","check-entry");entry.append(make("small","",categories[c.category]),make("strong","",c.check.replaceAll("_"," ")),make("p","",c.basis));grid.append(entry)}if(!filtered.length)grid.append(make("p","empty","No matching diagnostics."))}
search.addEventListener("input",renderChecks);category.addEventListener("change",renderChecks);renderChecks();
document.querySelector("#copy").addEventListener("click",async e=>{const b=e.currentTarget;try{await navigator.clipboard.writeText(document.querySelector("#install-command").textContent);b.textContent="Copied";setTimeout(()=>b.textContent="Copy commands",2000)}catch{b.textContent="Select and copy manually";}});
