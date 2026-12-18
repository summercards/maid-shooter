import {randomStream} from './gaussian.js';

// Everything in the score, the room tone and the foley is synthesized locally.
export function score(){
  let ac,master,room,echo,source,air,rain,engine,low,previous,beat,mode,area,lastTap=0,prevT=-1;
  let volume=.66, muted=false, paused=false;
  const random=randomStream(4253),midi=n=>440*2**((n-69)/12);
  function gain(input,vol,dest=master){
    const g=ac.createGain();g.gain.value=vol;input?.connect(g);g.connect(dest);return g;
  }
  function pan(p){
    if(!p)return master;
    const n=ac.createStereoPanner();n.pan.value=Math.min(1,Math.max(-1,p));n.connect(master);return n;
  }
  function init(){
    if(!window.AudioContext)return;
    if(ac){if(!paused)ac.resume().catch(()=>{});return;}
    ac=new AudioContext();
    master=ac.createGain();master.gain.value=0;
    const limit=ac.createDynamicsCompressor();master.connect(limit);limit.connect(ac.destination);
    limit.threshold.value=-13;limit.ratio.value=6;
    source=ac.createBuffer(2,ac.sampleRate*4,ac.sampleRate);
    const ir=ac.createBuffer(2,Math.floor(ac.sampleRate*2.8),ac.sampleRate);
    for(let ch=0;ch<2;ch++){
      const out=source.getChannelData(ch),rev=ir.getChannelData(ch);
      for(let i=0;i<out.length;i++)out[i]=random()*2-1;
      for(let i=0;i<rev.length;i++)rev[i]=(random()*2-1)*(1-i/rev.length)**3;
    }
    room=ac.createConvolver();room.buffer=ir;gain(room,.46);
    echo=ac.createDelay(1);echo.delayTime.value=.428;
    gain(echo,.27,echo);gain(echo,.36);
    function bed(freq,type){
      const n=ac.createBufferSource();n.buffer=source;n.loop=true;
      const f=ac.createBiquadFilter();f.type=type;f.frequency.value=freq;f.Q.value=.69;
      n.connect(f);n.start(0,random()*3);return gain(f,0).gain;
    }
    air=bed(680,'lowpass');rain=bed(4900,'highpass');engine=bed(88,'lowpass');
    const motor=ac.createOscillator();motor.frequency.value=43.65;motor.type='sine';motor.start();low=gain(motor,0).gain;
    setLevel();ac.resume().catch(()=>{});
  }
  function setLevel(){
    if(ac)master.gain.setTargetAtTime(muted?0:volume*.87,ac.currentTime,.052);
  }
  function note(hz,strength,duration,attack=.02,offset=0,stereo=0,to=hz,shape='sine',wet=.4){
    if(!ac)return;
    const t=ac.currentTime+offset,osc=ac.createOscillator();
    osc.type=shape;osc.frequency.setValueAtTime(hz,t);osc.frequency.exponentialRampToValueAtTime(to,t+duration);
    const env=gain(osc,0,pan(stereo));
    gain(env,wet,room);if(wet>.45)gain(env,wet*.5,echo);
    env.gain.setValueAtTime(0,t);env.gain.linearRampToValueAtTime(strength,t+attack);
    env.gain.exponentialRampToValueAtTime(.00006,t+duration);
    osc.start(t);osc.stop(t+duration+.04);
  }
  function hiss(from,to,duration,level,attack,p=0){
    if(!ac)return;
    const n=ac.createBufferSource(),t=ac.currentTime,f=ac.createBiquadFilter();
    n.buffer=source;n.loop=true;f.type='lowpass';f.Q.value=1.8;
    f.frequency.setValueAtTime(from,t);f.frequency.exponentialRampToValueAtTime(to,t+duration);
    n.connect(f);const e=gain(f,0,pan(p));e.gain.setValueAtTime(0,t);e.gain.linearRampToValueAtTime(level,t+attack);
    e.gain.exponentialRampToValueAtTime(.0001,t+duration);n.start(t,random()*3);n.stop(t+duration);
  }
  function chime(n,p=0,str=.047,offset=0){
    note(midi(n),str,2.6,.008,offset,p,midi(n),'sine',.85);
    note(midi(n)*2.003,str*.31,1.4,.009,offset,p);
    note(midi(n)*3.01,str*.084,.56,.004,offset,p);
  }
  const progression=[[38,50,57,60,65],[34,46,53,60,62],[41,48,53,57,64],[36,48,55,62,64]];
  const pattern=[2,3,4,3,1,3,2,4,2,3,4,1,3,4,3,2];
  // Lead the change of space with a Doppler sweep. Each cue straddles a
  // passage, so a chapter change must not reset its envelopes or the pulse.
  const passes=[
    [10.97,.52,.081,-.25],[12.39,.61,.112,.37],[15.34,.74,.16,-.44],
    [21.62,.83,.22,.92],[22.27,.33,.081,-.45],[27.73,.57,.133,.44],
    [29.74,.71,.161,-.87],[33.56,.4,.09,.6],[36.67,.86,.134,-.5],
    [39.7,.57,.122,.79],[42.07,.48,.144,-.77],[43.86,.72,.136,.24],
    [46.67,1.14,.173,.8],[48.28,.62,.125,-.47],[49.98,.71,.133,.2],
    [52.3,.77,.191,-.71],[54.37,.62,.147,.69],[58.66,.86,.137,-.47],
    [62.87,.87,.112,.36],[68.83,.76,.158,-.68],[73.12,.62,.13,.68],
    [74.61,.5,.085,-.55],[77.61,1.13,.162,.19],[81.8,1.43,.141,.72]
  ];
  function flyby(lead,level,side){
    const s=ac.currentTime,duration=lead*2.45;
    const n=ac.createBufferSource(),f=ac.createBiquadFilter(),stereo=ac.createStereoPanner();
    n.buffer=source;n.loop=true;n.connect(f);f.connect(stereo);
    const env=gain(stereo,0);gain(env,.44,room);
    f.type='lowpass';f.Q.value=1.31;
    f.frequency.setValueAtTime(190,s);f.frequency.exponentialRampToValueAtTime(3610,s+lead*.93);
    f.frequency.exponentialRampToValueAtTime(78,s+duration);
    stereo.pan.setValueAtTime(-side,s);stereo.pan.linearRampToValueAtTime(side,s+lead*1.47);
    env.gain.setValueAtTime(.0001,s);env.gain.linearRampToValueAtTime(level,s+lead);
    env.gain.exponentialRampToValueAtTime(.0001,s+duration);
    n.start(s,random()*2);n.stop(s+duration);note(167,level*.56,duration,lead*.92,0,-side*.34,34);
  }
  const flight=state=>['orbit','aerial','city'].includes(state);
  function tick(state,time,t,dist=100,pan=0){
    if(!ac||paused)return;
    if(underground&&state==='walk')return;
    const a=ac.currentTime;
    if(state!==mode){
      if(!flight(mode)||!flight(state)){previous=a;beat=0;}
      if(!mode||mode==='idle'||state==='walk')prevT=-1;
      const [b,g,h,e]=({idle:[.055,.026,.35,.045],wear:[.036,.019,.26,.041],orbit:[.055,0,.48,.097],
        aerial:[.125,.005,.15,.047],city:[.127,.015,.32,.069],walk:[.08,.02,.22,.037]})[state];
      [air,rain,engine,low].forEach((v,i)=>v.setTargetAtTime([b,g,h,e][i],a,.62));
      if(state==='wear'){hiss(2100,340,.42,.14,.06);chime(69);chime(76,0,.04,.22);}
      if(flight(state)&&!flight(mode)){
        note(96,.32,2.8,.047,0,0,25);hiss(820,110,3,.33,.18);
      }
      mode=state;
    }
    if(a>=previous){
      const cinematic=!['idle','wear','walk'].includes(mode);
      const chord=progression[Math.floor(beat/16)%4];
      const step=mode==='orbit'?.36:mode==='aerial'?.42:mode==='city'?.34:.53;
      if(beat%16===0&&mode!=='wear'){
        chord.forEach((n,i)=>{
          const freq=midi(n),l=(i===0?.128:.051)*(cinematic?1:.55);
          note(freq,l,step*23,step*4,.03*i,i%2?-.48:.41,freq*1.002);
          note(freq*.996,l*.59,step*21,step*5,.04*i,i%2?.43:-.4,freq);
        });
      }
      if(cinematic){
        const index=pattern[beat%16];
        if(mode==='orbit'||beat%2===0||beat%7===0)chime(chord[index]+(beat%7===0?12:0),Math.sin(beat*1.4)*.54,beat%4?.026:.049);
        if(mode!=='aerial'&&beat%4===0){note(86,.22,.6,.014,0,0,31);hiss(390,87,.22,.074,.01);}
      }else if(mode==='walk'&&dist<18&&beat%4===0)chime(81,pan,.049*(1-dist/18));
      else if(mode==='idle'&&beat%11===7)hiss(2600,1200,.14,.053,.007,random()*1.8-.9);
      previous=Math.max(a-.03,previous)+step;beat++;
    }
    if(mode==='wear')for(const cue of [3.8,6.6]){
      if(t>=cue&&prevT<cue&&t-cue<.36)hiss(840,320,.43,.103,.13,.06);
    }
    if(mode==='wear'||flight(mode))for(const [at,lead,level,side] of passes){
      if(prevT<at-lead&&t>=at-lead&&t<at-lead+.31)flyby(Math.max(.16,at-t),level,side);
    }
    if(mode==='walk'){
      const pass=Math.floor(t/8.2);
      if(pass!==area){hiss(96,1270,3,.11,1,pass%2?.44:-.44);note(53,.059,2.4,1,.04,.42,112,'triangle');area=pass;}
    }
    prevT=t;
  }
  let racing
  function motor(p){
    if(!ac)return
    if(!racing){
      if(!p)return
      const cutoff=ac.createBiquadFilter()
      cutoff.type='lowpass';cutoff.Q.value=1.1
      const rev=gain(cutoff,0)
      const rotors=[1,1.507,2.012,3.004].map((ratio,i)=>{
        const osc=ac.createOscillator()
        osc.type=i===2?'triangle':'sawtooth';osc.start()
        gain(osc,[.56,.25,.34,.22][i],cutoff)
        return {osc,ratio}
      })
      const n=ac.createBufferSource(),f=ac.createBiquadFilter()
      n.buffer=source;n.loop=true;f.type='bandpass';f.Q.value=.75
      n.connect(f);n.start()
      racing={rev,cutoff,rotors,f,skid:gain(f,0)}
    }
    const {rev,cutoff,rotors,f,skid}=racing,now=ac.currentTime
    const mod=(param,v,t=.065)=>param.setTargetAtTime(v,now,t)
    if(!p){mod(rev.gain,0);mod(skid.gain,0);return}
    const v=Math.abs(p.zSpeed),rpm=Math.min(1,p.rpm/7750)
    const freq=34+86*rpm+9*p.boost+Math.sin(now*21)*.55
    for(const {osc,ratio} of rotors)mod(osc.frequency,freq*ratio)
    mod(rev.gain,.106+.038*rpm+.035*p.boost)
    mod(cutoff.frequency,170+380*rpm+360*p.boost)
    mod(f.frequency,660+v*14+580*Math.abs(p.slip))
    mod(skid.gain,Math.min(1,v*.045)*(.053+.072*p.boost+.31*Math.abs(p.slip)+.042*p.brake))
  }
  function cue(id,force=1){
    if(!ac)return
    if(id==='coin'){
      const hz=1320*2**([0,3,5,7,10,12][force%6]/12)
      note(hz,.041,.105,.002,0,0,hz*1.015)
      note(hz*2.38,.009,.062,.001,.011,.22,hz*2.33)
      return
    }
    if(id==='beep'||id==='go'){
      const go=id==='go',f=go?988:494
      note(f,.152,go?1.07:.29,.007);note(f*2,.047,.25,.007)
      if(go)flyby(.61,.19,-.75)
    }else if(id==='blast'||id==='stomp'||id==='land'||id==='hit'){
      const big=id==='blast'||id==='stomp'
      note(big?107:132,.49*force,big?2.1:.59,.011,0,0,29)
      hiss(big?3180:1900,66,big?2.5:.74,.65*force,.024)
      if(big){
        for(let i=0;i<6;i++){
          const f=327+84.3*i
          note(f,.043*force,1.17-.061*i,.004,.063+i*i*.019,.43*Math.cos(i*2.6),f*.63,'triangle')
        }
        note(59,.3,1.58,.065,.22,.13,28,'triangle');hiss(380,81,3.2,.42,.28)}
    }else if(id==='roar'){
      for(const f of [47,50.2,74,91,139])note(f*1.78,.065,3.6,.56,0,0,f*.62,'sawtooth',.62)
      hiss(1220,165,3.6,.43,.56)
    }else if(id==='tram'){
      for(const delay of [0,.33]){
        for(const [hz,a] of [[756,.07],[1187,.042],[1900,.026],[2649,.012]])
          note(hz,a,.89,.004,delay,-.66,hz*.993)
      }
      note(278,.062,1.79,.095,.19,-.71,229,'triangle');hiss(2500,550,1.87,.083,.34,-.54)
    }else if(id==='horn'){
      note(112,.13,1.7,.06,0,.49,98,'triangle');note(151,.082,1.49,.073,.02,.49,134,'sawtooth')
    }else if(id==='door'){
      hiss(1800,320,.78,.16,.046);note(146,.14,.34,.008,0,-.3,44);note(120,.22,.39,.009,1.63,0,33)
    }else if(id==='lift')flyby(.8,.24,.26)
    else if(id==='finish')[62,69,74,78,81,86].forEach((n,i)=>chime(n,0,.096,i*.105))
    else chime(id==='turn'?72:50)
  }
  // The secret route owns one submix. Its moving sounds follow station distance;
  // after the exit the conductor follows the same 120 BPM clock as the mallets.
  let underground;
  function secret(t,s,v){
    if(t==null){
      if(underground){
        underground.close();
        underground=null;
        mode=null;
      }
      return;
    }
    if(!ac||paused)return;
    if(underground&&t<underground.last-.1){underground.close();underground=null;}
    underground??=serviceTrack();
    underground.play(t,s,v);
  }
  function serviceTrack(){
    const bus=gain(null,.84),rand=randomStream(90421),loops=[];
    gain(bus,.25,room);
    const waves=[[1,.43,.16,.07,.023,.011],[.88,.73,.61,.38,.23,.13,.07,.036,.017,.009]]
      .map(h=>ac.createPeriodicWave(new Float32Array(h.length+1),new Float32Array([0,...h])));
    [air,rain,engine,low].forEach((p,i)=>p.setTargetAtTime([.06,0,.089,.015][i],ac.currentTime,.35));
    const out=(node,side)=>{
      if(!side){node.connect(bus);return;}
      const speaker=ac.createStereoPanner();
      speaker.pan.value=side;node.connect(speaker);speaker.connect(bus);
    };
    const tap=(from,to,a,d,level,side=0,type='sine',attack=.005)=>{
      const o=ac.createOscillator(),e=ac.createGain();
      o.type=type;o.frequency.setValueAtTime(from,a);o.frequency.exponentialRampToValueAtTime(to,a+d);
      e.gain.setValueAtTime(0,a);e.gain.linearRampToValueAtTime(level,a+attack);
      e.gain.exponentialRampToValueAtTime(.00001,a+d);
      o.connect(e);out(e,side);o.start(a);o.stop(a+d+.02);
    };
    function noise(a,d,hz,to,level,side,attack=.016,q=.89){
      const n=ac.createBufferSource(),f=ac.createBiquadFilter(),e=ac.createGain();
      n.buffer=source;n.loop=true;n.connect(f);f.connect(e);out(e,side);
      f.type='bandpass';f.frequency.setValueAtTime(hz,a);f.frequency.exponentialRampToValueAtTime(to,a+d);f.Q.value=q;
      e.gain.setValueAtTime(0,a);e.gain.linearRampToValueAtTime(level,a+attack);
      e.gain.exponentialRampToValueAtTime(.00001,a+d);
      n.start(a,rand()*3);n.stop(a+d+.01);
    }
    function bed(hz,side,q){
      const n=ac.createBufferSource(),f=ac.createBiquadFilter(),e=ac.createGain();
      n.buffer=source;n.loop=true;n.connect(f);f.type='bandpass';f.frequency.value=hz;f.Q.value=q;
      f.connect(e);e.gain.value=0;out(e,side);
      n.start(ac.currentTime,rand()*3);loops.push(n);
      return (now,level,freq=hz)=>{
        e.gain.setTargetAtTime(level,now,.17);
        f.frequency.setTargetAtTime(freq,now,.22);
      };
    }
    const rail=bed(415,-.32,3),wind=bed(1630,.34,.79),fountain=bed(3900,-.19,.6);
    const bell=(n,a,k=.06,side=0)=>{
      const hz=midi(n);
      [.995,2.013,3.17,5.23].forEach((p,i)=>tap(hz*p,hz*p*.998,a,2.51/(1+i*.65),k/(1+i*3),side));
    };
    // Lip attack, overtone roll-off through the bell and slight section detune.
    function horn(n,a,d,level,side,bright=0){
      const o=ac.createOscillator(),f=ac.createBiquadFilter(),e=ac.createGain();
      const hz=midi(n)*(1+.006*(rand()-.5)),end=a+d;
      o.setPeriodicWave(waves[bright]);
      o.frequency.setValueAtTime(hz*.973,a);o.frequency.exponentialRampToValueAtTime(hz,a+.048);
      for(let j=.08;j<d;j+=.089)o.frequency.linearRampToValueAtTime(hz*(1+.003*Math.cos(j*35)),a+j);
      f.type='lowpass';f.Q.value=.83;
      f.frequency.setValueAtTime(hz*1.6,a);f.frequency.exponentialRampToValueAtTime(875+hz*5.2,a+.052);
      f.frequency.exponentialRampToValueAtTime(321+hz*1.9,end);
      e.gain.setValueAtTime(.00001,a);e.gain.linearRampToValueAtTime(level,a+.04);
      e.gain.linearRampToValueAtTime(level*.69,end-.045);e.gain.exponentialRampToValueAtTime(.00001,end+.15);
      o.connect(f);f.connect(e);out(e,side);o.start(a);o.stop(end+.17);
    }
    const changes=[[38,57,62,66],[33,57,61,64],[35,54,59,62],[31,55,59,62],
      [38,57,62,66],[31,55,59,62],[33,57,61,64],[33,55,61,64],[38,57,62,66]];
    const tune=[69,74,73,76,78,76,74,71,71,74,78,81,79,78,76,74,
      69,74,78,81,83,79,78,76,73,76,81,78,76,73,69,73,74];
    function band(i,a){
      const [bass,tenor,alto,sop]=changes[i>>2],side=Math.sin(i*.39)*.31;
      const k=Math.min(1,.26+i*.045)*(i===32?1.23:1);
      if(i%2===0){
        tap(149,54,a,.68,.21*k,-.34);
        tap(213,117,a,.46,.084*k,.42);
        horn(bass+(i%4?7:0),a+.012,i===32?1.41:.63,.128*k,.27);
      }else{
        noise(a,.27,2600,990,.067*k,.56,.004);
        tap(276,157,a,.21,.054*k,.5);
      }
      if(i%4===0)noise(a,1.29,6600,10580,.043*k,-.49,.014);
      if(i%4===3)for(let j=1;j<=3;j++)noise(a+j*.12,.15,2800,1041,.014*k*j,.41,.003);
      [tenor,alto,sop].forEach((n,j)=>horn(n,a+.006*j+rand()*.013,i===32?1.59:i%2?.24:.45,k*(.064-.009*j),-.56+.51*j,j===1?1:0));
      const short=i%4===2||i%8===7;
      horn(tune[i],a,i===32?1.55:short?.195:.41,.087*k,side,1);
      if(short)horn(tune[i]+(i%2?2:-2),a+.246,.185,.06*k,-side,1);
    }
    const film=[],stations=[];
    const at=(t,f)=>film.push([t,f]);
    const on=(s,f)=>stations.push([s,f]);
    on(-45.5,a=>{
      tap(113,33,a,1.45,.3);noise(a,1.82,760,93,.47,-.45,.09);
      tap(476,101,a+.16,1.48,.083,.34,'triangle',.25);
      for(let j=0;j<8;j++)tap(155,68,a+.16+j*.154,.164,.1,j%2?.4:-.4);
    });
    on(-30,a=>{tap(137,44,a,.99,.32);noise(a,.54,1445,287,.21,.25);});
    on(-1,a=>{tap(121,56,a,.56,.29);noise(a,.54,2800,250,.22,-.24);});
    for(let j=0;j<32;j++)on(31+j*51,a=>{
      const side=j%2?.71:-.71;
      noise(a,.65,730,2100,.048,side,.21);
      tap(244,109,a,.47,.036,side,'triangle',.15);
    });
    for(const m of [215,287,387,486])on(m,a=>{
      tap(193,63,a,1.34,.11,.68,'triangle',.26);noise(a,1.67,510,138,.23,-.5,.32);
    });
    function thud(a,k,side){
      tap(97,32,a,1.1,.31*k,side);noise(a,1.48,514,97,.31*k,side);
      noise(a+.045,.46,3511,980,.083*k,-side);
    }
    for(const m of [620,683,743])on(m,a=>{
      thud(a,.92,.4);[221,366,597,1086].forEach((hz,j)=>tap(hz,hz*.94,a+.02,1.48,.049/(j+1),-.4,'triangle'));
    });
    for(const m of [895,1156,1582])on(m,a=>{
      for(const f of [69,73,111,183])tap(f*1.65,f*.53,a,2.73,.039,-.26,'sawtooth',.61);
      noise(a,3.15,610,106,.54,-.13,.46);
    });
    on(951,a=>thud(a,1.37,.22));
    for(let i=0;i<14;i++)on(1180+35*i,a=>thud(a,.51+.032*i,i%2?.48:-.48));
    on(1688,a=>{noise(a,2.5,456,5940,.19,-.21,1.38);tap(94,261,a,2.2,.135,.24,'triangle',1.25);});
    at(61.41,a=>thud(a,1,-.3));
    at(62.17,a=>thud(a,1.22,.07));
    at(64.2,a=>[62,69,74,78,81].forEach((n,j)=>bell(n,a+.092*j,.07,.13*j-.31)));
    at(69.88,a=>{noise(a,2.97,1760,320,.217,.36,.86,2.42);tap(1118,437,a,2.86,.041,.42,'triangle',.63);});
    at(72.02,a=>{tap(201,71,a,.38,.152);noise(a,.94,1710,320,.16,-.33,.066);});
    at(78.93,a=>thud(a,.44,.4));
    for(let i=0;i<33;i++)at(68+.5*i,a=>band(i,a));
    for(let i=-32;i<19;i++)if(i< -8||i>=9)at(85+i*Math.PI/9.34,a=>{
      noise(a,.23,1174,293,.078,i%2?.23:-.23);
      tap(131,53,a,.187,.073);
    });
    for(let i=0;i<47;i++)at(82.83+i*.151,a=>{
      const p=Math.sin(i*.53),k=Math.sin(i*Math.PI/47);
      noise(a,.84,1900+rand()*2800,856,.046*k,p,.113);
      if(i%4===1)bell([74,78,81,86,88][i%5],a,.023*k,p);
    });
    at(85,a=>[38,45,50,57,66].forEach((n,j)=>tap(midi(n),midi(n)*1.002,a,6.62,.094-j*.013,-.55+j*.28,'triangle',3.45)));
    at(91.57,a=>thud(a,.37,.14));
    for(let i=0;i<6;i++)at(92+4*i,a=>{
      [38,45,57,62,64].forEach((n,j)=>tap(midi(n),midi(n)*.998,a,6,.059-j*.008,.19*j-.42,'sine',1.3));
    });
    [101.33,101.68,102.11,102.76,103.27,104,104.85,106.32].forEach((t,i)=>
      at(t,a=>bell([62,74,81,86,88,90,93,78][i],a,i===7?.14:.061,Math.cos(i)*.48)));
    at(105.78,a=>noise(a,1.42,560,108,.28,.05,.11));
    at(115.06,a=>{tap(176,94,a,1.04,.098);noise(a,.77,2100,284,.103,.35,.14);});
    at(116.71,a=>[74,78,81].forEach((n,i)=>bell(n,a+.13*i,.051)));
    at(119.32,a=>noise(a,2.69,780,4210,.116,-.35,.8));
    for(let j=0;j<30;j++)at(121.35+.159*j,a=>tap(1720+j*31,941,a,.068,.026,.39*Math.sin(j)));
    for(let j=0;j<12;j++)at(123.58+j*.435,a=>{
      const p=j%2?.73:-.73;
      thud(a+.09,.48,p);
      for(let k=0;k<5;k++)noise(a+.17+rand()*.42,.46,6800,1472,.055,p,.004);
    });
    at(126.45,a=>[50,57,62,66,69,74,81,86].forEach((n,j)=>{
      bell(n,a+j*.065,.078,-.58+.14*j);if(j<5)horn(n,a,1.62,.076,.12*j-.34);
    }));
    at(129.1,a=>{noise(a,1.36,3408,130,.128,.29,.14);tap(693,66,a,1.1,.052,-.15);});
    at(130.8,a=>noise(a,.65,2765,720,.065,-.36,.14));
    film.sort((a,b)=>a[0]-b[0]);stations.sort((a,b)=>a[0]-b[0]);
    let next=0,marker=0,automation=-1;
    return {
      last:-1,
      play(t,s,v){
        const a=ac.currentTime;
        while(marker<stations.length&&stations[marker][0]<=s){
          const [m,fn]=stations[marker++];
          if(m>=s-13)fn(a);
        }
        while(next<film.length&&film[next][0]<=t+.12){
          const [u,fn]=film[next++];
          if(u>=t-.16)fn(a+Math.max(0,u-t));
        }
        if(a>automation+.043){
          const speed=Math.min(1,Math.max(0,v/36)),inRail=Math.max(0,Math.min(1,(1740-s)/62));
          rail(a,(.031+.123*speed)*inRail,237+speed*350);
          wind(a,(.021+.068*speed)*inRail+.025*(1-inRail),980+speed*2040);
          fountain(a,.066*Math.max(0,Math.min(1,(t-66)*.44,(75-t)*.54)));
          automation=a;
        }
        this.last=t;
      },
      close(){
        const a=ac.currentTime;
        bus.gain.setTargetAtTime(0,a,.019);
        for(const n of loops)n.stop(a+.13);
      }
    };
  }
  return {init,tick,cue,motor,secret,
    get muted(){return muted},get volume(){return volume},
    toggle(){muted=!muted;setLevel();},
    setVolume(v){volume=v;muted=v===0;setLevel();},
    pause(stop){paused=stop;if(ac)(stop?ac.suspend():ac.resume()).catch(()=>{});},
    collect(n){[62,69,74,77,81].slice(0,n===3?5:3).forEach((f,i)=>chime(f,0,.105,.13*i));},
    step(hard=false){if(!ac||ac.currentTime-lastTap<.13)return;lastTap=ac.currentTime;hiss(790,142,.22,hard?.36:.21,.019);hiss(4300,1450,.17,.043,.04);note(120,.072,.144,.007,0,0,57);}
  };
}
