// A detailed clutch: real metal, a cutaway and a working diaphragm spring. Needs assets/three.js.
//   const clutch = Clutch(host, {duration: SCENE.duration, engineRpm: t => 3000, gearboxRpm: t => 0});
//   tl.to(clutch.S, {open: 0, duration: .6}, at('presses'));      the parts, camera and light
//   tl.to(clutch.label, {spring: 1, duration: .45}, at('spring'));  the labels
//   tl.eventCallback('onUpdate', () => clutch.draw(tl.time()));
// Parts are linked by geometry. Animate S.open and let draw() move them; never move one alone.
function Clutch(host,{duration,engineRpm=()=>0,gearboxRpm=()=>0}){
const T=THREE,PI=Math.PI,el=(tag,cls)=>{const e=document.createElement(tag);if(cls)e.className=cls;return host.appendChild(e)};
const canvas=el('canvas');canvas.width=1920;canvas.height=1080;
const rn=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});rn.setSize(1920,1080,false);
rn.localClippingEnabled=true;rn.toneMapping=T.ACESFilmicToneMapping;rn.toneMappingExposure=1.0;rn.shadowMap.enabled=true;rn.shadowMap.type=T.PCFSoftShadowMap;
const sc=new T.Scene(),LIGHT=new T.Color('#dfe5e9'),DARK=new T.Color('#0e1216');sc.background=LIGHT.clone();
const pm=new T.PMREMGenerator(rn);sc.environment=pm.fromScene(new T.RoomEnvironment(),.03).texture;
const cam=new T.PerspectiveCamera(29,16/9,.1,100);
const key=new T.DirectionalLight(0xfff4e6,3.2);key.position.set(2,6,6);key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.bias=-.0006;key.shadow.normalBias=.02;
Object.assign(key.shadow.camera,{left:-4,right:4,top:4,bottom:-4,near:1,far:16});sc.add(key);
const rim=new T.DirectionalLight(0x9fc0ff,2.0);rim.position.set(-5,3,-5);sc.add(rim);
const glow=new T.PointLight(0xff7a1a,0,5,1.6);sc.add(glow);
// The near upper quarter is cut away, so the parts can be seen squeezing together.
const cut=[new T.Plane(new T.Vector3(0,-1,0),0),new T.Plane(new T.Vector3(0,0,-1),0)];
// brushed-metal grain: concentric rings, drawn from a seeded sequence
function grain(seed,amp){const n=256,c=document.createElement('canvas');c.width=n;c.height=n;const x=c.getContext('2d'),d=x.createImageData(n,n);let r=seed;const rnd=()=>(r=(r*16807)%2147483647)/2147483647;
 for(let j=0;j<n;j++){const row=rnd();for(let i=0;i<n;i++){const v=210+amp*(row-.5)+amp*.35*(rnd()-.5),k=(j*n+i)*4;d.data[k]=d.data[k+1]=d.data[k+2]=v;d.data[k+3]=255}}
 x.putImageData(d,0,0);const t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(.5,2);return t}
const G1=grain(7,70),G2=grain(11,120);
const M=(c,me,ro,o={})=>{const m=new T.MeshStandardMaterial({color:c,metalness:me,roughness:ro,...o});m.userData.base=m.color.clone();return m};
const steel=()=>M('#b9bec3',1,.36,{roughnessMap:G1}),iron=()=>M('#8b9095',.95,.5,{roughnessMap:G2}),dark=()=>M('#3d4248',.9,.46),lining=()=>M('#6b5a49',.05,.88,{roughnessMap:G2}),zinc=()=>M('#c9a85a',.9,.35),brass=()=>M('#c58f3f',1,.32);
const all={};
function add(name,geo,mat,opt={}){const g=all[name]||(all[name]=new T.Group(),sc.add(all[name]),all[name].userData.m=[],all[name]);
 const mats=g.userData.m;mats.push(mat);const m=new T.Mesh(geo,mat);m.castShadow=m.receiveShadow=true;(opt.parent||g).add(m);
 if(opt.cut){mat.clippingPlanes=cut;mat.clipIntersection=true;mat.clipShadows=true;
  const b=new T.Mesh(geo,new T.MeshBasicMaterial({color:opt.cut,side:T.BackSide,clippingPlanes:cut,clipIntersection:true}));b.material.userData.base=b.material.color.clone();mats.push(b.material);(opt.parent||g).add(b);}
 return m}
