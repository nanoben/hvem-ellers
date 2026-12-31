"use strict";
/* Tegninger, som både fjernsyn og telefoner bruger: ballonen og lunten */
const FARVEPAR=[["#ffe9a8","#ffbf2e","#b06f00"],["#ffc0b3","#ff5a43","#8f1d10"]];
function lavBallon(hold,bredde,zone){
  const c=document.createElement("canvas");c.width=420;c.height=520;c.className="ballonlaerred";c.style.width=bredde;const g=c.getContext("2d");
  const b={c,maal:0,luft:0,ryk:0,sprunget:false,stumper:null};let foer=performance.now(),levende=false;
  const radius=l=>34+138*Math.pow(l/100,.62);
  const omrids=(x,y,bx,by,bund)=>{g.beginPath();g.moveTo(x-7,bund-18);g.bezierCurveTo(x-bx*.42,y+by*.86,x-bx*1.02,y+by*.52,x-bx,y-by*.08);g.bezierCurveTo(x-bx*.98,y-by*.76,x-bx*.5,y-by,x,y-by);g.bezierCurveTo(x+bx*.5,y-by,x+bx*.98,y-by*.76,x+bx,y-by*.08);g.bezierCurveTo(x+bx*1.02,y+by*.52,x+bx*.42,y+by*.86,x+7,bund-18);g.closePath();};
  b.saet=luft=>{if(luft>b.maal+.2)b.ryk=1;b.maal=Math.min(100,luft)};
  b.spring=()=>{if(b.stumper)return;b.sprunget=true;b.stumper=Array.from({length:34},()=>{const v=Math.random()*6.28,f=140+Math.random()*420;return{x:210,y:230,vx:Math.cos(v)*f,vy:Math.sin(v)*f-120,r:Math.random()*6,s:10+Math.random()*26}})};
  function mal(nu){if(c.isConnected)levende=true;else if(levende)return;requestAnimationFrame(mal);const dt=Math.min(.05,(nu-foer)/1000),T=nu/1000;foer=nu;b.luft+=(b.maal-b.luft)*Math.min(1,dt*7);b.ryk*=Math.exp(-dt*5);g.clearRect(0,0,420,520);
    const [lys,mel,moerk]=FARVEPAR[hold];
    /* Området mellem stregerne: herind skal den, men ikke længere */
    const inde=b.maal>=zone[0]&&!b.sprunget,streg=(l,f,w)=>{const r=radius(l),by=r*1.17;omrids(210,427-by,r,by,455);g.lineWidth=w;g.strokeStyle=f;g.setLineDash([3,13]);g.lineCap="round";g.lineDashOffset=-T*9;g.stroke();g.setLineDash([])};
    const zoneflade=()=>{const a=radius(zone[1]),i=radius(zone[0]);omrids(210,427-a*1.17,a,a*1.17,455);g.fillStyle=inde?"rgba(143,224,192,.34)":"rgba(143,224,192,.17)";g.fill();g.save();g.globalCompositeOperation="destination-out";omrids(210,427-i*1.17,i,i*1.17,455);g.fillStyle="#000";g.fill();g.restore()};
    const streger=()=>{streg(zone[0],"#8fe0c0",7);streg(zone[1],"#ff5a43",8);g.font="800 19px Spil,'Avenir Next',system-ui,sans-serif";g.textAlign="center";g.fillStyle="#ff8a78";g.fillText("Her springer den",210,427-radius(zone[1])*2.34-14)};
    if(!b.stumper)zoneflade();
    if(b.stumper){for(const s of b.stumper){s.vy+=700*dt;s.x+=s.vx*dt;s.y+=s.vy*dt;s.r+=dt*8;g.save();g.translate(s.x,s.y);g.rotate(s.r);g.fillStyle=mel;g.beginPath();g.moveTo(-s.s,-4);g.quadraticCurveTo(0,-s.s*.7,s.s,2);g.quadraticCurveTo(0,s.s*.2,-s.s,-4);g.fill();g.restore()}streger();return}
    const f=b.luft/100,fare=Math.max(0,Math.min(1,(b.luft-zone[0]-4)/(zone[1]-zone[0]-4))),r=radius(b.luft),sv=Math.sin(T*22)*b.ryk*.07,bx=r*(1-sv*.8),by=r*(1.17+sv),ry=fare*fare*7,x=210+Math.sin(T*1.3)*5*(1-f*.5)+(Math.random()-.5)*ry,bund=455,y=bund-28-by+(Math.random()-.5)*ry;
    /* slange og mundstykke */
    g.strokeStyle="#5b4a8a";g.lineWidth=13;g.lineCap="round";g.beginPath();g.moveTo(210,520);g.quadraticCurveTo(214,490,x,bund-8);g.stroke();g.fillStyle="#cfc6ea";g.fillRect(x-11,bund-20,22,22);
    /* krop */
    omrids(x,y,bx,by,bund);
    const gr=g.createRadialGradient(x-bx*.36,y-by*.42,r*.06,x,y,r*1.32);gr.addColorStop(0,lys);gr.addColorStop(.42,mel);gr.addColorStop(1,moerk);g.globalAlpha=1-f*.16;g.fillStyle=gr;g.fill();
    if(fare>0){g.globalAlpha=fare*.75;g.fillStyle="#ff1500";g.fill()}g.globalAlpha=1;
    g.save();g.clip();
    /* genskin fra scenen, blankt lys og folder ved mundstykket */
    g.globalAlpha=.3;const g2=g.createLinearGradient(x+bx*.4,y,x+bx,y+by*.5);g2.addColorStop(0,"#fff0");g2.addColorStop(1,"#ffffff");g.strokeStyle=g2;g.lineWidth=r*.13;g.beginPath();g.ellipse(x,y,bx*.88,by*.88,0,.15,1.25);g.stroke();
    g.globalAlpha=.35*(1-f);g.strokeStyle=moerk;g.lineWidth=3;for(let i=-2;i<=2;i++){g.beginPath();g.moveTo(x+i*3,bund-16);g.quadraticCurveTo(x+i*bx*.1,y+by*.85,x+i*bx*.2,y+by*.62);g.stroke()}
    if(fare>.2){g.globalAlpha=fare*.7;g.strokeStyle="#ffe2da";g.lineWidth=2.5;for(let i=0;i<6;i++){const v=i*1.05+.4;g.beginPath();g.moveTo(x+Math.cos(v)*bx*.35,y+Math.sin(v)*by*.35);g.quadraticCurveTo(x+Math.cos(v+.25)*bx*.6,y+Math.sin(v+.25)*by*.6,x+Math.cos(v)*bx*.95,y+Math.sin(v)*by*.95);g.stroke()}}
    g.restore();g.save();g.translate(x-bx*.42,y-by*.48);g.rotate(-.55);g.globalAlpha=.85;const h=g.createRadialGradient(0,0,0,0,0,r*.3);h.addColorStop(0,"#fff");h.addColorStop(1,"#fff0");g.fillStyle=h;g.beginPath();g.ellipse(0,0,r*.15,r*.3,0,0,7);g.fill();g.restore();streger()}
  requestAnimationFrame(mal);return b}
