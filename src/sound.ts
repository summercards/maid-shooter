import { asset } from './resource'
import { foley } from './foley'
import type { Mod } from './tactics'
import type { Run } from './game'

const clips=['foley','clutch','solo','burnout'] as const
type Clip=typeof clips[number]
type Sample=keyof typeof foley
type Bed={src:AudioBufferSourceNode,vol:GainNode}
type Phase=Run['phase']
const hz=(n:number)=>440*Math.pow(2,(n-69)/12)
const rifles=['rifle1','rifle2','rifle3'] as const
const chord=[66,69,73,76,78,81,85,88,90]
const pickup=[78,81,85,88,90]

// All the rhythmic layers use the audio hardware clock. The game loop only
// changes their envelopes, so a slow frame cannot slow down the drummer.
export class Sound {
  private ctx?:BaseAudioContext
  private bank:Partial<Record<Clip,AudioBuffer>>={}
  private loading?:Promise<void>
  private master!:GainNode
  private scoreBus!:GainNode
  private drive!:GainNode
  private tone!:BiquadFilterNode
  private noise!:AudioBuffer
  private loops:Bed[]=[]
  private rhythm?:Bed
  private melody?:Bed
  private engine?:Bed
  private playing=''
  private started=0
  private offset=0
  private resumeAt=0
  private lastShot=-10
  private lastSpecial=-10
  private lastKill=-10
  private lastGate=-10
  private lastMonster=-10
  private hero=0
  private chapter=0
  private shots=0
  private pan=0
  private phase?:Phase
  private enabled=true
  private seed=113
  private duckUntil=0
  private hidden=false