const lathe=(pts,seg=128)=>{const g=new T.LatheGeometry(pts.concat([pts[0]]).map(p=>new T.Vector2(p[0],p[1])),seg);g.rotateZ(-PI/2);return g}; // [radius, x]
const cyl=(r,d,x=0,seg=48)=>{const g=new T.CylinderGeometry(r,r,d,seg);g.rotateZ(PI/2);g.translate(x,0,0);return g};
const around=(n,r,f,off=0)=>{for(let i=0;i<n;i++){const a=i/n*PI*2+off;f(a,i,r*Math.cos(a),r*Math.sin(a))}};
const C1='#c3cbd2',C2='#aab4bd';
// ---- turns with the engine ----
add('fly',lathe([[.30,-.34],[.95,-.34],[1.02,-.42],[1.75,-.42],[1.84,-.36],[2.02,-.36],[2.02,-.10],[1.90,0],[.92,0],[.86,-.10],[.30,-.10]]),iron(),{cut:C1});
{const g=new T.BoxGeometry(.24,.13,.095),p=[],mt=steel();const im=new T.InstancedMesh(g,mt,90);const m=new T.Matrix4(),R=new T.Matrix4();around(90,2.10,(a,i,y,z)=>{R.makeRotationX(a);m.makeTranslation(-.23,y,z).multiply(R);im.setMatrixAt(i,m)});mt.clippingPlanes=cut;mt.clipIntersection=true;im.castShadow=true;all.fly.add(im);all.fly.userData.m.push(mt);}
around(8,.62,(a,i,y,z)=>{const b=new T.CylinderGeometry(.085,.085,.12,6);b.rotateZ(PI/2);b.translate(-.38,y,z);add('fly',b,dark())});
add('eng',lathe([[0,-5.2],[.40,-5.2],[.40,-.72],[.80,-.66],[.80,-.36],[0,-.36]],64),steel());
// cover: pressed steel, bolted to the flywheel
add('cover',lathe([[1.98,0],[1.98,.07],[1.80,.09],[1.76,.80],[1.66,.92],[1.10,.98],[1.10,.91],[1.62,.85],[1.69,.76],[1.73,.02],[1.78,0]]),dark(),{cut:'#5b646d'});
around(9,1.89,(a,i,y,z)=>{const b=new T.CylinderGeometry(.06,.06,.09,6);b.rotateZ(PI/2);b.translate(.11,y,z);add('cover',b,zinc(),{cut:'#a58a4a'})},.2);
// ring the spring pivots on, held by the cover
{const t=new T.TorusGeometry(.0+1.24,.035,12,96);t.rotateY(PI/2);t.translate(.70,0,0);add('cover',t,brass(),{cut:'#a5793a'})}
// the matching ring on the near side, never cut away so that the pivot can be seen
{const t=new T.TorusGeometry(1.24,.032,12,96);t.rotateY(PI/2);t.translate(.775,0,0);add('ring',t,brass())}
// pressure plate, with the raised ring that the spring pushes on
add('plate',lathe([[.98,0],[1.64,0],[1.64,.33],[1.51,.36],[1.51,.48],[1.44,.48],[1.44,.36],[1.02,.32]]),iron(),{cut:C2});
// thin steel straps: one end on the cover, the other on the plate. They bend as the plate moves.
const straps=[];around(3,0,(a,i)=>{const h=new T.Group();h.rotation.x=a;
 for(let j=0;j<3;j++){const g=new T.BoxGeometry(.014,.085,.80,1,1,14),m=add('strap',g,steel(),{parent:h});m.userData={j,rest:g.attributes.position.clone()};straps.push(m)}
 const c=cyl(.05,.28,.75,20);c.translate(0,1.57,-.36);add('strap',c,zinc(),{parent:h});
 const p=cyl(.05,.17,.415,20);p.translate(0,1.57,.36);const post=add('strap',p,zinc(),{parent:h});post.userData.post=1;straps.push(post);all.strap.add(h)});
