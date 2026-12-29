const $=i=>document.getElementById(i),esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
let P={mods:[]},tab=0,off=0,sel,cur='',packs=[],file='',files=[],src='all',visible=[];const checked=new Set();let noted='';const timers={};
function grow(on){for(const i of ['right','cfgright','histright','cfright'])$(i).classList.remove('big');if(on)$('notes').parentElement.classList.add('big');$('grow').textContent=on?'Collapse':'Expand'}const icons={};
const say=t=>{const dir=String(t).match(/place these files in (.+?) and re-run/);
 $('status').innerHTML=esc(t).replace(/https?:\/\/[^\s<&]+/g,u=>`<a href="${u}" target="_blank" rel="noreferrer">${u}</a>`);
 if(dir){const b=document.createElement('button');b.textContent='Copy import folder path';b.onclick=()=>navigator.clipboard.writeText(dir[1]);$('status').append('\n',b,' Then try again.')}
 if($('dlg').open)$('err').textContent=t;};
async function get(u,o){const r=await fetch(u,o),j=await r.json();if(!r.ok)throw Error(j.error||'Request failed: '+r.status);return j}
const run=f=>async e=>{try{await f(e)}catch(x){say(x.message)}};
async function act(a,more){say('Working…');document.body.inert=true;
 try{const j=await get('/do',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({a,pack:cur,...more})});
  if(a==='create'){$('dlg').close();openPack(more.pack)}await load();say(j.msg)}finally{document.body.inert=false}}
const face=p=>p.icon?`<img src="${esc(p.icon)}" alt="">`:esc(p.name[0].toUpperCase());
let grid=false;try{grid=localStorage.getItem('view')==='grid'}catch(e){}
function drawCards(){const q=$('pq').value.toLowerCase(),shown=packs.filter(p=>(p.name+' '+p.desc).toLowerCase().includes(q));
 $('cards').className=grid?'grid':'';$('vgrid').className=grid?'on':'';$('vlist').className=grid?'':'on';
 $('cards').innerHTML=shown.map(p=>`<div class="card" data-pack="${esc(p.name)}"><button class="pic" data-icon="1" title="Change icon" aria-label="Change icon">${face(p)}</button><div class="cmain"><div class="title"><b>${esc(p.name)}</b><span class="pair"><button class="mini" data-menu="1" title="Rename/Edit Description" aria-label="Rename/Edit Description"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M11 4H4v16h16v-7M17 3l4 4-9 9H8v-4z"/></svg></button><button class="mini" data-note="1" title="Notes" aria-label="Notes"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 3h13v18H6zM6 3v18M3 7h5M3 12h5M3 17h5M10 8h6"/></svg></button></span></div><small>Minecraft ${esc(p.mc)}, ${esc(p.loader)} ${esc(p.ver)}, ${p.mods.filter(m=>m.type==='mod').length} mods</small><p>${esc(p.desc)}</p></div><div class="acts"><button class="go" data-exp="1"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path d="M12 15V3M7 8l5-5 5 5M4 14v7h16v-7"/></svg> Export</button><button class="danger" data-delp="1">Delete</button></div></div>`).join('')||(packs.length?'No packs match.':'No packs yet. Create one to start.')}
const logo=k=>k==='all'?'':`<span class="site ${k}"><img src="https://${k==='modrinth'?'modrinth.com':'www.curseforge.com'}/favicon.ico" alt="" referrerpolicy="no-referrer" onerror="this.remove()"></span>`;
const picked=new Set();let kind='mod',only='mod';
const KINDS={mod:'Mods',datapack:'Data packs',resourcepack:'Resource packs',shader:'Shaders'};
const loadersFor=k=>encodeURIComponent(JSON.stringify(k==='mod'?[P.loader]:k==='datapack'?['datapack']:k==='resourcepack'?['minecraft']:['iris','optifine','canvas','vanilla']));
async function needs(k){const want={datapack:['paxi','Data packs need a loader mod to apply to every world. Add Paxi?'],shader:['iris','Shaders need a shader loader. Add Iris (and Sodium)?']}[k];
 if(want&&!P.mods.some(m=>m.key===want[0])&&confirm(want[1]))await act('add',{id:want[0]})}let bsrc='modrinth';try{bsrc=localStorage.getItem('bsrc')||bsrc}catch(e){}
