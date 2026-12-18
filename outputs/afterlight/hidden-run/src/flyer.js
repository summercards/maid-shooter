import * as T from 'three';
import {V,TAU,group,lit,pbr,orb,box,hoop,wire,add} from './studio.js';
import {loft,spar,press} from './metalwork.js';

let craft;
export function ship(o){
  if(craft){const copy=craft.clone();o.add(copy);return copy;}
  const g=group(o),ceramic=pbr(0xd1cfc4,.27,.42),panel=pbr(0x898f99,.42,.38),
        alloy=pbr(0x65717a,.65,.28),dark=pbr(0x242837,.4,.54),gasket=pbr(0x090e1a,.12,.64),
        copper=pbr(0xae6442,.49,.39),amber=lit(0xff7438,1.6),ion=lit(0x7fceff,3.3),blu=lit(0x235ee9,1.6);
  const glass=pbr(0x061c2e,.31,.15);glass.emissive.set(0x032132);
  loft(g,ceramic,[[-3.1,.038,.047,0,-.13],[-2.84,.145,.113,0,-.1],[-2.32,.236,.186,0,-.074],
    [-1.76,.355,.27],[-.86,.474,.337],[-.15,.56,.39],[.77,.52,.36],[1.28,.47,.285],[1.6,.39,.23]],.72,28);
  loft(g,dark,[[-2.81,.085,.039,0,-.19],[-1.62,.291,.17,0,-.18],[-.4,.469,.17,0,-.28],[.89,.36,.13,0,-.28],[1.49,.24,.11,0,-.18]],.61);
  loft(g,glass,[[-2.04,.08,.067,0,.18],[-1.39,.29,.282,0,.231],[-.65,.366,.42,0,.267],
    [-.184,.353,.406,0,.27],[.285,.281,.242,0,.314],[.486,.235,.125,0,.33]],.93);
  for(const [z,r,h] of [[-1.39,.29,.28],[-.64,.37,.417],[-.18,.36,.406],[.29,.28,.25]]){
    const band=hoop(g,alloy,1,.036,0,z<-1?.231:z>.1?.313:.27,z,Math.PI);
    band.scale.set(r,h,.74);
  }
  wire(g,panel,.021,[[0,.25,-2.02],[0,.521,-1.39],[0,.696,-.65],[0,.683,-.184],[0,.566,.285]]);
  for(let j=0;j<8;j++)box(g,j===0?copper:dark,0,.398-j*.015,.458+j*.103,.372,.061,.045).rotation.x=.27;
  function engine(parent,x,y,z,r){
    const jet=group(parent,x,y,z);jet.scale.setScalar(r);
    const barrel=(mat,pts)=>loft(jet,mat,pts.map(([z,d])=>[z,d,d]),1,24);
    barrel(alloy,[[-2.72,.41],[-2.38,.71],[-1,.96],[-.35,1.03],[.06,.77],[.48,.89],[.86,.72]]);
    barrel(gasket,[[.78,.714],[.91,.673]]);
    barrel(ion,[[.91,.57],[.93,.57]]);
    for(let j=0;j<7;j++)hoop(jet,[dark,copper,panel,alloy,blu,gasket,alloy][j],[.87,.92,.96,1,.91,.86,.751][j],.049,0,0,[-1.53,-1,-.84,-.48,.41,.6,.86][j]);
    for(let j=0;j<13;j++){
      const a=j*TAU/13,k=group(jet);k.rotation.z=a;
      const fin=box(k,j%3?dark:copper,0,.828,.569,.27,.09,.74);fin.rotation.x=.26;
      box(k,panel,0,.899,-1.451,.175,.17,1.34).rotation.x=-.134;
    }
    hoop(jet,blu,.458,.044,0,0,.952);
    orb(jet,lit(0xe4ffff,4.6),0,0,.942,.34,.34,.169);
    const plume=lit(0x229bff,1.2);plume.blending=T.AdditiveBlending;plume.transparent=true;plume.opacity=.41;plume.depthWrite=false;
    barrel(plume,[[.91,.57],[1.6,.43],[4.4,.061],[6.41,.002]]);
  }
  engine(g,0,0,1.77,.437);
  for(const s of [-1,1]){
    // Sculpted swept lifting body, dog-tooth tips and hinged trailing surfaces.
    const wing=group(g);wing.rotation.y=s*Math.PI/2;
    loft(wing,ceramic,[[.32,1.35,.167,0,-.059],[.61,1.14,.117,-s*.12,-.044],
      [1.32,.69,.069,-s*.347,0],[1.74,.524,.074,-s*.42,.14],[2.36,.435,.054,-s*.78,.64],[2.54,.291,.036,-s*1.02,.94]],.73,14);
    for(const [d,c,a] of [[.753,.93,-.018],[1.44,.614,.08],[2.21,.441,.53]]){
      const mark=group(g,s*d,a,d*.37-.146);mark.rotation.z=s*(d>1.6?.79:.16);
      box(mark,d===2.21?copper:dark,0,.011,0,.096,.175,c*2);
      box(mark,amber,s*.064,.011,c*.56,.016,.151,.23);
    }
    spar(g,alloy,[s*.604,-.029,.988],[s*1.44,.062,.956],.061);
    spar(g,gasket,[s*1.82,.169,1.06],[s*2.49,.948,1.292],.071,.027);
    spar(g,copper,[s*2.49,.894,.61],[s*2.49,.894,1.66],.039,.071);
    orb(g,amber,s*2.49,.894,1.69,.053,.064,.07);
    const nacelle=group(g,s*1.58,.123,.341);
    loft(nacelle,ceramic,[[-2.11,.075,.067],[-1.93,.16,.15],[-1.49,.216,.27],[-.57,.301,.338],[.55,.284,.29],[1,.254,.242]],.77,18);
    for(let j=0;j<8;j++)box(nacelle,j%3?dark:panel,0,.321,-.78+.118*j,.286,.064,.052).rotation.x=.25;
    for(const sign of [-1,1])wire(nacelle,copper,.024,[[sign*.14,.1,-1.7],[sign*.28,.12,-.58],[sign*.276,.142,.24],[sign*.24,.121,.91]]);
    engine(g,s*1.58,.123,1.608,.31);
    for(let i=0;i<6;i++)box(g,i%3===0?amber:panel,s*.433,.019,-.857+i*.147,.184,.117,.088);
    spar(g,alloy,[s*.229,.319,.55],[s*.399,.62,1.81],.092,.015);
  }
  craft=press(g);
  return craft;
}

