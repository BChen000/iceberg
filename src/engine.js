const FOLD={"ø":"o","æ":"ae","œ":"oe","ß":"ss","ł":"l","đ":"d","þ":"th","ı":"i","ð":"d"};
function fold(s){
return s.toLowerCase().replace(/[øæœßłđþıð]/g,c=>FOLD[c]).normalize("NFKD").replace(/[̀-ͯ]/g,"");
}
function norm(s){
return fold(s).replace(/c\+\+/g," cplusplus ").replace(/c#/g," csharp ").replace(/(\d)[,.](?=\d{3}(\D|$))/g,"$1").replace(/&/g," and ").replace(/['’‘`ʻ]/g,"").replace(/[^a-z0-9]+/g," ").trim();
}
function normKey(s){
return fold(s).replace(/['’‘`ʻ]/g,"").replace(/[^a-z0-9*]+/g," ").trim();
}
function parseFacts(topic){
if(topic.facts)return topic.facts;
topic.facts=topic.f.trim().split("\n").map((line,id)=>{
const p=line.split("|");
let spec=p[2],fb=false;
if(spec[0]==="~"){fb=true;spec=spec.slice(1)}
const rules=spec.split(";").map(r=>r.split("+").map(g=>g.split(",").map(a=>normKey(a).split(" ").filter(Boolean)).filter(a=>a.length)));
return {id,l:+p[0],n:p[1],note:p[3],fb,rules,wq:p[4]||null};
});
return topic.facts;
}
function lev(a,b){
let prev=Array.from({length:b.length+1},(_,j)=>j);
for(let i=1;i<=a.length;i++){
const cur=[i];
for(let j=1;j<=b.length;j++)cur[j]=Math.min(prev[j]+1,cur[j-1]+1,prev[j-1]+(a[i-1]===b[j-1]?0:1));
prev=cur;
}
return prev[b.length];
}
function tokMatch(p,t){
if(p.endsWith("*"))return t.startsWith(p.slice(0,-1));
if(t===p||t===p+"s")return true;
if(/(s|x|z|ch|sh|o)$/.test(p)&&t===p+"es")return true;
if(p.endsWith("y")&&t===p.slice(0,-1)+"ies")return true;
if(p.length>3&&p.endsWith("s")&&t===p.slice(0,-1))return true;
if(p.length>=6&&!/\d/.test(p)&&t[0]===p[0]&&t[1]===p[1]){
const lim=p.length>=10?2:1;
if(Math.abs(t.length-p.length)<=lim&&lev(t,p)<=lim)return true;
}
return false;
}
function altMatch(w,toks){
const n=w.length;
if(n===1){
const p=w[0];
for(const t of toks)if(tokMatch(p,t))return true;
if(!p.endsWith("*")&&p.length>=6)for(let i=0;i+1<toks.length;i++)if(toks[i]+toks[i+1]===p)return true;
return false;
}
for(let i=0;i+n<=toks.length;i++){
let ok=true;
for(let j=0;j<n&&ok;j++)ok=tokMatch(w[j],toks[i+j]);
if(ok)return true;
}
const joined=w.join("").replace(/\*/g,"");
if(joined.length>=5)for(const t of toks)if(t===joined||t===joined+"s")return true;
return false;
}
function detailFact(f,toks){
let best=0,hits=null;
for(const rule of f.rules){
let tot=0;const h=[];
for(const g of rule){
let gb=0,ga=null;
for(const a of g)if(altMatch(a,toks)){const L=a.join("").replace(/\*/g,"").length;if(L>gb){gb=L;ga=a.join(" ")}}
if(!gb){tot=0;break}
tot+=gb;h.push(ga);
}
if(tot)tot+=(rule.length-1)*2+1.5*f.l;
if(tot>best){best=tot;hits=h}
}
return best?{f,score:best,hits}:null;
}
function scoreFact(f,toks){const d=detailFact(f,toks);return d?d.score:0}
const FILLER=new Set("wear wears open opens hate hates close closes carry carries drink drinks cook break breaks cut cuts catch catches chase chases throw throws read reads sing sings watch watches hear hears feel feels touch touches change changes lift lifts push pushes pull pulls ride rides wash washes wait stop stops stay stays care cares fear fears enjoy enjoys prefer prefers hide hides steal steals save saves send sends protect protects avoid avoids refuse refuses shoot shoots block hit beat wore worn fell stole stolen ate eaten drank drunk drove driven flew flown froze frozen sang sung swam threw thrown chose chosen bit bitten hid hidden met paid rode ridden rose risen slept spoke spoken spent stood struck swore sworn taught tore torn woke sent heard felt caught hung dug fed shook shaken stuck sat lay laid lit enough plenty numerous various several thomas george garry gary edmund stephen steven john albert neil michael mark david donald daniel william edward robert james charles henry mary elizabeth joseph peter richard frank franklin anne ann margaret sarah andrew sandy ludwig isaac madame mister mr mrs ms dr sir lord lady american americans british english french german russian italian spanish chinese japanese european african asian irish scottish swedish feet foot meters metres meter metre miles mile kilometers kilometres km kg pounds dollars dollar cents percent a an the and or nor but so yet if then than as of in on at by for with without from to into onto upon over under above below after before during since until till while about against between among through throughout across along around behind beyond near off out up down via per is are was were be been being am do does did done doing have has had having can could would should will shall may might must cant couldnt wouldnt shouldnt wont dont doesnt didnt isnt arent wasnt werent hasnt havent hadnt i me my mine myself we us our ours you your yours he him his himself she her hers herself it its itself they them their theirs themselves this that these those who whom whose which what where when why how there here im ive youre hes shes theyre thats whats theres heres lets not no yes also too very really actually basically apparently supposedly technically literally pretty quite rather just only even still never always often sometimes usually once ever already almost nearly mostly mainly probably maybe perhaps definitely certainly especially simply truly reportedly allegedly all any some every each both either neither other another such same different own much many more most less least few several lot lots bit kind sort type one ones thing things stuff something anything everything nothing someone anyone everyone people person way ways part parts make makes made making get gets got gotten getting go goes went gone going come comes came coming take takes took taken give gives gave given use uses used using say says said tell told know knows knew known think thinks thought see sees saw seen look looks looked want wants wanted need needs needed like likes liked love loves loved call calls called name named names become becomes became start starts started help helped keep keeps kept let put try tried find finds found show showed shown seem seemed seems mean means meant happen happened happens believe believed claim claimed claims turn turned leave left create created build built write wrote written discover discovered design designed develop developed live lived lives born die died win won lose lost eat ate play played plays work worked works own owned sell sold buy bought fight fought kill killed run ran walk walked move moved hold held form formed cause caused lead led bring brought appear appeared include included contain contained reach reached return returned remain remained grow grew grown report reported consider considered man men woman women guy guys kid kids year years day days time times world place life home story number end side group team family friend friends cool interesting fun funny crazy weird strange wild insane amazing awesome great good bad nice real true fact facts famous famously popular important notable well big huge small tiny little new old long whole entire single certain sure main major early late high low full half able possible likely main because though although unless whether however instead whatever".split(" "));
function vocab(topic){
if(topic.vocab)return topic.vocab;
const v=new Set();
for(const f of parseFacts(topic))for(const r of f.rules)for(const g of r)for(const a of g)for(const w of a)v.add(w);
return topic.vocab=[...v];
}
function explainIdx(toks,c){
const set=new Set(),hw=c.hits.flatMap(h=>h.split(" "));
toks.forEach((t,i)=>{for(const w of hw){if(tokMatch(w,t))set.add(i);else if(toks[i+1]&&t+toks[i+1]===w.replace(/\*/g,"")){set.add(i);set.add(i+1)}}});
for(const h of c.hits){const j=h.replace(/[ *]/g,"");toks.forEach((t,i)=>{if(t===j||t===j+"s")set.add(i)})}
return set;
}
function modifierLike(w){return w.length>2&&!/(ed|ing|ly)$/.test(w)&&!(/s$/.test(w)&&!/(ous|ss|us|is)$/.test(w))}
function unknownIdx(topic,toks,c){
const tt=norm(topic.t).split(" "),V=vocab(topic),hit=explainIdx(toks,c),out=[];
toks.forEach((t,i)=>{
if(hit.has(i)||t.length<2||FILLER.has(t)||STOP.has(t))return;
if(tt.some(p=>tokMatch(p,t)||tokMatch(t,p)))return;
if(V.some(w=>tokMatch(w,t)))return;
out.push(i);
});
return {out,hit};
}
const STOP=new Set("the a an and of is was it its he she they are were in on to his her their them that this with for by at as be".split(" "));
function echoesTopic(topic,toks){
const tt=norm(topic.t).split(" ");
return toks.every(t=>STOP.has(t)||tt.some(p=>tokMatch(p,t)||tokMatch(t,p)));
}
function analyze(topic,raw){
const toks=norm(raw).split(" ").filter(Boolean);
const echo=!toks.length||echoesTopic(topic,toks);
const cands=echo?[]:parseFacts(topic).map(f=>detailFact(f,toks)).filter(Boolean);
cands.sort((a,b)=>(a.f.fb-b.f.fb)||(b.score-a.score)||(a.f.l-b.f.l));
const hit=cands.length?cands[0].f:null;
let unknown=[],ask=[];
if(hit&&hit.l>0){const u=unknownIdx(topic,toks,cands[0]);unknown=u.out.map(i=>toks[i]);ask=u.out.filter(i=>u.hit.has(i+1)&&modifierLike(toks[i])).map(i=>toks[i])}
return {toks,echo,cands,hit,unknown,ask};
}
function findFact(topic,raw){return analyze(topic,raw).hit}
