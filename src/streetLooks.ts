// Only the preview URL overrides the lighting sequence for all eight chapters.
type Palette = readonly [
  sky:number, horizon:number, upperFloors:number, shops:number,
  vegetation:number, pavement:number, fog:number, density:number
]
type StreetLook = { name:string, scene:'frostline'|'coast', palette:Palette }

export const streetLooks: readonly StreetLook[] = [
  { name:'杏金晨光', scene:'frostline', palette:[0xffc780,0xffefbc,0xffdaae,0xffeee0,0xb3cc92,0xb1a5ae,0xffbc81,.008] },
  { name:'雨后青空', scene:'frostline', palette:[0x51c7ff,0x8fddff,0xa6dcff,0xfff5ec,0x77cebe,0x82adc7,0x83d8ff,.007] },
  { name:'薄荷港湾', scene:'frostline', palette:[0x5bcdbb,0x96ffe4,0x85dcc9,0xffdcc1,0x60baa2,0x759d9c,0x73d6c4,.009] },
  { name:'绯红警戒', scene:'frostline', palette:[0xff7046,0xff916c,0xff976f,0xffc184,0x997575,0x806477,0xef6951,.011] },
  { name:'蓝调夜巡', scene:'frostline', palette:[0x19366a,0x4777cf,0x507cc7,0xffbc88,0x456999,0x4964a5,0x355da1,.010] },
  { name:'紫藤暮色', scene:'frostline', palette:[0xb682eb,0xffb6ee,0xc5a3ff,0xffcded,0x9978c5,0x907fb0,0xc789df,.009] },
  { name:'蜜桃海岸', scene:'coast', palette:[0xffab8e,0xffdbc6,0xffdfcf,0xffefdf,0xe8dec3,0x988998,0xe9938c,.008] },
  { name:'碧海晴昼', scene:'coast', palette:[0x47bdfb,0x87edff,0xacffff,0xc9f3ff,0x73e3cc,0x7098ac,0x7cd7ed,.007] },
  { name:'霓虹夜市', scene:'coast', palette:[0x402071,0xd647eb,0xcd69fb,0x869aff,0x6a70d5,0x684d98,0xa83bc4,.011] },
  { name:'琥珀落日', scene:'coast', palette:[0xff8631,0xffbe57,0xffb578,0xffca88,0xc59868,0x916569,0xf58739,.010] },
]