  // In the offline recorder the same graph receives a sample-accurate clock.
  constructor(render?:BaseAudioContext){ if(render)this.connect(render) }
  private get time(){return this.ctx!.currentTime}
  private rand(){
    this.seed=(Math.imul(this.seed,1664525)+1013904223)>>>0
    return this.seed/4294967296
  }
  prepare(){
    if(!this.loading && window.OfflineAudioContext){
      const decoder=this.ctx??new OfflineAudioContext(2,1,48000)
      this.loading=Promise.all(clips.map(async name=>{
        try {
          const response=await fetch(asset('/audio/'+name+'.ogg'))
          if(!response.ok)throw Error(response.statusText)
          this.bank[name]=await decoder.decodeAudioData(await response.arrayBuffer())
        } catch(err){ console.warn('Audio unavailable',name,err) }
      })).then(()=>{})
    }
    return this.loading
  }
  private connect(c:BaseAudioContext){
    this.ctx=c
    const limiter=c.createDynamicsCompressor()
    limiter.threshold.value=-9
    limiter.knee.value=7
    limiter.ratio.value=7
    limiter.attack.value=.002
    limiter.release.value=.16
    this.master=c.createGain()
    limiter.connect(this.master).connect(c.destination)
    this.drive=c.createGain()
    this.drive.connect(limiter)
    this.tone=c.createBiquadFilter()
    this.tone.type='lowpass'
    this.tone.Q.value=-2
    this.tone.frequency.value=16000
    this.scoreBus=c.createGain()
    this.scoreBus.connect(this.tone).connect(this.drive)
    this.noise=c.createBuffer(1,c.sampleRate,c.sampleRate)
    const a=this.noise.getChannelData(0)
    for(let i=0;i<a.length;i++)a[i]=this.rand()*2-1
  }
  unlock(enabled:boolean){
    const changed=enabled!==this.enabled
    this.enabled=enabled
    if(enabled && !this.ctx && window.AudioContext){
      this.connect(new AudioContext({latencyHint:'interactive'}))
      void this.prepare()
    }
    const c=this.ctx
    if(!c)return
    if(enabled && c.state==='suspended' && 'resume' in c)void (c as AudioContext).resume()
    if(changed){
      this.volume()
      if(!enabled)this.stop()
    }
  }
  visibility(hidden:boolean){
    this.hidden=hidden
    if(this.ctx)this.volume()
  }
  private volume(){
    this.master.gain.setTargetAtTime(this.enabled&&!this.hidden?.94:0,this.time,.009)
  }
  begin(hero:number,chapter:number){
    this.stop()
    this.chapter=chapter
    this.hero=hero
    this.pan=-.28
    this.shots=0
    this.resumeAt=0
    this.lastMonster=this.lastKill=this.lastShot=this.lastSpecial=this.lastGate=-10
  }
  scene(panel:string){
    if(!this.ctx)return
    if(panel==='pause'){
      if(this.playing==='road'||this.playing==='boss')this.resumeAt=this.time-this.started+this.offset
      this.stop()
    }else if(panel!=='game'&&panel!=='story'&&panel!=='intro')this.stop()
  }
  private stop(fade=.055){
    if(!this.ctx)return
    for(const {src,vol} of this.loops){
      vol.gain.setTargetAtTime(0,this.time,fade*.28)
      src.stop(this.time+fade*2)
    }
    this.loops=[]
    this.rhythm=this.engine=this.melody=undefined
    this.playing=''
    this.phase=undefined
  }
  private loop(id:Clip,gain:number,offset:number){
    const c=this.ctx!,src=c.createBufferSource(),vol=c.createGain()
    src.buffer=this.bank[id]!
    src.loop=true
    if(id==='foley'){
      src.loopStart=foley.motor[0]
      src.loopEnd=foley.motor[0]+foley.motor[1]
    }
    vol.gain.value=0
    vol.gain.setTargetAtTime(gain,this.started,.035)
    src.connect(vol).connect(id==='foley'?this.drive:this.scoreBus)
    src.start(this.started,offset)
    const bed={src,vol}
    this.loops.push(bed)
    return bed
  }
  private music(mode:'road'|'boss'|'radio'|'launch'){
    if(this.playing===mode || !this.bank.clutch || !this.bank.solo || !this.bank.foley || !this.bank.burnout)return
    const resume=this.resumeAt
    const crossing=this.playing==='launch' && mode==='road'
    this.stop(mode==='boss'?.18:.10)
    this.playing=mode
    this.started=this.time+.006
    const radio=mode==='radio',launch=mode==='launch',boss=mode==='boss'
    const length=boss?this.bank.burnout.duration:this.bank.clutch.duration
    const bar=4*60/168
    // Start on a section downbeat. The launch counts into the first riff.
    const section=[0,4,12,24,32,4,12,0][this.chapter]||0
    const cue=radio?20*bar:launch?length-3.6:boss?0:section*bar
    this.offset=(Math.max(0,resume)||cue)%length
    this.resumeAt=0
    this.duckUntil=this.time
    this.scoreBus.gain.setTargetAtTime(1,this.time,.05)
    this.tone.frequency.setTargetAtTime(radio?650:launch?1900:17800,this.time,.048)
    this.rhythm=this.loop(boss?'burnout':'clutch',radio?.17:launch?.32:boss?.48:.46,this.offset)
    if(!boss)this.melody=this.loop('solo',radio?.07:launch?.14:.39,this.offset)
    if(!radio&&!launch)this.engine=this.loop('foley',.10,foley.motor[0])
    if(crossing)this.hitBass(106,.48,.26)
  }
  private duck(d:number,level:number){
    const t=this.time
    if(t+d<=this.duckUntil)return
    this.duckUntil=t+d
    const g=this.scoreBus.gain
    g.cancelScheduledValues(t)
    g.setTargetAtTime(level,t,.013)
    g.setTargetAtTime(1,t+d,.094)
  }
  private panTo(src:AudioNode,pan:number){
    const node=this.ctx!.createStereoPanner()
    node.pan.value=Math.max(-1,Math.min(1,pan))
    src.connect(node).connect(this.drive)
    return node
  }
  private sample(id:Sample,amp:number,pan=0,rate=1,delay=0){
    const c=this.ctx!,buf=this.bank.foley
    if(!buf)return
    const src=c.createBufferSource(),vol=c.createGain()
    const [from,duration]=foley[id]
    src.buffer=buf
    src.playbackRate.value=rate
    vol.gain.value=amp
    this.panTo(src.connect(vol),pan)
    src.start(this.time+delay,from,duration)
  }
  private note(key:number,d:number,g:number,delay=0,pan=0,end=key,type:OscillatorType='sine'){
    const c=this.ctx!,o=c.createOscillator(),v=c.createGain(),t=this.time+delay
    o.type=type
    o.frequency.setValueAtTime(hz(key),t)
    o.frequency.exponentialRampToValueAtTime(hz(end),t+d)
    v.gain.setValueAtTime(0,t)
    v.gain.linearRampToValueAtTime(g,t+.003)
    v.gain.exponentialRampToValueAtTime(.0001,t+d)
    this.panTo(o.connect(v),pan)
    o.start(t)
    o.stop(t+d+.004)
  }
  private air(start:number,end:number,d:number,g:number,delay=0,pan=0){
    const c=this.ctx!,src=c.createBufferSource(),v=c.createGain(),filter=c.createBiquadFilter()
    const t=this.time+delay
    src.buffer=this.noise
    filter.type='bandpass'
    filter.Q.value=.83
    filter.frequency.setValueAtTime(start,t)
    filter.frequency.exponentialRampToValueAtTime(end,t+d)
    v.gain.setValueAtTime(0,t)
    v.gain.linearRampToValueAtTime(g,t+d*(end>start?.68:.065))
    v.gain.exponentialRampToValueAtTime(.0001,t+d)
    this.panTo(src.connect(filter).connect(v),pan)
    src.start(t,this.rand()*.05)
    src.stop(t+d)
  }
  private hitBass(freq:number,d:number,g:number){
    this.note(69+12*Math.log2(freq/440),d,g,0,0,28)
  }
  private chime(key:number,g:number,delay=0,pan=0){
    this.note(key,.50,g,delay,pan)
    this.note(key+12,.19,g*.36,delay,pan)
    this.note(key+19,.084,g*.28,delay,-pan)
    this.note(key,.33,g*.22,delay+.15,-pan)
  }
  private fire(){
    const gap=this.time-this.lastShot
    if(gap<.046)return
    this.lastShot=this.time
    const id=this.hero===1?'smg':this.hero===2?'heavy':rifles[this.shots++%3]
    this.sample(id,gap<.106?.304:.373,this.pan,.951+this.rand()*.102)
    if(gap>.31)this.sample(id,.052,-this.pan,.85,.104)
  }
  impact(first:boolean,kill:boolean,crit:boolean,mod:Mod|undefined,x:number){
    if(!this.ctx || !this.enabled)return
    const pan=x*.153
    if(first){
      this.fire()
      this.sample('flesh',crit?.139:.088,pan,.91+this.rand()*.18,.027)
      if(crit)this.air(5200,1400,.098,.118,.019,pan)
    }
    if(kill&&this.time-this.lastKill>.095){
      this.lastKill=this.time
      this.sample('down',.124,pan,.83+this.rand()*.28,.039)
    }
    if(mod&&this.time-this.lastSpecial>(mod==='frost'?.61:.21)){
      this.lastSpecial=this.time
      if(mod==='blast')this.sample('blast',.193,pan,.98+this.rand()*.19,.036)
      if(mod==='mark'){
        this.air(4800,320,.145,.19,.022,pan)
        this.note(87,.171,.092,.023,pan,48,'triangle')
      }
      if(mod==='frost'){
        this.air(8800,2450,.21,.122,.022,pan)
        this.note(97,.2,.041,.033,pan,95)
        this.note(102,.13,.023,.066,-pan,103)
      }
    }
  }
  gate(value:number,flipped:boolean){
    if(!this.ctx||!this.enabled)return
    this.fire()
    const n=Math.min(8,Math.max(0,Math.floor((value+30)/8)))
    this.sample('metal',.106,this.pan,.76+n*.06,.023)
    if(this.time-this.lastGate>.117 || flipped){
      this.lastGate=this.time
      this.note(chord[n],.21,.093,.023,-this.pan,chord[n]+.38)
    }
    if(flipped){
      this.air(950,7400,.35,.152)
      ;[78,85,90].forEach((k,i)=>this.chime(k,.152,i*.07,(i-1)*.31))
      this.duck(.20,.74)
    }
  }
  boost(mod?:Mod){
    if(!this.ctx||!this.enabled)return
    this.duck(.36,.52)
    this.hitBass(156,.55,.43)
    this.air(6700,275,.66,.44)
    if(mod==='blast')this.sample('blast',.32,-.12)
    if(mod==='frost')this.air(1250,8900,.63,.31)
    if(mod==='mark')this.note(59,.27,.18,.04,0,91,'triangle')
    const rise=mod==='frost'?[78,85,88,90]:mod==='mark'?[69,76,81,85]:[61,66,73,78]
    rise.forEach((n,i)=>this.chime(n,.177,i*.061,(i-1.5)*.30))
  }
  pickup(i:number,kind:string){
    if(!this.ctx||!this.enabled)return
    const n=pickup[i]??78
    this.chime(n,.187,0,this.pan)
    this.note(n-12,.225,.14,0,this.pan,n-11.25,'triangle')
    if(kind!=='coin'){
      this.air(1000,4200,.29,.128)
      this.chime(n+7,.093,.084,-this.pan)
    }
    if(i===4)this.chime(n+5,.102,.095,-this.pan)
  }
  move(dir:number){
    if(!this.ctx||!this.enabled)return
    this.sample('swerve',.215,dir*.39,.91+.1*this.rand())
    this.air(280,2400,.35,.171,0,-dir*.54)
    if(this.engine){
      const p=this.engine.src.playbackRate
      p.setTargetAtTime(1.23,this.time,.10)
      p.setTargetAtTime(.96,this.time+.33,.18)
    }
  }
  play(event:string){
    if(!this.ctx||!this.enabled)return
    switch(event){
      case 'radio':
        if(!this.playing)this.music('radio')
        this.air(2400,310,.29,.35)
        this.note(83,.13,.111,.085,-.22,83,'triangle')
        this.note(78,.21,.112,.205,-.22,78,'triangle')
        this.hitBass(125,.86,.30)
        break
      case 'driver':case 'reply':{
        const left=event==='driver'
        this.air(left?745:1440,290,.172,.23,0,left?-.39:.39)
        this.note(left?60:70,.16,.107,.012,left?-.3:.3,left?49:78,'triangle')
        break
      }
      case 'ignition':
        this.music('launch')
        this.sample('start',.55,-.09)
        this.hitBass(143,.5,.33)
        break
      case 'sweep':
        this.sample('start',.30,.21,1.25)
        this.air(320,4300,.71,.27,.06,-.37)
        break
      case 'rush':
        this.sample('swerve',.32,-.13,.77)
        this.air(290,5600,.884,.374)
        break
      case 'wave':
        this.air(210,2100,.51,.184)
        this.hitBass(128,.28,.19)
        break
      case 'break':
        this.air(5200,680,.38,.366)
        this.note(88,.28,.211,0,this.pan,42,'triangle')
        break
      case 'hurt':
        this.duck(.32,.50)
        this.sample('hurt',.48,this.pan,.94+.1*this.rand())
        break
      case 'alert':
        this.duck(.85,.33)
        for(let j=0;j<3;j++){
          const delay=j*.239
          const key=j===2?85:82
          this.note(key,.266,.263,delay,this.pan,key-2)
          this.note(key+12,.206,.111,delay,this.pan,key+10)
          this.note(key-1,.181,.155,delay+.044,this.pan,key-4,'triangle')
        }
        break
      case 'lost':case 'won':{
        this.stop(.22)
        const win=event==='won'
        this.sample(win?'blast':'hurt',.48)
        this.hitBass(167,.68,.44)
        this.air(300,5300,.63,.28)
        const fanfare=win?[66,69,73,78,81,85,88,90]:[69,66,61,60,54]
        fanfare.forEach((key,i)=>{
          this.chime(key,.19,.18+i*.113,(i%2-.5)*.58)
          this.note(key-24,.76,.22,.18+i*.113,0,key-24,'triangle')
        })
        if(win)for(const k of [42,54,61,69,73,78]){
          this.note(k,2.39,.129,1.08,0,k,'triangle')
          this.note(k,1.86,.074,1.26,.30,k+.04)
        }
        break
      }
      case 'click':this.note(82,.088,.117,0,0,91);break
      case 'upgrade':[73,78,85].forEach((k,i)=>this.chime(k,.142,i*.088));break
    }
  }
  score(phase:Phase,wave:number,travel:number){
    if(!this.ctx||!this.enabled)return
    this.pan=travel*.29
    const boss=phase==='boss'
    const mode=boss?'boss':'road'
    const resuming=this.resumeAt>0
    this.music(mode)
    if(!this.engine||!this.rhythm||this.phase===phase)return
    this.phase=phase
    const t=this.time
    const quiet=phase==='supply'||phase==='cruise'
    const gate=phase==='gate'
    this.tone.frequency.setTargetAtTime(quiet?6200:gate?13400:17800,t,quiet?.18:.048)
    this.rhythm.vol.gain.setTargetAtTime(quiet?.39:boss?.48:.46,t,.094)
    this.melody?.vol.gain.setTargetAtTime(quiet?.196:gate?.36:.445,t,.122)
    this.engine.vol.gain.setTargetAtTime(quiet?.173:gate?.102:.067,t,.156)
    this.engine.src.playbackRate.setTargetAtTime(quiet?.83:gate?1.09:.94+wave*.018,t,.27)
    if(boss&&!resuming){
      this.duck(.57,.68)
      this.sample('roar',.46)
      this.sample('blast',.29,0,.77)
    }else if(phase==='combat' && this.time-this.lastMonster>8){
      this.lastMonster=this.time
      this.sample('growl',.308,this.pan,.86+this.rand()*.30,.28)
    }
  }
}