// force arrows: they do not turn, and point the way the spring pushes
const arrowMat=new T.MeshBasicMaterial({color:'#ff7a00',transparent:true,toneMapped:false});arrowMat.userData.base=arrowMat.color.clone();all.push=new T.Group();sc.add(all.push);
for(const a of [.06,.52,1.05,1.51]){const g=new T.Group(),b=new T.Mesh(cyl(.028,.30,.17,20),arrowMat),c=new T.ConeGeometry(.075,.17,24);c.rotateZ(PI/2);g.add(b,new T.Mesh(c,arrowMat));g.position.set(0,1.475*Math.sin(a),1.475*Math.cos(a));all.push.add(g)}
// diaphragm spring: 18 slotted leaves. Each one rocks on the pivot ring.
const leaves=[];{const n=18,w=PI*2/n;for(let i=0;i<n;i++){const h=new T.Group();h.rotation.x=i*w;const k=new T.Group();k.position.y=1.24;h.add(k);
  const s=new T.Shape(),A=w/2*.995,B=w/2*.80;const P=(r,a)=>[r*Math.sin(a),r*Math.cos(a)-1.24];
  s.moveTo(...P(1.53,-A));for(let j=1;j<=6;j++)s.lineTo(...P(1.53,-A+2*A*j/6));s.lineTo(...P(1.17,A));s.lineTo(...P(1.12,B));s.lineTo(...P(.46,B*.82));for(let j=1;j<=4;j++)s.lineTo(...P(.46,B*.82*(1-2*j/4)));s.lineTo(...P(1.12,-B));s.lineTo(...P(1.17,-A));
  const g=new T.ExtrudeGeometry(s,{depth:.045,bevelEnabled:true,bevelSize:.008,bevelThickness:.008,bevelSegments:1});g.translate(0,0,-.022);g.rotateY(-PI/2);
  if(!all.spring){all.spring=new T.Group();sc.add(all.spring);all.spring.userData.m=[]}all.spring.add(h);if(!i)all.springMat=steel();all.springMat.roughness=.28;const m=new T.Mesh(g,all.springMat);m.castShadow=m.receiveShadow=true;k.add(m);leaves.push(k)}all.spring.userData.m.push(all.springMat)}