/* Gnistens vej: 0 er tændt, 1 er raketten. Farten skifter undervejs, men den når altid frem til tiden */
const luntePos=(t,L,f)=>{const u=Math.min(1,t/L);return u+.05*(Math.sin(u*11+f)-Math.sin(f)*(1-u)-Math.sin(11+f)*u)};
function lavLunte(){
  const c=document.createElement("canvas");c.width=640;c.height=600;c.className="luntelaerred";const g=c.getContext("2d"),b={c,p:0,taendt:false,bang:0,reddet:0},gn=[];let foer=performance.now(),levende=false;
  const P=[];for(let i=0;i<=300;i++){const u=i/300;P.push([70+u*455+Math.sin(u*8.2)*52*(1-u*.65),545-u*265-Math.sin(u*12.4)*62*(1-u*.8)])}
  const L=[0];for(let i=1;i<P.length;i++)L.push(L[i-1]+Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]));const sted=p=>{const l=p*L[300];let i=L.findIndex(x=>x>=l);return Math.max(1,i<0?300:i)};
  const linje=(a,z,f,w)=>{g.strokeStyle=f;g.lineWidth=w;g.beginPath();g.moveTo(...P[a]);for(let i=a+1;i<=z;i++)g.lineTo(...P[i]);g.stroke()};
  b.eksploder=()=>{if(b.bang)return;b.bang=performance.now();for(let i=0;i<150;i++){const v=Math.random()*6.28,f=60+Math.random()*560;gn.push({x:530,y:200,vx:Math.cos(v)*f,vy:Math.sin(v)*f,l:.7+Math.random()*.9,m:1.4,s:4+Math.random()*9,h:Math.random()*55})}};
  b.red=()=>{if(!b.reddet)b.reddet=performance.now()};
  function raket(x,y,ryst){g.save();g.translate(x+(Math.random()-.5)*ryst,y+(Math.random()-.5)*ryst);g.fillStyle="#c9a26a";g.fillRect(-4,60,8,120);
    let q=g.createLinearGradient(-34,0,34,0);q.addColorStop(0,"#b3261a");q.addColorStop(.35,"#ff6f59");q.addColorStop(1,"#8f1d10");g.fillStyle=q;g.fillRect(-34,-62,68,128);g.fillStyle="#ffc145";g.fillRect(-34,-30,68,16);g.fillRect(-34,28,68,16);
    q=g.createLinearGradient(-44,0,44,0);q.addColorStop(0,"#c98a12");q.addColorStop(.4,"#ffe08a");q.addColorStop(1,"#b06f00");g.fillStyle=q;g.beginPath();g.moveTo(-46,-60);g.lineTo(0,-138);g.lineTo(46,-60);g.fill();g.restore()}
  function mal(nu){if(c.isConnected)levende=true;else if(levende)return;requestAnimationFrame(mal);const dt=Math.min(.05,(nu-foer)/1000);foer=nu;const i=sted(b.p),[x,y]=P[i],naer=Math.max(0,(b.p-.7)/.3);g.clearRect(0,0,640,600);
    g.lineCap=g.lineJoin="round";linje(0,i,"#0009",7);linje(0,i,"#5a5266",3);
    if(!b.bang){if(naer&&!b.reddet){const r=g.createRadialGradient(530,200,10,530,200,190);r.addColorStop(0,`rgba(255,80,30,${naer*.6*(1+Math.sin(nu/60)*.3)})`);r.addColorStop(1,"#ff500000");g.fillStyle=r;g.fillRect(300,0,340,420)}
      linje(i,300,"#3a2412",19);linje(i,300,"#c58b4e",13);g.setLineDash([5,11]);linje(i,300,"#f0c88c",13);g.setLineDash([]);
      raket(530,200,b.reddet?0:naer*9)}
    if(b.taendt&&!b.bang&&!b.reddet){for(let n=0;n<5;n++){const v=Math.random()*6.28,f=40+Math.random()*190;gn.push({x,y,vx:Math.cos(v)*f,vy:Math.sin(v)*f-50,l:.2+Math.random()*.4,m:.6,s:2+Math.random()*4,h:25+Math.random()*30})}
      const r=g.createRadialGradient(x,y,0,x,y,48+Math.random()*16);r.addColorStop(0,"#fff");r.addColorStop(.25,"#ffe08a");r.addColorStop(.55,"#ff8a2bbb");r.addColorStop(1,"#ff500000");g.fillStyle=r;g.beginPath();g.arc(x,y,70,0,7);g.fill()}
    for(let n=gn.length;n--;){const q=gn[n];q.l-=dt;if(q.l<=0){gn.splice(n,1);continue}q.vy+=330*dt;q.x+=q.vx*dt;q.y+=q.vy*dt;g.globalAlpha=Math.min(1,q.l/q.m*2);g.fillStyle=`hsl(${q.h} 100% 62%)`;g.beginPath();g.arc(q.x,q.y,q.s,0,7);g.fill()}g.globalAlpha=1;
    if(b.bang){const t=(nu-b.bang)/1000;if(t<.7){const r=g.createRadialGradient(530,200,0,530,200,80+t*900);r.addColorStop(0,`rgba(255,255,230,${1-t/.7})`);r.addColorStop(.4,`rgba(255,150,40,${.9-t/.7*.9})`);r.addColorStop(1,"#ff500000");g.fillStyle=r;g.fillRect(0,0,640,600)}}}
  requestAnimationFrame(mal);return b}