const vers=()=>picked.size?[...picked]:[P.mc];
const newest=v=>{const own=v.filter(x=>x.game_versions.includes(P.mc)),a=own.length?own:v;return a.find(x=>x.version_type==='release')||a[0]};
const fits=x=>x.game_versions.includes(P.mc)||confirm(`This build does not list ${P.mc}. It may crash or fail to load. Add it anyway?`);
async function addMod(id){const v=await get(`/api/project/${id}/version?loaders=${loadersFor(kind)}&game_versions=${encodeURIComponent(JSON.stringify(vers()))}`),best=newest(v);
 if(!best)throw Error('No matching build found.');if(fits(best)){await act('add',{id,vid:best.id,type:kind});await needs(kind)}}
function drawVersions(){$('mconly').textContent='Only '+P.mc;
 $('mclist').innerHTML=[...$('mc').options].map(o=>`<label><input type="checkbox" value="${esc(o.value)}" ${vers().includes(o.value)?'checked':''}> ${esc(o.value)}</label>`).join('')}
async function load(){const s=await get('/packs');packs=s.packs;
 P=packs.find(p=>p.name===cur)||{mods:[]};
 drawCards();
 $('t2').textContent='Installed';await view();if(sel&&cur)await show(sel)}
function openPack(name){try{localStorage.setItem('lastpack',name)}catch(e){}cur=name;sel=null;tab=2;$('q').value='';for(const b of document.querySelectorAll('#work .x button'))b.style.visibility='hidden';src='all';only='mod';kind='mod';$('cfhits').textContent='';$('cfq').value='';picked.clear();checked.clear();file='';$('text').value='';$('cfgpath').value='';$('cfgq').value='';$('cfgname').textContent='Choose a file.';$('cftext').value='';$('detail').textContent='Click a mod to see its details.';$('list').textContent=''}
async function view(){const p=packs.find(x=>x.name===cur);
 $('head').hidden=tab===0;$('current').textContent=p?p.name:'';$('picon').innerHTML=p?face(p):'';$('pdesc').textContent=p?p.desc:'';$('menu').hidden=true;$('sub').textContent=p?`Minecraft ${p.mc} · ${({neoforge:'NeoForge',forge:'Forge',fabric:'Fabric'})[p.loader]} ${p.ver}`:'';
 for(const n of [1,2,3,4])$('t'+n).className=n===tab?'on':'';
 const onCf=tab===1&&bsrc==='curseforge';
 $('cfg').hidden=tab!==3;$('mods').hidden=tab>2||onCf;$('hist').hidden=tab!==4;
 $('home').hidden=tab!==0;$('work').hidden=tab===0;$('cfbar').hidden=!onCf;$('types').hidden=tab!==1&&tab!==2;
 const chosen=tab===1?kind:only;
 $('types').innerHTML=Object.entries(KINDS).map(([k,l])=>`<button data-kind="${k}" class="${k===chosen?'on':''}">${l}${tab===2?` (${P.mods.filter(m=>m.type===k).length})`:''}</button>`).join('');$('srcbar').hidden=tab!==1;
 $('srcbar').innerHTML=['modrinth','curseforge'].map(k=>`<button data-bsrc="${k}" class="${k===bsrc?'on':''}">${logo(k)}${k==='modrinth'?'Modrinth':'CurseForge'}</button>`).join('');
 if(p)$('cfopen').href='https://www.curseforge.com/minecraft/search?class=mc-mods&version='+encodeURIComponent(p.mc)+'&gameFlavorsIds='+({forge:1,fabric:4,neoforge:6})[p.loader];$('tools').hidden=tab!==2;$('mcbtn').hidden=tab!==1;$('mcmenu').hidden=true;$('bulk').hidden=tab!==2;
 $(tab===3?'cfgright':tab===4?'histright':onCf?'cfright':'right').prepend($('notes'));
 if(noted!==cur){noted=cur;$('ntext').value=P.notes||'';$('saved').textContent='';$('notes').hidden=true;grow(false)}
 if(tab===4)await loadHist();else if(tab===3)await loadCfg();else if(tab&&!onCf)await list()}