// ---- turns with the gearbox ----
const segs=(x)=>around(16,0,(a,i)=>{const w=PI/16-.022,s=new T.Shape();s.absarc(0,0,1.60,a-w,a+w);s.absarc(0,0,1.06,a+w,a-w,true);const g=new T.ExtrudeGeometry(s,{depth:.065,bevelEnabled:false,curveSegments:8});g.rotateY(PI/2);g.translate(x,0,0);add('pads',g,lin,{cut:'#8a765f'})});
const lin=lining();segs(0);segs(.095);
add('disc',lathe([[.30,.066],[1.58,.066],[1.58,.094],[.30,.094]]),steel(),{cut:C1});
around(16,1.2,(a,i,y,z)=>{const b=cyl(.03,.166,0,14);b.translate(.08,y,z);add('disc',b,brass(),{cut:'#8f6a30'})},PI/16);around(16,1.47,(a,i,y,z)=>{const b=cyl(.03,.166,0,14);b.translate(.08,y,z);add('disc',b,brass(),{cut:'#8f6a30'})},PI/16);
add('hub',lathe([[.24,-.04],[.40,-.04],[.40,.02],[.86,.02],[.86,.045],[.86,.115],[.86,.14],[.40,.14],[.40,.34],[.24,.34]]),dark());
// damper springs, between the hub and the outside of the disc
const dampers=[];around(6,.64,(a,i)=>{class H extends T.Curve{getPoint(t,o=new T.Vector3()){const L=(t-.5)*.36,b=t*PI*2*6;return o.set(.08+.075*Math.cos(b),.64+.075*Math.sin(b),L)}}const h=new T.Group();h.rotation.x=a;const m=add('damper',new T.TubeGeometry(new H(),110,.02,6),zinc(),{parent:h});dampers.push(m);all.damper.add(h)});
// white lines that show the outside of the disc turning against the middle
const white=()=>{const m=new T.MeshBasicMaterial({color:'#ffffff'});m.userData.base=m.color.clone();return m};
add('rimMark',new T.BoxGeometry(.012,.52,.05).translate(.168,1.33,0),white());add('hubMark',new T.BoxGeometry(.012,.36,.05).translate(.146,.66,0),white());
add('shaft',cyl(.20,6.2,3.1,48),steel());around(20,.205,(a,i,y,z)=>{const g=new T.BoxGeometry(1.5,.035,.03);g.rotateX(a);g.translate(.72,y,z);add('shaft',g,steel())});
// release bearing: slides along the shaft and pushes the finger tips
add('bear',lathe([[.27,.0],[.44,.0],[.50,.03],[.50,.10],[.44,.12],[.62,.14],[.62,.42],[.36,.46],[.36,.95],[.27,.95]]),dark());add('bear',lathe([[.40,-.02],[.52,-.02],[.54,.0],[.54,.05],[.40,.05]]),steel());
// ---- everything that moves. Animate these numbers, then draw(t) places every part.
const S={az:0,el:0,size:5,tx:0,ty:0,fov:29,ox:-170,oy:8, // camera: angles, visible height, target, lens, shift
 apart:0,open:0,cut:1,night:0,                           // gearbox side pulled away, pedal down, cutaway, dark stage
 engine:0,shaft:0,cover:0,fly:0,plate:0,spring:0,disc:0,bearing:0, // blue "look here", 0 to 1
 heat:0,strap:0,ring:0,crank:0,  // crank: the engine shaft without the flywheel
 spread:0,rest:1,clear:0,free:0, // discs pulled apart; cover, spring and bearing in place; all but the spring moved away; spring uncompressed
 solo:0,twist:0,mark:0,damper:0,hub:0, // friction disc alone; its outside turned against the hub, in radians; white marks
 wear:0,                        // lining worn away, 0 new to 1 finished
 lift:0,                        // spring and bearing taken away, so nothing squeezes
 push:0,turn:0};                // force arrows; extra turn of the engine side, in radians
const FPS=60,N=Math.ceil(duration*FPS)+1,TURN=.7/60,aE=[0],aG=[0]; // spins in slow motion, so the eye can follow it
for(let i=1;i<=N;i++){aE.push(aE[i-1]+engineRpm(i/FPS)/60*PI*2/FPS*TURN);aG.push(aG[i-1]+gearboxRpm(i/FPS)/60*PI*2/FPS*TURN)}
const BLUE=new T.Color('#1f55ff'),HOT=new T.Color('#ff5a00');
const tint=(n,k)=>{for(const m of all[n].userData.m){m.color.copy(m.userData.base).lerp(BLUE,k*.82);if(m.isMeshStandardMaterial)m.emissive.copy(BLUE).multiplyScalar(k*.16)}};
// ---- labels: text, then [x, y, z] on the part and where the words sit, for the 3D and side views
const at3={};
const LABELS={
 engine:['Engine',()=>[-2,.40,0],[-60,-150],[-2.6,-.40],[0,150]],
 fly:['Flywheel',()=>[-.2,1.5,.01],[-330,20],[-.27,1.80],[-400,-70]],
 disc:['Friction disc',()=>[at3.disc+.08,1.45,.01],[-420,40],[.08,1.33],[-560,-10]],
 plate:['Pressure plate',()=>[at3.plate+.1,1.36,.01],[440,-120],[.36,1.40],[330,-150]],
 spring:['Diaphragm spring',()=>[.73-.44*Math.sin(at3.th),.78,.12],[520,-190],[.72,1.05],[520,-90]],
 bearing:['Release bearing',()=>[at3.bear+.28,.62,.05],[330,210],[1.25,-.36],[330,220]],
 gearbox:['Gearbox',()=>[at3.disc+1.7,.2,0],[70,-170],[2.75,.2],[120,-120]],
 pivot:['Pivot ring',()=>[.79,.93,.82],[470,-330],[.70,1.24],[520,-90]],
 strap:['Steel straps',()=>[.60,1.57*Math.cos(at3.turn),1.57*Math.sin(at3.turn)],[420,-170],[.60,1.57],[420,-120]],
 slip:['Slipping',()=>[at3.disc+.08,1.33,.01],[-430,40],[.08,1.33],[-560,-10]]};