/* ---------- Raketfinalen. Ét lærred med himmel og gnister, ét med raketter og navne ---------- */
const NYTAAR=()=>{const d=new Date();return d.getFullYear()+(d.getMonth()>5?1:0)};
/* Klipper det sorte væk og beskærer til selve tegningen, så alle raketter bliver store */
function raketbillede(url){return new Promise((ok,nej)=>{const i=new Image();i.onerror=nej;i.onload=()=>{
  const c=document.createElement("canvas"),n=c.width=c.height=400,g=c.getContext("2d",{willReadFrequently:true});g.drawImage(i,0,0,n,n);const d=g.getImageData(0,0,n,n),q=d.data;let x0=n,y0=n,x1=0,y1=0;const antal={};
  for(let k=0;k<q.length;k+=4){const m=Math.max(q[k],q[k+1],q[k+2]);if(m<46){q[k+3]=0;continue}const a=Math.min(1,m/200);q[k]=Math.min(255,q[k]/a);q[k+1]=Math.min(255,q[k+1]/a);q[k+2]=Math.min(255,q[k+2]/a);q[k+3]=a*255;const x=k/4%n,y=Math.floor(k/4/n);x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
    if(m>120){const f=[q[k],q[k+1],q[k+2]].map(v=>Math.round(v/51)*51).join();antal[f]=(antal[f]||0)+1}}
  if(x1-x0<8||y1-y0<8){x0=y0=0;x1=y1=n-1}g.putImageData(d,0,0);const u=document.createElement("canvas");u.width=x1-x0+1;u.height=y1-y0+1;const ug=u.getContext("2d",{willReadFrequently:true});ug.drawImage(c,-x0,-y0);
  const farver=Object.entries(antal).sort((a,b)=>b[1]-a[1]).slice(0,4).map(e=>`rgb(${e[0]})`),px=ug.getImageData(0,0,u.width,u.height).data,punkter=[];
  let inde=0;for(let k=3;k<px.length;k+=4)if(px[k]>90)inde++;const hver=Math.max(1,inde/650);let t=0;for(let k=0;k<px.length;k+=4)if(px[k+3]>90&&(t+=1)>=hver){t-=hver;punkter.push([(k/4%u.width)/u.width-.5,Math.floor(k/4/u.width)/u.height-.5,`rgb(${px[k]},${px[k+1]},${px[k+2]})`])}
  ok({c:u,farver:farver.length?farver:["#ffc145","#ff6f59"],punkter})};i.src=url})}
