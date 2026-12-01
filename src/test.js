const fs=require("fs");
const T=[];
for(const f of ["t1.js","t2.js","t3.js","t4.js","t5.js"])eval(fs.readFileSync(__dirname+"/"+f,"utf8"));
eval(fs.readFileSync(__dirname+"/engine.js","utf8")+";globalThis.E={findFact,parseFacts,norm};");
let bad=0,total=0;
for(const t of T){
const lines=t.f.trim().split("\n");
const lv=new Array(11).fill(0);
lines.forEach((l,i)=>{
const p=l.split("|");
if((p.length!==4&&!(p.length===5&&p[4].trim()&&/^[a-z0-9 *+.]+$/.test(p[4])))||!(+p[0]>=0&&+p[0]<=10)||!p[1]||!p[2]||!p[3]){console.log("BAD LINE",t.t,i,l.slice(0,80));bad++}
if(p[1]&&p[1].length>30)console.log("LONG LABEL",t.t,p[1]);
if(p[3]&&p[3].length>140)console.log("LONG NOTE",t.t,p[3].length,p[1]);
lv[+p[0]]++;
});
total+=lines.length;
const facts=E.parseFacts(t);
const seen=new Map();
for(const f of facts){
for(const rule of f.rules){
if(rule.length!==1)continue;
for(const a of rule[0]){
const k=a.join(" ");
if(seen.has(k)&&seen.get(k)!==f.n)console.log("DUP KEY",t.t,JSON.stringify(k),"in",seen.get(k),"&",f.n);
seen.set(k,f.n);
}
}
}
console.log(t.t.padEnd(28),lines.length,"facts  levels:",lv.slice(1).join(" "));
}
console.log("topics",T.length,"facts",total,"bad",bad);
const cases=require("./cases.js");
let fail=0;
for(const [topic,input,want] of cases){
const t=T.find(x=>x.t===topic);
const hit=E.findFact(t,input);
const got=hit?hit.n:null;
const ok=want===null?got===null:(got&&got.toLowerCase().includes(want.toLowerCase()));
if(!ok){fail++;console.log("FAIL",topic,"|",input,"| want:",want,"| got:",got,hit?hit.l:"")}
}
console.log("cases",cases.length,"fail",fail);
