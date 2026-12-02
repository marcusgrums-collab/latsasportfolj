"""Skapar rapportsidorna (HTML) som du öppnar i webbläsaren."""
import html
import json
import math
from datetime import datetime

import pandas as pd

from .aktielista import SVERIGE, USA
from .statistik import serie, nyckeltal, per_ar, avgifter

MANADER = ["januari", "februari", "mars", "april", "maj", "juni", "juli", "augusti", "september",
           "oktober", "november", "december"]
MAN_KORT = ["jan", "feb", "mar", "apr", "maj", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]
LAND = {SVERIGE: "Sverige", USA: "USA"}
e = html.escape


# ---------------------------------------------------------------- format
def tal(x, dec=0):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    s = f"{abs(x):,.{dec}f}".replace(",", " ").replace(".", ",")
    return ("−" if x < 0 and round(abs(x), dec) != 0 else "") + s


def kr(x, dec=0, tecken=False):
    if x is None:
        return "–"
    pre = "+" if tecken and x > 0 and round(x, dec) != 0 else ""
    return pre + tal(x, dec) + " kr"


def pct(x, dec=1, tecken=True):
    if x is None:
        return "–"
    pre = "+" if tecken and x > 0 and round(x * 100, dec) != 0 else ""
    return pre + tal(x * 100, dec) + " %"


def datum_sv(d, ar=True):
    d = pd.Timestamp(d)
    return f"{d.day} {MANADER[d.month - 1]}" + (f" {d.year}" if ar else "")


def klass(x):
    return "upp" if x and x > 0 else ("ned" if x and x < 0 else "")


# ---------------------------------------------------------------- diagram
SERIER = [("varde", "Portföljen", "s1"), ("index_blandat", "Index", "s2")]


def _fina_steg(spann, mal=5):
    for steg in (0.5, 1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 500):
        if spann / steg <= mal:
            return steg
    return 1000