function lavFyrvaerkeri(boks,lyd){
  const W=1280,H=Math.round(1280*Math.min(1,Math.max(.45,innerHeight/innerWidth))),mk=()=>{const c=document.createElement("canvas");c.width=W;c.height=H;c.className="fyrlag";boks.append(c);return c.getContext("2d")},g=mk(),o=mk(),R=Math.random,GULD=["#ffd76a","#ffb52e","#fff1c2"],REGN=["#ff4d6d","#ffc145","#5ef2b8","#59b8ff","#c77dff","#ff8a3d"];
  /* Himmel, stjerner og byens tage */
  const him=document.createElement("canvas");him.width=W;him.height=H;(h=>{const d=h.createLinearGradient(0,0,0,H);d.addColorStop(0,"#03040f");d.addColorStop(.6,"#0c1538");d.addColorStop(1,"#2c1d52");h.fillStyle=d;h.fillRect(0,0,W,H);for(let i=0;i<170;i++){h.globalAlpha=.25+R()*.7;h.fillStyle="#fff";const s=R()<.1?2.4:1.2;h.fillRect(R()*W,R()*H*.75,s,s)}h.globalAlpha=1;
    for(const[f,a,b]of[["#0a0e25",60,85],["#05071a",25,60]])for(let x=-10;x<W;){const w=34+R()*60,t=H-a-R()*b;h.fillStyle=f;h.fillRect(x,t,w,H);const v=R();if(v<.35){h.beginPath();h.moveTo(x,t);h.lineTo(x+w/2,t-26);h.lineTo(x+w,t);h.fill()}else if(v<.45){h.beginPath();h.moveTo(x+w*.3,t);h.lineTo(x+w/2,t-95);h.lineTo(x+w*.7,t);h.fill()}h.fillStyle="#ffcf6b";for(let y=t+10;y<H-8;y+=15)for(let q=x+7;q<x+w-9;q+=13)if(R()<.32){h.globalAlpha=.35+R()*.5;h.fillRect(q,y,4,6)}h.globalAlpha=1;x+=w+2}})(him.getContext("2d"));
  g.drawImage(him,0,0);
  const p=[],raketter=[],navne=[],glimt=[],koe=[],plan=[];let bog=null,T=0,foer=performance.now(),ryst=0,levende=false,naeste=0,kraft=1,maks=2600,klarTil=0;
  const til=(x,y,vx,vy,l,s,f,m)=>{if(p.length<maks)p.push(Object.assign({x,y,vx,vy,l,m:l,s,f,g:85,d:1.5},m))},om=(t,f)=>plan.push([T+t,f]),en=l=>l[Math.floor(R()*l.length)];
  /* Bomberne: 0 kugle, 1 dobbeltring, 2 grædepil, 3 hjerte, 4 deler sig, 5 knitrer */
  function bombe(x,y,farver,type,k){
    glimt.push({x,y,r:260*k,l:.45,m:.45,f:farver[0]});ryst=Math.max(ryst,13*k);lyd.brag(k);const n=a=>Math.round(a*kraft*Math.min(1,.45+k*.6));
    if(type===1){for(let r=0;r<2;r++){const h=R()*3;for(let i=0;i<n(66);i++){const v=i/n(66)*6.283,f=(r?210:400)*k,a=Math.cos(v)*f,b=Math.sin(v)*f*.42;til(x,y,a*Math.cos(h)-b*Math.sin(h),a*Math.sin(h)+b*Math.cos(h),1.7+R()*.3,4,farver[r%farver.length],{d:1.3})}}for(let i=0;i<n(50);i++){const v=R()*6.283,f=R()*130*k;til(x,y,Math.cos(v)*f,Math.sin(v)*f,1.4,4,"#fff")}}
    else if(type===2)for(let i=0;i<n(170);i++){const v=R()*6.283,f=Math.sqrt(R())*430*k;til(x,y,Math.cos(v)*f,Math.sin(v)*f-40,2.6+R()*1.3,3.4,en(GULD),{d:1.9,g:95,blink:1})}
    else if(type===3)for(let i=0;i<n(150);i++){const v=i/n(150)*6.283,f=(i%3?1:.6)*21*k;til(x,y,16*Math.sin(v)**3*f,-(13*Math.cos(v)-5*Math.cos(2*v)-2*Math.cos(3*v)-Math.cos(4*v))*f,1.9+R()*.3,4.6,i%3?"#ff3d6e":"#ffb3c7",{d:1.35,g:45})}
    else if(type===4)for(let i=0;i<n(26);i++){const v=i/n(26)*6.283,f=(250+R()*90)*k;til(x,y,Math.cos(v)*f,Math.sin(v)*f,.75+R()*.12,7,farver[i%farver.length],{del:1,d:1})}
    else for(let i=0;i<n(230);i++){const v=R()*6.283,f=Math.pow(R(),.45)*470*k;til(x,y,Math.cos(v)*f,Math.sin(v)*f,1.3+R()*1,4.4,farver[i%farver.length],{knit:type===5&&R()<.5})}}
  function spraeng(r,x,y,b,h){
    ryst=26;glimt.push({x,y,r:720,l:.6,m:.6,f:"#ffffff"});for(const q of r.b.punkter){const v=R()*.5+.75,px=q[0]*b,py=q[1]*h;til(x+px,y+py,px*5.2*v+(R()-.5)*130,py*4.2*v+(R()-.5)*130-60,1.3+R()*1.3,5.4,q[2],{d:1.7,g:120})}
    bombe(x,y,r.b.farver,r.i%6,1.35);navne.push({t:0,x,y,v:r.navn});lyd.knitter();
    for(let i=0;i<4;i++)om(.32+i*.24+R()*.1,()=>bombe(Math.max(90,Math.min(W-90,x+(R()-.5)*560)),Math.max(70,Math.min(H*.62,y+(R()-.5)*270)),i%2?REGN.slice(i):r.b.farver.concat("#fff"),(r.i+i+1)%6,.55+R()*.3))}
  function skriv(linjer){const c=document.createElement("canvas");c.width=W;c.height=H;const x=c.getContext("2d");x.textAlign="center";x.fillStyle="#fff";let y=H*.36;for(const[t,s]of linjer){x.font=`900 ${s}px Spil,'Avenir Next',system-ui,sans-serif`;x.fillText(t,W/2,y);y+=s*1.55}const d=x.getImageData(0,0,W,H).data,l=[],skridt=kraft>.7?7:9;for(let y=0;y<H;y+=skridt)for(let q=0;q<W;q+=skridt)if(d[(y*W+q)*4+3]>120)l.push({x:q,y,a:W/2+(R()-.5)*300,b:H*.45+(R()-.5)*160,f:en(R()<.7?GULD:REGN),t:R()*.5});bog={t:0,l}}
  const F={farver:{GULD,REGN},bombe:(x,y,k,type,farver)=>bombe(x*W,y*H,farver||REGN,type,k),glimt(){ryst=30;glimt.push({x:W/2,y:H*.4,r:1100,l:.8,m:.8,f:"#fff"})},send(url,navn,i){raketbillede(url).then(b=>koe.push({b,navn,i}),()=>{})},ledig:()=>!koe.length&&!raketter.length&&T>klarTil,
    finale(){lyd.floejt();for(let i=0;i<48;i++)om(.1+i*.2+R()*.12,()=>bombe(80+R()*(W-160),60+R()*H*.48,i%3?[en(REGN),en(REGN),"#fff"]:GULD,i%6,.6+R()*.55));om(1.5,()=>{ryst=30;glimt.push({x:W/2,y:H*.4,r:1100,l:.8,m:.8,f:"#fff"});lyd.brag(1.6);skriv([["GODT NYTÅR",150],[String(NYTAAR()),230]])})}};
  function mal(nu){if(g.canvas.isConnected)levende=true;else if(levende)return;requestAnimationFrame(mal);const raa=(nu-foer)/1000,dt=Math.min(.05,raa);foer=nu;T+=dt;
    /* Kan fjernsynet ikke følge med, bruges der færre gnister */
    if(raa>.045&&raa<.5){kraft=Math.max(.35,kraft-.015);maks=Math.max(900,maks-25)}
    for(let i=plan.length;i--;)if(plan[i][0]<=T)plan.splice(i,1)[0][1]();
    if(koe.length&&T>=naeste&&raketter.length<3){const r=koe.shift(),spor=[.5,.24,.76,.38,.64][r.i%5];raketter.push(Object.assign(r,{t:0,x:W*spor,top:H*(.33+(r.i%3)*.05)}));naeste=T+.9;klarTil=T+6;lyd.floejt()}
    g.globalCompositeOperation="source-over";g.globalAlpha=1-Math.pow(.0009,dt);g.drawImage(him,0,0);g.globalAlpha=1;g.globalCompositeOperation="lighter";
    for(let i=glimt.length;i--;){const q=glimt[i];q.l-=dt;if(q.l<=0){glimt.splice(i,1);continue}const a=q.l/q.m,d=g.createRadialGradient(q.x,q.y,0,q.x,q.y,q.r);d.addColorStop(0,"#fff");d.addColorStop(.25,q.f);d.addColorStop(1,"#0000");g.globalAlpha=a*a*.13;g.fillStyle=d;g.fillRect(q.x-q.r,q.y-q.r,q.r*2,q.r*2)}
    for(let i=p.length;i--;){const q=p[i];q.l-=dt;if(q.l<=0){p[i]=p[p.length-1];p.pop();if(q.del)for(let n=0;n<9;n++){const v=n/9*6.283;til(q.x,q.y,Math.cos(v)*150,Math.sin(v)*150,.9+R()*.3,4,q.f)}else if(q.knit)til(q.x,q.y,0,0,.08,7,"#fff",{g:0});continue}
      const e=1-q.d*dt;q.vx*=e;q.vy=q.vy*e+q.g*dt;q.x+=q.vx*dt;q.y+=q.vy*dt;const a=q.l/q.m;if(q.blink&&a<.5&&R()<.4)continue;g.globalAlpha=Math.min(1,a*1.7);g.fillStyle=a>.95?"#fff":q.f;const s=q.s*(.5+a*.5);g.fillRect(q.x-s/2,q.y-s/2,s,s)}
    g.globalAlpha=1;o.clearRect(0,0,W,H);
    for(let i=raketter.length;i--;){const r=raketter[i];r.t+=dt;const op=2.1,u=Math.min(1,r.t/op),e=1-Math.pow(1-u,2.4),k=Math.min(H*.52/r.b.c.height,W*.3/r.b.c.width),b=r.b.c.width*k,h=r.b.c.height*k,slut=Math.max(0,(r.t-op)/.4),x=r.x+Math.sin(r.t*5)*16*(1-u)+(R()-.5)*slut*22,y=H+h*.6+(r.top-H-h*.6)*e+(R()-.5)*slut*22;
      for(let n=0;n<7*kraft;n++)til(x+(R()-.5)*b*.22,y+h*.5,(R()-.5)*120,190+R()*300,.35+R()*.5,4+R()*5,en(["#fff3b0","#ffb52e","#ff6a1f"]),{g:150});
      const fl=h*(.26+R()*.14)*(1-slut*.6),d=o.createLinearGradient(0,y+h*.45,0,y+h*.5+fl);d.addColorStop(0,"#fff");d.addColorStop(.3,"#ffd24a");d.addColorStop(1,"#ff3d0000");o.fillStyle=d;o.beginPath();o.moveTo(x-b*.13,y+h*.46);o.quadraticCurveTo(x-b*.1,y+h*.5+fl*.6,x,y+h*.5+fl);o.quadraticCurveTo(x+b*.1,y+h*.5+fl*.6,x+b*.13,y+h*.46);o.fill();
      o.save();o.translate(x,y);o.rotate(Math.sin(r.t*5)*.07*(1-u));const st=1+slut*.16;o.scale(st,st);o.drawImage(r.b.c,-b/2,-h/2,b,h);if(slut>0){o.globalCompositeOperation="lighter";o.globalAlpha=slut*.8;o.drawImage(r.b.c,-b/2,-h/2,b,h)}o.restore();
      if(slut>=1){raketter.splice(i,1);spraeng(r,x,y,b,h)}}
    for(let i=navne.length;i--;){const n=navne[i];n.t+=dt;if(n.t>2.6){navne.splice(i,1);continue}const s=n.t<.3?1.25*n.t/.3:1+.25*Math.max(0,1-(n.t-.3)*5);o.save();o.translate(n.x,n.y);o.scale(s,s);o.globalAlpha=Math.min(1,(2.6-n.t)*2);o.font=`900 ${n.v.length>9?72:104}px Spil,'Avenir Next',system-ui,sans-serif`;o.textAlign="center";o.textBaseline="middle";o.lineJoin="round";o.lineWidth=18;o.strokeStyle="#0b0a24";o.strokeText(n.v,0,0);o.fillStyle="#ffd24a";o.fillText(n.v,0,0);o.restore()}
    if(bog){bog.t+=dt;for(const q of bog.l){const u=Math.max(0,Math.min(1,(bog.t-q.t)/.8)),e=1-Math.pow(1-u,3),s=(R()<.08?8:5)*Math.min(1,u*3);o.globalAlpha=.75+R()*.25;o.fillStyle=q.f;o.fillRect(q.a+(q.x-q.a)*e-s/2,q.b+(q.y-q.b)*e-s/2,s,s)}o.globalAlpha=1}
    ryst*=Math.exp(-dt*5);boks.style.transform=ryst>.6?`translate(${(R()-.5)*ryst}px,${(R()-.5)*ryst}px) scale(1.03)`:""}
  requestAnimationFrame(mal);return F}