async function list(more){
 if(tab===2){$('more').hidden=true;const need=P.mods.filter(m=>m.id&&!(m.id in icons)).map(m=>m.id);
  for(let i=0;i<need.length;i+=100){try{for(const p of await get('/api/projects?ids='+encodeURIComponent(JSON.stringify(need.slice(i,i+100)))))icons[p.id]=p.icon_url}catch(e){}}
  if(tab!==2)return;const q=$('q').value.toLowerCase();
  const base=P.mods.filter(m=>m.type===only),nc=base.filter(m=>m.cf).length;
  $('filters').innerHTML=[['all','All',base.length],['modrinth','Modrinth',base.length-nc],['curseforge','CurseForge',nc]].map(([k,l,n])=>`<button data-src="${k}" class="${k===src?'on':''}">${logo(k)}${l} (${n})</button>`).join('');
  const norm=s=>s.toLowerCase().replace(/\(.*?\)|\[.*?\]|\b(neoforge|forge|fabric)\b/g,'').replace(/[^a-z0-9]/g,''),groups={};
  for(const m of P.mods)(groups[norm(m.name)]||=[]).push(m);
  $('dupes').innerHTML=Object.values(groups).filter(g=>g.length>1).map(g=>`<p style="color:#f0866a">Possible duplicate: ${g.map(m=>esc(m.name)+(m.cf?' (CurseForge)':' (Modrinth)')).join(' and ')}. Remove one before exporting.</p>`).join('');
  visible=P.mods.filter(m=>m.name.toLowerCase().includes(q)&&(src==='all'||(src==='curseforge')===m.cf)&&m.type===only);
  for(const k of checked)if(!P.mods.some(m=>m.key===k))checked.delete(k);
  $('list').innerHTML=visible.map(m=>`<div class="mod ${m.cf?'cf':'mr'}" data-key="${esc(m.key)}"><input type="checkbox" data-check="${esc(m.key)}" aria-label="Select ${esc(m.name)}" ${checked.has(m.key)?'checked':''}>${icons[m.id]?`<img src="${esc(icons[m.id])}" alt="">`:`<span class="ph">${esc(m.name[0])}</span>`}<div><b>${esc(m.name)}</b><br><small>${esc(m.file)} ${m.cf?'(CurseForge)':''} ${m.pin?'(pinned)':''} ${esc(m.note.tag)}</small></div><button class="danger" data-del="${esc(m.key)}">Remove</button></div>`).join('');bulk();mark();return}
 if(!P.loader){$('list').innerHTML='Create a pack to start browsing.';return}
 off=more?off+30:0;const f=[['project_type:'+kind],...(kind==='mod'?[['categories:'+P.loader]]:[]),vers().map(v=>'versions:'+v)];
 const d=await get(`/api/search?limit=30&offset=${off}&query=${encodeURIComponent($('q').value)}&facets=${encodeURIComponent(JSON.stringify(f))}`);
 const h=d.hits.map(m=>`<div class="mod" data-id="${m.project_id}"><img src="${esc(m.icon_url)}" alt=""><div><b>${esc(m.title)}</b><br><small>${esc(m.description)}</small>${m.versions.includes(P.mc)?'':`<br><small class="off">No ${esc(P.mc)} build</small>`}</div>${P.mods.some(x=>x.id===m.project_id)?`<button class="added" aria-label="Remove from pack" data-del="${esc(P.mods.find(x=>x.id===m.project_id).key)}"></button>`:`<button data-add="${m.project_id}">Add</button>`}</div>`).join('');
 more?$('list').insertAdjacentHTML('beforeend',h):$('list').innerHTML=h;$('more').hidden=false;mark()}
