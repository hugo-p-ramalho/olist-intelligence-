"use strict";
const $ = s => document.querySelector(s);
const num = n => n.toLocaleString("pt-BR");
const money = n => (n/100).toLocaleString("pt-BR",{style:"currency",currency:"BRL"});
const pct = n => n.toLocaleString("pt-BR",{style:"percent",minimumFractionDigits:2});
const rate = r => r.base ? pct(r.atrasos/r.base) : "—";
const month = s => s.slice(5)+"/"+s.slice(0,4);
const year=$("#year"), state=$("#state"), metric=$("#metric"), form=$("form");
let rows=[], monthly=[];
for(const button of document.querySelectorAll("nav button")){
  button.onclick=()=>{
    document.querySelectorAll("section").forEach(s=>s.hidden=s.id!==button.dataset.id);
    document.querySelectorAll("nav button").forEach(b=>b.setAttribute("aria-pressed",b===button));
  };
}
function sum(data){
  const out={pedidos:0,valor:0,frete:0,base:0,atrasos:0};
  for(const r of data) for(const k in out) out[k]+=r[k];
  return out;
}
const keys=(data,key)=>[...new Set(data.map(r=>r[key]))].sort();
const group=(data,key)=>keys(data,key).map(id=>({id,...sum(data.filter(r=>r[key]===id))}));
function draw(){
  const data=rows.filter(r=>r.mes.startsWith(year.value)&&(!state.value||state.value===r.uf));
  $("#content").hidden=!data.length;
  $("#status").textContent=data.length?"":"Sem pedidos neste recorte. Altere o ano ou o destino.";
  if(!data.length)return;
  monthly=group(data,"mes");
  const t=sum(data), key=metric.value, fmt=key==="pedidos"?num:money;
  $("#cards").innerHTML=[["Mercadorias",money(t.valor),"Sem frete"],["Pedidos entregues",num(t.pedidos),"Por data de compra"],
    ["Ticket médio",money(t.valor/t.pedidos),"Por pedido"],["Taxa de atraso",rate(t),num(t.atrasos)+" entregas atrasadas"]]
    .map(([label,value,sub])=>'<article><p>'+label+'</p><b>'+value+'</b><p>'+sub+'</p></article>').join("");
  const peak=monthly.reduce((a,b)=>a[key]>b[key]?a:b);
  const describe=r=>month(r.id)+" · "+fmt(r[key]);
  $("#peak").textContent="Pico em "+describe(peak);
  $("#detail").textContent="Último mês · "+describe(monthly.at(-1));
  $("#chart").replaceChildren();
  monthly.forEach((r,i)=>{
    const b=document.createElement("button");
    b.style.height=Math.max(1,100*r[key]/(peak[key]||1))+"%";
    b.title=describe(r);
    b.setAttribute("aria-label",b.title);
    if(i%Math.ceil(monthly.length/5)===0)b.innerHTML="<small>"+month(r.id)+"</small>";
    b.onfocus=b.onmouseenter=b.onclick=()=>$("#detail").textContent=describe(r);
    $("#chart").append(b);
  });
  $("#rank").textContent=state.value?"Meses com mais vendas":"Estados com mais vendas";
  const ranked=state.value?[...monthly]:group(data,"uf");
  $("#bars").innerHTML=ranked.sort((a,b)=>b.valor-a.valor).slice(0,5).map(r=>{
    const share=t.valor?r.valor/t.valor:0;
    return '<div class="row"><span>'+(state.value?month(r.id):r.id)+'</span><span>'+pct(share)+'</span></div><progress aria-label="Participação" max="1" value="'+share+'"></progress>';
  }).join("");
  $("#log").textContent=num(t.atrasos)+" entregas após o dia prometido entre "+num(t.base)+" pedidos elegíveis. Excluídos por datas ausentes ou inconsistentes: "+num(t.pedidos-t.base)+".";
  $("tbody").innerHTML=monthly.map(r=>"<tr>"+[month(r.id),num(r.pedidos),money(r.valor),money(r.frete),num(r.base),num(r.atrasos),rate(r)].map(v=>"<td>"+v+"</td>").join("")+"</tr>").join("");
}
$("#download").onclick=()=>{
  const csv=["mes;pedidos;mercadorias_centavos;frete_centavos;elegiveis;atrasos",...monthly.map(r=>[r.id,r.pedidos,r.valor,r.frete,r.base,r.atrasos].join(";"))];
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([csv.join("\n")],{type:"text/csv"}));
  a.download="olist-"+(state.value||"BR")+"-"+(year.value||"total")+".csv";
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
async function init(){
  try{
    const res=await fetch("dados.json");
    if(!res.ok)throw Error();
    const {series,segmentos,fonte}=await res.json();
    if(fonte)$("footer").textContent="Fonte · "+fonte;
    rows=series;
    for(const y of [...new Set(rows.map(r=>r.mes.slice(0,4)))].sort())year.add(new Option(y,y));
    for(const uf of keys(rows,"uf"))state.add(new Option(uf,uf));
    year.onchange=state.onchange=metric.onchange=draw;
    draw();
    const total=segmentos.reduce((n,r)=>n+r.clientes,0);
    $("#groups").innerHTML=segmentos.map((r,i)=>"<article><h2>"+((r.recorrente??Boolean(i))?"Dois ou mais pedidos":"Pedido único")+"</h2><b>"+num(r.clientes)+" clientes</b><p>"+pct(r.clientes/total)+" da base</p><progress max='1' value='"+r.clientes/total+"'></progress><p>Gasto mediano · "+money(100*r.mediana)+"</p><p>Recência mediana · "+r.dias+" dias</p></article>").join("");
  }catch{
    $("#status").textContent=$("#groups").textContent="Falha ao carregar dados. Recarregue a página.";
  }
}
init();
for(const uf of "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" "))form.elements.uf.add(new Option(uf,uf,false,uf==="SP"));
const result=$("#result");
form.oninput=()=>result.textContent="Simule novamente para atualizar os riscos.";
form.onsubmit=async e=>{
  e.preventDefault();
  const f=Object.fromEntries(new FormData(form));
  if(f.due<f.time.slice(0,10)){result.textContent="A entrega deve ocorrer a partir do dia da aprovação.";return;}
  const body={mercadorias_centavos:Math.round(f.price*100),frete_centavos:Math.round(f.freight*100),uf:f.uf,aprovacao:f.time+":00",promessa:f.due};
  result.textContent="Calculando…";
  for(const el of form.elements)el.disabled=true;
  try{
    const res=await fetch("/v1/previsoes",{method:"POST",headers:{"Content-Type":"application/json",...(f.key?{"X-API-Key":f.key}:{})},body:JSON.stringify(body),signal:AbortSignal.timeout(10000)});
    if(res.status===401){result.textContent="Confira a chave da API.";return;}
    if(res.status===422){result.textContent="Confira valores e datas do pedido.";return;}
    if(!res.ok)throw Error();
    const r=await res.json();
    result.innerHTML="Atraso<b>"+pct(r.atraso_original)+"</b>Nota baixa<b>"+pct(r.nota_baixa_calibrada)+"</b>";
    result.append("Versão "+r.versao);
  }catch{result.textContent="API indisponível. Tente novamente.";}
  finally{for(const el of form.elements)el.disabled=false;}
};