/* Bomben springer på stedet: glimt, trykbølge, ild og røg oven på alt andet */
function spraengHer(x,y){const c=document.createElement("canvas"),W=c.width=1280,H=c.height=Math.round(1280*innerHeight/innerWidth),k=W/innerWidth,g=c.getContext("2d"),R=Math.random,t0=performance.now(),p=[];c.style.cssText="position:fixed;inset:0;width:100vw;height:100vh;z-index:30;pointer-events:none";document.body.append(c);x*=k;y*=k;
  for(let i=0;i<230;i++){const v=R()*6.283,f=Math.pow(R(),.5)*780;p.push({x,y,vx:Math.cos(v)*f,vy:Math.sin(v)*f-90,l:.5+R()*1.3,s:4+R()*9,f:["#fff3b0","#ffc145","#ff8a2b","#ff4d3d"][Math.floor(R()*4)]})}
  const roeg=Array.from({length:16},()=>({v:R()*6.283,a:40+R()*110,r:40+R()*60}));let foer=t0;
  (function mal(nu){const t=Math.max(0,nu-t0)/1000,dt=Math.min(.05,Math.max(0,nu-foer)/1000);foer=nu;if(t>2)return c.remove();requestAnimationFrame(mal);g.clearRect(0,0,W,H);
    for(const q of roeg){g.globalAlpha=Math.max(0,.4-t*.55);g.fillStyle="#2a2333";g.beginPath();g.arc(x+Math.cos(q.v)*q.a*Math.min(1.5,t*3),y+Math.sin(q.v)*q.a*Math.min(1.5,t*3)-t*45,q.r*Math.min(1.3,.3+t*2.5),0,7);g.fill()}
    g.globalCompositeOperation="lighter";if(t<.55){const u=t/.55,r=130+u*330,d=g.createRadialGradient(x,y,0,x,y,r);d.addColorStop(0,`rgba(255,255,235,${1-u})`);d.addColorStop(.35,`rgba(255,170,50,${.85*(1-u)})`);d.addColorStop(1,"rgba(255,60,0,0)");g.globalAlpha=1;g.fillStyle=d;g.fillRect(x-r,y-r,r*2,r*2)}
    if(t<.8){g.globalAlpha=1-t/.8;g.strokeStyle="#ffe9b8";g.lineWidth=16*(1-t/.8)+1;g.beginPath();g.arc(x,y,t*720,0,7);g.stroke()}
    for(const q of p){if((q.l-=dt)<=0)continue;q.vx*=1-1.6*dt;q.vy=q.vy*(1-1.6*dt)+420*dt;q.x+=q.vx*dt;q.y+=q.vy*dt;g.globalAlpha=Math.min(1,q.l*2);g.fillStyle=q.f;g.beginPath();g.arc(q.x,q.y,q.s*Math.min(1,q.l+.3),0,7);g.fill()}g.globalCompositeOperation="source-over"})(t0)}

