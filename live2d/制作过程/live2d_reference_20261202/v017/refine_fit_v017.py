from pathlib import Path
p=Path(__file__).resolve().parent/'fit_atlas_v017.py'
s=p.read_text('utf8')
s=s.replace('    ymap=sy0+t*np.maximum(1.0,sy1-sy0)','''    sample_mode=ndimage.gaussian_filter1d
    smooth_source_end=np.interp(xmap-.5,full,sample_mode(sb,src.shape[1]*.029))
    smooth_target_end=np.interp(x-.5,np.arange(w),sample_mode(tb,w*.029))
    stable_t=np.clip((y-ty0)/np.maximum(2,smooth_target_end-ty0),0,1)
    stable=sy0+stable_t*np.maximum(1,smooth_source_end-sy0)
    exact=sy0+t*np.maximum(1,sy1-sy0)
    q=np.clip((t-.28)/.72,0,1)
    balance=q*q*(3-2*q)
    ymap=stable*(1-balance)+exact*balance''')
p.write_text(s,encoding='utf8')

