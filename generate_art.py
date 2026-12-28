"""Original procedural product illustrations, SVG only; no external images."""
from pathlib import Path
P=Path(__file__).parent/'assets';P.mkdir(exist_ok=True)
palette={'sage':('#91a58b','#526955','#c9d6c3'),'ink':('#434b4a','#222d2b','#788584'),'sand':('#d0b887','#9d8055','#eee1c2'),'forest':('#4d6b54','#294334','#829b78'),'chalk':('#e5dfcd','#aaa18b','#f8f5e8'),'terra':('#c67b60','#8c503e','#e6ae91'),'oat':('#c9bea6','#8e8069','#e8ddc6'),'clay':('#af765f','#754737','#e4b29a'),'olive':('#8b936b','#525a3a','#bbc3a0'),'moss':('#71886a','#405b45','#9db196'),'charcoal':('#697171','#3d4848','#959d9b')}
data={'lamp':['sage','ink'],'mat':['sand','forest'],'cup':['chalk','terra'],'tray':['oat','clay'],'clock':['olive','chalk'],'notebook':['moss','ink'],'cable':['sand','charcoal'],'bookends':['sand','ink']}

def art(kind,col):
    if kind=='lamp':
      return '''<ellipse cx="320" cy="420" rx="120" ry="23" fill="#48584a" opacity=".14" filter="url(#soft)"/>
<ellipse cx="298" cy="408" rx="82" ry="25" fill="url(#body)"/><ellipse cx="298" cy="398" rx="79" ry="19" fill="url(#highlight)"/>
<path d="M298 399 L298 205 Q298 150 348 150 L394 150" fill="none" stroke="url(#body)" stroke-width="22" stroke-linecap="round"/>
<path d="M292 394 L292 205 Q292 154 348 154" fill="none" stroke="#fff" opacity=".35" stroke-width="3" stroke-linecap="round"/>
<circle cx="375" cy="151" r="15" fill="url(#body)" stroke="#243b2d" stroke-opacity=".18"/>
<path d="M367 153 Q414 124 458 154 L480 220 Q422 238 350 220 Z" fill="url(#body)"/><ellipse cx="415" cy="220" rx="65" ry="17" fill="#817658" stroke="#4c4d38" stroke-opacity=".35"/><ellipse cx="415" cy="222" rx="52" ry="12" fill="#fff4cd"/><path d="M367 152 Q414 124 458 154" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="3"/><path d="M280 419 C250 457 220 456 196 474" fill="none" stroke="#586259" stroke-width="4" opacity=".65"/>'''
    if kind=='mat':
      return '''<ellipse cx="326" cy="392" rx="225" ry="40" fill="#544e43" opacity=".13" filter="url(#soft)"/>
<path d="M144 184 Q131 173 153 161 L449 116 Q465 114 480 129 L553 322 Q558 335 537 344 L248 409 Q231 414 217 394 Z" fill="#82755f" opacity=".75"/>
<path d="M144 175 Q131 164 153 153 L449 108 Q465 106 480 120 L553 314 Q558 327 537 336 L248 401 Q231 406 217 386 Z" fill="url(#body)" stroke="#665749" stroke-opacity=".28" stroke-width="2"/>
<path d="M157 176 L449 122 Q460 120 466 132 L538 315 L246 388 Z" fill="none" stroke="#fff" stroke-width="1.5" stroke-opacity=".38" stroke-dasharray="4 6"/>
<path d="M183 172 L465 124 L528 298 L247 368 Z" fill="url(#texture)" opacity=".32"/>
<path d="M403 139 l55 -8 7 16 -55 9z" fill="#eee8d3" opacity=".85"/><path d="M414 144 l29 -4" stroke="#645f4d" stroke-width="1.5"/>'''
    if kind=='cup':
      lines=''.join(f'<path d="M{x} 222 Q{x+9} 303 {x+3} 365" stroke="#fff" stroke-opacity=".19" fill="none" stroke-width="2"/>' for x in range(258,389,15))
      return f'''<ellipse cx="328" cy="412" rx="122" ry="24" filter="url(#soft)" fill="#615445" opacity=".16"/>
<g transform="rotate(-13 296 210)"><rect x="283" y="126" width="17" height="149" rx="6" fill="#aa926d"/><path d="M283 127 L291 94 L300 127 Z" fill="#c2a489"/><path d="M288 108 L291 94 L295 108" fill="#45443a"/></g>
<g transform="rotate(10 356 224)"><rect x="347" y="120" width="17" height="151" rx="7" fill="#3d5348"/><rect x="347" y="116" width="17" height="28" rx="5" fill="#c6b486"/></g>
<path d="M239 228 Q240 207 324 207 Q405 208 410 228 L393 376 Q388 407 324 408 Q260 407 255 376 Z" fill="url(#body)"/>{lines}
<ellipse cx="325" cy="227" rx="86" ry="25" fill="url(#highlight)"/><ellipse cx="325" cy="227" rx="70" ry="16" fill="#4a4940" opacity=".75"/><ellipse cx="325" cy="228" rx="58" ry="10" fill="#5a5140"/><g fill="#d5b58d"><circle cx="291" cy="222" r="8"/><circle cx="352" cy="222" r="8"/></g>'''
    if kind=='tray':
      return '''<ellipse cx="329" cy="410" rx="214" ry="25" filter="url(#soft)" fill="#6b5541" opacity=".16"/>
<path d="M145 266 L419 207 Q450 200 473 215 L528 290 Q537 311 511 325 L270 394 Q243 401 221 381 L140 292 Q131 280 145 266Z" fill="url(#body)"/>
<path d="M143 247 L420 188 Q451 181 474 196 L528 271 Q537 292 510 306 L265 376 Q239 383 220 361 L138 273 Q129 261 143 247Z" fill="url(#highlight)" stroke="#a5947a" stroke-opacity=".5"/>
<path d="M160 256 L425 200 Q444 195 459 210 L504 274 Q507 280 493 285 L258 349 Q244 352 235 343 Z" fill="url(#body)" opacity=".86"/>
<path d="M176 262 L432 210 L484 271" fill="none" stroke="#fff" stroke-opacity=".30" stroke-width="2"/>
<ellipse cx="292" cy="267" rx="39" ry="24" fill="#f1dfbd" opacity=".85" transform="rotate(-12 292 267)"/><ellipse cx="294" cy="264" rx="25" ry="14" fill="none" stroke="#bcaa91" stroke-width="2" transform="rotate(-12 294 264)"/>
<path d="M394 230 l34 18 -28 18 -32 -16z" fill="#59614d"/><path d="M394 234 l25 14 -18 11 -21 -10z" fill="#aeb6a0"/>'''
    if kind=='clock':
      ticks=''.join(f'<line x1="320" y1="163" x2="320" y2="177" stroke="#556354" stroke-width="{2 if i%3 else 4}" transform="rotate({i*30} 320 262)"/>' for i in range(12))
      return f'''<ellipse cx="328" cy="420" rx="144" ry="27" filter="url(#soft)" fill="#4c5843" opacity=".16"/><path d="M220 385 L220 264 Q220 155 326 145 Q432 155 432 264 L432 385Z" fill="url(#body)"/>
<path d="M205 377 L205 267 Q205 149 320 136 Q435 149 435 267 L435 377 Q435 393 419 393 L221 393 Q205 393 205 377Z" fill="url(#highlight)"/><circle cx="320" cy="260" r="101" fill="#f4efde" stroke="#5c6b54" stroke-opacity=".25" stroke-width="2"/>{ticks}
<path d="M320 260 L285 222 M320 260 L361 244" stroke="#465447" stroke-width="7" stroke-linecap="round"/><circle cx="320" cy="260" r="8" fill="#465447"/>
<path d="M220 385 H419" stroke="#fff" stroke-opacity=".4" stroke-width="2"/>'''
    if kind=='notebook':
      lines=''.join(f'<path d="M208 {300+i*4} L438 {251+i*4}" stroke="#9e9582" opacity=".5" stroke-width=".6"/>' for i in range(16))
      return f'''<ellipse cx="328" cy="408" rx="188" ry="26" filter="url(#soft)" fill="#494634" opacity=".17"/><path d="M166 195 L393 145 Q418 139 431 162 L494 330 Q500 346 483 355 L252 407 Q232 411 222 392 Z" fill="url(#body)"/>
<path d="M178 204 L397 158 L476 335 L249 386 Z" fill="#f1ead4"/>
<path d="M190 194 L408 147 L486 326 L257 378 Z" fill="url(#highlight)" stroke="#345340" stroke-opacity=".4"/>
<path d="M161 183 L389 132 Q410 127 420 151 L486 310 L253 361 Q235 364 226 348Z" fill="url(#body)"/><path d="M185 185 L237 345" stroke="#fff" stroke-opacity=".2" stroke-width="9"/><path d="M203 185 L255 339" stroke="#fff" stroke-opacity=".24" stroke-width="1"/>
<path d="M321 185 l57 -12 4 9 -56 12z" fill="#e7d5aa" opacity=".88"/><path d="M334 215 l45 -10" stroke="#dcc9a3" stroke-width="2"/>
<path d="M422 152 L478 305 L464 309 L410 155" fill="#282d2a" opacity=".5"/>'''
    if kind=='cable':
      return '''<ellipse cx="328" cy="382" rx="153" ry="31" filter="url(#soft)" fill="#514b3b" opacity=".2"/><path d="M208 279 Q217 244 268 238 Q357 220 414 259 Q448 282 450 320 Q449 356 417 367 Q340 398 259 369 Q209 350 208 310Z" fill="url(#body)"/><ellipse cx="328" cy="279" rx="108" ry="44" fill="url(#highlight)"/>
<path d="M271 255 Q284 270 292 299 Q299 312 319 308 Q332 304 328 287 L311 247" fill="#635d4d" stroke="#f6e9d1" stroke-opacity=".28" stroke-width="2"/>
<path d="M348 247 L363 281 Q369 295 387 286 Q399 280 391 259" fill="#625e50" stroke="#fff" stroke-opacity=".26" stroke-width="2"/>
<path d="M306 306 C325 350 407 376 476 356" stroke="#464e48" stroke-width="8" fill="none" stroke-linecap="round"/>'''
    return '''<ellipse cx="320" cy="421" rx="204" ry="30" filter="url(#soft)" fill="#5b5341" opacity=".2"/>
<path d="M165 376 L165 225 Q165 154 214 154 Q263 154 263 225 L263 376 L294 376 L294 399 L146 399 L146 376Z" fill="url(#body)"/>
<path d="M175 376 L175 225 Q175 166 214 166 Q253 166 253 225 L253 376Z" fill="none" stroke="#fff" stroke-opacity=".24" stroke-width="3"/>
<path d="M365 376 L365 225 Q365 154 414 154 Q463 154 463 225 L463 376 L483 376 L483 399 L338 399 L338 376Z" fill="url(#body)"/>
<path d="M375 376 L375 225 Q375 166 414 166 Q453 166 453 225 L453 376" fill="none" stroke="#fff" stroke-opacity=".25" stroke-width="3"/>'''
for kind,cols in data.items():
 for col in cols:
  a,b,c=palette[col]
  svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="500" viewBox="0 0 640 500">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f4f1e9"/><stop offset="1" stop-color="#dedbce"/></linearGradient>
