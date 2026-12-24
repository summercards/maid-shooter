import * as T from 'three'

// Focus on the rider. Use the distance behind the focal plane to drive a
// single small disk filter. Never blend the rider into the distant street.
export function createFocus(renderer:T.WebGLRenderer) {
  const target=new T.WebGLRenderTarget(1,1,{
    samples:2, colorSpace:T.SRGBColorSpace, depthTexture:new T.DepthTexture(1,1),
  })
  const size=new T.Vector2()
  const uniforms={
    image:{value:target.texture}, depth:{value:target.depthTexture},
    pixel:{value:new T.Vector2()}, clip:{value:new T.Vector2()},
    focus:{value:4.5}, spread:{value:1},
  }
  const mat=new T.ShaderMaterial({
    uniforms,depthTest:false,depthWrite:false,
    vertexShader:`varying vec2 tex;
      void main(){tex=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`uniform sampler2D image,depth;
      uniform vec2 pixel,clip;
      uniform float focus,spread;
      varying vec2 tex;
      void main(){
        float z=texture2D(depth,tex).r;
        float distanceToLens=clip.x*clip.y / (clip.y-z*(clip.y-clip.x));
        float coc=spread*max(0.,1.-focus/distanceToLens);
        vec3 color=texture2D(image,tex).rgb;
        if(coc>.42){
          vec2 stepUV=pixel*coc;
          vec3 sum=color;
          for(int i=0;i<12;i++) {
            float angle=float(i)*2.399963;
            vec2 offset=vec2(cos(angle),sin(angle))*sqrt((float(i)+1.)/12.);
            sum+=texture2D(image,tex+stepUV*offset).rgb;
          }
          color=mix(color,sum/13.,smoothstep(.42,.78,coc));
        }
        gl_FragColor=vec4(color,1.);
        #include <colorspace_fragment>
      }`,
  })
  const screen=new T.Mesh(new T.PlaneGeometry(2,2),mat)
  screen.frustumCulled=false
  const ortho=new T.OrthographicCamera(-1,1,1,-1,0,1)
  const focalPoint=new T.Vector3()
  return (scene:T.Scene,camera:T.PerspectiveCamera,head:T.Vector3) => {
    renderer.getDrawingBufferSize(size)
    target.setSize(size.x,size.y)
    uniforms.pixel.value.set(1/size.x,1/size.y)
    uniforms.clip.value.set(camera.near,camera.far)
    uniforms.focus.value=-focalPoint.copy(head).applyMatrix4(camera.matrixWorldInverse).z
    const focalLength=18 / (Math.min(16/9,camera.aspect)*Math.tan(T.MathUtils.degToRad(camera.fov/2)))
    // Portrait uses a narrow film gate. Keep the authored depth blur instead
    // of treating the narrower field of view as a long telephoto lens.
    const blurLens=camera.aspect<1 ? Math.min(35,focalLength) : focalLength
    uniforms.spread.value=Math.min(size.x,16/9*size.y)/1280 * (blurLens/27)**1.25 * 1.38
    renderer.setRenderTarget(target)
    renderer.render(scene,camera)
    renderer.setRenderTarget(null)
    renderer.render(screen,ortho)
  }
}
