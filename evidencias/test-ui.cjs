const {JSDOM}=require("jsdom"), assert=require('node:assert/strict');
const base='http://127.0.0.1:8000/';
(async()=>{
const dom=await JSDOM.fromURL(base,{resources:"usable",runScripts:"dangerously",beforeParse(w){w.fetch=(path,options)=>fetch(new URL(path,base),options)}});
try {
 const d=dom.window.document;
 const read=()=>Object.fromEntries(['temperatura','umidade','atualizacao','texto-conexao','origem','contagem'].map(k=>[k,d.getElementById(k).textContent]));
 await new Promise(r=>setTimeout(r,1000));const a=read();console.log(a);
 await new Promise(r=>setTimeout(r,4100));const b=read();console.log(b);
 assert.notEqual(a.atualizacao,b.atualizacao);
 assert.notEqual(a.contagem,b.contagem);
 assert.match(b.origem,/MQTT/);
 assert.equal(b['texto-conexao'],'Leitura recebida');
 assert.equal(d.querySelectorAll('#historico li').length,5);
 assert.equal(d.querySelectorAll('#pontos-grafico circle').length,8);
 console.log("Histórico, gráfico e atualização automática OK");
}finally{dom.window.close()}
})()
