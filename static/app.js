let S=null;const $=s=>document.querySelector(s),f1=v=>v==null?"—":Number(v).toLocaleString("pt-BR",{maximumFractionDigits:1});
const cor=g=>({crítico:"var(--cr)",preocupante:"var(--pr)",atenção:"var(--at)"}[g]||"var(--ok)");
const go=p=>{document.querySelectorAll(".sec-page").forEach(e=>e.classList.toggle("on",e.id==p));document.querySelectorAll("nav a").forEach(a=>a.classList.toggle("on",a.dataset.p==p))};
document.querySelectorAll("nav a").forEach(a=>a.onclick=()=>go(a.dataset.p));
function chart(id,type,series,labels){const c=$(id),x=c.getContext("2d"),W=c.width=c.clientWidth*2,H=c.height=380;x.clearRect(0,0,W,H);x.font="22px sans-serif";x.fillStyle="#8b97a8";
 if(type=="ring"){const p=series[0]/100,cx=W/2,cy=H/2,r=130;x.lineWidth=34;x.strokeStyle="#26303f";x.beginPath();x.arc(cx,cy,r,0,7);x.stroke();x.strokeStyle="#3ecf6e";x.beginPath();x.arc(cx,cy,r,-1.57,-1.57+6.283*p);x.stroke();x.fillStyle="#e8edf3";x.font="bold 56px sans-serif";x.textAlign="center";x.fillText(Math.round(series[0])+"%",cx,cy+18);return}
 const all=series.flatMap(s=>s.v).filter(v=>v!=null),mx=Math.max(1,...all)*1.15,L=60,B=H-40,w=(W-L-10)/Math.max(1,labels.length);
 x.textAlign="right";x.fillText(f1(mx),L-6,26);x.fillText("0",L-6,B);x.textAlign="center";labels.forEach((l,i)=>x.fillText(l,L+w*(i+.5),H-10));
 series.forEach(s=>{x.strokeStyle=x.fillStyle=s.c;x.lineWidth=4;let pr=null;s.v.forEach((v,i)=>{if(v==null){pr=null;return}const px=L+w*(i+.5),py=B-(B-30)*v/mx;
  if(type=="bar"){x.globalAlpha=s.e?.35:1;x.fillRect(px-w*.3,py,w*.6,B-py);x.globalAlpha=1}else{if(pr){x.beginPath();x.moveTo(...pr);x.lineTo(px,py);x.stroke()}x.beginPath();x.arc(px,py,6,0,7);x.fill();pr=[px,py]}})});
 if(!all.length){x.fillStyle="#8b97a8";x.textAlign="center";x.fillText("Sem dados reais ainda",W/2,H/2)}}