const NS='http://www.w3.org/2000/svg',svg=host.appendChild(document.createElementNS(NS,'svg'));svg.setAttribute('class','lines');svg.setAttribute('viewBox','0 0 1920 1080');
const label={},parts={};S.side=0; // side: 1 places the labels for the side view
for(const k in LABELS){label[k]=0;const l=svg.appendChild(document.createElementNS(NS,'line')),c=svg.appendChild(document.createElementNS(NS,'circle')),e=el('div','tag');c.setAttribute('r',7);e.textContent=LABELS[k][0];parts[k]={l,c,e}}
const v=new T.Vector3(),ink=new T.Color('#15191d'),pale=new T.Color('#f4f7f9');
function placeLabel(k){const {l,c,e}=parts[k],o=label[k],side=S.side>.5,L=LABELS[k];l.style.opacity=c.style.opacity=e.style.opacity=o;if(!o)return;
 v.set(...(side?[...L[3],.02]:L[1]())).project(cam);const X=(v.x+1)*960,Y=(1-v.y)*540,[dx,dy]=side?L[4]:L[2],x=X+dx*o,y=Y+dy*o;
 for(const [n,z] of [['x1',X],['y1',Y],['x2',x],['y2',y]])l.setAttribute(n,z);c.setAttribute('cx',X);c.setAttribute('cy',Y);
 e.style.transform=`translate(${x}px,${y+(dy<0?-10:10)}px) translate(-50%,${dy<0?'-100%':'0'})`}
