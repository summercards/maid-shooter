import * as T from 'three'
import type { Pickup } from './game'

// The badge and its halo share the scene depth test, including the truck bed.
export function badge(kind:Pickup['kind']){
  const canvas=document.createElement('canvas')
  canvas.width=canvas.height=128
  const c=canvas.getContext('2d')!
  const [light,dark]={
    coin:['#ffe94b','#ed8300'],shield:['#65efff','#1561e3'],heal:['#6cffbf','#04a976']
  }[kind]
  c.translate(64,64)
  const fill=c.createLinearGradient(0,-44,0,44)
  fill.addColorStop(0,light)
  fill.addColorStop(1,dark)
  c.fillStyle=fill
  c.shadowColor=light
  c.shadowBlur=15
  c.beginPath()
  c.arc(0,0,45,0,Math.PI*2)
  c.fill()
  c.shadowBlur=0
  c.strokeStyle='#fffceb'
  c.lineWidth=4
  c.stroke()
  c.beginPath()
  c.arc(0,0,36,0,Math.PI*2)
  c.strokeStyle=dark
  c.stroke()
  c.fillStyle='white'
  c.shadowColor=dark
  c.shadowOffsetY=3
  c.fill(new Path2D({
    coin:'M0 -28 L8 -10 27 -8 13 6 17 25 0 16 -17 25 -13 6 -27 -8 -8 -10Z',
    shield:'M0 -27 L23 -18 Q23 14 0 28 Q-23 14 -23 -18Z',
    heal:'M-8 -25H8V-8H25V8H8V25H-8V8H-25V-8H-8Z'
  }[kind]))
  const map=new T.CanvasTexture(canvas)
  map.colorSpace=T.SRGBColorSpace
  return new T.SpriteMaterial({map,depthTest:true,depthWrite:false,fog:false})
}