<linearGradient id="body" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{c}"/><stop offset=".35" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><linearGradient id="highlight" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{c}"/><stop offset="1" stop-color="{a}"/></linearGradient><filter id="soft"><feGaussianBlur stdDeviation="10"/></filter><pattern id="texture" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 0 L6 6 M-3 3 L3 9" stroke="#fff" opacity=".32" stroke-width=".6"/></pattern></defs>
<rect width="640" height="500" fill="url(#bg)"/><ellipse cx="320" cy="337" rx="450" ry="167" fill="#e9e6d8" opacity=".4"/><path d="M0 393 Q320 358 640 395 V500 H0Z" fill="#d8d3c2" opacity=".23"/>{art(kind,col)}
</svg>'''
  (P/f'{kind}-{col}.svg').write_text(svg,encoding='utf-8')
# A composed hero scene references local original products through embedded sub-SVG data, no remote calls.
from base64 import b64encode
def uri(name):return 'data:image/svg+xml;base64,'+b64encode((P/name).read_bytes()).decode()
(P/'hero.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="500" viewBox="0 0 880 500">
<defs><linearGradient id="back" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#e5e4d8"/><stop offset="1" stop-color="#c9d2bf"/></linearGradient><clipPath id="r"><rect x="17" y="18" width="846" height="464" rx="20"/></clipPath></defs><rect width="880" height="500" rx="22" fill="url(#back)"/><g clip-path="url(#r)">
<image href="{uri('lamp-sage.svg')}" x="-22" y="-21" width="535" height="540" preserveAspectRatio="xMidYMid slice"/>
<image href="{uri('cup-chalk.svg')}" x="512" y="-18" width="360" height="258" preserveAspectRatio="xMidYMid slice"/>
<image href="{uri('notebook-moss.svg')}" x="512" y="248" width="360" height="250" preserveAspectRatio="xMidYMid slice"/>
<path d="M512 0 V500 M512 244 H880" stroke="#f0eee6" stroke-width="8"/></g></svg>''',encoding='utf-8')
print('Generated',len(list(P.glob('*.svg'))),'original SVG illustrations')
