import * as T from 'three'
import {put,h,tw,cos,sin,ring} from './games-core.js'

export {courseBuilder} from './golf-crown.js'

export {golfer} from './golf-swing.js'

// Raised turf bosses, scored brass bezels, an illuminated split collar and
// physical stamped numbers. Radii are all tied to the scoring plate.
export function scoringPlate(a,k,r,color,hero,index){
  const white=0xffe0b4,metal=0x43354d,ink=0x441c29
  const c=new T.Color(color),rim=c.clone().multiplyScalar(.42)
  for(const side of [-1,1]){
    k.cyl(0x242f36,r*.353*side,0,-r*.27,.71*r,.658*r,h)
  }
  const nr=hero?96:48
  const sleeve=(rad,z,depth,tint,emission=0)=>{
    const m=emission?new T.MeshBasicMaterial({color:new T.Color(tint).multiplyScalar(emission)}):new T.MeshPhongMaterial({color:tint,specular:0x5b5163,shininess:23})
    put(a,new T.CylinderGeometry(rad*r,rad*r,depth*r,nr),m,0,0,r*z,h)
  }
  sleeve(1.006,.119,.34,metal)
  sleeve(.983,.301,.187,rim)
  sleeve(.941,.467,.204,c,.98)
  sleeve(.698,.562,.069,ink)
  sleeve(.637,.598,.07,white,hero?1.91:1.332)
  if(hero){
    // Inlaid translucent sectors on the lit scoring collar.
    const bright=new T.MeshPhongMaterial({color:0xfd3675,emissive:0xff1186,emissiveIntensity:.75,shininess:61})
    for(let i=0;i<6;i++){
      const arc=new T.CylinderGeometry(.974*r,.986*r,.249*r,12,1,false,i*tw/6,.493)
      put(a,arc,bright,0,0,.444*r,h)
    }
    sleeve(.689,.573,.032,ink)
  }
  ring(a,0,0,.571*r,.953*r,.026*r,color,1.31,nr)
  ring(a,0,0,.595*r,.693*r,.029*r,c,.898,nr)
  ring(a,0,0,.638*r,.578*r,.011*r,ink,.74,nr)
  const count=hero?64:32
  for(let j=0;j<count;j++){
    const v=j*tw/count,C=cos(v),S=sin(v),mark=j%(count/8)===0
    if(!hero||mark)k.box(mark?0xffefdc:ink,.824*r*C,.824*r*S,.582*r,mark?.104*r:.053*r,(mark?.025:.014)*r,.022*r,0,0,v,mark?1.31:.78)
    k.box(j%2===0?0xb9936c:metal,.997*r*C,.997*r*S,.201*r,.054*r,tw*r/count*.862,.223*r,0,0,v)
    if(j%2===0)k.ball(ink,.497*r*C,.497*r*S,.639*r,.021*r,.021*r,.016*r,.753)
    if(hero&&j%4===0)k.ball(white,.976*r*C,.976*r*S,.293*r,.023*r,.023*r,.023*r,.82)
  }
  k.text(hero?'100':String([10,25,50,10][index%4]),0,0,.652*r,.326*r,ink,.79,.035*r,.163)
  if(hero){
    for(let j=0;j<9;j++){
      const v=tw*j/9
      k.rod(0x9d7850,[.516*r*cos(v),.516*r*sin(v),.641*r],[.563*r*cos(v),.563*r*sin(v),.641*r],r*.0072)
    }
  }
}

export function launchGantry(f){
  const trim=0xb3c1d7,brace=0x49627d,blue=0x309aff
  for(const s of [-1,1]){
    for(let j=0;j<13;j++){
      const z=j*1.184-7.4
      f.box(trim,8.783*s,3.885,z,.095,.938,.094)
      f.box(0xf8d369,8.764*s,3.507,z,.194,.187,.676)
      f.box(trim,8.783*s,4.354,z,.092,.109,1.234)
      f.box(blue,7.833*s,3.443,z,.196,.045,.789,0,0,0,2.3)
    }
    for(let j=0;j<6;j++){
      const y=1-j*4
      f.beam(trim,[s*5,y-2,0],[s*5,y+2,8],.086)
      f.box(brace,s*5,y,7.2,.172,4,.172)
      f.beam(trim,[s*5,y+2,0],[s*5,y-2,8],.086)
      f.box(brace,0,y-1.966,7.211,10,.131,.117)
    }
    for(let j=0;j<12;j++){
      const x=j*1.376-7.584
      f.box(trim,x,2.587,7.91,.083,.894,.212)
      f.beam(trim,[x,3,7.91],[x+s*1.264,1.797,7.91],.075)
      f.box(brace,x,1.76,7.947,1.467,.098,.11)
    }
    for(let j=0;j<2;j++){
      const x=s*(3.171+5.124*j)
      f.box(brace,x,8.82,-3.449,.237,10.86,.311)
      f.beam(trim,[x,3.58,-6.964],[x,11.497,-3.126],.196)
      f.box(blue,x,13.725,-3.338,.178,.231,.225,0,0,0,4.98)
    }
  }
}
