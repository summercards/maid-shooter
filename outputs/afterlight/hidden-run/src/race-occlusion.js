import * as T from 'three'

// Metre-calibrated skyline field. Rasterise the actual footprints, including
// oriented, stepped upper storeys, into a top elevation grid. A sample in
// the shader refers to the same city position as the main geometry.
const cell=2,width=1536,height=2048,minX=-2550,minZ=-5270
const field=new Uint8Array(width*height)
const atlas=new T.DataTexture(field,width,height,T.RedFormat,T.UnsignedByteType)
atlas.minFilter=atlas.magFilter=T.LinearFilter
atlas.generateMipmaps=false
atlas.needsUpdate=true

export function beginSkyline(){field.fill(0);atlas.needsUpdate=true}
export function bakeTower(transform){
  const m=transform.elements,top=Math.min(255,Math.ceil(m[13]+m[5]*.5))
  const w=Math.hypot(m[0],m[2]),d=Math.hypot(m[8],m[10])
  const x=m[12]-minX,z=m[14]-minZ
  const hx=(Math.abs(m[0])+Math.abs(m[8]))*.5,hz=(Math.abs(m[2])+Math.abs(m[10]))*.5
  const ix=Math.max(0,Math.floor((x-hx)/cell)),iz=Math.max(0,Math.floor((z-hz)/cell))
  const endX=Math.min(width,Math.ceil((x+hx)/cell)),endZ=Math.min(height,Math.ceil((z+hz)/cell))
  for(let j=iz;j<endZ;j++){
    const dz=cell*(j+.5)-z
    for(let i=ix;i<endX;i++){
      const dx=cell*(i+.5)-x
      if(Math.abs(m[0]*dx+m[2]*dz)>w*w*.5||Math.abs(m[8]*dx+m[10]*dz)>d*d*.5)continue
      const index=j*width+i
      if(top>field[index])field[index]=top
    }
  }
}
export function skylineShader(shader){
  shader.uniforms.cityRoofs={value:atlas}
  return `uniform sampler2D cityRoofs;
float roofY(vec2 p){
   return textureLod(cityRoofs,(p+vec2(2550.,5270.))/vec2(3072.,4096.),0.).r*255.;
}
const vec3 sunVector=vec3(.34,.22,-1.0);
float facadeAO(vec3 origin,vec3 outward){
   vec2 n=outward.xz,t=vec2(n.y,-n.x);
   vec2 p=origin.xz;
   float h=origin.y;
   float farY=roofY(p+n*44.);
   float closeY=roofY(p+n*10.);
   float left=roofY(p+n*14.+t*17.);
   float right=roofY(p+n*14.-t*17.);
   float canyon=.35*smoothstep(-2.,34.,farY-h)+.31*smoothstep(-3.,15.,closeY-h);
   canyon+=.17*(smoothstep(-4.,24.,left-h)+smoothstep(-4.,24.,right-h));
   return 1.-.62*canyon;
}
float directSun(vec3 origin,vec3 outward){
   if(dot(outward,sunVector)<.005)return 0.;
   vec3 point=origin+outward*2.41;
   float light=1.;
   float t=5.;
   for(int i=0;i<9;i++){
     vec3 v=point+sunVector*t;
     light=min(light,smoothstep(-2.6-.024*t,1.85+.024*t,v.y-roofY(v.xz)));
     t=1.48*t+3.125;
   }
   return light;
}
float mirrorCity(vec3 origin,vec3 N,vec3 R){
   vec3 p=origin+N*2.175;
   float bright=1.;
   float t=8.;
   for(int i=0;i<6;i++){
     vec3 v=p+t*R;
     bright=min(bright,smoothstep(-3.7,2.2,v.y-roofY(v.xz)));
     t=1.61*t+3.04;
   }
   return bright;
}
`
}