function bulk(){$('bclr').style.visibility=$('bulk').style.visibility=checked.size?'visible':'hidden';$('num').textContent=checked.size?checked.size+' selected':'';
 const n=visible.filter(m=>checked.has(m.key)).length;$('all').checked=n>0&&n===visible.length;$('all').indeterminate=n>0&&n<visible.length}
const same=(a,b)=>a&&(a.key&&b.key?a.key===b.key:(a.id||P.mods.find(m=>m.key===a.key)?.id)===(b.id||P.mods.find(m=>m.key===b.key)?.id));
function mark(){for(const r of $('list').querySelectorAll('.mod'))r.classList.toggle('picked',!!same(sel,r.dataset))}
function unpick(){sel=null;$('detail').textContent='Click a mod to see its details.';mark()}
let hooked=false;
function md(text){if(!window.marked||!window.DOMPurify)return`<pre>${esc(text)}</pre>`;
 if(!hooked){hooked=true;DOMPurify.addHook('afterSanitizeAttributes',n=>{if(n.tagName==='A'){n.setAttribute('target','_blank');n.setAttribute('rel','noreferrer')}})}
 const html=marked.parse(text).replace(/<iframe[^>]*src="(https:[^"]+)"[^>]*>(\s*<\/iframe>)?/gi,'<a href="$1">Watch video</a>');
 return DOMPurify.sanitize(html,{FORBID_TAGS:['style','form','input','button','select','textarea','dialog'],FORBID_ATTR:['id','name','class','style'],ALLOW_DATA_ATTR:false})}
async function show(s){if(sel!==s&&!same(sel,s))grow(false);sel=s;
 const m=P.mods.find(x=>s.key?x.key===s.key:x.id===s.id),id=s.id||m?.id;
 if(!id&&!m){$('detail').textContent='';return}
 const p=id?await get('/api/project/'+id):null;if(sel!==s)return;
 $('detail').innerHTML=`${p?`<img src="${esc(p.icon_url)}" alt="" width="64">`:''}<h2>${esc(p?p.title:m.name)}</h2>${p?`<a href="https://modrinth.com/mod/${esc(p.slug)}" target="_blank" rel="noreferrer">Open on Modrinth</a>`:''}<p>${esc(p?p.description:'CurseForge mod. Details are not available here.')}</p>
 ${m?`<button id="pin">${m.pin?'Unpin':'Pin'}</button><button id="one">Update</button><button id="del" class="danger">Remove</button><br><label>Runs on <select id="side">${["both","client","server"].map(x=>`<option ${x===m.side?'selected':''}>${x}</option>`).join('')}</select></label> <select id="tag">${['','maybe','tested','crashes'].map(t=>`<option ${t===(m.note.tag||'')?'selected':''}>${t}</option>`).join('')}</select><input id="note" placeholder="Note" value="${esc(m.note.note)}"><button id="savenote">Save note</button>`:`<button id="add">Add to pack</button>`}
 ${p?`<p><select id="vers"><option>Loading versions…</option></select> <button id="change" hidden>Change version</button></p><div class="md">${md(p.body)}</div>`:''}`;
 const on=(i,f)=>{if($(i))$(i).onclick=run(f)};
 on('add',()=>act('add',{id}));on('pin',()=>act(m.pin?'unpin':'pin',{key:m.key}));on('one',()=>act('update',{key:m.key}));on('del',()=>act('remove',{key:m.key}));
 if($('side'))$('side').onchange=run(()=>act('side',{key:m.key,side:$('side').value}));
 on('savenote',()=>act('note',{key:m.key,tag:$('tag').value,note:$('note').value}));
 if(p){if($('add'))$('add').disabled=true;
  const v=await get(`/api/project/${id}/version?loaders=${loadersFor(m?.type||kind)}&game_versions=${encodeURIComponent(JSON.stringify(tab===1?vers():[P.mc]))}`);
  if(m?.vid&&!v.some(x=>x.id===m.vid))v.unshift(await get('/api/version/'+m.vid));if(sel!==s)return;
  const best=newest(v),start=m?m.vid:best?.id,e=$('vers');
  e.innerHTML=v.map(x=>`<option value="${x.id}">${esc(x.version_number)} (${x.version_type}${x===best?', latest':''})</option>`).join('')||'<option value="">No matching versions</option>';
  if(start&&v.some(x=>x.id===start))e.value=start;
  let box=$('supported');if(!box){box=document.createElement('div');box.id='supported';box.className='supported';e.parentElement.after(box)}
  const sup=()=>{box.textContent='Supports: '+(v.find(x=>x.id===e.value)?.game_versions.join(', ')||'unknown')};sup();
  if($('add')){$('add').disabled=!v.length;$('add').onclick=run(()=>{if(fits(v.find(x=>x.id===e.value)))return act('add',{id,vid:e.value,type:m?.type||kind}).then(()=>needs(m?.type||kind))})}
  e.onchange=()=>{sup();if(m)$('change').hidden=e.value===m.vid};
  on('change',()=>{if(!m.pin||confirm('This mod is pinned. Change its version and keep it pinned?')){if(fits(v.find(x=>x.id===e.value)))return act('add',{id,vid:e.value})}})}}