/* Dyst-banen: isflagen og curlingbanen med spillernes ansigter. Bruges af både fjernsyn og telefon */
if(!CanvasRenderingContext2D.prototype.roundRect)CanvasRenderingContext2D.prototype.roundRect=function(x,y,b,h){this.rect(x,y,b,h)};      // ældre telefoner
const ANSIGTER=new Map();function ansigtsbillede(f){if(!f)return null;let i=ANSIGTER.get(f);if(!i){i=new Image();i.src="/foto/"+f;ANSIGTER.set(f,i)}return i.complete&&i.naturalWidth?i:null}
const FLAGE=new Image();
function lavArena(variant,stoed,tv){
  if(variant==="is"&&!FLAGE.src)FLAGE.src="/bane/flage.webp";const spor=[];
  const W=800,c=document.createElement("canvas");c.width=c.height=W;c.className="arena";const g=c.getContext("2d"),k=W/2/116,X=v=>W/2+v*k;
  const a={c,variant,R:100,r:9,folk:[],jeg:null,pil:null,film:null,k};let levende=false,isR=100,naeste=0;const revner=Array.from({length:9},(_,i)=>[i*.7+Math.random()*.4,.25+Math.random()*.4,Math.random()*.5-.25]);
  a.start=film=>{a.film=film;a.t0=performance.now()+500;naeste=0};a.tid=()=>a.film?(performance.now()-a.t0)/1000:0;
  const baggrund=T=>{
    if(tv&&variant==="is"&&FLAGE.naturalWidth){const R=isR*k;g.strokeStyle="#bfeaff";for(let i=0;i<4;i++){const u=((T*.22+i/4)%1);g.globalAlpha=.4*(1-u);g.lineWidth=5*(1-u)+1;g.beginPath();g.arc(W/2,W/2+6,Math.min(W/2-4,R+4+u*70),0,7);g.stroke()}g.globalAlpha=1;
      g.fillStyle="#03102a88";g.beginPath();g.ellipse(W/2+6,W/2+16,R*1.01,R*1.01,0,0,7);g.fill();g.save();g.translate(W/2,W/2);g.rotate(Math.sin(T*.35)*.02);g.drawImage(FLAGE,-R*1.045,-R*1.045,R*2.09,R*2.09);g.restore();return}
    if(tv&&variant!=="is"){g.save();g.shadowColor="#0b3a6680";g.shadowBlur=14;for(const[r,f]of[[38,"#2f7df6"],[30,"#f4fbff"],[22,"#f0402f"],[9,"#ffc145"]]){const q=g.createRadialGradient(X(-12),X(-58),2,X(0),X(-45),r*k);q.addColorStop(0,"#ffffff");q.addColorStop(.35,f);q.addColorStop(1,f);g.globalAlpha=.9;g.fillStyle=q;g.beginPath();g.arc(X(0),X(-45),r*k,0,7);g.fill();g.shadowBlur=0}g.restore();
      g.strokeStyle="#e0301f";g.lineWidth=7;g.globalAlpha=.75;g.beginPath();g.moveTo(X(-78),X(58));g.lineTo(X(78),X(58));g.stroke();g.globalAlpha=1;g.lineCap="round";for(const q of spor){g.globalAlpha=.5;g.strokeStyle="#ffffff";g.lineWidth=a.r*k*.7;g.beginPath();q.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.stroke()}g.globalAlpha=1;return}
    if(variant==="is"){const v=g.createRadialGradient(W/2,W/2,80,W/2,W/2,W*.6);v.addColorStop(0,"#2b7fc4");v.addColorStop(1,"#0b2f66");g.fillStyle=v;g.beginPath();g.roundRect(0,0,W,W,60);g.fill();g.strokeStyle="#ffffff30";g.lineWidth=4;
      for(let i=0;i<4;i++){const r=(isR+6+((T*7+i*9)%36))*k;g.globalAlpha=Math.max(0,1-r/(W*.62));g.beginPath();g.arc(W/2,W/2+10,r,0,7);g.stroke()}g.globalAlpha=1;
      const R=isR*k;g.fillStyle="#6fa9cf";g.beginPath();g.arc(W/2,W/2+20,R,0,7);g.fill();const s=g.createRadialGradient(W*.42,W*.38,20,W/2,W/2,R);s.addColorStop(0,"#ffffff");s.addColorStop(1,"#cdeaf8");g.fillStyle=s;g.beginPath();g.arc(W/2,W/2,R,0,7);g.fill();
      g.strokeStyle="#9ccbe6";g.lineWidth=3;for(const[v,l,b]of revner){g.beginPath();g.moveTo(W/2+Math.cos(v)*R*.98,W/2+Math.sin(v)*R*.98);g.lineTo(W/2+Math.cos(v+b*.4)*R*(1-l*.5),W/2+Math.sin(v+b*.4)*R*(1-l*.5));g.lineTo(W/2+Math.cos(v+b)*R*(1-l),W/2+Math.sin(v+b)*R*(1-l));g.stroke()}
      g.strokeStyle="#ff6f59";g.lineWidth=6;g.setLineDash([16,14]);g.beginPath();g.arc(W/2,W/2,R-4,0,7);g.stroke();g.setLineDash([])}
    else{const v=g.createLinearGradient(0,0,0,W);v.addColorStop(0,"#eaf7fd");v.addColorStop(1,"#c3e2f1");g.fillStyle=v;g.beginPath();g.roundRect(0,0,W,W,50);g.fill();
      for(const[r,f]of[[38,"#3d8bff"],[30,"#ffffff"],[22,"#ff4d3d"],[9,"#ffc145"]]){g.fillStyle=f;g.beginPath();g.arc(X(0),X(-45),r*k,0,7);g.fill()}g.strokeStyle="#ff6f59";g.lineWidth=5;g.beginPath();g.moveTo(30,X(58));g.lineTo(W-30,X(58));g.stroke();g.strokeStyle="#0002";g.beginPath();g.moveTo(X(0),20);g.lineTo(X(0),W-20);g.stroke()}};
  const brik=(p,x,y,st)=>{const r=a.r*k*st,i=ansigtsbillede(p.foto);if(r<2)return;g.fillStyle="#0004";g.beginPath();g.ellipse(x+5,y+r*.34,r*1.04,r*.98,0,0,7);g.fill();g.fillStyle="#2a2140";g.beginPath();g.arc(x,y+r*.2,r*1.05,0,7);g.fill();g.save();g.beginPath();g.arc(x,y,r,0,7);g.fillStyle=p.farve;g.fill();g.clip();if(i)g.drawImage(i,x-r,y-r,r*2,r*2);else{g.fillStyle="#fff";g.font="900 "+r*1.1+"px Spil,sans-serif";g.textAlign="center";g.textBaseline="middle";g.fillText(p.navn[0].toUpperCase(),x,y+r*.06)}g.restore();
    g.lineWidth=r*.16;g.strokeStyle=p.id===a.jeg?"#ff4d3d":p.farve;g.beginPath();g.arc(x,y,r,0,7);g.stroke();g.strokeStyle="#ffffffb0";g.lineWidth=r*.07;g.beginPath();g.arc(x,y,r*1.03,3.5,5);g.stroke();g.fillStyle="#ffc145";g.strokeStyle="#a86b00";g.lineWidth=2;g.beginPath();g.moveTo(x-r*.42,y-r*.86);g.lineTo(x+r*.1,y-r*1.75);g.lineTo(x+r*.5,y-r*.8);g.closePath();g.fill();g.stroke()};
  const navn=(p,x,y)=>{const t=p.id===a.jeg?"Dig":p.navn;g.font="900 "+(a.r>8?25:21)+"px Spil,sans-serif";g.textAlign="center";g.textBaseline="top";if(tv){const b=g.measureText(t).width+18;g.fillStyle="#180d36d9";g.beginPath();g.roundRect(x-b/2,y+2,b,a.r>8?30:26,15);g.fill();g.fillStyle="#fff";g.fillText(t,x,y+6);return}g.lineWidth=6;g.lineJoin="round";g.strokeStyle="#fff";g.strokeText(t,x,y);g.fillStyle="#1d1238";g.fillText(t,x,y)};
  function mal(nu){if(c.isConnected)levende=true;else if(levende)return;requestAnimationFrame(mal);const T=nu/1000;isR+=(a.R-isR)*.05;g.clearRect(0,0,W,W);baggrund(T);const F=a.film,t=Math.max(0,a.tid()),l=[];
    for(const p of a.folk){let x=p.x,y=p.y,st=1;if(F){const f=F.f[p.id];if(!f)continue;const m=f.length/2-1,q=Math.min(m,t*20),i=Math.floor(q),j=Math.min(m,i+1),u=q-i;x=f[i*2]+(f[j*2]-f[i*2])*u;y=f[i*2+1]+(f[j*2+1]-f[i*2+1])*u;const ud=F.ud[p.id];if(ud!==undefined&&t>ud){st=Math.max(0,1-(t-ud)*2.4);const z=(t-ud)/.9;if(z<1){g.strokeStyle="rgba(255,255,255,"+(1-z)+")";g.lineWidth=9*(1-z)+1;for(const o of[.6,1]){g.beginPath();g.arc(X(x),X(y),(8+34*z*o)*k*.5,0,7);g.stroke()}g.fillStyle="rgba(200,235,255,"+(1-z)+")";for(let d=0;d<9;d++){const v=d*.7;g.beginPath();g.arc(X(x)+Math.cos(v)*z*90,X(y)+Math.sin(v)*z*90-60*z*(1-z)*2,9*(1-z)+2,0,7);g.fill()}}}}
      if(x===undefined)continue;l.push([p,X(x),X(y),st]);if(tv&&F&&variant!=="is"){const q=p.spor||(p.spor=[]);if(!spor.includes(q))spor.push(q);const z=q[q.length-1];if(q.length<90&&(!z||Math.hypot(z[0]-X(x),z[1]-X(y))>9))q.push([X(x),X(y)])}}
    if(F){while(naeste<F.stoed.length&&F.stoed[naeste][0]<=t){if(stoed&&t-F.stoed[naeste][0]<.3)stoed("stoed",F.stoed[naeste][1]);naeste++}if(stoed)for(const[i,ud]of Object.entries(F.ud))if(t>ud&&!(F.sagt||(F.sagt={}))[i]){F.sagt[i]=1;stoed("plask",1)}}
    l.sort((p,q)=>p[2]-q[2]);l.forEach(([p,x,y,st])=>brik(p,x,y,st));l.slice().sort((p,q)=>p[1]-q[1]).forEach(([p,x,y,st],i)=>{if(st===1)navn(p,x,tv&&variant!=="is"&&i%2&&y>X(58)?y-a.r*k*1.75-34:y+a.r*k+3)});
    if(F&&F.point&&t*20>=Math.max(...Object.values(F.f).map(f=>f.length/2-1)))l.forEach(([p,x,y,st])=>{const v=F.point[p.id];if(st===1&&v){g.font="900 58px Spil,sans-serif";g.textAlign="center";g.textBaseline="bottom";g.lineWidth=12;g.strokeStyle="#1d1238";g.strokeText("+"+v,x,y-a.r*k*1.2);g.fillStyle="#ffc145";g.fillText("+"+v,x,y-a.r*k*1.2)}});
    if(a.pil){const p=a.folk.find(p=>p.id===a.jeg),q=Math.hypot(...a.pil);if(p&&q>.04){const x=X(p.x),y=X(p.y),L=q*330,v=Math.atan2(a.pil[1],a.pil[0]);g.save();g.translate(x,y);g.rotate(v);g.fillStyle="hsl("+(130-130*q)+" 85% 45%)";g.strokeStyle="#1d1238";g.lineWidth=5;g.beginPath();g.moveTo(a.r*k,-13);g.lineTo(a.r*k+L,-13);g.lineTo(a.r*k+L,-34);g.lineTo(a.r*k+L+52,0);g.lineTo(a.r*k+L,34);g.lineTo(a.r*k+L,13);g.lineTo(a.r*k,13);g.closePath();g.fill();g.stroke();g.restore()}}}
  requestAnimationFrame(mal);return a}
