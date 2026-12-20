const {decide,parts,kinds,methods}=require('../rules.js'),fs=require('fs'),assert=require('node:assert/strict');
const base={region:true,part:'D',kind:1,confirm:true,paint:'intact',access:true,severe:false,extra:false,w:[50,30,20]};
const test=(data,id)=>assert.equal(decide({...base,...data}).rows[0]?.i??-1,id);
test({},0);test({paint:'damaged'},1);test({access:false},1);test({part:'B'},1);
test({kind:2},4);test({kind:4},-1);test({kind:3},-1);test({confirm:false},-1);test({paint:'unknown'},-1);
test({severe:true},-1);test({severe:true,extra:true},0);test({region:false},-1);test({part:'L'},-1);
test({w:[0,0,0]},-1);test({w:[1,0,0]},1);test({w:[0,1,0]},0);test({w:[0,0,1]},3);
const hist={};let runs=['cost;time;quality;winner;loss'];
for(let c=0;c<=100;c+=5)for(let t=0;t<=100-c;t+=5){
 const w=[c,t,100-c-t],a=decide({...base,w}).rows[0];
 hist[a.name]=(hist[a.name]||0)+1;runs.push([...w,a.name,a.score.toFixed(6)].join(';'));
}
fs.writeFileSync(__dirname+'/weights.csv','\ufeff'+runs.join('\r\n'));
console.log('17 tests OK',runs.length-1,hist);
let outcomes={};let cases=['part;kind;paint;access;outcome'];
for(const part of ['D','H','W','T','B','F'])for(const kind of [1,2,3,4])for(const paint of ['unknown','damaged','intact'])for(const access of [true,false]){
 const r=decide({...base,part,kind,paint,access});
 const k=r.rows[0]?.name||'Осмотр';outcomes[k]=(outcomes[k]||0)+1;cases.push([part,kind,paint,access,k].join(';'));
}
fs.writeFileSync(__dirname+'/cases.csv','\ufeff'+cases.join('\r\n'));
console.log(cases.length-1,outcomes);