$('list').onclick=run(async e=>{const a=e.target.dataset.add,d=e.target.dataset.del,r=e.target.closest('.mod');
 if(a)await addMod(a);else if(d)await act('remove',{key:d});else if(e.target.dataset.check){const k=e.target.dataset.check;e.target.checked?checked.add(k):checked.delete(k);bulk()}
 else if(r){if(same(sel,r.dataset))unpick();else{const p=show({...r.dataset});mark();await p}}});
document.onkeydown=e=>{if(e.key!=='Escape')return;if(!$('menu').hidden||!$('mcmenu').hidden)$('menu').hidden=$('mcmenu').hidden=true;else if(!document.querySelector('dialog[open]'))unpick()};
$('all').onchange=run(async()=>{for(const m of visible)$('all').checked?checked.add(m.key):checked.delete(m.key);await list()});
$('notebtn').onclick=()=>{$('notes').hidden=!$('notes').hidden;grow(false);if(!$('notes').hidden)$('ntext').focus()};
$('grow').onclick=()=>grow($('grow').textContent==='Expand');
$('ntext').oninput=()=>{const pack=cur,text=$('ntext').value,p=packs.find(x=>x.name===pack);if(p)p.notes=text;$('saved').textContent='Saving…';
 clearTimeout(timers[pack]);timers[pack]=setTimeout(run(async()=>{await post('packnote',{pack,text});if(pack===cur)$('saved').textContent='Saved'}),600)};
$('bclr').onclick=run(async()=>{checked.clear();await list()});
$('bup').onclick=run(()=>act('updatemany',{keys:[...checked]}));
$('brm').onclick=run(async()=>{const gone=P.mods.filter(m=>checked.has(m.key)),kept=P.mods.filter(m=>!checked.has(m.key)&&m.vid);let warn='';
 try{if(kept.length){const vs=await get('/api/versions?ids='+encodeURIComponent(JSON.stringify(kept.map(m=>m.vid))));
  for(const v of vs)for(const d of v.dependencies){const g=gone.find(m=>m.id===d.project_id);if(g&&d.dependency_type==='required')warn+=`\n${kept.find(m=>m.vid===v.id).name} needs ${g.name}`}}}catch(e){warn='\nCould not check dependencies.'}
 if(confirm(`Remove ${gone.length} mods?\n${gone.map(m=>m.name).join('\n')}${warn?'\n\nWarning:'+warn:''}`))await act('removemany',{keys:gone.map(m=>m.key)})});
