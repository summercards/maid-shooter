import * as T from 'three'

const gold=0xe9a043,red=0x84231d,verm=0xf02126,dark=0x231f24,iron=0x394144
const glyphs={
 '茶':'1838 2878 3826 6866 5624 5626 5604 5694 2434 3373 5530 4241 4210 6270',
 '東':'1878 5059 26237676 2474 4370 5320 5390',
 '南':'1888 5956 0600 06969080 3625 7665 2565 2868 2373 5450',
 '京':'5948 0898 26247676 5440 5040 3210 7290',
 '街':'291706 371423 2200 4656 4858 5944 3656 4535 5231 4150 7989 6996 7686 868070',
 '天':'2878 0696 58543610 543620 54638090',
 '地':'2821 0626 0132 451564949170 48417090 5962 2975',
 '金':'05155895 2777 1585 5551 1341 8361 1090',
 '玉':'1888 2575 5850 1090 7281',
 '山':'5951 16118186',
 '海':'1908 0615 0311 4926 3797 36018186 37678481 2595 2571 4353 5462',
 '大':'0797 59553210 54628090',
 '中':'17238487 1787 5950',
 '香':'3889 1696 5954 4614 6494 23207073 2373 2171',
 '港':'1908 0615 0311 4878 3969 3965 7965 2595 4523 6574 3372724270 31308091',
 '永':'4938 274757515020 143363 5466 5587 53618090',
 '安':'5948 16189896 0595 47533381 75632100',
 '和':'182938 151635 2920 2412 2433 56528286 5686',
 '春':'2878 1777 0696 584311 546290 23737020 2171',
 '花':'1898 3937 6967 4614 3530 66613080 5684',
 '華':'1898 3937 6967 1686 0595 1484 2393 5650 3624 7664',
 '行':'291706 3614 2320 4989 4696 666050',
 '昌':'27257577 2777 23207073 2373 2171',
 '文':'5948 0898 27635110 773311 27365190',
 '成':'16130400 1696 15434131 5956668192 847231 7988',
 '生':'3714 2878 5951 2575 1090',
 '石':'1898 483605 33438083 3383 3033',
 '光':'5915 1826 8876 0595 353211 65619091',
 '明':'18123138 1838 1535 49528088 4888 4585 4383 4240',
 '仁':'392504 2520 4888 3191',
 '泰':'1888 2777 0696 584310 546493 545040 2241 5383 6371',
 '堂':'5957 2837 8877 06179795 36767434 3634 5351 2272 1090'
}
// Stroke coordinates are local to the extruded lamp housing. A stroke remains a
// solid bar when the camera passes underneath and sees the reverse of the sign.
function ideogram(b,ch,x,y,z,size,c,p){
 const strokes=glyphs[ch]
 if(!strokes)return
 const at=(v,i)=>[x+(+v[i]-4.5)*size/9,y+(+v[i+1]-4.5)*size/9,z]
 for(const path of strokes.split(' ')){
   for(let i=2;i<path.length;i+=2)b.beam(at(path,i-2),at(path,i),.072*size,c,p,.076*size)
 }
}

