'use strict';
/* Atmospheric depth pass: dynamic light, dust, reflections, fog and edge foreground.
 * It never paints over the navigation center with opaque shapes; all blurred props live at the four edges. */
(function(global){
  const TAU=Math.PI*2;
  const motes=Array.from({length:78},(_,i)=>({x:(i*149.7)%1080,y:120+(i*83.1)%540,s:.45+(i%5)*.22,drift:3+(i%7)*1.7,phase:i*1.618}));
  const dust=Array.from({length:22},(_,i)=>({x:(i*227.3)%1080,y:120+(i*137.9)%520,r:12+(i%6)*5,phase:i*2.31}));
  // Coordinates measured against the 1080x720 room artwork, not guessed screen positions.
  const lamps=[[49,177,66],[164,136,64],[227,209,77],[394,145,70],[397,34,55],[190,430,87],[256,665,73],[863,602,99],[528,35,128]];
  let enabled=true,quality='full',depth=true,ready=false,px=0,py=0,shock=0,lastClock=0;
  let blurredEdges,frontPalm,topDrape,crystal,fogSprite,vignette;
  function surface(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c;}
  function featherEdgeMask(){
    const mask=surface(1080,720),c=mask.getContext('2d');
    for(const [x0,y0,x1,y1,rect] of [[0,0,105,0,[0,0,105,720]],[1080,0,975,0,[975,0,105,720]],[0,0,0,72,[0,0,1080,72]],[0,720,0,632,[0,632,1080,88]]]){
      const g=c.createLinearGradient(x0,y0,x1,y1);g.addColorStop(0,'#ffffff');g.addColorStop(.34,'#ffffffb3');g.addColorStop(1,'#ffffff00');c.fillStyle=g;c.fillRect(...rect);
    }return mask;
  }
  function prepare(lobby){
    if(ready||!lobby.naturalWidth)return;
    blurredEdges=surface(1080,720);const b=blurredEdges.getContext('2d');b.filter='blur(5px)';b.drawImage(lobby,-9,-6,1098,732);b.filter='none';b.globalCompositeOperation='destination-in';b.drawImage(featherEdgeMask(),0,0);
    frontPalm=surface(340,300);const p=frontPalm.getContext('2d');
    for(let i=0;i<11;i++){
      p.save();p.translate(24,278);p.rotate(-1.62+i*.142);
      const len=175+(i%4)*31;
      p.strokeStyle='#20251b';p.lineWidth=3;p.beginPath();p.moveTo(0,0);p.quadraticCurveTo(len*.5,-12,len,0);p.stroke();
      for(let k=1;k<10;k++){const x=len*k/11,w=(Math.sin(k/11*Math.PI)*31+9)*(i%2?.88:1);
        for(const s of [-1,1]){p.beginPath();p.moveTo(x-7,0);p.quadraticCurveTo(x+10,s*w,x+30,s*w*.75);p.quadraticCurveTo(x+22,s*w*.16,x+8,0);p.closePath();const g=p.createLinearGradient(x,0,x,s*w);g.addColorStop(0,'#101611');g.addColorStop(.62,'#2b2e20');g.addColorStop(1,'#5d594030');p.fillStyle=g;p.fill();}}
      p.restore();
    }
    const palmBlur=surface(340,300),pb=palmBlur.getContext('2d');pb.filter='blur(3.3px)';pb.drawImage(frontPalm,0,0);frontPalm=palmBlur;
    topDrape=surface(390,142);const d=topDrape.getContext('2d');d.filter='blur(2.8px)';
    const velvet=d.createLinearGradient(0,0,0,118);velvet.addColorStop(0,'#080b0e');velvet.addColorStop(.52,'#25231e');velvet.addColorStop(1,'#090c0e');
    d.fillStyle=velvet;d.beginPath();d.moveTo(-10,-10);d.lineTo(380,-10);d.bezierCurveTo(280,25,172,91,0,104);d.closePath();d.fill();
    d.strokeStyle='#8e75485e';d.lineWidth=3;d.beginPath();d.moveTo(0,103);d.bezierCurveTo(168,95,292,30,380,0);d.stroke();
    for(let i=0;i<12;i++){d.strokeStyle=i%2?'#b7a27713':'#03060a70';d.lineWidth=4;d.beginPath();d.moveTo(i*28,0);d.quadraticCurveTo(i*22,36,i*17,90-i*3.7);d.stroke();}
    crystal=surface(48,150);const k=crystal.getContext('2d');k.filter='blur(2px)';k.strokeStyle='#978467bb';k.lineWidth=1.5;k.beginPath();k.moveTo(24,0);k.lineTo(24,101);k.stroke();
    k.fillStyle='#d1b7835c';k.strokeStyle='#e5d0a770';k.beginPath();k.moveTo(24,91);k.lineTo(33,113);k.lineTo(24,139);k.lineTo(15,113);k.closePath();k.fill();k.stroke();k.strokeStyle='#f7e3b48a';k.beginPath();k.moveTo(24,92);k.lineTo(24,138);k.stroke();
    fogSprite=surface(400,150);const f=fogSprite.getContext('2d');
    for(let i=0;i<23;i++){const x=(i*73)%390,y=35+(i*37)%80,r=24+(i%5)*11;const g=f.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,'#c2c9b92b');g.addColorStop(.45,'#a4b5b815');g.addColorStop(1,'#a4b5b800');f.fillStyle=g;f.fillRect(x-r,y-r,r*2,r*2);}
    vignette=surface(1080,720);const v=vignette.getContext('2d');const vg=v.createRadialGradient(545,393,245,545,393,655);vg.addColorStop(0,'#06091000');vg.addColorStop(.55,'#0609100a');vg.addColorStop(.82,'#0507095c');vg.addColorStop(1,'#030507bd');v.fillStyle=vg;v.fillRect(0,0,1080,720);
    ready=true;
  }
  function tick(dt,o={}){if(!enabled)return;const blend=1-Math.exp(-Math.max(0,dt)*3.2);const tx=(o.focusX===undefined?540:o.focusX)-540,ty=(o.focusY===undefined?360:o.focusY)-360;px+=(Math.max(-1,Math.min(1,tx/540))*5-px)*blend;py+=(Math.max(-1,Math.min(1,ty/360))*3-py)*blend;shock=Math.max(0,shock-dt*2.4);}
  function pulse(strength=1){shock=Math.max(shock,Math.min(1,strength));}
  function circle(ctx,x,y,r,fill){ctx.beginPath();ctx.arc(x,y,r,0,TAU);ctx.fillStyle=fill;ctx.fill();}
  function glow(ctx,x,y,r,core,alpha){const g=ctx.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,core);g.addColorStop(1,'transparent');ctx.globalAlpha=alpha;circle(ctx,x,y,r,g);ctx.globalAlpha=1;}
  function leaf(ctx,x,y,len,width,angle,color,alpha){
    ctx.save();ctx.translate(x,y);ctx.rotate(angle);ctx.globalAlpha=alpha;ctx.fillStyle=color;ctx.beginPath();
    ctx.moveTo(0,0);ctx.bezierCurveTo(len*.24,-width,len*.78,-width*.8,len,0);ctx.bezierCurveTo(len*.72,width*.8,len*.25,width,0,0);ctx.closePath();ctx.fill();
    ctx.strokeStyle='#d6b67a66';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(len*.86,0);ctx.stroke();ctx.restore();ctx.globalAlpha=1;
  }
  function drawBack(ctx,o){
    if(!enabled)return;
    const {clock=0,focusX=540,intensity=1}=o||{};
    lastClock=clock;ctx.save();
    if(ready&&depth&&quality==='full')ctx.drawImage(blurredEdges,0,0);
    // Room-scale low haze lies behind entities, never over bullets or enemy telegraphs.
    if(ready){ctx.globalAlpha=.10;for(let i=0;i<3;i++){const fx=-170+i*450+Math.sin(clock*.11+i*2)*55;ctx.drawImage(fogSprite,fx,500+Math.sin(clock*.17+i)*24,570,170);}ctx.globalAlpha=1;}
    // Additional fronds bend about the existing plant crowns; furniture remains stationary.
    for(const [x,y,side,scale] of [[117,224,1,.67],[432,91,-1,.55],[918,284,-1,.55],[1031,581,-1,.83]]){
      ctx.save();ctx.translate(x,y);ctx.scale(scale*side,scale);for(let j=0;j<6;j++){const a=-2.15+j*.42+Math.sin(clock*.8+j*1.2+x)*.06;leaf(ctx,0,3,36+(j%3)*12,4.3,a,'#343827',.44);}ctx.restore();
    }
    // Warm pools breathe independently, making the hotel feel inhabited rather than static.
    for(let i=0;i<lamps.length;i++){
      const [x,y,r]=lamps[i],flicker=1+Math.sin(clock*(3.2+i*.19)+i*1.7)*.045+Math.sin(clock*(8.3+i*.13))* .018;
      ctx.globalCompositeOperation='screen';
      glow(ctx,x,y,r*flicker,'#ffbd6048',.72*intensity);glow(ctx,x,y,r*.33*flicker,'#ffe5a575',.42*intensity);
      // Match the existing lamp cores; no double painted flames outside the actual fixture.
      ctx.globalAlpha=.24+.14*Math.sin(clock*2.5+i);circle(ctx,x,y,1.1+flicker,'#ffecd0');ctx.globalAlpha=1;
      if(i===2||i===3||i===5||i===7){ctx.save();ctx.translate(x+Math.sin(clock*.6+i)*3,y+48);ctx.scale(.42,1);glow(ctx,0,0,35,'#ddb36533',.34*intensity);ctx.restore();}
      ctx.globalCompositeOperation='source-over';
    }
    // Moving chandelier caustics and reflected amber ribbons on the marble.
    ctx.save();ctx.globalCompositeOperation='screen';ctx.globalAlpha=.075*intensity;
    const sweep=Math.sin(clock*.38)*22+focusX*.008;
    const rg=ctx.createLinearGradient(430+sweep,190,680+sweep,605);rg.addColorStop(0,'transparent');rg.addColorStop(.5,'#edc17d');rg.addColorStop(1,'transparent');
    ctx.fillStyle=rg;ctx.beginPath();ctx.moveTo(485+sweep,182);ctx.lineTo(585+sweep,182);ctx.lineTo(735+sweep,610);ctx.lineTo(340+sweep,610);ctx.closePath();ctx.fill();ctx.restore();
    // Slow floating dust, stronger in light cones and calmer around the player.
    for(const m of motes){const x=(m.x+Math.sin(clock*.17+m.phase)*m.drift+focusX*.006)%1080;let y=120+((m.y-120-clock*(2+m.drift*.25))%530+530)%530;const light=0.35+0.65*Math.sin((x+m.phase)%120/120*Math.PI);ctx.globalAlpha=(.10+.12*light)*intensity;circle(ctx,x,y,m.s,'#f2d39a');}
    ctx.globalAlpha=1;
    for(const d of dust){const x=d.x+Math.sin(clock*.22+d.phase)*16,y=d.y+Math.cos(clock*.15+d.phase)*12;ctx.globalAlpha=.035*intensity;ctx.strokeStyle='#d6b27a';ctx.lineWidth=1;ctx.beginPath();ctx.arc(x,y,d.r+Math.sin(clock+d.phase)*3,0,TAU);ctx.stroke();}
    // Tiny chandelier glints, a readable motion cue at the top of the room.
    ctx.globalCompositeOperation='lighter';
    for(let i=0;i<12;i++){const a=i*2.37, x=550+Math.cos(a)*42, y=45+Math.sin(a)*27;const pulse=.4+.6*Math.max(0,Math.sin(clock*2.6+i));ctx.globalAlpha=.18*pulse*intensity;circle(ctx,x,y,1.3,'#ffe7af');}
    ctx.globalCompositeOperation='source-over';ctx.globalAlpha=1;
    // Wisps of steam curl above the small table, keeping environmental motion localized.
    ctx.save();ctx.strokeStyle='#e4d6b623';ctx.lineWidth=1.5;for(let i=0;i<3;i++){const y=526-((clock*8+i*15)%48);ctx.beginPath();ctx.moveTo(149+i*4,y);ctx.bezierCurveTo(138+Math.sin(clock+i)*5,y-8,162+Math.cos(clock*.7+i)*6,y-13,150,y-23);ctx.stroke();}ctx.restore();
    if(shock>0){ctx.globalCompositeOperation='screen';glow(ctx,o.playerX||540,o.playerY||420,240,'#ffde972b',shock*.6);ctx.globalCompositeOperation='source-over';}
    ctx.restore();
  }
  function drawFront(ctx,o){
    if(!enabled)return;
    const {clock=0,intensity=1}=o||{};
    if(!ready)return;
    ctx.save();
    if(depth){
      // All soft silhouettes are preblurred once, not filtered fullscreen every frame.
      const sway=Math.sin(clock*.43)*.023+shock*Math.sin(clock*19)*.012;
      for(const side of [-1,1]){
        ctx.save();ctx.translate(side<0?-50+px:1130+px,778+py);ctx.scale(side<0?.84:-.84,.84);ctx.rotate(sway*side);ctx.globalAlpha=.85;ctx.drawImage(frontPalm,0,-300);ctx.restore();
        ctx.save();ctx.translate(side<0?-155+px:1235+px,458+py);ctx.scale(side<0?.62:-.62,.62);ctx.rotate(Math.sin(clock*.38+side)*.045);ctx.globalAlpha=.6;ctx.drawImage(frontPalm,0,-300);ctx.restore();
        ctx.save();ctx.translate(side<0?-25+px:1105+px,-27+py);ctx.scale(side<0?.9:-.9,.7);ctx.rotate(Math.sin(clock*.32+side)*.009);ctx.globalAlpha=.82;ctx.drawImage(topDrape,0,0);ctx.restore();
      }
      for(const [i,x,len] of [[0,332,112],[1,732,88],[2,802,127]]){ctx.save();ctx.translate(x+px,-43+py);ctx.rotate(Math.sin(clock*.67+i)*.045+shock*Math.sin(clock*16)*.018);ctx.globalAlpha=.57;ctx.drawImage(crystal,-24,0,48,len+42);ctx.restore();}
    }
    // Out-of-focus dust close to lens: larger, slower and translucent.
    ctx.globalCompositeOperation='screen';
    for(let i=0;i<10;i++){const x=i%2?1040+(i*17)%55:-15+(i*23)%55,y=125+((i*73+clock*(7+i))%510);ctx.globalAlpha=.05*intensity;circle(ctx,x,y,2+(i%3),'#f3d8a5');}
    ctx.globalCompositeOperation='source-over';ctx.filter='none';
    // A soft depth vignette leaves the fighting zone readable while pushing the frame edges back.
    if(depth){ctx.globalAlpha=.87;ctx.drawImage(vignette,0,0);}
    // Bottom veil moves almost imperceptibly like cool air over the marble.
    ctx.globalAlpha=.07*intensity;const fogTop=612+Math.sin(clock*.19)*12;const fog=ctx.createLinearGradient(0,fogTop,0,720);fog.addColorStop(0,'transparent');fog.addColorStop(1,'#d1ac6c');ctx.fillStyle=fog;ctx.fillRect(0,fogTop,1080,720-fogTop);
    ctx.restore();
  }
  global.SceneAmbience={prepare,tick,pulse,reset(){shock=0;px=0;py=0;},drawBack,drawFront,setEnabled(v){enabled=!!v;},toggle(){enabled=!enabled;return enabled;},setDepth(v){depth=!!v;},setQuality(v){quality=v==='low'?'low':'full';},get enabled(){return enabled;},get status(){return {enabled,depth,quality,ready,clock:lastClock,parallax:[px,py],shock,blurCached:true,centerBlurRadius:0};}};
})(window);
