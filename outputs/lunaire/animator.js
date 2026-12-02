'use strict';
(function(global){
 const data=global.NOELLE_ANIM;
 if(!data)throw new Error('Missing Noelle animation manifest');
 const images={};
 const ready=Promise.all(Object.entries(data.states).map(([key,s])=>{const im=new Image();images[key]=im;im.src=s.image;return im.decode().then(()=>{if(im.width!==data.frameWidth*s.frames||im.height!==data.frameHeight*8)throw new Error('Invalid atlas '+key);});}));
 function direction(angle){return ((Math.round(angle/(Math.PI/4))%8)+8)%8;}
 function sample(state,time,angle){
  if(!data.states[state])throw new Error('Unknown Noelle state: '+state);
  const clip=data.states[state];
  const t=Math.max(0,time);
  const frame=clip.loop?Math.floor(t/clip.duration*clip.frames)%clip.frames:Math.min(clip.frames-1,Math.floor(t/clip.duration*clip.frames));
  return {state,frame,direction:direction(angle),directionName:data.directions[direction(angle)],clip};
 }
 function draw(ctx,{x,y,scale=1,angle=0,state='idle',time=0,alpha=1}){
  const s=sample(state,time,angle),im=images[state];
  if(!im.complete||!im.naturalWidth)return s;
  ctx.save();ctx.globalAlpha*=alpha;
  ctx.drawImage(im,s.frame*data.frameWidth,s.direction*data.frameHeight,data.frameWidth,data.frameHeight,x-data.pivot[0]*scale,y-data.pivot[1]*scale,data.frameWidth*scale,data.frameHeight*scale);
  ctx.restore();return s;
 }
 global.NoelleAnimator={ready,draw,sample,direction,data};
})(window);
