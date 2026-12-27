// Concept services. Coordinates use the same feet and origin as the floor model.
const sheet=$('sheet'),diagram=$('diagram'),phase=$('phase'),layers=$('layers');
const systems=['Air ducts','Lighting','Water','Drainage'],colors=['#457795','#eb961c','#009783','#c45039'];
const groups=systems.map((name,i)=>{
 const g=new T.Group(),b=document.createElement('button');
 scene.add(g);b.dataset.i=i;b.style.setProperty('--dot',colors[i]);b.textContent=name;
 b.onclick=()=>{pauseTour();visibility(i,!g.visible);phase.textContent='Custom layers';draw()};
 layers.append(b);return g
});
let mep=false,focus,raf=0,time=0,last=0;
function visibility(i,on){
 groups[i].visible=on;layers.querySelector('[data-i="'+i+'"]').setAttribute('aria-pressed',on);
 const g=$('sys'+i);if(g)g.style.display=on?'':'none'
}
function clearMEP(){
 for(const g of groups){g.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});g.clear()}
}
function routeServices(){
 clearMEP();center=4.5;
 document.querySelector('footer').textContent='MEP concept only · Routes are illustrative and require engineering review';
 $('storey').textContent=plan.name;
 diagram.setAttribute('viewBox',[-1,-1,W+2,D+2].join(' '));
 const rooms=plan.rooms.filter(r=>!['stairs','balcony','garden','parking','terrace','pool'].includes(r.type))
 .map(r=>({...r,cx:r.x+r.w/2,cy:r.y+r.d/2}));
 if(!rooms.length){diagram.innerHTML='';$('counts').textContent='No enclosed rooms';focus=null;return}
 focus=rooms.find(r=>r.type==='living')||rooms[0];
 const wet=r=>['kitchen','bathroom','utility'].includes(r.type);
 let svg=rooms.map(r=>'<rect fill="#f4f6f7" stroke="#c7d1d8" stroke-width=".13" x="'+r.x+'" y="'+(D-r.y-r.d)+'" width="'+r.w+'" height="'+r.d+'"/>').join('');
 for(const [a,b,c,d] of plan.cells)svg+='<rect fill="#34414a" x="'+a+'" y="'+(D-d)+'" width="'+(c-a)+'" height="'+(d-b)+'"/>';
 const dark='#243e4b',silver='#b1c4cb';
 systems.forEach((name,i)=>{
  const color=colors[i],z=[8.22,7.32,9.04,.28][i],offset=[0,1.22,-1.17,-.72][i];
  const targets=rooms.filter(r=>i>=2?wet(r):i===1||r.type!=='corridor');
  svg+='<g id="sys'+i+'" fill="'+color+'" stroke="'+color+'" stroke-width=".32">';
  function item(geo,x,y,h,c){
   const o=new T.Mesh(geo,new T.MeshStandardMaterial({color:c,roughness:.52,metalness:.13}));
   o.position.set(x-W/2,h,D/2-y);groups[i].add(o);return o
  }
  const block=(x,y,h,a,b,t,c)=>item(new T.BoxGeometry(a,t,b),x,y,h,c);
  function rod(x,y,h,r,len,c){return item(new T.CylinderGeometry(r,r,len,14),x,y,h,c)}
  function line(a,b){
   const [x,y]=a,[u,v]=b,X=(x+u)/2,Y=(y+v)/2,L=Math.hypot(x-u,y-v);
   if(L<.01)return;
   svg+='<path d="M'+x+' '+(D-y)+' L'+u+' '+(D-v)+'"/>';
   if(i===0){
    block(X,Y,z,Math.abs(x-u)+1.06,Math.abs(y-v)+1.06,.68,color);
    for(let k=1;k<L;k+=4)block(x+(u-x)*k/L,y+(v-y)*k/L,z,x===u?1.15:.09,x===u?.09:1.15,.78,dark)
   }else{
    const R=[0,.082,.119,.15][i],o=rod(X,Y,z,R,L,color);
    if(x===u)o.rotation.x=Math.PI/2;else o.rotation.z=Math.PI/2;
    item(new T.SphereGeometry(R*1.15,10,8),x,y,z,color)
   }
  }
  // Link room centres through a spanning tree, using Manhattan distance.
  const point=r=>[r.cx+Math.sign(offset)*Math.min(Math.abs(offset),r.w*.27),r.cy+Math.sign(offset)*Math.min(Math.abs(offset),r.d*.27)];
  const connected=[],pending=targets.slice();
  if(pending.length)connected.push(pending.splice(Math.max(0,pending.indexOf(focus)),1)[0]);
  while(pending.length){
   let best=Infinity,A,B;
   for(const a of connected)for(const b of pending){
    const cost=Math.abs(a.cx-b.cx)+Math.abs(a.cy-b.cy);
    if(cost<best){best=cost;A=a;B=b}
   }
   const a=point(A),b=point(B),p=Math.abs(a[0]-b[0])>Math.abs(a[1]-b[1])?[b[0],a[1]]:[a[0],b[1]];
   line(a,p);line(p,b);connected.push(B);pending.splice(pending.indexOf(B),1)
  }
  for(const r of targets){
   const [x,y]=point(r);
   svg+='<circle cx="'+x+'" cy="'+(D-y)+'" r=".54"/>';
   if(!i){
    for(const side of [-.5,.5])rod(x+side,y,8.95,.028,1.18,dark);
    block(x,y,z,1.18,1.18,.78,color);rod(x,y,7.57,.37,.61,silver);
    block(x,y,7.21,1.55,1.55,.16,dark);
    for(let j=-3;j<=3;j++)block(x+j*.19,y,7.11,.085,1.35,.06,silver)
   }else if(i===1){
    rod(x,y,6.94,.045,.76,dark);rod(x,y,6.59,.61,.26,'#a9692e');
    rod(x,y,6.44,.56,.09,'#fff5ca').material.emissive.setHex(0xffe5a6)
   }else{
    const h=i===2?2.2:2;
    rod(x,y,(z+h)/2,.12,Math.abs(z-h),color);
    rod(x,y,h,.2,.22,dark)
   }
  }
  svg+='</g>';visibility(i,true)
 });
 diagram.innerHTML=svg;
 $('counts').textContent=rooms.length+' light points  /  '+rooms.filter(wet).length+' wet rooms';
 phase.textContent='All systems · Orbit to inspect'
}
function openMEP(){
 time=0;pauseTour();separate(0);if(+level.value<0)level.value='0';
 refreshRoom();mep=true;renderer.shadowMap.autoUpdate=false;layers.hidden=sheet.hidden=phase.hidden=false;
 for(const o of level.options)o.disabled=+o.value<0;
 $('services').textContent='View house';zoom=1.07;tilt=.77;az=.56;routeServices();draw()
}
function leaveMEP(){
 pauseTour();separate(0);mep=false;clearMEP();layers.hidden=sheet.hidden=phase.hidden=true;
 for(const o of level.options)o.disabled=false;
 $('services').textContent='MEP view';
}
$('services').onclick=()=>mep?refreshRoom():openMEP();
function separate(h){
 groups.forEach((g,i)=>g.position.y=h*[8,5,11,2][i])
}
$('inside').onclick=()=>{pauseTour();const up=!groups[0].position.y;separate(up?1:0);phase.textContent=up?'Separated services':'Combined services';draw()};
function pauseTour(){
 cancelAnimationFrame(raf);raf=0;$('tour').textContent='▶ Play reel'
}
function tourAt(t){
 time=t;
 separate(t>=12&&t<17?Math.sin((t-12)*Math.PI/5):0);
 const n=t<2?0:t<4?1:t<6?2:t<8?3:4;
 groups.forEach((g,i)=>visibility(i,i<n));
 phase.textContent=t<12?['01   /   Architecture','02   /   Air distribution','03   /   Electrical lighting','04   /   Water supply','05   /   Drainage'][n]:t<17?'06   /   Separated services':'07   /   Combined services';
 az=.2+t*.088;tilt=.82-.32*Math.sin(Math.PI*t/21);zoom=1.02+.06*Math.exp(-((t-11)**2)/4);draw()
}
function playTour(){
 pauseTour();last=performance.now();$('tour').textContent='Ⅱ Pause';
 function step(now){
  time+=Math.min(.25,(now-last)/1000);last=now;
  if(time>=21){pauseTour();tourAt(21);time=0;return}
  tourAt(time);raf=requestAnimationFrame(step)
 }
 raf=requestAnimationFrame(step)
}
$('tour').onclick=()=>{if(raf)pauseTour();else playTour()};