const alerta=a=>`<div class="alert ${a.gravidade}" style="border-color:${cor(a.gravidade)}"><b>${a.categoria} — ${a.gravidade}</b>${a.motivo}<br><span class="mut">Sugestão: ${a.acao}</span></div>`;
function render(){const s=S;$("#hoje").textContent=s.hoje.split("-").reverse().join("/");
 const k=(t,v,sub,p,c)=>`<div class="card"><div class="mut">${t}</div><div class="big">${v}</div><div class="mut">${sub}</div>${p!=null?`<div class="bar"><i style="width:${Math.min(100,p)}%;background:${c}"></i></div>`:""}</div>`;
 const dc=d=>d==null?"var(--mut)":d<3?"var(--cr)":d<7?"var(--pr)":d<14?"var(--at)":"var(--ok)",ds=d=>d==null?"sem consumo registrado suficiente":f1(d)+" dias estimados";
 $("#kpis").innerHTML=k("ÁGUA",f1(s.agua)+" L",ds(s.dias.agua),s.dias.agua==null?null:s.dias.agua/30*100,dc(s.dias.agua))+k("ALIMENTOS",f1(s.alimento/1000)+" kg",ds(s.dias.alimento),s.dias.alimento==null?null:s.dias.alimento/30*100,dc(s.dias.alimento))+k("BATERIA",f1(s.bat.pct)+"%",`${f1(s.bat.atual/1000)} kWh / ${f1(s.bat.cap/1000)} kWh`,s.bat.pct,"var(--ok)")+k("HABITANTES",s.habitantes,"Autonomia energética: "+s.autonomia.texto);
 const d=s.series.datas,l=d.map(x=>x.slice(8)+"/"+x.slice(5,7)),se=s.series;
 chart("#c-agua","line",[{v:se.agua_est,c:"#3aa7f0"}],l);chart("#c-ali","bar",[{v:se.alimento_est,c:"#f5b82e"}],l);chart("#c-bat","ring",[s.bat.pct]);
 chart("#c-ger","line",[{v:se.geracao,c:"#f5b82e"},{v:se.energia,c:"#3aa7f0"}],l);chart("#c-um","line",[{v:se.umidade,c:"#3ecf6e"}],se.umidade.map((_,i)=>i+1));
 $("#al-dash").innerHTML=s.alertas.slice(0,3).map(alerta).join("")||'<div class="alert estável" style="border-color:var(--ok)">Nenhum alerta ativo.</div>';$("#al-all").innerHTML=s.alertas.map(alerta).join("")||'<p class="mut">Nenhum alerta ativo.</p>';
 $("#medias").innerHTML=`Média real de água: ${f1(s.media.agua)} L/dia · alimentos: ${f1(s.media.alimento)} g/dia. Dias sem registro aparecem como estimados (barras/pontos pela média real) e não entram na média.`;
 $("#aut").innerHTML=`Geração média: ${f1(s.media.geracao)} Wh/dia · consumo médio: ${f1(s.media.energia)} Wh/dia · <b>${s.autonomia.texto}</b>`;
 $("#sel-el").innerHTML=s.eletronicos.map(e=>`<option value="${e.id}">${e.nome}</option>`).join("");$("#tb-el").innerHTML="<tr><th>ID</th><th>Nome</th><th>Potência</th></tr>"+s.eletronicos.map(e=>`<tr><td>${e.id}</td><td>${e.nome}</td><td>${e.watts} W</td></tr>`).join("");
 const cats=[...new Set(s.historico.map(h=>h.categoria))],cs=$("#f-cat"),cv=cs.value;cs.innerHTML='<option value="">Todas</option>'+cats.map(c=>`<option>${c}</option>`).join("");cs.value=cv;hist()}
function hist(){const c=$("#f-cat").value,a=$("#f-de").value,b=$("#f-ate").value;let ult=S.historico.find(h=>h.desfazivel&&!h.desfeito);
 $("#tb-his").innerHTML="<tr><th>ID</th><th>Data/hora</th><th>Categoria</th><th>Operação</th><th>Quantidade</th><th>Descrição</th><th></th></tr>"+S.historico.filter(h=>(!c||h.categoria==c)&&(!a||h.ts.slice(0,10)>=a)&&(!b||h.ts.slice(0,10)<=b)).map(h=>`<tr style="${h.desfeito?"opacity:.5":""}"><td>${h.id}</td><td>${h.ts}</td><td>${h.categoria}</td><td>${h.operacao}</td><td>${h.qtd==null?"—":f1(h.qtd)+" "+(h.unidade||"")}</td><td>${h.descricao||""}</td><td>${ult&&ult.id==h.id?`<button class="sec" onclick="desfazer(${h.id})">Desfazer</button>`:""}</td></tr>`).join("")}
["#f-cat","#f-de","#f-ate"].forEach(i=>$(i).onchange=hist);
const erro=t=>{$("#msg").innerHTML=`<div class="err">${t}</div>`;setTimeout(()=>$("#msg").innerHTML="",6000)};
const conf=t=>new Promise(r=>{$("#dlg-t").textContent=t;$("#dlg").showModal();$("#dlg-s").onclick=()=>{$("#dlg").close();r(true)};$("#dlg-n").onclick=()=>{$("#dlg").close();r(false)}});
async function post(u,b){const r=await fetch(u,{method:"POST",body:JSON.stringify(b)}),j=await r.json();if(!r.ok){erro(j.erro);return false}S=j;render();return true}
async function desfazer(id){if(await conf("Desfazer a operação #"+id+"?"))post("/api/undo",{id})}
document.querySelectorAll("form[data-k]").forEach(f=>f.onsubmit=async e=>{e.preventDefault();const b={kind:f.dataset.k};new FormData(f).forEach((v,k)=>{if(v!=="")b[k]=v});
 for(const k of ["qtd","watts","horas"])if(b[k]!==undefined&&Number(b[k])<0)return erro("Valores negativos não são permitidos.");
 if(f.dataset.conf||["pessoas","bat_cap"].includes(b.kind)){if(!await conf("Confirmar esta operação?"))return}
 if(await post("/api/op",b))f.reset()});
fetch("/api/state").then(r=>r.json()).then(j=>{S=j;render()});
