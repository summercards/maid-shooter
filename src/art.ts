// Inline vector artwork keeps the arcade marks sharp on high-DPI screens.
const paths: Record<string,string> = {
  star:'<path fill="currentColor" stroke="none" d="m12 0 3.7 7.7 8.3 1-6 6 1.5 8.3L12 19l-7.5 4L6 14.7l-6-6 8.3-1Z"/>',
  sound:'<path fill="currentColor" d="M3 9h4l5-5v16l-5-5H3z"/><path d="M16 8q3 4 0 8M19 4q6 8 0 16"/>',
  mute:'<path fill="currentColor" d="M3 9h4l5-5v16l-5-5H3z"/><path d="m16 9 6 6m-6 0 6-6"/>',
  right:'<path d="m9 5 7 7-7 7" stroke-width="3.5"/>',
  left:'<path d="m15 5-7 7 7 7" stroke-width="3.5"/>',
  boost:'<path d="M2 4h6l5 8-5 8H2l5-8zM12 4h6l5 8-5 8h-6l5-8Z" stroke="none" fill="currentColor"/>',
  close:'<path d="m5 5 14 14M5 19 19 5" stroke-width="3"/>',
  pause:'<path d="M8 5v14m8-14v14" stroke-width="5" stroke-linecap="square"/>',
  help:'<path d="M6 8C6 1 18 1 18 8c0 4-6 4-6 7M12 20v.25" stroke-width="3.5"/>',
  swap:'<path d="M3 8h17l-5-5m6 13H4l5 5" stroke-width="2.8"/>',
  lock:'<rect x="4" y="10" width="16" height="12" rx="2" fill="currentColor" stroke="none"/><path d="M7 10V7a5 5 0 1 1 10 0v3"/>',
  flag:'<path d="M4 22 7 3h14l-1.5 11H5.5"/><path stroke="none" fill="currentColor" d="M7 3h5l-.8 5.5H6zm9 0h5l-.8 5.5h-5zm-5 5h5l-1 6h-5z"/>',
  shield:'<path d="M12 2 3 6c0 9 3 13 9 16 6-3 9-7 9-16Z"/><path fill="currentColor" d="M12 7v10q4-3 4-8Z"/>',
  heart:'<path fill="currentColor" d="M12 21 3 12C-2 6 6 0 12 7c6-7 14-1 9 5Z"/>',
  target:'<circle cx="12" cy="12" r="8"/><path d="M1 12h6m10 0h6M12 1v6m0 10v6"/><circle cx="12" cy="12" r="1"/>',
  plus:'<path d="M12 4v16M4 12h16" stroke-width="6" stroke-linecap="square"/>',
  bolt:'<path d="M13 1 3 14h8l-1 9 11-14h-8Z" fill="currentColor"/>',
  speed:'<path d="M3 17a10 10 0 1 1 18 0M12 14l7-7M6 20h12"/><circle cx="12" cy="14" r="1.5"/>',
  pierce:'<path d="m2 15 17-8M13 5l8 1-4 7M3 9l5-2M7 19l5-2"/>',
  skull:'<path d="M5 16C-2 8 5 2 12 2s14 6 7 14l-2 1v4H7v-4z"/><path d="m7 10 2 2m6 0 2-2M12 18v3" stroke-width="3"/>',
  expand:'<path d="M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5"/>',
  coin:'<circle cx="12" cy="12" r="10"/><path d="m12 7 4 5-4 5-4-5Z" fill="currentColor"/>',
}
export function icon(id:string) {
  return `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[id]}</svg>`
}
export const coin = `<span class="coin">${icon('star')}</span>`
export const stars = (n:number)=>`<span class="stars" aria-label="${n} 星">${[1,2,3].map(i=>`<i class="${i<=n?'lit':''}">${icon('star')}</i>`).join('')}</span>`
export const logo = `
<svg class="logo" viewBox="0 0 530 210" role="img" aria-label="女仆射击 Maid Shooter">
  <defs>
    <linearGradient id="dusk" x2="0%" y2="100%"><stop stop-color="#ffed75"/><stop offset="1" stop-color="#ff244e"/></linearGradient>
    <linearGradient id="gold" x2="0%" y2="100%"><stop stop-color="#ffff95"/><stop offset=".47" stop-color="#ffed3a"/><stop offset="1" stop-color="#ffab00"/></linearGradient>
    <linearGradient id="ice" x2="0%" y2="100%"><stop stop-color="#fff"/><stop offset=".56" stop-color="#fff"/><stop offset="1" stop-color="#cce8ff"/></linearGradient>
    <g id="han"><text x="0" y="0" textLength="432" lengthAdjust="spacingAndGlyphs">女仆射击</text></g>
    <clipPath id="sunset"><path d="M0 0h530v47H0zm0 50h530v10H0zm0 14h530v9H0zm0 13h530v7H0zm0 11h530v6H0z"/></clipPath>
  </defs>
  <g transform="rotate(-4 260 110)">
    <circle cx="382" cy="80" r="66" fill="url(#dusk)" clip-path="url(#sunset)"/>
    <path d="M46 89 8 80l105 2 394-20-40 74 48 10-111 4-321 16-71-8 72-4z" fill="#ff215a"/>
    <path fill="#19142c" d="M387 102q9-39 37-65-20-5-38 20 0-19 21-26l-26 4q16-16 40-7-11-13-28-13 20-9 36 10 11-18 39-12-22 4-30 16 30-7 41 17-17-12-40-10 18 8 18 27-12-20-26-21-20 19-26 59Z"/>
    <path d="m26 97 97 1-22 25H0l73-9Zm392 7 108-16-72 39-32 5Z" fill="#ffdc26"/>
    <path d="m54 122 439-29-49 73-379 21 27-28-92-18 79-2Z" fill="#1d142f"/>
    <g transform="translate(40 146) skewX(-14)" font-family="Road, sans-serif" font-weight="900" font-size="110" stroke-linejoin="bevel">
      <use href="#han" stroke="#19142c" stroke-width="18" transform="translate(0 6)"/>
      <use href="#han" stroke="#ff2d5c" stroke-width="10" transform="translate(0 7)"/>
      <use href="#han" stroke="#19142c" stroke-width="12"/>
      <text x="0" y="0" textLength="216" lengthAdjust="spacingAndGlyphs" fill="url(#ice)" stroke="white" stroke-width="1">女仆</text>
      <text x="216" y="0" textLength="216" lengthAdjust="spacingAndGlyphs" fill="url(#gold)" stroke="#ffe531" stroke-width="1">射击</text>
    </g>
    <g transform="translate(70 153) skewX(-22)">
      <path fill="#1a142c" d="M0 0h370l-8 34H0z"/>
      <path fill="#ff285c" d="m7 8 48 0v17H7zm291 0h60v17h-60z"/>
      <path stroke="#251530" stroke-width="5" d="M19 4v24M33 4v24m278 0V4m14 0v24m14 0V4"/>
      <text x="68" y="26" font-family="Barlow" font-size="27" font-weight="900" fill="#fff" letter-spacing="4" textLength="220" lengthAdjust="spacingAndGlyphs">MAID SHOOTER</text>
    </g>
    <path fill="white" d="m492 40 1 16 16 3-16 3-5 17-1-17-16-3 16-3zM49 43l1 10 11 2-11 2-4 11-1-11-10-2 11-2z"/>
  </g>
</svg>`
