"use strict";
const $ = id => document.getElementById(id);
const icons = {
  sliders:"M4 7h9m4 0h3M4 17h3m4 0h9M13 4v6M9 14v6",
  plus:"M12 5v14M5 12h14", arrow:"M12 20V4m-7 7 7-7 7 7",
  graph:"M9 6a3 3 0 1 0 6 0 3 3 0 1 0-6 0M2 18a3 3 0 1 0 6 0 3 3 0 1 0-6 0M16 18a3 3 0 1 0 6 0 3 3 0 1 0-6 0M10 9l-4 6m8-6 4 6M8 18h8",
  search:"M18 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 5 6",
  list:"M8 6h13M8 12h13M8 18h13M3 6h.5M3 12h.5M3 18h.5",
  expand:"M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5",
  fit:"M3 9h4V5m10 0v4h4M3 15h4v4m10 0v-4h4",
  trash:"M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
  chat:"M21 13a6 6 0 0 1-6 6H9l-6 3V9a6 6 0 0 1 6-6h6a6 6 0 0 1 6 6ZM8 9h8m-8 5h5",
  spark:"M10 3q0 9 8 9-8 0-8 9 0-9-8-9 8 0 8-9ZM19 2v6m-3-3h6",
  file:"M5 3h9l5 5v13H5ZM14 3v6h5M9 13h6m-6 4h4",
  cpu:"M5 5h14v14H5ZM9 9h6v6H9ZM9 2v3m6-3v3m-6 14v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3",
  upload:"M4 15v5h16v-5M12 15V3m-5 5 5-5 5 5",
  db:"M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0M4 6v12a8 3 0 1 0 16 0V6M4 12a8 3 0 1 0 16 0",
  next:"M5 12h14m-6-6 6 6-6 6"
};
function el(tag, text="", cls="") {
  const e=document.createElement(tag);e.className=cls;e.textContent=text;return e;
}
function svg(tag, attrs, text="") {
  const e=document.createElementNS("http://www.w3.org/2000/svg",tag);
  for (const [k,v] of Object.entries(attrs)) e.setAttribute(k,v);
  e.textContent=text;return e;
}
function icon(key){
  const e=svg("svg",{viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":1.8,"stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"});
  e.append(svg("path",{d:icons[key]}));return e;
}
document.querySelectorAll("[data-i]").forEach(e=>e.append(icon(e.dataset.i)));
function btn(text,fn,key) {
  const b=el("button",text);b.type="button";b.onclick=fn;
  if(key)b.prepend(icon(key));return b;
}
let notification;
function notify(text){
  const n=$("toast");(document.querySelector("dialog[open]")||document.body).append(n);
  n.hidden=false;n.textContent=text;clearTimeout(notification);notification=setTimeout(()=>n.hidden=true,4200);
}
async function api(action,body={}){
  const r=await fetch("/api/"+action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  const result=await r.json();if(!r.ok)throw Error(result.error||"请求失败");return result;
}
const example={documents:["operations.md"],relations:[
  ["星弧采集器","安装于","银杉机柜"],["银杉机柜","位于","白鹭机房"],["白鹭机房","隶属于","云岬园区"],["蓝湾服务站","保障","云岬园区"]
].map(triple=>({triple,sources:["operations.md"]}))};
let state, current="", graph=example, busy=false, selection="", files=[], messages=new Map();
const net=$("network"),palette=["#435cd6","#0c998c","#9165d9","#de8545","#4782c8"];
let scale=1,offset=[0,0],points=[],edges=[],drag,layer;
function transform(){
  layer?.setAttribute("transform","translate("+offset.join(" ")+") scale("+scale+")");
  $("zoom").textContent=Math.round(scale*100)+"%";
}
function zoom(factor){
  const next=Math.max(.25,Math.min(4,scale*factor));
  offset=offset.map(v=>v*next/scale);scale=next;transform();
}
function row(r) {
  const [a,p,b]=r.triple, line=el("p",a+"  →  "+p+"  →  "+b);
  line.append(el("small",r.sources.join("、")));return line;
}
function selectNode(name){
  selection=name;const d=$("detail");d.hidden=!name;
  if(name){
    const bar=el("div","","row");bar.append(el("b",name),btn("×",()=>selectNode("")));
    bar.lastChild.className="close";
    d.replaceChildren(bar,...graph.relations.filter(r=>r.triple[0]===name||r.triple[2]===name).map(row));
  }
  draw();
}
function draw(){
  if(!layer)return;
  const parts=[];
  for(const {a,b,r} of edges){
    const dx=b.x-a.x,dy=b.y-a.y,dist=Math.hypot(dx,dy)||1;
    const near=!selection||selection===a.name||selection===b.name;
    const g=svg("g",{class:"edge",opacity:near?1:.22});
    g.append(svg("path",{d:"M"+a.x+" "+a.y+" L"+(b.x-dx*32/dist)+" "+(b.y-dy*32/dist),
      stroke:near&&selection?"#5069d5":"#98aaca","stroke-width":1.6,"marker-end":"url(#end)"}));
    const t=svg("text",{x:(a.x+b.x)/2,y:(a.y+b.y)/2-6,"text-anchor":"middle"},r.triple[1]);g.append(t);parts.push(g);
  }
  for(const node of points){
    const {x,y,name,color}=node, active=name===selection;
    const g=svg("g",{class:"node",transform:"translate("+x+" "+y+")",tabindex:"0",role:"button","aria-label":name});
    g.append(svg("title",{},name),svg("circle",{r:active?38:33,fill:color,opacity:active?.25:.12,class:"halo"}),
      svg("circle",{r:26,fill:color,stroke:"#fff","stroke-width":3}),
      svg("path",{d:icons[node.glyph],transform:"translate(-12 -12)",stroke:"white",fill:"none","stroke-width":1.8,"stroke-linejoin":"round","stroke-linecap":"round"}),
      svg("text",{y:49,"text-anchor":"middle"},name.length>14?name.slice(0,13)+"…":name));
    g.addEventListener("pointerdown",e=>startDrag(e,node));
    g.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();selectNode(name)}};
    parts.push(g);
  }
  layer.replaceChildren(...parts);
}
function layout(){
  const names=[...new Set(graph.relations.flatMap(r=>[r.triple[0],r.triple[2]]))];
  const query=$("search").value.trim().toLowerCase();
  const hit=names.find(n=>n.toLowerCase().includes(query));
  const pool=query&&hit?[hit,...graph.relations.filter(r=>[r.triple[0],r.triple[2]].includes(hit)).flatMap(r=>[r.triple[0],r.triple[2]]),...names]:names;
  const visible=[...new Set(pool)].slice(0,60), n=visible.length;
  const W=net.clientWidth||600,H=net.clientHeight||520;
  const width=Math.max(W,460), height=Math.max(H,440);
  net.setAttribute("viewBox",[-width/2,-height/2,width,height].join(" "));
  const sample=[[-.28,-.26],[.13,-.29],[-.025,-.015],[-.25,.235],[.255,.25]];
  points=visible.map((name,i)=>{
    const angle=2*Math.PI*i/n-Math.PI*.82;
    const [x,y]=!current?sample[i]:n===3?[[0,-.24],[-.25,.18],[.25,.18]][i]:
      n===2?[[.23,.1],[-.23,-.1]][i]:[.30*Math.cos(angle),.30*Math.sin(angle)];
    return {name,x:x*width,y:y*height,color:palette[i%5],glyph:["graph","db","cpu","file","spark"][i%5]};
  });
  const byName=new Map(points.map(p=>[p.name,p]));
  edges=graph.relations.map(r=>({a:byName.get(r.triple[0]),b:byName.get(r.triple[2]),r})).filter(e=>e.a&&e.b);
  if(n>5){
    points.forEach((p,i)=>{p.x=Math.cos(i*2.4)*85*Math.sqrt(i);p.y=Math.sin(i*2.4)*85*Math.sqrt(i)});
    for(let k=0;k<90;k++){
      for(let i=0;i<n;i++) for(let j=i+1;j<n;j++){
        const a=points[i],b=points[j],dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy)||1;
        if(d<140){const f=(140-d)*.13/d;a.x-=f*dx;a.y-=f*dy;b.x+=f*dx;b.y+=f*dy}
      }
      for(const {a,b} of edges){
        const dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy)||1,f=(d-165)*.04/d;
        a.x+=f*dx;a.y+=f*dy;b.x-=f*dx;b.y-=f*dy;
      }
    }
  }
  scale=Math.min(1,...points.flatMap(p=>[width/(2*Math.abs(p.x)+170),height/(2*Math.abs(p.y)+210)]));
  offset=[0,0];selection="";$("detail").hidden=true;
  $("stats").textContent=names.length+" 个实体  ·  "+graph.relations.length+" 条关系";
  $("tip").textContent=!n?"未抽取到关系，仍可使用文档问答":query&&!hit?"没有匹配的实体":names.length>60?"仅显示 60 个实体，可搜索定位":!current?"示例预览 · 设备运维":"";
  const marker=svg("marker",{id:"end",markerWidth:8,markerHeight:8,refX:7,refY:4,orient:"auto"});
  marker.append(svg("path",{d:"M0 0 L8 4 L0 8 Z",fill:"#8da0bf"}));
  layer=svg("g",{});net.replaceChildren(marker,layer);
  if(query&&hit){selection=hit;scale=1;const p=byName.get(hit);offset=[-p.x,-p.y]}
  transform();draw();
}
function coords(e){return new DOMPoint(e.clientX,e.clientY).matrixTransform(net.getScreenCTM().inverse())}
function startDrag(e,node){
  e.stopPropagation();net.setPointerCapture(e.pointerId);drag={node,pos:coords(e),moved:false};
}
net.onpointerdown=e=>startDrag(e,null);
net.onpointermove=e=>{
  if(!drag)return;
  const p=coords(e),dx=p.x-drag.pos.x,dy=p.y-drag.pos.y;
  if(!drag.moved&&Math.abs(dx)+Math.abs(dy)<3)return;
  drag.moved=true;drag.pos=p;
  if(drag.node){drag.node.x+=dx/scale;drag.node.y+=dy/scale;draw()}
  else{offset[0]+=dx;offset[1]+=dy;transform()}
};
net.onpointerup=()=>{if(drag&&!drag.moved)selectNode(drag.node?.name||"");drag=null};
net.onpointercancel=()=>drag=null;
net.addEventListener("wheel",e=>{e.preventDefault();zoom(e.deltaY>0?.88:1.12)},{passive:false});
$("plus").onclick=()=>zoom(1.2);$("minus").onclick=()=>zoom(1/1.2);
$("fit").onclick=()=>{$("search").value="";layout()};
$("search").oninput=layout;
$("expand").onclick=()=>document.querySelector(".canvas").classList.toggle("expanded");
$("list").onclick=()=>{$("rows").replaceChildren(...graph.relations.map(row));if(!graph.relations.length)$("rows").textContent="暂无关系";$("relations").showModal()};
new ResizeObserver(layout).observe(net);

