// Full-floor styling. Decorative objects are preview-only.
const palette=$('finish'), finishes=[
 [0x375452,0xbf794c,0x674433,0xf6e9d7,0xcebeaa,0x253638],
 [0x60816c,0xb67549,0x976437,0xf8f1dd,0xd9cbb7,0x323e36],
 [0x304563,0xb28d58,0x52392d,0xefebe4,0xb4b6bb,0x202d41]
];
let scheme=finishes[0],fabric;
const fabrics={ivory:0xf7efe0,navy:0x294465,green:0x2a6654,terracotta:0xb15d3e,grey:0x717478};
function applyFinish(i,c){
 pauseTour();palette.selectedIndex=i;scheme=finishes[i];fabric=c;build()
}
palette.onchange=()=>applyFinish(palette.selectedIndex);
$('ask').onclick=()=>{pauseTour();$('custom').showModal()};
$('cancel').onclick=()=>$('custom').close();
$('designHome').onsubmit=e=>{
 e.preventDefault();const t=$('request').value.toLowerCase();
 const i=['walnut','oak','midnight'].findIndex(k=>t.includes(k));
 const k=Object.keys(fabrics).find(k=>t.includes(k));
 if(i<0&&!k){$('result').textContent='Choose one of the finishes or sofa colours listed above.';return}
 $('custom').close();if(+level.value===-1)level.value='0';
 applyFinish(i<0?palette.selectedIndex:i,fabrics[k])
};
const detail=new T.Group(),cylinder=new T.CylinderGeometry(1,1,1,32),orb=new T.SphereGeometry(1,16,10);
scene.add(detail);
const paints=new Map();
function clearDetails(){detail.clear()}
function shape(geo,x,y,z,w,d,h,c){
 if(!paints.has(c))paints.set(c,new T.MeshStandardMaterial({color:c,roughness:.63}));
 const o=new T.Mesh(geo,paints.get(c));o.scale.set(w,h,d);o.position.set(x-W/2,z+lift,D/2-y);
 o.castShadow=o.receiveShadow=true;detail.add(o);return o
}
const gold=0xc49450,linen=0xf9f0db;
function round(x,y,z,r,h,c){return shape(cylinder,x,y,z+h/2,r,r,h,c)}
function plant(x,y,z,s){
 if(!interiors.checked)return;
 round(x,y,z,.44*s,.81*s,linen);
 round(x,y,z+.8*s,.39*s,.04*s,0x594334);
 for(let j=0;j<9;j++){
  const a=j*2.4,r=(j%3)*.15*s;
  const o=shape(orb,x+r*Math.cos(a),y+r*Math.sin(a),z+s*(1.33+.13*(j%4)),.18*s,s*.29,s*.78,[0x456445,0x6a8d56,0x285448][j%3]);
  o.rotation.set(.58*Math.sin(a),a,.62*Math.cos(a))
 }
}
function furniture({x,y,w,d,name,back}){
 const [accent,clay,wood,cream,stone,dark]=scheme,X=x+w/2,Y=y+d/2;
 function add(z,h,c,a=0,b=0,u=1,v=1){box(x+w*a,y+d*b,z,w*u,d*v,h,c)}
 function rear(z,h,c,a,b,u,v){
  const [l,r,s,t]=({N:[a,b,u,v],S:[a,1-b-v,u,v],W:[1-b-v,a,v,u],E:[b,a,v,u]})[back]||[a,b,u,v];
  add(z,h,c,l,r,s,t)
 }
 if(name==='Plant')return plant(X,Y,0,1.18);
 if(name==='Bed'){
  add(.1,.57,wood);add(.67,.85,cream);rear(1.52,.27,accent,0,0,1,.61);
  for(let j=0;j<9;j++)rear(1.8,.035,stone,.01+j*.11,.11,.101,.16);
  for(let j=0;j<6;j++)rear(.17,2.92,wood,j/6,.94,.16,.06);
  for(const a of [.05,.52]){
   rear(1.52,.39,white,a,.67,.43,.22);rear(1.84,.23,clay,a+.075,.64,.28,.13)
  }
 }else if(['Sofa','Armchair'].includes(name)){
  const c=name==='Sofa'?(fabric??(interiors.checked?cream:0x337775)):(interiors.checked?accent:0xb8794c),n=name==='Sofa'?3:1;
  add(.15,.6,wood);add(.75,.39,c);rear(1,1.58,c,0,.78,1,.22);
  for(const a of [0,.88])rear(.61,1.31,c,a,0,.12,.8);
  for(let i=0;i<n;i++){
   rear(1,.45,c,.13+i*.75/n,.03,.73/n,.7);
   rear(1.46,.91,c,.13+i*.75/n,.58,.73/n,.19)
  }
  if(n===3)for(const a of [.15,.7])rear(1.49,.91,a<.5?accent:clay,a,.37,.14,.21)
 }else if(name==='TV unit'){
  add(.2,1.28,wood);add(1.48,.11,white);
  for(let j=0;j<16;j++)rear(1.6,2.8,wood,j/16,.89,.045,.09);
  rear(1.84,2.33,0x1d2731,.08,.66,.84,.11);rear(1.61,.12,dark,.23,.31,.54,.13)
 }else if(/Wardrobe|Fridge|Cabinet|Shelf|Bookshelf|Dresser|Sideboard/.test(name)){
  const h=/Wardrobe|Fridge|Bookshelf/.test(name)?tall?7:4:2.65;
  add(0,h,name==='Fridge'?0xa6b3b5:wood);
  for(const k of [.04,.51]){rear(.27,h-.47,stone,k,0,.45,.05);rear(h*.46,.61,gold,k+.21,-.03,.024,.045)}
  if(/Shelf|Bookshelf/.test(name)){
   for(let i=0;i<10;i++)rear(h,.47+.1*(i%3),[accent,cream,clay][i%3],.04+i*.091,.28,.08,.53)
  }
 }else if(/Counter|Sink|Hob|Basin/.test(name)){
  add(0,2.66,accent);add(2.66,.19,white);
  if(name==='Hob'){
   add(2.86,.04,dark,.08,.08,.84,.84);
   for(let a of [.31,.69])for(let b of [.31,.69])round(x+w*a,y+d*b,2.91,.13*Math.min(w,d),.05,0x748085)
  }else{
   add(2.86,.05,ink,.16,.19,.68,.62);add(2.92,.04,0xbaced0,.2,.24,.6,.52);
   rear(2.86,.7,gold,.47,.84,.06,.06);rear(3.51,.06,gold,.47,.62,.06,.24)
  }
 }else if(name==='WC'){
  rear(0,2.31,white,0,.76,1,.23);round(X,Y,0,.59,1.4,white);round(X,Y,1.41,.44,.04,0xa9bdc1)
 }else if(name==='Shower'){
  add(0,.15,white);add(.16,.05,0x89b4bb,.06,.06,.88,.88);rear(.2,3,gold,.47,.91,.05,.05);round(X,Y,3.23,.41,.09,ink);rear(3.24,.06,gold,.47,.5,.05,.45)
 }else if(name==='Coffee table'||name==='Side table'){
  const r=Math.min(w,d)*.47;
  round(X,Y,.12,r*.62,1.22,wood);round(X,Y,1.34,r,.09,gold);round(X,Y,1.43,r,.15,linen);
  if(name==='Side table'){round(X,Y,1.59,.06,.78,gold);round(X,Y,2.37,r*.58,.45,cream)}
  else plant(X,Y,1.59,.32)
 }else{
  for(let a of [.07,.85])for(let b of [.07,.85])add(0,2.42,dark,a,b,.08,.08);
  add(2.42,.18,wood);
  if(name==='Dining table'&&interiors.checked){
   for(let u of [.18,.5,.82])for(let v of [.22,.78]){
    const a=w>d?u:v,b=w>d?v:u;
    round(x+w*a,y+d*b,2.61,.42,.06,white);round(x+w*a,y+d*b,2.68,.3,.02,stone)
   }
   plant(X,Y,2.63,.47)
  }else if(/Desk|Study/.test(name)){
   rear(2.61,.07,dark,.21,.36,.58,.42);rear(2.67,1.11,ink,.21,.75,.58,.05);plant(x+w*.1,Y,2.63,.38)
  }
 }
}
function essentials(f){
 const keep=new Set(['Sofa','TV unit','Coffee table','Bed','Wardrobe','Dining table','Counter + sink','Hob','Fridge','Cabinet','WC','Basin','Shower','Desk','Shelf','Washing machine','Sink']);
 const halls=f.rooms.filter(r=>r.type==='living'&&r.w>=14&&r.d>=12);
 for(const item of f.furniture){
  if(!keep.has(item.name))continue;
  if(['Sofa','TV unit','Coffee table'].includes(item.name)&&halls.some(r=>item.x+item.w/2>=r.x&&item.x+item.w/2<r.x+r.w&&item.y+item.d/2>=r.y&&item.y+item.d/2<r.y+r.d))continue;
  furniture(item)
 }
 for(const r of halls){
  const X=r.x+r.w*.5,Y=r.y+r.d/2;
  box(X-5.95,Y-3.83,.045,11.9,8.1,.035,0x9d8265);
  box(X-5.8,Y-3.68,.084,11.6,7.8,.032,0xe2c7a0);
  furniture({name:'Sofa',x:X-4.7,y:Y+1.39,w:9.4,d:3.05,back:'N'});
  box(X-4.7,Y-1.9,.15,2.62,3.32,.98,0x215659);
  box(X-4.7,Y-1.9,1.13,2.62,3.32,.32,0x337775);
  box(X-4.7,Y-1.9,1.45,.46,3.32,.66,0x215659);
  furniture({name:'Armchair',x:X+2.96,y:Y-2.33,w:2.72,d:2.85,back:'E'});
  box(X-1.18,Y-1.75,.13,2.9,1.55,1.14,scheme[2]);
  box(X-1.5,Y-1.98,1.27,3.54,2.01,.18,linen);
  box(X-.81,Y-1.45,1.46,1.02,.7,.1,ink);
  furniture({name:'TV unit',x:X-3.3,y:Y-5.36,w:6.6,d:1.46,back:'S'})
 }
 for(const r of f.rooms){
  if(!['bathroom','kitchen'].includes(r.type))continue;
  const X=r.x+r.w/2,Y=r.y+r.d/2;
  const clear=(x,y,w,d)=>!f.furniture.some(a=>a.x<x+w&&a.x+a.w>x&&a.y<y+d&&a.y+a.d>y);
  if(r.type==='bathroom'&&r.w>=11&&r.d>=5.4){
   const x=X-.7,y=r.y+r.d-1.92;
   if(clear(x-2.77,y-1.36,5.54,2.72)){
    shape(cylinder,x,y,.78,2.73,1.31,1.52,white);
    shape(cylinder,x,y,1.56,2.44,1.05,.08,0x68bcc6);
    round(x+2.52,y,1.53,.08,.7,gold);box(x+1.95,y-.07,2.14,.64,.14,.12,gold);
    box(x-2.27,y-.58,1.6,.58,1.16,.16,linen)
   }
  }
  if(r.type==='kitchen'&&r.w>=10&&r.d>=8){
   const w=Math.min(7.8,r.w-7),d=2.75;
   if(clear(X-w/2,Y-d/2,w,d)){
    box(X-w/2+.19,Y-1.2,.03,w-.38,2.4,2.7,0x926645);
    box(X-w/2,Y-d/2,2.73,w,d,.25,linen);
    box(X-w*.38,Y-.73,2.99,w*.34,1.46,.09,0xa0663d);
    if(w>4)for(const k of [-1,1]){
     const x=X+k*w*.26,y=Y-2.14;
     if(clear(x-.7,y-.7,1.4,1.4)){round(x,y,0,.38,1.8,ink);round(x,y,1.8,.66,.24,0xb87b42)}
    }
   }
  }
 }
 diningChairs(f)
}
function dress(f){
 const inside=(item,r)=>item.x+item.w/2>=r.x&&item.x+item.w/2<r.x+r.w&&item.y+item.d/2>=r.y&&item.y+item.d/2<r.y+r.d;
 const wide=f.rooms.filter(r=>r.type==='living'&&r.w>=22&&r.d>=13);
 f.furniture.filter(a=>!wide.some(r=>inside(a,r)&&['Coffee table','Armchair'].includes(a.name))).forEach(furniture);
 for(const r of wide){
  const X=r.x+r.w/2,Y=r.y+r.d/2;
  furniture({name:'Sofa',x:X-3.5,y:Y+1.7,w:7,d:2.7,back:'N'});
  for(let k of [-1,1])furniture({name:'Armchair',x:X+4.5*k-1.25,y:Y-1.65,w:2.5,d:2.5,back:k>0?'E':'W'});
  round(X,Y-.6,.13,1.26,1.12,scheme[2]);round(X,Y-.6,1.25,1.8,.09,gold);round(X,Y-.6,1.34,1.82,.16,linen);
  plant(X,Y-.6,1.5,.42);
  if(r.w>31)for(let k of [-1,1]){
   const a=X+k*9;
   box(a-.75,Y-3,.06,1.5,6,.72,scheme[2]);
   for(let i=-2;i<=2;i++)plant(a,Y+i,.77,.85);
   for(let j=0;j<7;j++)box(a-.06,Y-2.94+j*.19,.8,.12,.09,4.25,scheme[2])
  }
 }
 diningChairs(f);
 // Decorate unused central bays only when the existing furniture clears them.
 for(const r of f.rooms){
  const X=r.x+r.w/2,Y=r.y+r.d/2;
  function free(w,d){
   return w+2<=r.w&&d+2<=r.d&&!f.furniture.some(a=>a.x<X+w/2&&a.x+a.w>X-w/2&&a.y<Y+d/2&&a.y+a.d>Y-d/2)
  }
  if(['atelier','study'].includes(r.type)&&free(6.8,5.4)){
   const art=r.type==='atelier';
   box(X-2.9,Y-.85,.11,5.8,1.8,2.21,scheme[2]);box(X-3,Y-1,2.32,6,2,.17,art?linen:scheme[0]);
   for(let i=0;i<4;i++)box(X-2.6+i*.84,Y-.63,2.51,.73,1.25,.05,[scheme[1],linen,scheme[2],scheme[4]][i]);
   if(art){
    for(let j=0;j<5;j++)round(X-2.2+j*.83,Y+.45,2.6,.26,.31,[0x9a4830,0xd39237,0x517471,0x40517c,linen][j])
   }else{
    box(X-.91,Y+.49,2.57,1.85,.12,1.13,ink);box(X-.83,Y+.44,2.66,1.68,.03,.94,0x83b3c0)
   }
   plant(X+2.34,Y,2.5,.55);
   for(const a of art?[-1.5,1.5]:[0]){
    round(X+a,Y-1.81,.11,.37,1.29,scheme[2]);round(X+a,Y-1.81,1.4,.7,.27,scheme[1])
   }
  }
  if(r.type==='salon'&&free(9,7)){
   box(X-4.5,Y-3.5,.1,9,7,.21,scheme[2]);
   for(let i=0;i<4;i++)box(X-4.35+i*2.2,Y-3.36,.31,2.13,6.72,.08,0xe0cca3);
   round(X,Y,.39,1.82,.87,scheme[2]);round(X,Y,1.26,1.94,.12,gold);
   plant(X,Y,1.39,.35);
   for(const a of [-1,1])for(const b of [-1,1])round(X+a*2.42,Y+b*1.76,.41,.93,.44,scheme[0])
  }
  if(r.type==='bathroom'&&free(6.6,3.1)&&r.w>=14){
   shape(orb,X,Y,.84,3.13,1.42,.92,white);
   shape(orb,X,Y,1.44,2.76,1.11,.41,0x8bc7c9);
   round(X+2.92,Y,.2,.07,1.94,gold);box(X+2.38,Y-.07,2.1,.61,.14,.13,gold)
  }
  if(r.type==='kitchen'&&free(6.4,3.35)){
   box(X-2.8,Y-1.14,0,5.6,2.28,2.73,scheme[0]);box(X-3,Y-1.31,2.73,6,2.62,.19,linen);
   box(X-2.31,Y-.72,2.93,2.19,1.44,.08,scheme[2]);plant(X+2,Y,2.95,.59)
  }
 }
}

function diningChairs(f){
 for(const r of f.rooms.filter(r=>r.type==='dining')){
  const table=f.furniture.find(a=>a.name==='Dining table'&&a.x+a.w/2>=r.x&&a.x+a.w/2<r.x+r.w&&a.y+a.d/2>=r.y&&a.y+a.d/2<r.y+r.d);if(!table)continue;
  const {x,y,w,d}=table;
  for(let k of [-1,1])for(let t of (interiors.checked?[.18,.5,.82]:[.24,.76])){
   const X=w>d?x+w*t:x+w/2+k*(w/2+.69),Y=w>d?y+d/2+k*(d/2+.69):y+d*t;
   if(X<r.x+1||X>r.x+r.w-1||Y<r.y+1||Y>r.y+r.d-1)continue;
   round(X,Y,.1,.44,1.13,scheme[2]);round(X,Y,1.23,.71,.29,scheme[0]);
   box(X+(w>d?-.61:k*.65-.07),Y+(w>d?k*.65-.07:-.61),1.4,w>d?1.22:.14,w>d?.14:1.22,1.23,scheme[2])
  }
 }
}