const go=n=>run(async()=>{tab=n;say('');await view()});
for(const n of [0,1,2,3,4])$('t'+n).onclick=go(n);$('more').onclick=run(()=>list(true));
let t;$('q').oninput=()=>{clearTimeout(t);t=setTimeout(run(()=>list()),350)};
async function rename(name){const to=prompt('Rename pack',name)?.trim();if(!to||to===name)return;
 const here=cur===name&&tab;const msg=await post('rename',{pack:name,new:to});
 try{const f=localStorage.getItem('fmt:'+name);if(f)localStorage.setItem('fmt:'+to,f)}catch(e){}
 if(here){cur=noted=to}await load();say(msg)}
let menuFor='';
function showMenu(at,name){menuFor=name;const m=$('menu'),r=at.getBoundingClientRect();m.hidden=false;m.style.left=r.left+scrollX+'px';m.style.top=r.bottom+scrollY+4+'px'}
$('ren').onclick=()=>showMenu($('ren'),cur);
$('mren').onclick=run(async()=>{$('menu').hidden=true;await rename(menuFor)});
$('mdesc').onclick=run(async()=>{$('menu').hidden=true;$('etext').value=packs.find(p=>p.name===menuFor).desc;$('edlg').showModal()});
$('ecancel').onclick=()=>$('edlg').close();
$('esave').onclick=run(async()=>{const desc=$('etext').value;$('edlg').close();await act('describe',{pack:menuFor,desc})});
document.addEventListener('click',e=>{for(const i of ['menu','mcmenu'])if(!$(i).hidden&&!$(i).contains(e.target)){$(i).hidden=true;e.stopPropagation();e.preventDefault()}},true);
$('pq').addEventListener('input',drawCards);
let found={term:'',kind:'mod'};
const cfSearch=run(async()=>{const term=$('cfq').value.trim(),k=kind,pack=cur;if(!term)return;
 $('cfhits').textContent='Searching…';$('cfgo').disabled=true;
 try{const hits=await post('cfsearch',{term,kind:k});if(pack!==cur||k!==kind)return;found={term,kind:k};
  $('cfhits').innerHTML=hits.map(x=>`<div class="mod"><div>${esc(x.name)}</div><button data-n="${x.n}">Add</button></div>`).join('')}
 catch(e){$('cfhits').textContent='';throw e}finally{$('cfgo').disabled=false}});
$('cfgo').onclick=cfSearch;$('cfq').onkeydown=e=>{if(e.key==='Enter')cfSearch()};
$('cfhits').onclick=run(async e=>{const n=e.target.dataset.n;if(!n)return;await act('cfpick',{...found,n:+n});await needs(found.kind)});
$('types').onclick=run(async e=>{const k=e.target.dataset.kind;if(!k)return;if(tab===1){kind=k;$('cfhits').textContent='';unpick()}else only=k;await view()});
$('imp').onclick=()=>{$('impfile').value='';$('impfile').click()};
$('impfile').onchange=run(async()=>{const f=$('impfile').files[0];if(!f)return;
 const name=prompt('Name for the imported pack',f.name.replace(/\.(zip|mrpack)$/i,''))?.trim();if(!name)return;
 const data=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(f)});
 say('Importing. Large packs can take several minutes…');document.body.inert=true;
 try{const msg=await post('import',{pack:name,data});await load();say(msg)}finally{document.body.inert=false}});
$('srcbar').onclick=run(async e=>{const b=e.target.closest('[data-bsrc]');if(!b)return;bsrc=b.dataset.bsrc;try{localStorage.setItem('bsrc',bsrc)}catch(x){}grow(false);await view()});
const stamp=list=>JSON.stringify(list.map(p=>[p.name,p.mods.map(m=>m.file)]));
window.addEventListener('focus',run(async()=>{if(document.body.inert||document.querySelector('dialog[open]'))return;
 const s=await get('/packs');if(stamp(s.packs)!==stamp(packs))await load()}));