const letters={
 A:'0e11111f111111',B:'1e11111e11111e',C:'0f10101010100f',D:'1e11111111111e',E:'1f10101e10101f',F:'1f10101e101010',
 G:'0f10101711110f',H:'1111111f111111',I:'1f04040404041f',J:'0101010101110e',K:'11121418141211',L:'1010101010101f',
 M:'111b1515111111',N:'11191515151311',O:'0e11111111110e',P:'1e11111e101010',Q:'0e11111115120d',R:'1e11111e141211',
 S:'0f10100e01011e',T:'1f040404040404',U:'1111111111110e',V:'11111111110a04',W:'11111115151b11',X:'11110a040a1111',
 Y:'11110a04040404',Z:'1f01020408101f',0:'0e11131519110e',1:'040c140404041f',2:'0e11010204081f',3:'1e01010e01011e',
 4:'02060a121f0202',5:'1f10101e01011e',6:'0e10101e11110e',7:'1f010204081010',8:'0e11110e11110e',9:'0e11110f01010e'
}
export function lettering(b,text,x,y,z,h,color,power){
 const s=h/7
 for(let i=0;i<text.length;i++){
  const font=letters[text[i]]
  if(!font)continue
  for(let row=0;row<7;row++){
   const m=parseInt(font.slice(row*2,row*2+2),16)
   for(let k=0;k<5;k++){
     if(!(m&(16>>k)))continue
     let n=1
     while(k+n<5&&(m&(16>>(k+n))))n++
     b.lit(x+(6*(i-text.length*.5)+k+n*.5)*s,y+(3-row)*s,z,(n+.075)*s,s*1.08,.112*h,color,power)
     k+=n-1
   }
  }
 }
}
const brands=['金玉堂','大華','永安行','南山茶','文昌','天香','金山','仁和堂','泰安','花生','海港','大成','春光','金石']
const boards=[[0x710d1c,0xffc13d],[0x101923,0xff3141],[0x142d29,0xa9ffe1],[0x541627,0xff9847]]
export function neon(b,basis,side,index,x,y,z){
 const wording=brands[index%brands.length]
 const [ground,glow]=boards[index%boards.length]
 const vertical=index%3===1,w=vertical?1.62:4.03,h=vertical?4.86:1.62
 const pivot=new T.Matrix4().makeRotationY(Math.PI*side*.5)
 pivot.setPosition(x,y,z+w*.5+.21)
 for(const dir of [-1,1]){
  b.cube(x,y+dir*h*.36,z+w*.5,.122,.117,w+.49,iron)
  b.beam([x,y+dir*(h*.48+.58),z],[x,y+dir*.31*h,z+.83*w],.069,iron)
 }
 b.set(new T.Matrix4().multiplyMatrices(basis,pivot))
 b.cube(0,0,0,w+.144,h+.122,.345,iron)
 b.cube(0,0,.167,w,h,.095,ground)
 for(const sign of [-1,1]){
   b.lit(0,sign*(h*.5-.117),.236,w-.191,.047,.063,glow,3.3)
   b.lit(sign*(w*.5-.117),0,.236,.047,h-.235,.063,glow,3.3)
 }
 const size=vertical?1.002:.947
 for(let j=0;j<wording.length;j++){
   const t=j-.5*(wording.length-1)
   ideogram(b,wording[j],vertical?0:t*1.22,vertical?-t*1.352:0,.261,size,glow,3.29)
 }
 b.mist(0,0,.59,w*.49,h*.6,.34,1.25,.114,.034,.125)
 b.set(basis)
}
export function lantern(b,x,y,z,scale=1){
 const r=.42*scale
 b.emit('silk',0xf02a16,x,y,z,r,r*1.047,r,0,0,0,1.59)
 for(const e of [-1,1]){
   b.pole(x,y+r*.978*e,z,.412*r,.21*r,gold)
   b.pole(x,y+r*1.128*e,z,.339*r,.11*r,red)
 }
 b.pole(x,y-1.53*r,z,.073*r,.744*r,gold)
 b.emit('tip',verm,x,y-2.211*r,z,.15*r,.855*r,.15*r)
 b.mist(x,y,z,r*1.97,r*1.83,r*1.82,1.28,.035,.007,.234)
}
export function arcade(b,width,large=false){
 const posts=width+2.64,y=11.9
 if(!large){
  let prev
  for(let i=0;i<=12;i++){
    const u=i/6-1,x=u*posts,h=11.94+1.38*u*u
    const node=[x,h,0]
    if(prev)b.beam(prev,node,.035,dark)
    if(i>0&&i<12){
      b.pole(x,h-.217,0,.014,.45,iron)
      lantern(b,x,h-.982,0,i%2===0?1.037:.811)
    }
    prev=node
  }
  return
 }
 const jade=0x194743
 for(const d of [-1,1]){
   for(const z of [-1.41,1.41]){
     b.cube(d*posts,1.18,z,1.36,2.42,1.35,0x696363)
     b.cube(d*posts,2.49,z,1.58,.254,1.58,0x989090)
     b.pole(d*posts,7.84,z,.461,12.67,red)
     for(let i=0;i<3;i++)b.pole(d*posts,2.91+i*4.095,z,.492,.182,gold)
     for(let i=0;i<5;i++)b.cube(d*posts,11.42+i*.416,z,1.493+i*1.83,.364,1.89+i*.412,i%2?jade:red)
   }
   b.cube(0,y+.69,d*1.061,posts*2+5,1.529,.804,red)
   for(let i=0;i<3;i++)b.cube(0,y+.139+i*.53,d*1.53,posts*2+5,.103,.064,gold)
   for(let j=0;j<25;j++)b.cube((j-12)*posts/12,y+.651,d*1.57,.352,.352,.057,gold,0,0,.785)
   for(let j=0;j<5;j++)lantern(b,d*(3.3+j*2.04),10.859,1.11,j%2?1.19:.91)
 }
 // Two rows of glazed pantiles, with lifting tips, ridge beads and deep eaves.
 for(let layer=0;layer<2;layer++){
   const r=layer===0?posts+4:posts*.608,n=Math.ceil(r/.229)
   for(let j=-n;j<=n;j++){
    const u=j/n,off=Math.pow(Math.abs(u),4),dx=u*r
    for(const side of [-1,1]){
      b.beam([dx,15.19+layer*2.227+off*.73,0],[dx,13.5+layer*2.227+1.86*off,side*3.64],.258,j%3?jade:0x225852)
      b.cube(dx,13.5+layer*2.227+1.86*off,side*3.64,.236,.183,.204,gold)
    }
    b.cube(dx,15.332+layer*2.227+off*.73,0,.249,.38,.47,red)
   }
 }
 b.cube(0,12.739,1.63,7.16,1.986,.383,jade)
 for(const sign of [-1,1])b.cube(0,12.739+sign*.965,1.869,7.266,.112,.12,gold)
 Array.from('中華街').forEach((c,i)=>ideogram(b,c,(i-1)*1.84,12.751,1.899,1.344,0xffca59,1.91))
}