const SWING=.42;
function draw(t){const i=Math.min(N,Math.max(0,Math.round(t*FPS))),ex=S.apart*1.5;
 // One chain: bearing pushes the fingers, the spring rocks on its ring, its edge frees the plate, the plate frees the disc.
 const thick=.16-.09*S.wear,th=Math.asin((thick-.1834)/.235)+SWING*S.open-.42*S.free,plateX=Math.max(thick,.67+.235*Math.sin(th)-.4866)+.12*Math.min(1,S.lift*4),discX=(plateX-thick)/2;
 const off=(1-S.rest)*8,out=S.lift*6,gone=S.clear*7,plateAt=plateX+2.5*S.spread-gone,discAt=discX+ex+1.25*S.spread-gone;
 Object.assign(at3,{th,plate:plateAt,disc:discAt,bear:.75-.78*Math.sin(th)+off+gone+out,turn:aE[i]+S.turn});
 all.pads.scale.x=all.disc.scale.x=thick/.16;for(const n of ['hub','damper','rimMark','hubMark'])all[n].position.x=discAt;all.pads.position.x=all.disc.position.x=all.shaft.position.x=discAt;all.plate.position.x=plateAt;all.spring.position.x=.70+off+out;all.cover.position.x=off+gone;all.ring.position.x=off+gone+out;all.fly.position.x=all.eng.position.x=-gone;
 for(const m of straps){if(m.userData.post){m.position.x=plateX;continue}const {j,rest}=m.userData,q=m.geometry.attributes.position;for(let n=0;n<q.count;n++){const z=rest.getZ(n),k=Math.min(1,Math.max(0,(z+.36)/.72));q.setXYZ(n,rest.getX(n)+.60+j*.017+(plateX+.44-.60)*k*k*(3-2*k),rest.getY(n)+1.57,z)}q.needsUpdate=true}
 all.push.visible=S.push>.01;all.rimMark.visible=all.hubMark.visible=S.mark>.5;arrowMat.opacity=S.push;all.push.position.x=.78+.16*(1-S.push);for(const k of leaves)k.rotation.z=-th;all.bear.position.x=at3.bear;
 for(const n of ['cover','plate','spring','bear'])all[n].visible=S.apart<.02;all.ring.visible=S.apart<.02&&S.clear<.02;for(const n of ['cover','spring','bear','ring'])all[n].visible&&=S.rest>.01;
 for(const n of ['fly','eng','pads','disc','shaft','hub','damper'])all[n].visible=S.clear<.99;all.plate.visible&&=S.clear<.99;
 all.strap.visible=S.apart<.02&&S.rest>.99&&S.spread<.01&&S.clear<.01&&S.lift<.01;for(const n of ['spring','bear','ring'])all[n].visible&&=S.lift<.99;
 for(const n of ['fly','eng','cover','plate','spring','strap'])all[n].rotation.x=aE[i]+S.turn;for(const n of ['shaft','hub','damper','hubMark'])all[n].rotation.x=aG[i];for(const n of ['pads','disc','rimMark'])all[n].rotation.x=aG[i]+S.twist;
 {const k=Math.min(.6,Math.abs(S.twist)*.64/.36);for(const m of dampers){m.scale.z=1-k;m.position.z=Math.sign(S.twist)*.18*k}}
 cut[0].constant=cut[1].constant=(1-S.cut)*4;
 if(S.solo>.5)for(const n in all)if(all[n].isGroup&&!['pads','disc','hub','damper','rimMark','hubMark'].includes(n))all[n].visible=false;
 if(S.solo>.5&&S.solo<.9)all.shaft.visible=true; // .7 keeps the shaft
 tint('hub',Math.max(S.shaft,S.hub));tint('damper',Math.max(S.shaft,S.damper));tint('fly',Math.max(S.engine,S.fly));tint('ring',S.ring);tint('eng',Math.max(S.engine,S.crank));tint('cover',S.cover);tint('plate',S.plate);tint('spring',S.spring);tint('strap',Math.max(S.strap,S.cover));tint('bear',S.bearing);tint('shaft',S.shaft);tint('disc',S.shaft);tint('pads',Math.max(S.shaft,S.disc));
 if(S.heat>0)for(const m of all.pads.userData.m){m.color.lerp(HOT,S.heat*.9);if(m.emissive)m.emissive.copy(HOT).multiplyScalar(S.heat*1.5)}
 glow.position.set(.08,1.25,.7);glow.intensity=S.heat*9;
 sc.background.copy(LIGHT).lerp(DARK,S.night);sc.environmentIntensity=.95-.5*S.night;key.intensity=3.2-S.night;rim.intensity=2+4*S.night;
 host.style.setProperty('--c','#'+(S.night>.5?pale:ink).getHexString());
 const d=S.size/2/Math.tan(S.fov*PI/360);cam.fov=S.fov;cam.setViewOffset(1920,1080,S.ox,S.oy,1920,1080);
 cam.position.set(S.tx+d*Math.cos(S.el)*Math.sin(S.az),S.ty+d*Math.sin(S.el),d*Math.cos(S.el)*Math.cos(S.az));cam.lookAt(S.tx,S.ty,0);cam.updateMatrixWorld();rn.render(sc,cam);
 for(const k in LABELS)placeLabel(k)}
// A camera at (x, y, z) looking at (tx, ty, 0), as numbers for S.
const view=(x,y,z,tx,ty)=>{const a=x-tx,b=y-ty,d=Math.hypot(a,b,z);return{az:Math.atan2(a,z),el:Math.asin(b/d),size:2*d*Math.tan(29*PI/360),tx,ty,fov:29,ox:-170,oy:8}};
// Square-on, with a long lens so nothing looks tilted.
const SIDE={az:0,el:0,size:5.71,tx:.72,ty:0,fov:9.6,ox:0,oy:0};
return{S,label,LABELS,angle:t=>aE[Math.min(N,Math.max(0,Math.round(t*FPS)))],draw,view,SIDE}}