$('mcbtn').onclick=()=>{drawVersions();const m=$('mcmenu'),r=$('mcbtn').getBoundingClientRect();m.hidden=false;m.style.left=r.left+scrollX+'px';m.style.top=r.bottom+scrollY+4+'px'};
const refilter=run(async()=>{drawVersions();await list();if(sel)await show(sel)});
$('mclist').onchange=e=>{const now=new Set(vers());e.target.checked?now.add(e.target.value):now.delete(e.target.value);picked.clear();for(const v of now)picked.add(v);refilter()};
$('mconly').onclick=()=>{picked.clear();refilter()};
for(const [id,g] of [['vlist',false],['vgrid',true]])$(id).onclick=()=>{grid=g;try{localStorage.setItem('view',g?'grid':'list')}catch(e){}drawCards()};
let doomed='',noting='',iconFor='';
function pickIcon(name){iconFor=name;$('iconfile').value='';$('iconfile').click()}
$('picon').onclick=()=>pickIcon(cur);
$('iconfile').onchange=run(async()=>{const file=$('iconfile').files[0];if(!file)return;
 let img;try{img=await createImageBitmap(file)}catch(e){throw Error('That file is not a usable image.')}
 const side=Math.min(img.width,img.height),c=document.createElement('canvas');c.width=c.height=128;
 c.getContext('2d').drawImage(img,(img.width-side)/2,(img.height-side)/2,side,side,0,0,128,128);
 const msg=await post('icon',{pack:iconFor,data:c.toDataURL('image/png')});await load();say(msg)});
$('cards').onclick=run(async e=>{const b=e.target.closest('button'),c=e.target.closest('[data-pack]');
 if(!b){if(c){openPack(c.dataset.pack);say('');await load()}return}
 const d=b.dataset,p=packs.find(x=>x.name===c.dataset.pack);
 if(d.icon)pickIcon(p.name);
 else if(d.menu)showMenu(b,p.name);
 else if(d.note){noting=p.name;$('ntitle').textContent='Notes: '+p.name;$('htext').value=p.notes;$('ndlg').showModal()}
 else if(d.exp){cur=p.name;P=p;sel=null;askExport()}
 else if(d.delp){doomed=p.name;$('deltext').textContent=`Delete "${p.name}" and its ${p.mods.length} mods?`;$('deldlg').showModal()}});
$('htext').oninput=()=>{const pack=noting,text=$('htext').value;packs.find(x=>x.name===pack).notes=text;noted='';
 clearTimeout(timers[pack]);timers[pack]=setTimeout(run(()=>post('packnote',{pack,text})),600)};
$('nclose').onclick=()=>$('ndlg').close();$('delno').onclick=()=>$('deldlg').close();
$('delyes').onclick=run(async()=>{$('deldlg').close();if(cur===doomed)cur=noted='';await act('delete',{pack:doomed})});
let log=[];
async function loadHist(){log=await post('history');$('entries').innerHTML=log.map((x,i)=>`<div class="entry ${x.working?'good':''}" data-h="${x.id}"><b>${esc(x.label)}</b> <small>${esc(x.time)}${x.working?' <b class="ok">✓ marked working</b>':''}</small><br><small>${x.changes.map(esc).join('<br>')}</small><div class="row"><input data-comment value="${esc(x.comment)}" placeholder="Comment"><button data-do="before">Restore to before this</button><button data-do="work">${x.working?'Unmark':'Mark as working'}</button>${x.working&&i?'<button data-do="after">Restore to this state</button>':''}</div></div>`).join('')||'No changes recorded yet.'}
$('entries').onchange=run(async e=>{if('comment' in e.target.dataset)await post('mark',{id:e.target.closest('[data-h]').dataset.h,comment:e.target.value})});
$('entries').onclick=run(async e=>{const what=e.target.dataset.do;if(!what)return;const id=e.target.closest('[data-h]').dataset.h;
 if(what==='work'){await post('mark',{id,working:!log.find(x=>x.id===id).working});return loadHist()}
 const after=what==='after',lines=await post('preview',{id,after});
 if(!lines.length)return say('The pack already matches that state.');
 if(confirm('Restoring will make these changes:\n'+lines.join('\n')))await act('restore',{id,after})});