function controls(){
  $("create").disabled=busy||!state;
  $("send").disabled=$("query").disabled=busy||!current;
  $("scope").textContent=current||"示例预览";
  $("current").textContent=state?.config.chat||"—";
  $("libraries").replaceChildren(...(state?.collections.length?state.collections:[""]).map(key=>{
    const b=btn(key||"设备运维 · 示例",()=>choose(key),"db");
    b.disabled=busy;b.classList.toggle("active",key===current);return b;
  }));
  $("count").textContent=state?.collections.length||0;
}
function suggestion(text){
  const button=btn(text,()=>{$("query").value=text;$("query").focus()});
  button.append(icon("next"));return button;
}
function conversation(){
  const box=$("messages"), history=messages.get(current)||[];
  box.replaceChildren();
  if(!history.length){
    const intro=el("div","","welcome"),i=el("i");i.append(icon("spark"));
    intro.append(i,el("h2",current?"想了解什么？":"从一份文档开始"),el("p",current?"根据当前知识库检索关系和原文。可以试试下面的问题。":"正在展示示例图谱。上传你的文档后，就可以在这里提问并查看检索来源。"));
    box.append(intro);
    if(!current)box.append(btn("上传文档并构建",()=>$("create").click(),"upload"));
    else {
      if(current==="harbor" && graph.documents.some(s=>s.startsWith("arrival.md · "))
         && graph.documents.some(s=>s.startsWith("harbor.md · "))){
        intro.querySelector("h2").textContent="试试跨文档问答";
        intro.querySelector("p").textContent="示例库包含靠泊登记和港区名录。点击问题，再发送，看看两份文件如何关联。";
        box.append(suggestion("星澜号停靠的码头位于哪个港区？"));
      }
      for(const {triple:[a,,b]} of graph.relations.slice(0,3)){
        box.append(suggestion("“"+a+"”与“"+b+"”有什么关系？"));
      }
    }
  }
  for(const item of history){
    box.append(el("div",item.question,"bubble mine"));
    const answer=el("div",item.message||item.answer?.replace(/<reference id="chunk:0_(\d+)"><\/reference>/g,(_,i)=>"["+(+i+1)+"]").replaceAll("**","")||"正在检索并生成回答…","bubble");
    if(item.sources){
      const refs=el("div","","evidence");
      refs.append(el("b","检索来源 · "+item.sources.length));
      item.sources.forEach((s,i)=>refs.append(el("div","["+(i+1)+"] "+s)));
      for(const edge of item.edges||[])refs.append(el("div",edge.join(" → ")));
      refs.append(el("small",item.route+" · "+item.seconds+" 秒"));answer.append(refs);
    }
    box.append(answer);
  }
  box.scrollTop=box.scrollHeight;
}
async function choose(key,summary){
  busy=true;controls();
  try{
    const data=summary||(key?await api("inspect",{key}):example);
    graph=data;current=key;$("search").value=$("query").value="";
    const names=[...new Set(data.documents.map(s=>s.split(" · ")[0]))];
    $("fileCount").textContent=names.length;
    $("sources").replaceChildren(...names.map(name=>{
      const d=el("div",name,"file");d.prepend(icon("file"));return d;
    }));
    layout();conversation();
  }catch(e){notify(e.message)}
  finally{busy=false;controls()}
}
const phases={upload:"接收文件",parse:"解析文档",project:"创建项目",extract:"抽取关系",embed:"生成向量",write:"写入图谱",index:"构建索引",ask:"检索与生成",done:"已完成"};
async function follow(job){
  busy=job.status==="running";controls();
  $("build").hidden=false;
  $("phase").textContent=job.key+"\n"+(job.status==="error"?"任务失败":phases[job.stage]);
  const bar=document.querySelector("progress");
  if(job.status==="done")bar.value=100;
  else if(job.message)bar.value=0;
  else if(job.total)bar.value=100*job.done/job.total;
  else bar.removeAttribute("value");
  $("elapsed").textContent=job.message||((busy&&job.total?job.done+" / "+job.total+" · ":"")+Math.max(0,Math.floor((job.finished||Date.now()/1000)-job.started))+" 秒");
  if(job.action==="ask"){
    const list=messages.get(job.key)||[];
    const item={id:job.id,question:job.question,message:job.message,...job.result};
    if(list.at(-1)?.id!==job.id)list.push(item);else list[list.length-1]=item;
    messages.set(job.key,list);if(current===job.key)conversation();
  }
  if(busy)setTimeout(poll,850);
  else if(job.message)notify(job.message);
  else if(job.action==="import")await choose(job.key,job.result);
}
async function poll(){
  try{state=await api("state");await follow(state.job)}
  catch(e){notify("连接中断，请刷新页面检查任务状态。")}
}
for(const b of document.querySelectorAll(".close"))b.onclick=()=>b.closest("dialog").close();
$("clear").onclick=()=>{if(!busy){messages.delete(current);conversation()}};
$("question").onsubmit=async e=>{
  e.preventDefault();const question=$("query").value.trim();if(!question||busy||!current)return;
  busy=true;controls();
  try{const job=await api("ask",{key:current,question});$("query").value="";await follow(job)}
  catch(e){busy=false;controls();notify(e.message)}
};
$("query").onkeydown=e=>{
  if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();$("question").requestSubmit()}
};
function pending(){
  $("pending").replaceChildren(...files.map((f,i)=>{
    const line=el("div",f.name,"row");
    line.append(btn("移除",()=>{files.splice(i,1);pending()}));return line;
  }));
  const size=files.reduce((sum,f)=>sum+f.size,0)/1048576;
  $("size").textContent=files.length+" 个文件 · "+size.toFixed(2)+" MiB";
  $("start").disabled=!files.length||files.length>32||size>48||files.some(f=>!f.size||f.size>16777216)||new Set(files.map(f=>f.name)).size!==files.length;
  $("limits").textContent="最多 32 个非空文件，名称不能重复。单个 ≤ 16 MiB，合计 ≤ 48 MiB。";
}
$("create").onclick=()=>{files=[];$("uploadForm").reset();pending();$("upload").showModal()};
$("files").onchange=e=>{files.push(...e.target.files);e.target.value="";pending()};
$("drop").ondragover=e=>e.preventDefault();
$("drop").ondrop=e=>{e.preventDefault();files.push(...e.dataTransfer.files);pending()};
function encode(file){
  return new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve({name:file.name,data:reader.result.split(",")[1]});
    reader.onerror=()=>reject(Error("文件读取失败"));reader.readAsDataURL(file);
  });
}
$("uploadForm").onsubmit=async e=>{
  e.preventDefault();if(busy||$("start").disabled)return;
  busy=true;controls();$("start").disabled=true;
  try{
    const job=await api("import",{key:$("key").value,files:await Promise.all(files.map(encode))});
    $("upload").close();files=[];await follow(job);
  }catch(e){busy=false;controls();pending();notify(e.message)}
};
$("settings").onclick=()=>{
  if(!state)return;
  $("chatModel").replaceChildren(...state.chats.map(m=>new Option(m,m)));
  $("chatModel").value=state.config.chat;
  $("hops").replaceChildren(...Array.from({length:8},(_,i)=>new Option(i+1+" 跳",i+1)));
  $("hops").value=state.config.hops;
  $("embedding").value=state.embedding;
  $("degree").value=$("temperature").value=state.config.temperature;
  $("ocr").textContent=state.ocr?"本地 OCR 已安装":"本地 OCR 未安装";
  $("model").showModal();
  $("residency").textContent="正在读取推理设备…";
  const describe=(devices,name)=>{
    const row=devices[name];
    if(!row?.device)return "未加载或状态未知";
    return row.device==="gpu" ? "GPU · 显存 "+row.mib+" MiB" : "CPU";
  };
  const showDevices=devices=>{
    $("chatModel").onchange=()=>{
      $("residency").textContent="对话："+describe(devices,$("chatModel").value)+
        "　向量："+describe(devices,state.embedding);
    };
    $("chatModel").onchange();
  };
  api("device").then(showDevices).catch(()=>showDevices({}));
};
$("temperature").oninput=e=>$("degree").value=e.target.value;
$("modelForm").onsubmit=async e=>{
  e.preventDefault();
  try{
    state.config=await api("config",{chat:$("chatModel").value,hops:+$("hops").value,temperature:+$("temperature").value});
    $("model").close();controls();notify("已保存模型配置");
  }catch(e){notify(e.message)}
};
async function init(){
  controls();
  try{
    state=await api("state");$("status").textContent="本地已连接";$("status").className="online";
    const job=state.job;
    const key=state.collections.includes(job.key)?job.key:state.collections[0]||"";
    if(job.action!=="import"||job.status!=="done")await choose(key);
    if(job.id)await follow(job);
  }catch(e){$("status").textContent="连接失败";notify(e.message)}
}
init();