const spillerfarve=(l,id)=>{const n=l.map(p=>p.id).sort().indexOf(id);return"hsl("+(n*137.5+20)%360+" 72% 52%)"};
/* Hel krop i gallauniform, med spillerens ansigt som hoved. Brystet er tomt, så der er plads til ordner */
function uniform(g,foto){
  const f=(c,...p)=>{g.fillStyle=c;g.beginPath();p.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fill()},rund=(c,x,y,rx,ry)=>{g.fillStyle=c;g.beginPath();g.ellipse(x,y,rx,ry,0,0,7);g.fill()},stok=(c,b,...p)=>{g.strokeStyle=c;g.lineWidth=b;g.lineCap=g.lineJoin="round";g.beginPath();p.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.stroke()};
  const blaa="#24407e",lys="#33549c",guld="#f0b429",sort="#1b1f2e",hud="#f1c39c";
  g.save();rund("#0002",320,622,170,14);
  f(sort,[250,400],[390,400],[384,592],[326,592],[320,452],[314,592],[256,592]);stok(guld,5,[261,432],[266,584]);stok(guld,5,[379,432],[374,584]);
  f("#0c0e16",[250,584],[314,584],[314,618],[228,618],[232,602]);f("#0c0e16",[390,584],[326,584],[326,618],[412,618],[408,602]);
  stok(blaa,46,[232,262],[192,350],[186,414]);stok(blaa,46,[408,262],[448,350],[454,414]);stok(guld,9,[166,404],[208,408]);stok(guld,9,[474,404],[432,408]);rund("#fff",185,440,21,24);rund("#fff",455,440,21,24);
  f(blaa,[270,228],[370,228],[424,250],[408,340],[410,440],[230,440],[232,340],[216,250]);f(lys,[270,228],[320,240],[320,440],[230,440],[232,340],[216,250]);
  stok(guld,5,[320,246],[320,438]);for(const y of[268,302,336,406])rund(guld,320,y,8,8);
  f(sort,[231,364],[409,364],[409,388],[231,388]);g.fillStyle=guld;g.fillRect(301,360,38,32);g.fillStyle=sort;g.fillRect(309,368,22,16);
  for(const x of[222,418]){rund(guld,x,246,36,13);for(let i=-3;i<4;i++)stok(guld,5,[x+i*10,250],[x+i*11,270])}
  f(hud,[290,196],[350,196],[354,232],[286,232]);f(guld,[280,218],[360,218],[366,240],[274,240]);
  g.beginPath();g.ellipse(320,138,82,92,0,0,7);g.fillStyle=hud;g.fill();if(foto){g.save();g.clip();g.drawImage(foto,220,38,200,200);g.restore()}g.lineWidth=4;g.strokeStyle="#14292a";g.beginPath();g.ellipse(320,138,82,92,0,0,7);g.stroke();
  g.restore()}
