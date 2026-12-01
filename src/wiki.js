const WIKIMAP={"Nikola Tesla":["Nikola Tesla","\"Nikola Tesla\"","Nikola Tesla"],"The French and Indian War":["French and Indian War","\"French and Indian War\"","French and Indian War"],"Knitting":["Knitting","knitting","knitting"],"The Titanic":["Titanic","Titanic","Titanic"],"Albert Einstein":["Albert Einstein","Einstein","Einstein"],"Chess":["Chess","chess","chess"],"Octopuses":["Octopus","octopus","octopus"],"The Moon Landing":["Apollo 11","\"Apollo 11\"","Apollo 11"],"Napoleon Bonaparte":["Napoleon","Napoleon","Napoleon"],"Coffee":["Coffee","coffee","coffee"],"Minecraft":["Minecraft","Minecraft","Minecraft"],"Cleopatra":["Cleopatra","Cleopatra","Cleopatra"],"Sharks":["Shark","shark","shark"],"Abraham Lincoln":["Abraham Lincoln","\"Abraham Lincoln\"","Abraham Lincoln"],"Black Holes":["Black hole","\"black hole\"","black hole"],"Mount Everest":["Mount Everest","Everest","Everest"]};
const WAPI="https://en.wikipedia.org/w/api.php";
const WIKI={mem:new Map(),failAt:0};
const WTTL=12096e5;
function lsGet(k){try{const v=localStorage.getItem("ib2:"+k);if(!v)return null;const i=v.indexOf("|");if(Date.now()-+v.slice(0,i)>WTTL){localStorage.removeItem("ib2:"+k);return null}return JSON.parse(v.slice(i+1))}catch(e){return null}}
function lsSet(k,d){try{localStorage.setItem("ib2:"+k,Date.now()+"|"+JSON.stringify(d))}catch(e){}}
try{for(let i=localStorage.length-1;i>=0;i--){const k=localStorage.key(i);if(!k)continue;if(k.startsWith("ib1:"))localStorage.removeItem(k);else if(k.startsWith("ib2:")){const v=localStorage.getItem(k)||"";if(!(Date.now()-+v.slice(0,v.indexOf("|"))<=WTTL))localStorage.removeItem(k)}}}catch(e){}
function wget(params){
const u=WAPI+"?"+new URLSearchParams({...params,format:"json",formatversion:"2",origin:"*"}).toString();
if(WIKI.mem.has(u))return WIKI.mem.get(u);
const saved=lsGet(u);
if(saved){const p=Promise.resolve(saved);WIKI.mem.set(u,p);return p}
const p=(async()=>{
const ctl=new AbortController(),to=setTimeout(()=>ctl.abort(),8000);
try{
const r=await fetch(u,{signal:ctl.signal});
if(!r.ok)throw new Error("HTTP "+r.status);
const j=await r.json();
if(j.error)throw new Error(j.error.info||"Wikipedia API error");
lsSet(u,j);
return j;
}finally{clearTimeout(to)}
})();
WIKI.mem.set(u,p);
p.catch(()=>WIKI.mem.delete(u));
return p;
}
function wikiSetup(t){
const m=WIKIMAP[t.t]||[t.t,`"${t.t}"`,t.t];
t.wt=m[0];t.wa=m[1];t.wn=m[2];
t.tw=norm(t.t).split(" ").filter(w=>w&&!STOP.has(w));
}
function topicInfo(t){
if(t._wi)return t._wi;
t._wi=Promise.all([
wget({action:"query",list:"search",srsearch:t.wa,srlimit:"1",srinfo:"totalhits",srprop:""}),
wget({action:"query",prop:"extracts",exintro:"1",explaintext:"1",titles:t.wt,redirects:"1"})
]).then(([s,x])=>{
const N=(s.query&&s.query.searchinfo&&s.query.searchinfo.totalhits)||0;
const pg=(x.query&&x.query.pages&&x.query.pages[0])||{};
const lead=(pg.extract||"").split(/\n=+\s/)[0];
const first=lead.split(/\n+/).map(v=>v.trim()).find(v=>v.length>60)||lead;
return {N:Math.max(N,20),title:pg.title||t.wt,lead:" "+norm(lead)+" ",first:" "+norm(first)+" "};
});
t._wi.catch(()=>{t._wi=null});
return t._wi;
}
function wpat(w){
if(w.endsWith("*"))return w.slice(0,-1).replace(/[^a-z0-9]/g,"")+"[a-z0-9]*";
w=w.replace(/[^a-z0-9]/g,"");
const b=w.length>5?w.replace(/(ing|ed|es|s)$/,""):w.length>3?w.replace(/s$/,""):w;
return b+(b.length>4?"[a-z0-9]{0,4}":"(?:e|s|es|ed|ing|er|ers)?");
}
function phraseRe(words,gap){return new RegExp(" "+words.map(wpat).join(`(?: [a-z0-9]+){0,${gap}} `)+" ")}
function wikiLevel(B,N,lead,first){
if(first)return 1;
const top=Math.max(N/10,20);
let v=Math.round(10-9*Math.log(Math.max(B,1))/Math.log(top));
v=Math.max(1,Math.min(10,v));
return lead?Math.min(v,2):v;
}
async function evidence(t,words,near){
const info=await topicInfo(t);
const clean=words.map(w=>w.replace(/\*/g,"")).filter(Boolean);
const ph=clean.join(" ");
const pre=words.length===1&&words[0].endsWith("*")&&clean[0].length>=4;
const q=pre?`${clean[0]}* ${t.wa}`:`"${ph}"${near?"~6~":"~"} ${t.wa}`;
const r=await wget({action:"query",list:"search",srsearch:q,srlimit:"3",srinfo:"totalhits",srprop:"snippet"});
const B=(r.query&&r.query.searchinfo&&r.query.searchinfo.totalhits)||0;
const re=phraseRe(words,near?6:1);
const first=re.test(info.first),lead=first||re.test(info.lead);
const found=B>0||lead;
return {q,ph,pre,near:!!near,B,N:info.N,lead,first,found,lv:found?wikiLevel(B,info.N,lead,first):0,top:((r.query&&r.query.search)||[]).map(s=>({title:s.title,snippet:s.snippet||""})),title:info.title,anchor:t.wn};
}
function keyWords(toks){
const skip=w=>STOP.has(w)||FILLER.has(w);
let a=0,b=toks.length;
while(a<b&&skip(toks[a]))a++;
while(b>a&&skip(toks[b-1]))b--;
return toks.slice(a,b).slice(0,8);
}
function phraseOf(hits){return {words:hits.flatMap(h=>h.split(" ")).filter(Boolean),near:hits.length>1}}
function canon(f){
if(f.wq){const parts=f.wq.split("+").map(v=>v.trim()).filter(Boolean);return {words:parts.join(" ").split(" ").filter(Boolean),near:parts.length>1}}
const g=f.rules[0];return {words:g.flatMap(alts=>alts[0]),near:g.length>1};
}
function htmlText(h){return new DOMParser().parseFromString(h,"text/html").body.textContent.replace(/\s+/g," ").trim()}
function cap1(s){return s.charAt(0).toUpperCase()+s.slice(1)}
function nice(raw){let s=raw.replace(/\s+/g," ").trim().replace(/[.!?,;:]+$/,"");if(s.length>60)s=s.slice(0,57).trim()+"…";return cap1(s)}
function snip(ev){
const s=ev.top.find(x=>x.snippet);
if(!s)return ev.lead?`Mentioned in the intro of Wikipedia’s “${ev.title}” article.`:`Found on Wikipedia alongside ${ev.anchor}.`;
return `“…${htmlText(s.snippet)}…” — Wikipedia, ${s.title}`;
}
function evFact(ev,src,n,note){return {n,l:ev.lv,note,ev,src:src||null}}
function offFact(t,f){return {n:f.n,l:f.l,note:f.note,ev:null,src:f,off:t.wn}}
async function wikiJudge(t,raw){
const a=analyze(t,raw),tries=[];
const R=(kind,o)=>Object.assign({kind,a,tries,wiki:true},o||{});
const ev=async(w,n)=>{const e=await evidence(t,w,n);tries.push(e);return e};
const fev=f=>{const c=canon(f);return ev(c.words,c.near)};
if(a.echo)return R("echo");
if(a.hit&&a.hit.l===0)return R("myth");
const K=keyWords(a.toks);
if(!K.length&&!(a.hit&&a.hit.l>0))return R("vague");
const c0=a.cands[0],hw=c0?c0.hits.flatMap(h=>h.split(" ")):[];
const extra=a.ask.length?a.ask:K.filter(w=>!STOP.has(w)&&!FILLER.has(w)&&!hw.some(p=>tokMatch(p,w)));
const cur=a.hit&&a.hit.l>0&&!a.hit.fb&&!a.ask.length?a.hit:null;
const free=e=>R("hit",{f:evFact(e,null,nice(raw),snip(e))});
const topicW=w=>t.tw.some(p=>tokMatch(p,w)||tokMatch(w,p));
const C=K.filter(w=>!STOP.has(w)&&!FILLER.has(w));
const own=cur?[...cur.rules.flat(3),...(cur.wq?cur.wq.split(/[ +]/).filter(Boolean):[])]:[];
const more=C.filter(w=>!topicW(w)&&!own.some(p=>tokMatch(p,w)));
let triedK=false;
if(K.length&&(!cur||(more.length&&C.length<=3))){triedK=true;const e=await ev(K,false);if(e.found)return free(e)}
if(cur){
const e=await fev(cur);
if(e.found)return R("hit",{f:evFact(e,cur,cur.n,cur.note)});
if(!triedK&&K.length){const e2=await ev(K,false);if(e2.found)return R("hit",{f:evFact(e2,cur,cur.n,cur.note)})}
return R("hit",{f:offFact(t,cur)});
}
if(a.hit&&a.hit.l>0&&!a.hit.fb){
const e=await fev(a.hit);
return R("ask",{f:e.found?evFact(e,a.hit,a.hit.n,a.hit.note):offFact(t,a.hit),extra});
}
if(a.hit&&a.hit.fb){
const P=phraseOf([c0.hits[0]]),e=await ev(P.words,false);
return R("hit",{f:e.found?evFact(e,a.hit,a.hit.n,a.hit.note):offFact(t,a.hit)});
}
const C2=C.filter(w=>!topicW(w)),W=C2.length?C2:C;
if(W.length>1||(W.length&&W.join(" ")!==K.join(" "))){const e=await ev(W,W.length>1);if(e.found)return R("ask",{f:evFact(e,null,nice(raw),snip(e)),loose:true,extra:[]})}
return R("none");
}
function rankTopic(t,onProg){
t._prog=onProg;
if(t._rank)return Promise.resolve(t._rank);
if(t._rankP)return t._rankP;
t._rankP=(async()=>{
await topicInfo(t);
const facts=t.facts.filter(f=>f.l>0&&!f.fb),out=new Map(),queue=facts.slice();
let done=0,fails=0;
async function worker(){
while(queue.length){
if(fails>=4)throw new Error("Wikipedia unreachable");
const f=queue.shift(),c=canon(f);
try{out.set(f,await evidence(t,c.words,c.near));fails=0}catch(e){out.set(f,null);fails++}
done++;
if(t._prog)t._prog(done,facts.length);
}
}
await Promise.all([worker(),worker(),worker()]);
if(facts.length&&[...out.values()].every(v=>v===null))throw new Error("Wikipedia unreachable");
t._rank=out;
return out;
})();
t._rankP.catch(()=>{t._rankP=null});
return t._rankP;
}
