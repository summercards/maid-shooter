// Procedural surface library shared by the workshop and the headset.
import * as T from 'three'

export function vanSurfaces(rd){
  function paint(w,h,draw,srgb=true){
    const canvas=document.createElement('canvas')
    canvas.width=w;canvas.height=h
    const c=canvas.getContext('2d')
    draw(c,w,h)
    const tex=new T.CanvasTexture(canvas)
    tex.wrapS=tex.wrapT=T.RepeatWrapping
    tex.anisotropy=4
    if(srgb)tex.colorSpace=T.SRGBColorSpace
    return tex
  }
  function gradient(c,x,y,r,col){
    let g=c.createRadialGradient(x,y,0,x,y,r)
    g.addColorStop(0,col);g.addColorStop(1,'transparent')
    c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2)
  }
  const environment=paint(512,256,(c,w,h)=>{
    c.fillStyle='#2e3943';c.fillRect(0,0,w,h)
    c.fillStyle='#111015';c.fillRect(0,142,w,130)
    for(let i=0;i<45;i++){
      c.fillStyle=rd()<.4?'#070910':'#493728'
      c.fillRect(rd()*512,rd()*160+30,rd()*64,rd()*90)
    }
    for(let i=0;i<5;i++){
      c.fillStyle='#bbe9ff';c.fillRect(24+i*19,88,17,50)
      c.fillStyle='#ffb86b';c.fillRect(354+i*18,58,16,5)
      c.fillStyle='#ecfbff';c.fillRect(91+i*30,46,27,3)
    }
    c.fillStyle='#ffdb9c';c.fillRect(335,102,49,10)
    c.fillStyle='#cdeeff';c.fillRect(171,112,32,23)
  })
  environment.mapping=T.EquirectangularReflectionMapping
  const scratches=paint(512,512,(c,w,h)=>{
    const a=c.createImageData(w,h)
    for(let i=0;i<w*h;i++){
      const g=205+50*rd()
      a.data.set([g,g,g,255],i*4)
    }
    c.putImageData(a,0,0)
    for(let i=0;i<650;i++){
      c.globalAlpha=rd()*.085
      gradient(c,rd()*w,rd()*h,rd()*54,'#110c0a')
    }
    for(let j=0;j<500;j++){
      const x=rd()*w,y=rd()*h,l=rd()**4*63,b=rd()*6.28
      c.globalAlpha=rd()*.56;c.strokeStyle=rd()>.54?'white':'black';c.lineWidth=.15+rd()*.8
      c.beginPath();c.moveTo(x,y);c.lineTo(x+l*Math.cos(b),y+l*Math.sin(b));c.stroke()
    }
    for(let j=0;j<900;j++){
      c.globalAlpha=rd()*.46;c.fillStyle='black';c.fillRect(rd()*w,rd()*h,2,1)
    }
  },false)
  const fiber=paint(512,512,(c,w,h)=>{
    const a=c.createImageData(w,h)
    for(let i=0;i<w*h;i++){
      const x=i%w,y=i>>9
      const g=176+45*rd()+25*Math.sin((x+y)*Math.PI*.5)*Math.sin((x-y)*Math.PI*.25)
      a.data.set([g,g,g,255],i*4)
    }
    c.putImageData(a,0,0)
    for(let j=0;j<12000;j++){
      const x=rd()*w,y=rd()*h
      c.globalAlpha=rd()*.23;c.strokeStyle=rd()>.5?'white':'black';c.lineWidth=.7
      c.beginPath();c.moveTo(x,y);c.lineTo(x+7*rd(),y+7*rd());c.stroke()
    }
  },false)
  const lamps={value:0}
  const rain=paint(1024,1024,(c,w,h)=>{
    c.fillStyle='black';c.fillRect(0,0,w,h)
    for(let i=0;i<4400;i++){
      const x=rd()*w,y=rd()*h,r=rd()**4*6+.55
      c.save();c.translate(x,y)
      if(r>5&&rd()>.59){
        c.strokeStyle='rgba(255,255,255,.22)';c.lineWidth=1+rd()
        c.beginPath();c.moveTo(0,0)
        for(let j=1;j<24;j++)c.lineTo(Math.sin(j*.25)*4+2*rd(),-j*4)
        c.stroke()
      }
      c.scale(1,.84+rd()*.72);c.rotate(rd()*.28)
      const g=c.createRadialGradient(0,0,0,0,0,r)
      g.addColorStop(0,'white');g.addColorStop(.8,'#888');g.addColorStop(1,'#111')
      c.fillStyle=g;c.fillRect(-r,-r,r*2,r*2);c.restore()
    }
  },false)
  function windowGlass(w,h){
    return new T.ShaderMaterial({
      uniforms:{rain:{value:rain},clock:lamps,size:{value:new T.Vector2(w,h)}},
      vertexShader:`
        varying vec2 vUv;varying vec3 wp;
        void main(){
          vUv=uv; wp=(modelMatrix*vec4(position,1.)).xyz;
          gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
        }`,
      fragmentShader:`
        varying vec2 vUv;varying vec3 wp;
        uniform sampler2D rain;uniform vec2 size;uniform float clock;
        void main(){
          vec3 dir=normalize(wp-cameraPosition);
          vec2 uv=vec2(atan(dir.x,-dir.z)*.265+.45,.426+dir.y*.72);
          vec2 dr=vUv*size*.73;
          vec2 disp=vec2(0.,clock*.154);
          float r=texture2D(rain,dr).r;
          vec2 slope=vec2(texture2D(rain,dr+vec2(.001,0)).x,texture2D(rain,dr+vec2(0,.001)).x)-r;
          float moving=texture2D(rain,dr*vec2(1.3,.56)+disp,.5).x;
          float line=texture2D(rain,dr*vec2(1.4,.126)+disp*1.8,.75).x;
          uv+=slope*.156+vec2(.013*moving,.017*line);
          vec3 back=mix(vec3(.12,.172,.218),vec3(.87,.84,.76),smoothstep(.12,.69,uv.y+.15*line+.16*r));
          vec3 passing=vec3(0.);
          for(int i=0;i<3;i++){
            float k=float(i);
            float path=fract(.27+.217*k+clock*(i==1?-.086:.076));
            float x=uv.x-path;
            float y=uv.y-(.314+k*.062-.089*uv.x);
            float streak=exp(-abs(y)*441.-abs(x)*47.);
            float head=1.-smoothstep(.0,.008,length(vec2(x,y*.52)));
            float halo=exp(-length(vec2(x,y*.52))*54.);
            vec3 light=i==1?vec3(.34,1.,1.72):vec3(1.8,.54,.092);
            passing+=light*(streak*.9+3.3*head+.68*halo);
          }
          float drop=smoothstep(.1,.55,r);
          vec3 col=back*vec3(.88,1.42,1.76)+pow(back,vec3(3.))*1.23+passing;
          col*=1.-drop*.65;
          col+=(.28*line+.46*moving+.073*r+max(0.,slope.y)*1.86)*vec3(.55,.88,1.2);
          col+=vec3(.65,.95,1.3)*exp(-abs(uv.y-.526)*253.)*.087;
          vec2 edge=min(vUv,1.-vUv)*size;
          col*=.63+.37*smoothstep(.0,.14,min(edge.x,edge.y));
          gl_FragColor=vec4(col,1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`
    })
  }
  function monitor(amber){
    const canvas=paint(768,448,(c,w,h)=>{
      c.fillStyle='#00161b';c.fillRect(0,0,w,h)
      const col=amber?'#ffb855':'#63e7fe'
      c.strokeStyle=col;c.fillStyle=col
      c.font='bold 24px monospace';c.fillText(amber?'▸  MODULE  /  SIGNAL STATUS':'▸  ARRAY  /  TOPOGRAPHIC SCAN',23,40)
      c.font='17px monospace'; c.fillText('T-07   /   LIVE',578,39)
      c.fillRect(22,54,724,2);c.fillRect(22,394,724,1)
      c.globalAlpha=.23
      for(let i=0;i<30;i++)c.fillRect(24+i*17,68,1,314)
      for(let j=0;j<19;j++)c.fillRect(24,68+j*17,500,1)
      c.globalAlpha=.86
      c.lineWidth=1.8
      for(let k=0;k<(amber?3:44);k++){
        c.beginPath()
        for(let i=0;i<490;i+=2){
          const t=i+k*2
          const height=amber?117+103*k+Math.sin(i*.08)*Math.sin(i*.02)*36+6*rd():180+4.43*k-(1-k*.011)*(21*Math.sin(.039*t)+6*Math.sin(.136*t)+91*Math.exp(-((t-270)**2)/5300))
          c.lineTo(i+30,height)
        }
        c.stroke()
      }
      c.font='bold 45px monospace';c.fillText(amber?'99.6 %':'48.162',550,120)
      for(let j=0;j<6;j++){c.fillRect(550,154+36*j,rd()*130+40,9)}
      c.font='17px monospace';c.fillText('NODE_02    /    TRACKING ONLINE    +    0066.43    /    ADL-SYSTEMS',27,426)
      c.fillStyle='#00161b55'
      for(let y=0;y<h;y+=4)c.fillRect(0,y,w,1)
    })
    const screen=new T.MeshBasicMaterial({map:canvas,color:new T.Color(1.7,1.7,1.7)})
    screen.onBeforeCompile=shader=>{
      shader.uniforms.screenClock=lamps
      shader.fragmentShader='uniform float screenClock;\n'+shader.fragmentShader.replace('#include <map_fragment>',`
        #include <map_fragment>
        vec2 monitorUV=vMapUv;
        float w=fract(monitorUV.x-screenClock*.28);
        float r=fract(monitorUV.y+screenClock*.18);
        float scan=exp(-w*8.)+.45*exp(-r*71.);
        float mask=step(.09,monitorUV.y)*step(monitorUV.y,.87);
        diffuseColor.rgb*=.906+.55*scan*mask+.014*sin(148.*screenClock);
        diffuseColor.rgb+=vec3(.02,.064,.071)*mask*exp(-w*41.);
      `)
    }
    return screen
  }
  function decal(str,fg='#e6d9ba',bg='#282826',aspect=5){
    const tex=paint(640,Math.round(640/aspect),(c,w,h)=>{
      c.fillStyle=bg;c.fillRect(0,0,w,h)
      c.fillStyle=fg;c.font='bold '+h*.76+'px monospace';c.textAlign='center';c.textBaseline='middle'
      c.fillText(str,w*.5,h*.54,w*.92)
      for(let i=0;i<800;i++){
        c.fillStyle=rd()>.8?'#d9cec026':'#15151641';c.fillRect(rd()*w,rd()*h,rd()*6,rd()*3)
      }
    })
    return new T.MeshStandardMaterial({map:tex,roughness:.78})
  }
  return {paint,environment,fiber,scratches,lamps,windowGlass,monitor,decal}
}
