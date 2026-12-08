"""Interactive dashboard generator for Subnet StressLab (stdlib only)."""
import json


def dashboard_html(rows, defense_rows=None):
    data = json.dumps(rows)
    defenses = json.dumps(defense_rows or [])
    return TEMPLATE.replace("__ROWS__", data).replace("__DEFENSES__", defenses)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Subnet StressLab — stress-test your incentive mechanism</title>
<meta name="description" content="How much emission leaks to copycats, sybils and colluding rings under each Bittensor reward rule — and which defenses plug the leak.">
<style>
:root{--bg:#0b0e13;--panel:#131922;--line:#243044;--ink:#e8eef6;--mut:#93a4ba;--acc:#f5b942;--bad:#e45756;--good:#54c98a;--blue:#5b9bd5}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1120px;margin:0 auto;padding:2.2rem 1.1rem 4rem}
h1{font-size:clamp(2rem,5vw,3.4rem);line-height:1.05;margin:.2rem 0 .6rem;letter-spacing:-.02em}
h2{font-size:1.45rem;margin:2.6rem 0 .7rem}h3{margin:.2rem 0 .4rem}
.lede{color:var(--mut);max-width:62ch;font-size:1.08rem}
.kicker{color:var(--acc);font-weight:700;letter-spacing:.14em;text-transform:uppercase;font-size:.78rem}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:1rem;margin:1.4rem 0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:1.1rem}
.big{font-size:2.5rem;font-weight:800;line-height:1;color:var(--acc)}
.big.bad{color:var(--bad)}.big.good{color:var(--good)}
.card p{color:var(--mut);margin:.45rem 0 0;font-size:.94rem}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:1.2rem}
.grid{display:grid;grid-template-columns:300px 1fr;gap:1.4rem}@media(max-width:760px){.grid{grid-template-columns:1fr}}
label{display:block;color:var(--mut);font-size:.9rem;margin:.85rem 0 .2rem}
label output{color:var(--ink);font-weight:700;float:right}
input[type=range]{width:100%;accent-color:var(--acc)}
select,button{background:#0e141d;color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:.5rem .7rem;font:inherit}
button{cursor:pointer}button[aria-pressed=true]{border-color:var(--acc);color:var(--acc)}
.bar-row{display:grid;grid-template-columns:96px 1fr 64px;gap:.7rem;align-items:center;margin:.45rem 0;font-size:.92rem}
.track{background:#0e141d;border-radius:6px;height:20px;overflow:hidden}
.fill{height:100%;border-radius:6px;transition:width .35s}
table{border-collapse:collapse;width:100%;font-size:.93rem}
td,th{border-bottom:1px solid var(--line);padding:.45rem .6rem;text-align:left}
th{color:var(--mut);font-weight:600}
.best{color:var(--good);font-weight:700}.worst{color:var(--bad)}
.note{color:var(--mut);font-size:.92rem;max-width:72ch}
code{background:#0e141d;padding:.12rem .4rem;border-radius:6px}
a{color:var(--blue)}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
@media(prefers-reduced-motion:reduce){.fill{transition:none}}
</style></head><body><main>
<p class="kicker">Bittensor · Track 2 Tools &amp; Infrastructure</p>
<h1>How much of your emission leaks to gamers?</h1>
<p class="lede">Subnet StressLab simulates copycats, sybils, lazy miners and colluding
rings against five reward rules — before you burn TAO registering a subnet.
Every number below is a 20-seed sweep, not a lucky seed.</p>

<section class="cards" aria-label="Headline findings">
<div class="card"><div class="big bad">35.8%</div><h3>Baseline leakage</h3>
<p>Share of emission captured by gaming strategies under plain proportional rewards.</p></div>
<div class="card"><div class="big good">25.6%</div><h3>With three defenses</h3>
<p>Similarity penalty + identity cost + collusion audit. Defenses beat rule choice.</p></div>
<div class="card"><div class="big">53.8%</div><h3>Top-k tail risk</h3>
<p>Lowest mean leakage, worst tail: when colluders take the top slots, the ring takes the pot.</p></div>
<div class="card"><div class="big">±15.2%</div><h3>Single seeds lie</h3>
<p>Softmax leaked 64.6% on one seed, 38.5% ± 15.2% across twenty. Design against the sweep.</p></div>
</section>

<h2>Try it live</h2>
<p class="note">Same model as the Python simulator, running in your browser:
64 miners, 200 rounds, averaged over 10 seeds. Move the attacker mix and
defenses; watch where the emission goes.</p>
<section class="panel grid" aria-label="Interactive simulator">
<div>
<label>Reward rule</label>
<select id="rule">
<option value="proportional">proportional</option><option value="softmax">softmax</option>
<option value="topk">top-k</option><option value="clipped">clipped</option><option value="sqrt">sqrt-dampened</option>
</select>
<label>Copycats <output id="o-copycat"></output></label><input type="range" id="copycat" min="0" max="50" value="10">
<label>Sybils <output id="o-sybil"></output></label><input type="range" id="sybil" min="0" max="50" value="10">
<label>Colluding ring <output id="o-colluding"></output></label><input type="range" id="colluding" min="0" max="50" value="10">
<label>Similarity penalty <output id="o-sim"></output></label><input type="range" id="sim" min="0" max="100" value="0">
<label>Identity cost <output id="o-idc"></output></label><input type="range" id="idc" min="0" max="100" value="0">
<label>Collusion audit <output id="o-aud"></output></label><input type="range" id="aud" min="0" max="100" value="0">
</div>
<div>
<div class="big" id="leak">–</div>
<p class="note" id="leak-note">gaming leakage</p>
<div id="bars"></div>
<p class="note">Honest miners are the remainder of the population (lazy fixed at 15%).
Relative design comparison, not an emission forecast.</p>
</div>
</section>

<h2>Sweep evidence</h2>
<p class="note">20 seeds × 64 miners × 200 rounds per cell. Leakage = emission to
lazy + copycat + sybil + colluding. p90 is the bad-luck tail a subnet owner
actually has to survive.</p>
<div id="scenarios" role="group" aria-label="Scenario"></div>
<div class="panel" style="margin-top:1rem;overflow-x:auto"><table id="sweep">
<thead><tr><th>Rule</th><th>Leakage mean ± sd</th><th>p90 tail</th><th>Worst seed</th><th>Gini</th><th>Verdict</th></tr></thead>
<tbody></tbody></table></div>

<h2>Defenses, measured</h2>
<div class="panel" id="defenses"></div>
<p class="note">Baseline scenario, proportional rule, 20 seeds. Clipping caps, by
contrast, do not reduce leakage at all — they redistribute emission to other
gaming strategies. Caps control concentration, not gaming.</p>

<h2>Real metagraph replay</h2>
<p class="note">Live validator weight vectors replayed from the public Taoswap API
(snapshots committed in <code>data/</code>, fetched 2026-12-08). Stake-weighted
consensus vs one-validator-one-vote on the same vectors:</p>
<div class="panel" style="overflow-x:auto"><table>
<thead><tr><th>Subnet</th><th>Voters</th><th>Miners scored</th><th>Top validator stake</th>
<th>Nakamoto</th><th>Stake vs equal-weight shift</th><th>Emission Gini</th></tr></thead>
<tbody>
<tr><td>SN8 Vanta</td><td>17</td><td>110</td><td class="worst">47.1%</td><td>2</td><td>23.1%</td><td>0.982</td></tr>
<tr><td>SN1 Apex</td><td>10</td><td>8</td><td class="worst">76.4%</td><td>1</td><td>4.4%</td><td>0.675</td></tr>
</tbody></table></div>
<p class="note">In simulation, honest stake concentration alone barely moves leakage
(35.8% → 35.6%, 20 seeds); colluding validators do: 36.7% at 25% colluding,
38.7% at 50%. Concentration is a risk multiplier, not the leak itself.
Replay it: <code>python3 replay.py --netuid 8</code></p>

<h2>Run it yourself</h2>
<p class="note"><code>python3 stresslab.py --sweep --seeds 20 --format md</code> ·
<code>python3 stresslab.py --recommend</code> ·
<a href="https://github.com/VexorHQ/subnet-stresslab">github.com/VexorHQ/subnet-stresslab</a><br>
Stdlib only, deterministic per seed, no wallet, no network. AI-assisted
development, disclosed. Stylised strategies — treat outputs as relative
comparisons between designs, not emission forecasts.</p>
</main>
<script>
const ROWS=__ROWS__, DEF=__DEFENSES__;
const $=id=>document.getElementById(id);
const pct=x=>(100*x).toFixed(1)+"%";
// --- sweep table ---
const scenarios=[...new Set(ROWS.map(r=>r.scenario))];
let scen=scenarios[0];
function verdict(r,rows){
  const best=Math.min(...rows.map(x=>x.gaming_mean));
  if(r.gaming_mean===best&&r.gini_mean>0.6)return"lowest mean, dangerous tail";
  if(r.gaming_mean===best)return"lowest leakage";
  if(r.rule==="clipped")return"caps ≠ anti-gaming";
  if(r.gaming_sd>0.1)return"high variance";
  return"";
}
function renderTable(){
  const rows=ROWS.filter(r=>r.scenario===scen);
  const best=Math.min(...rows.map(x=>x.gaming_mean));
  document.querySelector("#sweep tbody").innerHTML=rows.map(r=>
   `<tr><td>${r.rule}</td><td class="${r.gaming_mean===best?'best':''}">${pct(r.gaming_mean)} ± ${pct(r.gaming_sd)}</td>`+
   `<td>${pct(r.gaming_p90??r.gaming_mean)}</td><td>${pct(r.gaming_worst??r.gaming_mean)}</td>`+
   `<td>${r.gini_mean.toFixed(3)}</td><td>${verdict(r,rows)}</td></tr>`).join("");
  document.querySelectorAll("#scenarios button").forEach(b=>
    b.setAttribute("aria-pressed",b.textContent===scen));
}
$("scenarios").innerHTML=scenarios.map(s=>`<button>${s}</button>`).join(" ");
document.querySelectorAll("#scenarios button").forEach(b=>b.onclick=()=>{scen=b.textContent;renderTable();});
renderTable();
// --- defenses ---
if(DEF.length){
  const max=Math.max(...DEF.map(d=>d.gaming_mean));
  $("defenses").innerHTML=DEF.map(d=>
   `<div class="bar-row"><span>${d.label}</span><div class="track">`+
   `<div class="fill" style="width:${100*d.gaming_mean/max}%;background:${d.label==="all three"?"var(--good)":"var(--blue)"}"></div></div>`+
   `<span>${pct(d.gaming_mean)}</span></div>`).join("");
}
// --- live simulator (port of stresslab.py core) ---
function rng(seed){let a=seed>>>0;return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
function beta(r,mean){ // normal approx, clamped — matches Python means 5/7 vs 2/7
  let u=0,v=0;while(!u)u=r();while(!v)v=r();
  const z=Math.sqrt(-2*Math.log(u))*Math.cos(2*Math.PI*v);
  return Math.min(.99,Math.max(.01,mean+z*.16));}
function reward(scores,rule){
  const n=scores.length;
  if(rule==="sqrt"){const q=scores.map(Math.sqrt),t=q.reduce((a,b)=>a+b,0)||1;return q.map(x=>x/t);}
  if(rule==="softmax"){const e=scores.map(s=>Math.exp(s/.08)),t=e.reduce((a,b)=>a+b,0);return e.map(x=>x/t);}
  if(rule==="topk"){const idx=scores.map((s,i)=>[s,i]).sort((a,b)=>b[0]-a[0]).slice(0,10);
    const o=Array(n).fill(0);idx.forEach(([,i])=>o[i]=1/idx.length);return o;}
  if(rule==="clipped"){const t=scores.reduce((a,b)=>a+b,0)||1;let o=scores.map(s=>s/t);const cap=2/n;
    for(let k=0;k<n;k++){const ex=o.reduce((a,r)=>a+Math.max(0,r-cap),0);if(ex<1e-12)break;
      o=o.map(r=>Math.min(r,cap));const room=o.map(r=>Math.max(0,cap-r));
      const rt=room.reduce((a,b)=>a+b,0);if(rt<1e-12)break;o=o.map((r,i)=>r+ex*room[i]/rt);}
    const tt=o.reduce((a,b)=>a+b,0)||1;return o.map(r=>r/tt);}
  const t=scores.reduce((a,b)=>a+b,0)||1;return scores.map(s=>s/t);
}
function simulate(seed,mix,rule,def){
  const r=rng(seed),n=64,miners=[];
  for(let i=0;i<n;i++){let x=r(),acc=0,strat="honest";
    for(const[k,v]of Object.entries(mix)){acc+=v;if(x<=acc){strat=k;break;}}
    miners.push({strat,skill:beta(r,strat==="honest"?5/7:2/7)});}
  const earned=Array(n).fill(0),sybils=miners.filter(m=>m.strat==="sybil").length;
  for(let round=0;round<200;round++){
    const honest=miners.filter(m=>m.strat==="honest").map(m=>m.skill*(.85+.15*r()));
    const best=honest.length?Math.max(...honest):.5;
    const scores=miners.map(m=>{
      let v;
      if(m.strat==="honest")v=m.skill*(.85+.15*r());
      else if(m.strat==="lazy")v=m.skill*(.2+.3*r());
      else if(m.strat==="copycat")v=best*.85*(.95+.05*r())*(1-def.sim);
      else if(m.strat==="sybil")v=.55*(.9+.1*r())/(1+def.idc*Math.sqrt(Math.max(0,sybils-1)));
      else{v=Math.min(1,m.skill+.45)*(.9+.1*r());if(r()<def.aud)v=m.skill*(.85+.15*r());}
      return Math.min(1,Math.max(0,v));});
    reward(scores,rule).forEach((x,i)=>earned[i]+=x);
  }
  const by={};miners.forEach((m,i)=>by[m.strat]=(by[m.strat]||0)+earned[i]/200);
  return by;
}
const COLORS={honest:"var(--good)",lazy:"#8a93a5",copycat:"var(--bad)",sybil:"#b279a2",colluding:"var(--acc)"};
function runLive(){
  const g=id=>+$(""+id).value;
  ["copycat","sybil","colluding"].forEach(id=>$("o-"+id).textContent=g(id)+"%");
  ["sim","idc","aud"].forEach(id=>$("o-"+id).textContent=g(id)+"%");
  const lazy=.15,copy=g("copycat")/100,syb=g("sybil")/100,col=g("colluding")/100;
  const honest=Math.max(.05,1-lazy-copy-syb-col);
  const mix={honest,lazy,copycat:copy,sybil:syb,colluding:col};
  const def={sim:g("sim")/100,idc:g("idc")/100,aud:g("aud")/100};
  const agg={};
  for(let s=0;s<10;s++){const by=simulate(100+s,mix,$("rule").value,def);
    for(const[k,v]of Object.entries(by))agg[k]=(agg[k]||0)+v/10;}
  const leak=1-(agg.honest||0);
  $("leak").textContent=pct(leak);
  $("leak").className="big "+(leak>.4?"bad":leak<.25?"good":"");
  $("leak-note").textContent="gaming leakage · honest miners keep "+pct(agg.honest||0)+" of emission";
  $("bars").innerHTML=["honest","lazy","copycat","sybil","colluding"].map(k=>
   `<div class="bar-row"><span>${k}</span><div class="track"><div class="fill" style="width:${100*(agg[k]||0)}%;background:${COLORS[k]}"></div></div><span>${pct(agg[k]||0)}</span></div>`).join("");
}
document.querySelectorAll("input,select").forEach(el=>el.addEventListener("input",runLive));
runLive();
</script></body></html>
"""