for(const i of ['q','cfgq','pq']){const input=$(i),wrap=document.createElement('span'),x=document.createElement('button');
 wrap.className='x';input.before(wrap);x.textContent='×';x.setAttribute('aria-label','Clear search');x.style.visibility='hidden';wrap.append(input,x);
 input.addEventListener('input',()=>x.style.visibility=input.value?'visible':'hidden');
 x.onclick=()=>{input.value='';input.dispatchEvent(new Event('input'));input.focus()}}
const java=()=>{const [a,b=0,c=0]=$('mc').value.split('.').map(Number);$('java').textContent='Needs Java '+(a>1?25:b>20||(b===20&&c>=5)?21:b>=18?17:b===17?16:8)};
$('mc').onchange=()=>{java();loaders()};$('open').onclick=()=>{$('err').textContent='';$('dlg').showModal();loaders()};$('cancel').onclick=()=>$('dlg').close();
$('create').onclick=run(()=>act('create',{pack:$('name').value.trim(),desc:$('desc').value,mc:$('mc').value,loader:$('loader').value,ver:$('ver').value}));

const post=async(a,more)=>(await get('/do',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({a,pack:cur,...more})})).msg;
function drawCfg(){const q=$('cfgq').value.toLowerCase();$('files').innerHTML=files.filter(f=>f.path.toLowerCase().includes(q)).map(f=>`<div class="mod" data-file="${esc(f.path)}"><div>${esc(f.path)} <small>${f.ship?'(in exports)':''}</small></div></div>`).join('')||'No configs yet. Launch the pack once, then import them.'}
async function loadCfg(){files=await post('cfglist');drawCfg()}
$('cfgq').oninput=drawCfg;
$('files').onclick=run(async e=>{const r=e.target.closest('[data-file]');if(!r)return;grow(false);const path=r.dataset.file,text=await post('cfgread',{file:path});file=path;$('cfgname').textContent=path;$('text').value=text});
$('cfgimport').onclick=run(async()=>{say(await post('cfgimport',{path:$('cfgpath').value}));await loadCfg()});
for(const a of ['cfgsave','cfgrestore','cfgremove'])$(a).onclick=run(async()=>{if(!file)return;say(await post(a,{file,text:$('text').value}));if(a==='cfgrestore')$('text').value=await post('cfgread',{file});await loadCfg()});$('exp').onclick=()=>askExport();
function askExport(){let f;try{f=localStorage.getItem('fmt:'+cur)}catch(e){}
 $('fmt').value=f||(P.mods.filter(m=>m.cf).length*2>P.mods.length?'curseforge':'modrinth');$('xdlg').showModal()}
$('xcancel').onclick=()=>$('xdlg').close();
$('xgo').onclick=run(()=>{try{localStorage.setItem('fmt:'+cur,$('fmt').value)}catch(e){}$('xdlg').close();return act('export',{fmt:$('fmt').value})});
$('filters').onclick=run(async e=>{const b=e.target.closest('[data-src]');if(b){src=b.dataset.src;await list()}});
let ask=0;const loaders=async()=>{const n=++ask,opt='<option value="">Latest</option>';$('ver').innerHTML=opt;
 try{const v=await get('/loaders?loader='+$('loader').value+'&mc='+encodeURIComponent($('mc').value));
  if(n===ask)$('ver').innerHTML=opt+v.map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join('')}catch(e){$('err').textContent='Could not load loader versions. Latest will be used.'}};
$('loader').onchange=loaders;
$('cf').onclick=run(()=>act('cf',{text:$('cftext').value}));
setInterval(run(async()=>{$('rate').textContent=(await get('/rate')).n+' app requests to Modrinth in the last minute'}),5000);
run(async()=>{await load();const v=await get('/api/tag/game_version');$('mc').innerHTML=v.filter(x=>x.version_type==='release').map(x=>`<option>${esc(x.version)}</option>`).join('');$('mc').value='1.21.1';java();$('code').textContent=(await get('/token')).token;})();