def linjediagram(dagsvarden, indexnamn="Index", diagram_id="d1"):
    rader = [d for d in dagsvarden if d.get("varde") is not None]
    if len(rader) < 2:
        return '<p class="tyst">Grafen fylls på allt eftersom dagarna går. Kom tillbaka om några dagar!</p>'
    namn = {"varde": "Portföljen", "index_blandat": indexnamn}
    W, H, ml, mr, mt, mb = 760, 300, 46, 118, 14, 28
    iw, ih = W - ml - mr, H - mt - mb
    datum = [pd.Timestamp(d["datum"]) for d in rader]
    serier = {}
    for falt, _, _ in SERIER:
        bas = next((d[falt] for d in rader if d.get(falt)), None)
        serier[falt] = [((d[falt] / bas - 1) * 100) if (bas and d.get(falt)) else None for d in rader]
    alla = [v for s in serier.values() for v in s if v is not None] + [0]
    lo, hi = min(alla), max(alla)
    steg = _fina_steg(max(hi - lo, 1))
    lo, hi = math.floor(lo / steg) * steg, math.ceil(hi / steg) * steg
    if hi == lo:
        hi += steg
    t0, t1 = datum[0], datum[-1]
    dx = max((t1 - t0).days, 1)
    X = lambda t: ml + (t - t0).days / dx * iw
    Y = lambda v: mt + (hi - v) / (hi - lo) * ih
    xs = [round(X(t), 1) for t in datum]

    delar = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Utveckling i procent för portföljen och {e(indexnamn)}">']
    v = lo
    while v <= hi + 1e-9:
        y = Y(v)
        cls = "noll" if abs(v) < 1e-9 else "rut"
        delar.append(f'<line class="{cls}" x1="{ml}" x2="{ml + iw}" y1="{y:.1f}" y2="{y:.1f}"/>')
        delar.append(f'<text class="axel" x="{ml - 6}" y="{y + 4:.1f}" text-anchor="end">{tal(v, 0 if steg >= 1 else 1)} %</text>')
        v += steg
    # x-axel
    if dx > 730:
        tick = [pd.Timestamp(year=y, month=1, day=1) for y in range(t0.year + 1, t1.year + 1)]
        txt = lambda t: str(t.year)
    elif dx > 75:
        n = 1 if dx < 200 else (2 if dx < 400 else 3)
        tick = [t for t in pd.date_range(t0, t1, freq="MS") if (t.month - 1) % n == 0]
        txt = lambda t: f"{MAN_KORT[t.month - 1]} {str(t.year)[2:]}"
    else:
        tick = list(pd.date_range(t0, t1, freq="W-MON"))[::max(1, dx // 35)]
        txt = lambda t: f"{t.day} {MAN_KORT[t.month - 1]}"
    for t in tick:
        delar.append(f'<text class="axel" x="{X(t):.1f}" y="{H - 8}" text-anchor="middle">{txt(t)}</text>')
    # linjer
    slut = []
    for falt, _, cls in SERIER[::-1]:
        pts = [(x, Y(v)) for x, v in zip(xs, serier[falt]) if v is not None]
        if len(pts) < 2:
            continue
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        delar.append(f'<path class="linje {cls}" d="{d}"/>')
        sista = next(v for v in reversed(serier[falt]) if v is not None)
        slut.append([pts[-1][1], falt, cls, sista])
    # direktetiketter vid linjeslut, utan krockar
    slut.sort()
    for i in range(1, len(slut)):
        if slut[i][0] - slut[i - 1][0] < 30:
            slut[i][0] = slut[i - 1][0] + 30
    for y, falt, cls, v in slut:
        y = min(max(y, mt + 10), H - mb - 4)
        delar.append(f'<circle class="prick {cls}" cx="{xs[-1]}" cy="{y:.1f}" r="0"/>')
        delar.append(f'<text class="etikett" x="{ml + iw + 8}" y="{y - 1:.1f}">{e(namn[falt])}</text>')
        delar.append(f'<text class="etikett-v" x="{ml + iw + 8}" y="{y + 13:.1f}">{tal(v, 1)} %</text>')
    delar.append(f'<line class="sikte" x1="0" x2="0" y1="{mt}" y2="{mt + ih}" style="display:none"/>')
    for _, _, cls in SERIER:
        delar.append(f'<circle class="hover {cls}" r="4.5" style="display:none"/>')
    delar.append(f'<rect class="yta" x="{ml}" y="{mt}" width="{iw}" height="{ih}"/>')
    delar.append("</svg>")
    data = {"x": xs, "d": [datum_sv(t) for t in datum],
            "s": [{"namn": namn[f], "cls": c, "v": [None if v is None else round(v, 2) for v in serier[f]],
                   "y": [None if v is None else round(Y(v), 1) for v in serier[f]],
                   "kr": [rader[i].get(f) for i in range(len(rader))]} for f, _, c in SERIER],
            "W": W}
    legend = "".join(f'<span class="leg"><i class="{c}"></i>{e(namn[f])}</span>' for f, _, c in SERIER)
    # Tabellvy (månadsslut)
    df = pd.DataFrame(rader)
    df["datum"] = pd.to_datetime(df["datum"])
    man = df.groupby(df["datum"].dt.to_period("M")).tail(1)
    trad = "".join(f"<tr><td>{datum_sv(r.datum)}</td><td>{kr(r.varde)}</td><td>{kr(r.index_blandat)}</td></tr>"
                   for r in man.itertuples())
    return (f'<div class="legend">{legend}</div><div class="diagram" id="{diagram_id}">{"".join(delar)}'
            f'<div class="tips" style="display:none"></div>'
            f'<script type="application/json">{json.dumps(data, ensure_ascii=False)}</script></div>'
            f'<details><summary>Visa som tabell</summary><table><thead><tr><th>Datum</th><th>Portföljen</th>'
            f'<th>{e(indexnamn)}</th></tr></thead><tbody>{trad}</tbody></table></details>')


# ---------------------------------------------------------------- sidmall
CSS = """
:root{color-scheme:light;--yta:#fcfcfb;--sida:#f9f9f7;--text:#0b0b0b;--text2:#52514e;--tyst:#898781;
--rut:#e1e0d9;--bas:#c3c2b7;--ram:rgba(11,11,11,.10);--s1:#2a78d6;--s2:#eb6834;--upp:#006300;--ned:#c0392b;
--gul:#fff6dd;--gulram:#eda100}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--yta:#1a1a19;--sida:#0d0d0d;--text:#f0efec;
--text2:#c3c2b7;--tyst:#898781;--rut:#2c2c2a;--bas:#383835;--ram:rgba(255,255,255,.10);--s1:#3987e5;--s2:#d95926;
--upp:#0ca30c;--ned:#e66767;--gul:#2a2416;--gulram:#c98500}}
*{box-sizing:border-box}body{margin:0;background:var(--sida);color:var(--text);
font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:860px;margin:0 auto;padding:28px 18px 60px}
h1{font-size:1.7rem;margin:0 0 2px;letter-spacing:-.01em}h2{font-size:1.15rem;margin:34px 0 10px}
.under{color:var(--text2);margin:0 0 20px}.tyst{color:var(--tyst)}
.kort{background:var(--yta);border:1px solid var(--ram);border-radius:12px;padding:18px 20px;margin:14px 0}
.hjalte{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.hjalte div{background:var(--yta);border:1px solid var(--ram);border-radius:12px;padding:14px 16px}
.hjalte small{display:block;color:var(--text2);font-size:.85rem}.hjalte b{font-size:1.45rem;font-variant-numeric:tabular-nums}
.upp{color:var(--upp)}.ned{color:var(--ned)}
.dom{font-size:1.05rem;border-left:4px solid var(--s1);padding:10px 14px;background:var(--yta);border-radius:6px}
.varning{background:var(--gul);border:1px solid var(--gulram);border-radius:10px;padding:12px 16px;margin:12px 0}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.93rem}
th{text-align:left;color:var(--text2);font-weight:600;border-bottom:1px solid var(--bas);padding:6px 8px}
td{border-bottom:1px solid var(--rut);padding:7px 8px;vertical-align:top}td.n,th.n{text-align:right;white-space:nowrap}
.tabell{overflow-x:auto}
.affar{border-bottom:1px solid var(--rut);padding:10px 0}.affar:last-child{border:0}
.affar b{font-weight:650}.affar p{margin:3px 0 0;color:var(--text2);font-size:.93rem}
.tagg{display:inline-block;font-size:.75rem;font-weight:700;padding:1px 8px;border-radius:10px;margin-right:6px;
color:#fff;vertical-align:1px}.tagg.kop{background:#2a78d6}.tagg.salj{background:#7a4a1c}
ul.logg{padding-left:20px;margin:6px 0}ul.logg li{margin:3px 0;color:var(--text2)}
.legend{display:flex;gap:18px;font-size:.9rem;color:var(--text2);margin:4px 0 2px}
.leg i{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-right:6px}
.leg i.s1{background:var(--s1)}.leg i.s2{background:var(--s2)}
.diagram{position:relative}.diagram svg{width:100%;height:auto;display:block;overflow:visible}
.rut{stroke:var(--rut);stroke-width:1}.noll{stroke:var(--bas);stroke-width:1}
.axel{fill:var(--tyst);font-size:11px}.etikett{fill:var(--text);font-size:12px;font-weight:600}
.etikett-v{fill:var(--text2);font-size:12px}
.linje{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.linje.s1{stroke:var(--s1)}.linje.s2{stroke:var(--s2)}
.hover{stroke:var(--yta);stroke-width:2}.hover.s1{fill:var(--s1)}.hover.s2{fill:var(--s2)}
.sikte{stroke:var(--bas);stroke-width:1}.yta{fill:transparent;cursor:crosshair}
.tips{position:absolute;top:6px;pointer-events:none;background:var(--yta);border:1px solid var(--ram);
border-radius:8px;padding:8px 10px;font-size:.85rem;box-shadow:0 4px 14px rgba(0,0,0,.12);white-space:nowrap}
.tips i{display:inline-block;width:10px;height:3px;border-radius:2px;vertical-align:middle;margin-right:6px}
details{margin-top:8px}summary{cursor:pointer;color:var(--text2);font-size:.9rem}
.stapel{height:8px;border-radius:4px;background:var(--s1);display:inline-block;vertical-align:middle}
nav{display:flex;gap:16px;flex-wrap:wrap;font-size:.95rem;margin-bottom:18px}a{color:var(--s1)}
footer{margin-top:40px;color:var(--tyst);font-size:.85rem}
"""

JS = """
document.querySelectorAll('.diagram').forEach(function(el){
  var D=JSON.parse(el.querySelector('script').textContent), svg=el.querySelector('svg'),
      yta=svg.querySelector('.yta'), sikte=svg.querySelector('.sikte'), tips=el.querySelector('.tips'),
      prickar=svg.querySelectorAll('.hover');
  function visa(ev){
    var r=svg.getBoundingClientRect(), x=(ev.clientX-r.left)/r.width*D.W, i=0, best=1e9;
    for(var k=0;k<D.x.length;k++){var d=Math.abs(D.x[k]-x); if(d<best){best=d;i=k;}}
    sikte.setAttribute('x1',D.x[i]); sikte.setAttribute('x2',D.x[i]); sikte.style.display='';
    var h='<b>'+D.d[i]+'</b>';
    D.s.forEach(function(s,j){var p=prickar[j];
      if(s.v[i]===null){p.style.display='none';return;}
      p.setAttribute('cx',D.x[i]); p.setAttribute('cy',s.y[i]); p.style.display='';
      var kr=s.kr[i]===null?'':' ('+Math.round(s.kr[i]).toLocaleString('sv-SE')+' kr)';
      h+='<br><i style="background:var(--'+s.cls+')"></i>'+s.namn+': '+(s.v[i]>0?'+':'')+
         s.v[i].toLocaleString('sv-SE',{minimumFractionDigits:1,maximumFractionDigits:1})+' %'+kr;});
    tips.innerHTML=h; tips.style.display='';
    var px=D.x[i]/D.W*r.width, w=tips.offsetWidth;
    tips.style.left=(px+w+16>r.width? px-w-12 : px+12)+'px';
  }
  function gom(){sikte.style.display='none';tips.style.display='none';prickar.forEach(function(p){p.style.display='none';});}
  yta.addEventListener('mousemove',visa); yta.addEventListener('mouseleave',gom);
  yta.addEventListener('touchmove',function(ev){visa(ev.touches[0]);ev.preventDefault();},{passive:false});
  yta.addEventListener('touchend',gom);
});
"""


def sida(titel, innehall):
    return (f'<!DOCTYPE html><html lang="sv"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(titel)}</title><style>{CSS}</style></head><body><main>{innehall}'
            f'<footer>Låtsasportföljen är en simulering med fiktiva pengar och riktiga kurser från Yahoo Finance. '
            f'Inget här är ett råd om att köpa eller sälja värdepapper.</footer></main><script>{JS}</script></body></html>')


def _index_namn(st, cfg):
    j = st.get("jamforelse") or {}
    w = cfg.jämförelse_andel_sverige
    if w >= 0.999:
        return "OMXS30"
    if w <= 0.001:
        return "S&P 500"
    return f"Index ({round(w * 100):g}/{round((1 - w) * 100):g})"


def _jamforelse_text(st, cfg):
    j = st.get("jamforelse") or {}
    w = cfg.jämförelse_andel_sverige
    delar = []
    if SVERIGE in j:
        delar.append(f"{round(w * 100):g} % i {j[SVERIGE]['namn']}")
    if USA in j:
        delar.append(f"{round((1 - w) * 100):g} % i {j[USA]['namn']} omräknat till kronor")
    return ("Index = som om startkapitalet lagts med " + " och ".join(delar) +
            " på startdagen, utan några avgifter.") if delar else ""


def _dom(port, idx, period="sedan start"):
    if port is None or idx is None:
        return ""
    diff = port - idx
    if abs(diff) < 0.0005:
        return f"Portföljen har gått <b>lika bra som index</b> {period}."
    if diff > 0:
        return (f"Portföljen har gått <b class='upp'>bättre än index</b> {period}: "
                f"{pct(port)} mot {pct(idx)}, alltså {tal(diff * 100, 1)} procentenheter före.")
    return (f"Ärligt besked: portföljen har gått <b class='ned'>sämre än index</b> {period}: "
            f"{pct(port)} mot {pct(idx)}, alltså {tal(-diff * 100, 1)} procentenheter efter. "
            f"Att bara ha köpt index hade gett mer.")


def _affar_html(a):
    typ = "kop" if a["typ"] == "Köp" else "salj"
    kurs = tal(a["kurs_lokal"], 2) + (" kr" if a["marknad"] == SVERIGE else " dollar")
    avg = a["courtage_sek"] + a["valuta_sek"]
    if a["typ"] == "Köp":
        rubrik = (f"Köpte {a['antal']} {e(a['namn'])} à {kurs}, totalt {kr(-a['kassaflode_sek'])} "
                  f"inkl. avgifter ({kr(avg, 2)})")
    else:
        res = a.get("resultat_sek")
        rubrik = (f"Sålde {a['antal']} {e(a['namn'])} à {kurs}, fick {kr(a['kassaflode_sek'])} efter avgifter. "
                  f"<span class='{klass(res)}'>{'Vinst' if res and res > 0 else 'Förlust'} {kr(abs(res or 0))}</span>")
    return (f'<div class="affar"><span class="tagg {typ}">{a["typ"].upper()}</span><b>{rubrik}</b>'
            f'<p><span class="tyst">{datum_sv(a["datum"])}.</span> Varför: {e(a["motivering"])}</p></div>')


STRATEGI_TEXT = """
<p><b>Grundidé (momentum):</b> aktier som har gått bra det senaste året brukar fortsätta gå bra en tid till.
Det är ett av de mest undersökta mönstren på börsen, men det fungerar inte alltid, särskilt inte när
marknaden plötsligt vänder.</p>
<ul class="logg">
<li><b>En gång i månaden</b> rangordnas alla aktier efter hur mycket de stigit senaste 12 månaderna
(senaste månaden räknas inte, den studsar ofta tillbaka).</li>
<li>Bara aktier som ligger <b>över sitt 200-dagarssnitt</b> (genomsnittskursen de senaste ca 10 månaderna) får köpas,
det betyder att de är i en upptrend.</li>
<li>Om en hel börs (Stockholm eller USA) ligger under sitt 200-dagarssnitt köps <b>inget nytt</b> där. {filtertext}</li>
<li><b>Riskregler:</b> max {maxa} % i en aktie, max {maxb} % i en bransch, max {maxl} % i ett land,
alltid minst {kassa} % kassa.</li>
{stoptext}
<li>Alla beslut fattas på kvällen och genomförs nästa börsdag till öppningskursen, precis som i verkligheten.</li>
</ul>
"""


def strategi_html(cfg):
    return STRATEGI_TEXT.format(maxa=f"{cfg.max_andel_per_aktie_procent:g}", maxb=f"{cfg.max_andel_per_bransch_procent:g}",
                                maxl=f"{cfg.max_andel_per_land_procent:g}", kassa=f"{cfg.minsta_kassa_procent:g}",
                                filtertext=("Det andra landet får då fylla hela portföljen. Är båda börserna i nedtrend "
                                            "ligger pengarna kvar som kassa." if cfg.marknadsfilter == "hela" else
                                            "Pengarna ligger då kvar som kassa."),
                                stoptext=(f"<li><b>Stop-loss:</b> faller en aktie {cfg.stop_loss_procent:g} % från sin högsta "
                                          f"kurs sedan köpet säljs den nästa dag.</li>" if cfg.stop_loss_procent > 0 else
                                          "<li><b>Ingen daglig stop-loss:</b> förlorare säljs vid månadsgenomgången, "
                                          "när de fallit under sitt 200-dagarssnitt eller tappat i styrka.</li>"))


# ---------------------------------------------------------------- daglig rapport
def daglig_rapport(st, cfg, status=None):
    dv = st["dagsvarden"]
    p = st["portfolj"]
    indexnamn = _index_namn(st, cfg)
    ut = ['<h1>Låtsasportföljen</h1>']
    if not dv:
        ut.append('<p class="under">Portföljen har inte startat än. Den första körningen sker efter börsens stängning.</p>')
        if status:
            ut.append(f'<div class="varning">{e(status)}</div>')
        return sida("Låtsasportföljen", "".join(ut))
    idag = dv[-1]
    ds = idag["datum"]
    ut.append(f'<p class="under">Läget efter börsdagen {datum_sv(ds)} · startade {datum_sv(st["start_datum"])} '
              f'· risknivå: {e(cfg.risknivå)}</p>')
    ut.append('<nav><a href="#affarer">Dagens affärer</a><a href="#innehav">Innehav</a>'
              '<a href="#beslut">Beslutslogg</a><a href="historiskt-test.html">Historiskt test →</a></nav>')
    if status:
        ut.append(f'<div class="varning">{e(status)}</div>')

    start = p["startkapital"]
    forra = dv[-2]["varde"] if len(dv) > 1 else start
    tot = idag["varde"] / start - 1
    dag = idag["varde"] / forra - 1
    idx_tot = idag["index_blandat"] / start - 1 if idag.get("index_blandat") else None
    ut.append('<div class="hjalte">'
              f'<div><small>Värde idag</small><b>{kr(idag["varde"])}</b></div>'
              f'<div><small>Sedan start</small><b class="{klass(tot)}">{pct(tot)}</b><br>'
              f'<span class="tyst">{kr(idag["varde"] - start, tecken=True)}</span></div>'
              f'<div><small>Idag</small><b class="{klass(dag)}">{pct(dag, 2)}</b><br>'
              f'<span class="tyst">{kr(idag["varde"] - forra, tecken=True)}</span></div>'
              f'<div><small>{e(indexnamn)} sedan start</small><b class="{klass(idx_tot)}">{pct(idx_tot)}</b></div>'
              '</div>')
    ut.append(f'<p class="dom">{_dom(tot, idx_tot)}</p>')

    ut.append('<h2>Portföljen jämfört med index</h2><div class="kort">')
    ut.append(linjediagram(dv, indexnamn))
    ut.append(f'<p class="tyst" style="font-size:.85rem">{e(_jamforelse_text(st, cfg))}</p>')
    if idag.get("index_sverige") and idag.get("index_usa"):
        ut.append(f'<p class="tyst" style="font-size:.85rem">Var för sig sedan start: OMXS30 '
                  f'{pct(idag["index_sverige"] / start - 1)}, S&amp;P 500 i kronor {pct(idag["index_usa"] / start - 1)}.</p>')
    ut.append('</div>')

    # Dagens affärer
    ut.append('<h2 id="affarer">Dagens affärer</h2><div class="kort">')
    dagens = [a for a in p["affarer"] if a["datum"] == ds]
    if dagens:
        ut.extend(_affar_html(a) for a in dagens)
    else:
        ut.append('<p>Inga köp eller försäljningar idag. Det är normalt: strategin handlar mest '
                  'en gång i månaden, plus när en säljregel slår till.</p>')
        tidigare = p["affarer"][-5:][::-1]
        if tidigare:
            ut.append('<p class="tyst">De senaste affärerna:</p>')
            ut.extend(_affar_html(a) for a in tidigare)
    vantar = st.get("vantande_order", [])
    if vantar:
        namn = {**{k: h["namn"] for k, h in p["innehav"].items()}}
        from .aktielista import alla_aktier
        namn.update({k: v["namn"] for k, v in alla_aktier().items() if k not in namn})
        ut.append('<p style="margin-top:14px"><b>Planerat till nästa börsdag:</b></p><ul class="logg">')
        for o in vantar:
            verb = "Köpa" if o["typ"] == "kop" else "Sälja"
            ut.append(f'<li>{verb} {e(namn.get(o["kod"], o["kod"]))}. {e(o["motivering"])}</li>')
        ut.append('</ul>')
    ut.append('</div>')

    # Innehav
    kurser = {}
    rader = []
    fx = idag["valutakurs"]
    for kod, h in p["innehav"].items():
        v = h["antal"] * h.get("senaste_kurs", 0) * (fx if h["marknad"] == USA else 1)
        rader.append((kod, h, v, v / h["anskaffning_sek"] - 1 if h["anskaffning_sek"] else 0))
    rader.sort(key=lambda r: -r[2])
    ut.append(f'<h2 id="innehav">Innehav ({len(rader)} aktier + kassa)</h2>')
    if rader:
        best = sorted(rader, key=lambda r: -r[3])
        vinn = [r for r in best if r[3] > 0][:3]
        forl = [r for r in best[::-1] if r[3] < 0][:3]
        ut.append('<div class="hjalte">')
        ut.append('<div><small>Största vinnare (sedan köp)</small>' + ("".join(
            f'<div style="border:0;padding:2px 0">{e(h["namn"])} <b class="upp" style="font-size:1rem">{pct(r)}</b></div>'
            for _, h, _, r in vinn) or '<span class="tyst">Inga än</span>') + '</div>')
        ut.append('<div><small>Största förlorare (sedan köp)</small>' + ("".join(
            f'<div style="border:0;padding:2px 0">{e(h["namn"])} <b class="ned" style="font-size:1rem">{pct(r)}</b></div>'
            for _, h, _, r in forl) or '<span class="tyst">Inga än</span>') + '</div>')
        ut.append('</div>')
    ut.append('<div class="kort tabell"><table><thead><tr><th>Aktie</th><th>Land</th><th>Bransch</th>'
              '<th class="n">Antal</th><th class="n">Värde</th><th class="n">Andel</th>'
              '<th class="n">Sedan köp</th></tr></thead><tbody>')
    V = idag["varde"]
    for kod, h, v, r in rader:
        ut.append(f'<tr><td>{e(h["namn"])}<br><span class="tyst" style="font-size:.8rem">köpt {datum_sv(h["kopdatum"])}</span></td>'
                  f'<td>{LAND[h["marknad"]]}</td><td>{e(h["bransch"])}</td><td class="n">{h["antal"]}</td>'
                  f'<td class="n">{kr(v)}</td><td class="n">{pct(v / V, 1, False)}</td>'
                  f'<td class="n {klass(r)}">{pct(r)}</td></tr>')
    ut.append(f'<tr><td><b>Kassa</b></td><td></td><td></td><td></td><td class="n">{kr(p["kassa"])}</td>'
              f'<td class="n">{pct(p["kassa"] / V, 1, False)}</td><td></td></tr></tbody></table>')
    # Spridning
    land = {m: sum(v for _, h, v, _ in rader if h["marknad"] == m) / V for m in (SVERIGE, USA)}
    bransch = {}
    for _, h, v, _ in rader:
        bransch[h["bransch"]] = bransch.get(h["bransch"], 0) + v / V
    ut.append(f'<p style="margin-top:14px"><b>Spridning:</b> Sverige {pct(land[SVERIGE], 0, False)}, '
              f'USA {pct(land[USA], 0, False)}, kassa {pct(p["kassa"] / V, 0, False)}. Branscher: ' +
              ", ".join(f"{e(b)} {pct(a, 0, False)}" for b, a in sorted(bransch.items(), key=lambda x: -x[1])) + '.</p>')
    ut.append('<p class="tyst" style="font-size:.85rem">"Sedan köp" räknas efter alla avgifter men utan utdelningar.</p></div>')

    # Beslutslogg
    ut.append('<h2 id="beslut">Beslutslogg</h2><div class="kort">')
    senaste = [b for b in st["beslut"] if b["datum"] == ds]
    if senaste:
        ut.append(f'<p><b>{datum_sv(ds)}</b></p><ul class="logg">' +
                  "".join(f'<li>{e(b["text"])}</li>' for b in senaste) + '</ul>')
    else:
        ut.append('<p>Inga särskilda beslut idag. Stop-loss och storlek på innehaven har kontrollerats: allt inom gränserna.</p>')
    man = [b for b in st["beslut"] if b["typ"] == "manad" and b["datum"] != ds]
    if man:
        sist = man[-1]["datum"]
        ut.append(f'<details><summary>Senaste månadsgenomgången ({datum_sv(sist)})</summary><ul class="logg">' +
                  "".join(f'<li>{e(b["text"])}</li>' for b in man if b["datum"] == sist) + '</ul></details>')
    ut.append('</div>')

    # Kostnader & strategi
    avg = avgifter(p["affarer"])
    utd = sum(u["kassaflode_sek"] for u in p["utdelningar"])
    ut.append('<h2>Avgifter och utdelningar sedan start</h2><div class="kort">'
              f'<p>Courtage {kr(avg["courtage"])} · valutaväxling {kr(avg["valuta"])} · spread (ingår i priserna) '
              f'cirka {kr(avg["spread"])}. Antal affärer: {len(p["affarer"])}. '
              f'Utdelningar efter skatt: {kr(utd)}.</p>'
              '<p class="tyst" style="font-size:.85rem">Skatt på ISK (schablonskatt) räknas inte med.</p>'
              '<p><a href="filer/affarer.csv">Ladda ner alla affärer</a> · <a href="filer/dagsvarden.csv">'
              'portföljens värde per dag</a> · <a href="filer/beslutslogg.csv">hela beslutsloggen</a> '
              '(öppnas i Excel)</p></div>')
    ut.append('<h2>Så fungerar strategin</h2><div class="kort">' + strategi_html(cfg) + '</div>')
    return sida(f"Låtsasportföljen – {datum_sv(ds)}", "".join(ut))


# ---------------------------------------------------------------- historiskt test
def historisk_rapport(st, cfg, meta):
    dv = st["dagsvarden"]
    p = st["portfolj"]
    indexnamn = _index_namn(st, cfg)
    s_p, s_i = serie(dv, "varde"), serie(dv, "index_blandat")
    s_se, s_us = serie(dv, "index_sverige"), serie(dv, "index_usa")
    n_p, n_i = nyckeltal(s_p), nyckeltal(s_i)
    ut = ['<h1>Historiskt test</h1>',
          f'<p class="under">Så hade strategin gått från {datum_sv(dv[0]["datum"])} till {datum_sv(dv[-1]["datum"])} '
          f'med {kr(p["startkapital"])} och risknivå {e(cfg.risknivå)}. Körd {e(meta.get("kord", ""))}.</p>',
          '<nav><a href="index.html">← Tillbaka till dagens rapport</a></nav>']
    ut.append(f'<p class="dom">{_dom(n_p["total"], n_i["total"] if n_i else None, "under testperioden")}</p>')
    ut.append('<div class="kort">' + linjediagram(dv, indexnamn, "h1") +
              f'<p class="tyst" style="font-size:.85rem">{e(_jamforelse_text(st, cfg))}</p></div>')

    def rad(namn, n):
        if not n:
            return ""
        return (f'<tr><td>{namn}</td><td class="n {klass(n["total"])}">{pct(n["total"])}</td>'
                f'<td class="n">{pct(n["arlig"])}</td><td class="n ned">{pct(n["max_nedgang"])}</td>'
                f'<td class="n">{pct(n["volatilitet"], 0, False)}</td></tr>')
    ut.append('<h2>Nyckeltal</h2><div class="kort tabell"><table><thead><tr><th></th><th class="n">Totalt</th>'
              '<th class="n">Per år</th><th class="n">Största nedgång</th><th class="n">Svängighet</th></tr></thead><tbody>' +
              rad("<b>Portföljen</b>", n_p) + rad(e(indexnamn), n_i) + rad("OMXS30", nyckeltal(s_se)) +
              rad("S&amp;P 500 (i kronor)", nyckeltal(s_us)) + '</tbody></table>'
              '<ul class="logg" style="font-size:.88rem"><li><b>Per år</b>: genomsnittlig årlig avkastning.</li>'
              '<li><b>Största nedgång</b>: hur mycket värdet som mest föll från en topp till en botten. '
              'Ett mått på hur ont det hade gjort.</li><li><b>Svängighet</b> (volatilitet): hur mycket värdet '
              'brukar röra sig upp och ner under ett år. Lägre = lugnare.</li></ul></div>')

    pa, ia = per_ar(s_p), per_ar(s_i) if len(s_i) else {}
    ut.append('<h2>År för år</h2><div class="kort tabell"><table><thead><tr><th>År</th><th class="n">Portföljen</th>'
              f'<th class="n">{e(indexnamn)}</th><th>Vinnare</th></tr></thead><tbody>')
    for ar, v in pa.items():
        i = ia.get(ar)
        vinn = "–" if i is None else ("Portföljen" if v > i else "Index")
        ut.append(f'<tr><td>{ar}</td><td class="n {klass(v)}">{pct(v)}</td><td class="n {klass(i)}">{pct(i)}</td>'
                  f'<td>{vinn}</td></tr>')
    ut.append('</tbody></table><p class="tyst" style="font-size:.85rem">Första och sista året är inte hela kalenderår.</p></div>')

    ut.append(_varianter_html(meta, indexnamn))
    avg = avgifter(p["affarer"])
    salj = [a for a in p["affarer"] if a["typ"] == "Sälj"]
    vinnande = sum(1 for a in salj if a["resultat_sek"] > 0)
    stop = sum(1 for a in salj if a["motivering"].startswith("Stop-loss"))
    ut.append('<h2>Handel och avgifter</h2><div class="kort">'
              f'<p>{len(p["affarer"])} affärer, varav {len(salj)} försäljningar. {vinnande} av {len(salj)} '
              f'försäljningar gav vinst. Stop-loss användes {stop} gånger.</p>'
              f'<p>Avgifter totalt: courtage {kr(avg["courtage"])}, valutaväxling {kr(avg["valuta"])}, spread '
              f'cirka {kr(avg["spread"])}. Sammanlagt {kr(sum(avg.values()))}.</p></div>')

    ut.append('<h2>Viktigt att veta om testet</h2><div class="kort"><ul class="logg">'
              '<li><b>Inget framtidsfusk:</b> varje beslut bygger bara på kurser fram till den dagen och genomförs '
              'nästa börsdag. Det kontrolleras av ett automatiskt test.</li>'
              '<li><b>Överlevnadsfel:</b> testet använder bolag som är stora <i>idag</i>. Bolag som gick så dåligt att '
              'de åkte ur listan saknas, och sådana bolag hade strategin ibland kunnat köpa. Därför ser testet troligen '
              '<b>något bättre ut</b> än verkligheten hade blivit.</li>'
              '<li>Historiska resultat är ingen garanti för framtiden. Momentum har haft perioder med kraftiga ras, '
              't.ex. när marknaden vänder snabbt uppåt efter en krasch.</li>'
              f'<li>{meta.get("saknas_text", "")}</li>'
              '<li>Index räknas helt utan avgifter, vilket är lite till indexets fördel.</li></ul></div>')

    ut.append('<h2>Affärer under testet</h2><div class="kort"><details><summary>Visa de senaste 60 affärerna</summary>' +
              "".join(_affar_html(a) for a in p["affarer"][-60:][::-1]) + '</details></div>')
    ut.append('<h2>Strategin</h2><div class="kort">' + strategi_html(cfg) + '</div>')
    return sida("Låtsasportföljen – historiskt test", "".join(ut))


def _varianter_html(meta, indexnamn):
    v = meta.get("varianter")
    if not v:
        return ""
    ni = meta.get("index") or {}
    rader = "".join(
        f'<tr><td>{e(x["namn"])}</td><td class="n {klass(x["total"])}">{pct(x["total"])}</td>'
        f'<td class="n">{pct(x["arlig"])}</td><td class="n ned">{pct(x["max_nedgang"])}</td>'
        f'<td class="n">{pct(x["kassa"], 0, False)}</td><td class="n">{x["affarer"]}</td>'
        f'<td class="n">{kr(x["avgifter"])}</td></tr>' for x in v)
    if ni:
        rader += (f'<tr><td><b>{e(indexnamn)}</b> (att jämföra med)</td><td class="n {klass(ni["total"])}">'
                  f'{pct(ni["total"])}</td><td class="n">{pct(ni["arlig"])}</td>'
                  f'<td class="n ned">{pct(ni["max_nedgang"])}</td><td class="n">–</td><td class="n">–</td>'
                  f'<td class="n">0 kr</td></tr>')
    basta = max(v, key=lambda x: x["total"])
    if ni and basta["total"] > ni["total"]:
        dom = (f"Bäst gick {e(basta['namn'])} med {pct(basta['total'])}, mot index {pct(ni['total'])}. "
               "Den slog alltså index under testperioden, men tänk på förbehållen nedan.")
    elif ni:
        dom = ("<b>Ingen av varianterna slog index</b> under testperioden. Bäst gick "
               f"{e(basta['namn'])} med {pct(basta['total'])}, mot index {pct(ni['total'])}.")
    else:
        dom = ""
    return ('<h2>Jämförelse av varianter</h2><div class="kort tabell">'
            '<p>Varianterna bestämdes <b>innan</b> resultaten var kända, och alla visas oavsett hur de gick. '
            'Annars är det lätt att råka "anpassa efter facit": att välja det som råkade fungera just dessa år.</p>'
            '<table><thead><tr><th>Variant</th><th class="n">Totalt</th><th class="n">Per år</th>'
            '<th class="n">Största nedgång</th><th class="n">Snitt kassa</th><th class="n">Affärer</th>'
            f'<th class="n">Avgifter</th></tr></thead><tbody>{rader}</tbody></table>'
            f'<p class="dom" style="margin-top:14px">{dom}</p>'
            '<p class="tyst" style="font-size:.85rem">Grafen och tabellerna ovanför visar variant A '
            '(de inställningar som portföljen använder nu).</p></div>')
