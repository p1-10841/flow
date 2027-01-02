"""Artefatti HTML di flow: una pagina autonoma (un file, nessuna risorsa esterna).

La CLI non pubblica: stampa la pagina, e chi la chiama la pubblica o la apre.
La veste e' quella di DESIGN.md; la disposizione del quadro e' «uno alla volta
sopra le fasce»: in alto i lavori che aspettano Mattia, uno per volta, sotto le
quattro fasi con tutti i lavori aperti.
"""
import base64
from datetime import date, datetime
from html import escape
from pathlib import Path

from flow.errori import PRECONDIZIONE, ErroreFlow

FASI_APERTE = ("vibe", "aim", "implement", "no-mistake")
SOGGETTI = ("quadro",)
PREVISTI = ("lavoro", "doctor")  # soggetti disegnati ma non ancora costruiti
ASPETTA_MATTIA = "Mattia"
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")

# Che cosa succede in ogni fase: solo fatti del metodo, nessuna deduzione sul singolo lavoro.
IN_FASE = {
    "vibe": "È in brainstorming.",
    "aim": "Si sta strutturando il lavoro.",
    "implement": "Un agente lo sta costruendo.",
    "no-mistake": "È in revisione al gate.",
}
# attesa -> (classe di colore, testo per chi non vede il colore)
ATTESE = {
    ASPETTA_MATTIA: ("tu", "aspetta te"),
    "quota": ("quota", "aspetta la quota"),
    "altro lavoro": ("altro", "aspetta un altro lavoro"),
}

# I caratteri stanno accanto al codice e finiscono dentro la pagina; quelli che mancano si saltano.
CARTELLA_CARATTERI = Path(__file__).resolve().parent / "caratteri"
CARATTERI = (
    ("newsreader-600.woff2", "Newsreader", 600),
)

FRECCIA = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{d}"/></svg>'
SINISTRA = FRECCIA.format(d="M19 12H5m6-6-6 6 6 6")
DESTRA = FRECCIA.format(d="M5 12h14m-6-6 6 6-6 6")

CSS = """
:root{color-scheme:dark;--bg:#0f1115;--panel:#11141a;--raised:#171a21;--lift:#1c212b;--line:#303745;--ls:#3c4557;
--fg:#f7f3ea;--dim:#b9c0cf;--lab:#8c96aa;--acc:#f4c95d;--acc-bg:#2a2412;--medio:#f2a65a;--medio-bg:#2a1e12;
--lieve:#8fb4ff;--lieve-bg:#141c2c;--ok:#8fe39e;--ok-bg:#172419;--rosa:#f2a0c4;--r:10px;
--mono:'JetBrainsMono Nerd Font','JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
--sans:var(--mono);
--serif:'Newsreader','Iowan Old Style',Georgia,serif}
*{box-sizing:border-box;margin:0;min-width:0}
html{scrollbar-color:var(--ls) var(--bg)}
body{background:var(--bg);color:var(--fg);font:400 15px/1.45 var(--sans);-webkit-font-smoothing:antialiased;padding:34px max(16px,4vw) 56px;overflow-x:clip}
::selection{background:var(--rosa);color:#2a0f1c}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
a{color:inherit;text-decoration:none}
a:hover{text-decoration:underline;text-underline-offset:.18em}
.grande a{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:.2em}
.riga .card{position:relative}.riga h3 a::after{content:"";position:absolute;inset:0}
.riga .card:not(.tu):not(.quota):not(.altro):has(a):hover{border-color:var(--lab)}
main{max-width:1240px;margin:0 auto}
h1{font:600 clamp(28px,4vw,40px)/1.1 var(--serif);color:var(--rosa);text-align:center;font-variant-caps:small-caps;letter-spacing:.02em;text-wrap:balance}
h2{font:600 21px/1.2 var(--serif);font-variant-caps:small-caps;letter-spacing:.03em;text-align:center}
h3{font:600 17px/1.25 var(--serif);font-variant-caps:small-caps;letter-spacing:.02em;text-align:center;text-wrap:balance;overflow-wrap:anywhere}
.meta{font:400 13px/1.35 var(--mono);color:var(--lab);font-variant-numeric:tabular-nums}
.quando{text-align:center;margin-top:8px}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.card{border:1px solid var(--line);background:var(--raised);border-radius:var(--r);padding:10px 14px;display:flex;flex-direction:column;gap:6px}
.card .meta{display:flex;flex-wrap:wrap;justify-content:center;gap:2px 16px}
.tu{border-color:var(--acc);background:var(--acc-bg)}.tu h3{color:var(--acc)}
.quota{border-color:rgba(242,166,90,.5);background:var(--medio-bg)}.quota h3{color:var(--medio)}
.altro{border-color:rgba(143,180,255,.45);background:var(--lieve-bg)}.altro h3{color:var(--lieve)}
.sel{border-width:3px;padding:8px 12px}
.conta{display:none;text-align:center;margin:22px 0 8px;font:600 14px/1 var(--mono);color:var(--lab);font-variant-numeric:tabular-nums}
.scena{display:grid;grid-template-columns:52px minmax(0,820px) 52px;grid-template-areas:"prima palco dopo";justify-content:center;align-items:center;gap:20px}
.palco{grid-area:palco;display:flex;overflow-x:auto;scroll-snap-type:x mandatory;border-radius:var(--r)}
.js .palco{scrollbar-width:none}.js .palco::-webkit-scrollbar{display:none}
.grande{flex:0 0 100%;scroll-snap-align:center;padding:24px clamp(18px,4vw,40px);gap:12px}
.grande h3{font-size:clamp(22px,3.2vw,30px)}
.grande p{font-size:18px;text-align:justify;hyphens:auto;-webkit-hyphens:auto;text-indent:1.2em}
.grande p+p{margin-top:.1em}
.grande .meta{justify-content:space-between;border-top:1px solid rgba(244,201,93,.3);padding-top:10px;margin-top:6px;color:var(--dim)}
.fr{width:52px;height:52px;border-radius:50%;border:1px solid var(--ls);background:var(--raised);color:var(--fg);display:none;place-items:center;cursor:pointer}
.fr:hover{background:var(--lift);border-color:var(--lab)}
.js .fr{display:grid}.js .conta{display:block}.scena{margin-top:22px}.js .scena{margin-top:0}
.grande:focus-visible{outline-offset:-5px}
.prima{grid-area:prima}.dopo{grid-area:dopo}
.libero{max-width:820px;margin:22px auto 0;border:1px solid rgba(143,227,158,.4);background:var(--ok-bg);border-radius:var(--r);padding:20px;text-align:center;color:var(--ok);font:600 20px/1.3 var(--serif);font-variant-caps:small-caps;letter-spacing:.02em}
.fasce{display:grid;gap:10px;margin-top:34px}
.fascia{display:grid;grid-template-columns:170px minmax(0,1fr);gap:18px;align-items:center;border-top:1px solid var(--ls);padding-top:10px}
.fascia>header{display:flex;flex-direction:column;gap:5px;align-items:center}
.n{font:500 13px/1 var(--mono);color:var(--lab)}
.riga{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.vuota{color:var(--lab);font-size:15px}
@media (max-width:760px){
.grande p{text-align:left;font-size:16px}
.scena{grid-template-columns:1fr 1fr;grid-template-areas:"palco palco" "prima dopo";gap:12px}
.prima{justify-self:end}.dopo{justify-self:start}
.fascia{grid-template-columns:1fr;gap:10px}.fascia>header{flex-direction:row;justify-content:center;align-items:baseline;gap:10px}
.vuota{text-align:center}
.fasce{gap:24px}.fascia{padding-top:14px}}
"""

JS = """
(()=>{const p=document.querySelector('.palco');if(!p)return;const c=[...p.children],n=document.querySelector('.conta b'),
voce=document.querySelector('.voce');
if(c.length<2)return;document.documentElement.classList.add('js');let i=0,fermo=false;
const piano=matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth';
const segna=k=>{i=k;n.textContent=k+1;document.querySelectorAll('.riga .sel').forEach(e=>e.classList.remove('sel'));
const v=document.querySelector('.riga [data-id="'+CSS.escape(c[k].dataset.id)+'"]');if(v)v.classList.add('sel');
const t=c[k].querySelector('h3');if(voce&&t)voce.textContent=(k+1)+' di '+c.length+', '+t.textContent};
const libera=()=>{fermo=false};
const vai=k=>{k=(k+c.length)%c.length;fermo=true;segna(k);p.scrollTo({left:k*p.clientWidth,behavior:piano});
clearTimeout(vai.t);vai.t=setTimeout(libera,900)};
p.addEventListener('scrollend',libera);p.addEventListener('pointerdown',libera);p.addEventListener('wheel',libera,{passive:true});
const o=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting&&!fermo)segna(c.indexOf(e.target))}),{root:p,threshold:.6});
c.forEach(e=>o.observe(e));
document.querySelector('.prima').addEventListener('click',()=>vai(i-1));
document.querySelector('.dopo').addEventListener('click',()=>vai(i+1));
addEventListener('keydown',e=>{if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
if(e.key!=='ArrowLeft'&&e.key!=='ArrowRight')return;e.preventDefault();vai(e.key==='ArrowLeft'?i-1:i+1)});
document.querySelectorAll('.riga a[href^="#a-"]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();
const k=c.findIndex(x=>x.id===a.getAttribute('href').slice(1));if(k<0)return;vai(k);
document.querySelector('.scena').scrollIntoView({behavior:piano,block:'center'});c[k].focus({preventScroll:true})}));
})();
"""


def _caratteri(cartella: Path) -> str:
    regole = []
    for nome, famiglia, peso in CARATTERI:
        try:
            dati = (cartella / nome).read_bytes()
        except OSError:
            continue
        codice = base64.b64encode(dati).decode("ascii")
        regole.append(
            f"@font-face{{font-family:'{famiglia}';font-weight:{peso};font-style:normal;font-display:swap;"
            f"src:url(data:font/woff2;base64,{codice}) format('woff2')}}"
        )
    return "".join(regole)


def _giorno(testo: str) -> date | None:
    try:
        return date.fromisoformat((testo or "")[:10])
    except ValueError:
        return None


def _fase(lavoro) -> str:
    """Una riga senza fase è un lavoro appena nato: vale «vibe», come nel resto della CLI."""
    return lavoro.fase or "vibe"


def _data_breve(cambiato: str, oggi: date) -> str:
    giorno = _giorno(cambiato)
    if giorno is None:
        return ""
    if giorno == oggi:
        return "oggi"
    return f"{giorno.day} {MESI[giorno.month - 1][:3]}" + ("" if giorno.year == oggi.year else f" {giorno.year}")


def _rimandi(lavoro) -> list[str]:
    """Collegamenti a issue e richieste di unione: solo indirizzi http(s), con il numero come testo."""
    voci = []
    for etichetta, campo in (("issue", lavoro.issue), ("PR", lavoro.pr)):
        for riga in (campo or "").splitlines():
            url = riga.strip()
            if not url.startswith(("https://", "http://")):
                continue
            numero = url.rstrip("/").rsplit("/", 1)[-1]
            testo = f"{etichetta} #{numero}" if numero.isdigit() else etichetta
            voci.append(f'<a href="{escape(url, quote=True)}">{escape(testo)}</a>')
    return voci


def _titolo(lavoro, href: str = "") -> str:
    nome = escape(lavoro.nome or lavoro.id)
    href = href or (lavoro.url if (lavoro.url or "").startswith(("https://", "http://")) else "")
    return f'<h3><a href="{escape(href, quote=True)}">{nome}</a></h3>' if href else f"<h3>{nome}</h3>"


def _chiavi(lavori) -> dict[int, str]:
    """Una chiave distinta per ogni lavoro: «Id» in Notion è testo libero, può mancare o ripetersi."""
    chiavi, viste = {}, set()
    for n, lavoro in enumerate(lavori):
        chiave = "".join(c if c.isalnum() or c == "-" else "-" for c in lavoro.id or lavoro.pagina)
        while not chiave or chiave in viste:
            chiave += f"-{n}"
        viste.add(chiave)
        chiavi[id(lavoro)] = chiave
    return chiavi


def _da_quanto(inizio: str, oggi: date) -> str:
    """«da oggi», «da ieri», «da N giorni»; vuoto se la data manca, non si legge o è nel futuro."""
    giorno = _giorno(inizio)
    if giorno is None or giorno > oggi:
        return ""
    giorni = (oggi - giorno).days
    return " da oggi" if giorni == 0 else " da ieri" if giorni == 1 else f" da {giorni} giorni"


def _card_grande(lavoro, oggi: date, chiave: str) -> str:
    # «Attesa dal» è l'inizio dell'attesa. Una riga che non lo ha (attesa messa a mano, o prima che il campo
    # esistesse) mostra l'ultimo cambio, che non è l'inizio: perciò lì la frase non dice da quanto.
    da_quanto = _da_quanto(lavoro.attesa_dal, oggi)
    quando = "" if da_quanto else _data_breve(lavoro.cambiato, oggi)
    sinistra = [escape(x) for x in (_fase(lavoro), lavoro.repository, lavoro.sessione) if x] + _rimandi(lavoro)
    destra = f"<span>ultimo cambio: {escape(quando)}</span>" if quando else ""
    return (
        f'<article class="card tu grande" id="a-{chiave}" tabindex="-1" data-id="{chiave}">'
        f"{_titolo(lavoro)}<p>{escape(IN_FASE[_fase(lavoro)])}</p><p>Aspetta una tua scelta{da_quanto}.</p>"
        f'<div class="meta"><span>{" · ".join(sinistra)}</span>{destra}</div></article>'
    )


def _card(lavoro, oggi: date, chiave: str, scelto: bool) -> str:
    classe, detto = ATTESE.get(lavoro.attesa, ("", ""))
    aspetta_te = lavoro.attesa == ASPETTA_MATTIA
    classi = " ".join(x for x in ("card", classe, "sel" if scelto else "") if x)
    meta = [escape(x) for x in (lavoro.sessione, _data_breve(lavoro.cambiato, oggi)) if x]
    return (
        f'<article class="{classi}" data-id="{chiave}">'
        f'{_titolo(lavoro, "#a-" + chiave if aspetta_te else "")}'
        + (f'<span class="sr">{escape(detto)}</span>' if detto else "")
        + (f'<div class="meta">{"".join(f"<span>{m}</span>" for m in meta)}</div>' if meta else "")
        + "</article>"
    )


def quadro(lavori, adesso: datetime, cartella_caratteri: Path | None = None) -> tuple[dict, str]:
    """I lavori aperti per fase, con in testa quelli che aspettano Mattia. Restituisce (dati, pagina)."""
    oggi = adesso.date()
    aperti = [l for l in lavori if _fase(l) in FASE_ORDINE]
    aperti.sort(key=lambda l: (FASE_ORDINE[_fase(l)], l.attesa != ASPETTA_MATTIA, l.cambiato or "9", l.id))
    in_attesa = sorted((l for l in aperti if l.attesa == ASPETTA_MATTIA), key=lambda l: (l.attesa_dal or l.cambiato or "9", l.id))

    quanti = "Nessun lavoro aperto" if not aperti else "1 lavoro aperto" if len(aperti) == 1 else f"{len(aperti)} lavori aperti"
    if in_attesa:
        quanti += " · 1 aspetta te" if len(in_attesa) == 1 else f" · {len(in_attesa)} aspettano te"
    chiavi = _chiavi(aperti)
    generato = f"generato il {oggi.day} {MESI[oggi.month - 1]} {oggi.year}, {adesso:%H:%M}"

    corpo = [f'<h1>Quadro dei lavori</h1><p class="meta quando">{escape(quanti)} · {escape(generato)}</p>']
    if in_attesa:
        frecce = len(in_attesa) > 1
        corpo.append('<section aria-labelledby="attesa"><h2 id="attesa" class="sr">Aspettano te</h2><span class="sr voce" aria-live="polite"></span>')
        corpo.append(f'<p class="conta"><b>1</b> / {len(in_attesa)}</p><div class="scena">')
        if frecce:
            corpo.append(f'<button class="fr prima" type="button" aria-label="Lavoro precedente">{SINISTRA}</button>')
        corpo.append('<div class="palco">' + "".join(_card_grande(l, oggi, chiavi[id(l)]) for l in in_attesa) + "</div>")
        if frecce:
            corpo.append(f'<button class="fr dopo" type="button" aria-label="Lavoro successivo">{DESTRA}</button>')
        corpo.append("</div></section>")
    elif aperti:
        corpo.append('<p class="libero">Nessun lavoro aspetta te</p>')

    primo = in_attesa[0] if in_attesa else None
    corpo.append('<div class="fasce">')
    for fase in FASI_APERTE:
        della_fase = [l for l in aperti if _fase(l) == fase]
        carte = "".join(_card(l, oggi, chiavi[id(l)], l is primo) for l in della_fase)
        riga = f'<div class="riga">{carte}</div>' if carte else '<p class="vuota">nessun lavoro</p>'
        corpo.append(f'<section class="fascia"><header><h2>{fase}</h2><span class="n">{len(della_fase)}</span></header>{riga}</section>')
    corpo.append("</div>")

    pagina = (
        '<!DOCTYPE html>\n<html lang="it"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>flow · quadro dei lavori</title>"
        '<meta name="claude:search" content="Il quadro dei lavori di flow: in alto, uno alla volta, i lavori che aspettano una scelta; '
        "sotto, tutti i lavori aperti nelle quattro fasi vibe, aim, implement e no-mistake. Pagina scura, statica, "
        'generata dalla riga di comando.">'
        f"<style>{_caratteri(cartella_caratteri or CARTELLA_CARATTERI)}{CSS}</style></head>"
        f'<body><main>{"".join(corpo)}</main><script>{JS}</script></body></html>\n'
    )
    dati = {
        "soggetto": "quadro",
        "aperti": len(aperti),
        "in_attesa": [l.id for l in in_attesa],
        "per_fase": {f: sum(1 for l in aperti if _fase(l) == f) for f in FASI_APERTE},
        "generato": adesso.isoformat(timespec="minutes"),
    }
    return dati, pagina


FASE_ORDINE = {f: i for i, f in enumerate(FASI_APERTE)}


def scrivi(pagina: str, percorso: str) -> str:
    """Scrive la pagina in un file e restituisce il percorso assoluto."""
    file = Path(percorso).expanduser()
    try:
        file.write_text(pagina, encoding="utf-8")
    except OSError as e:
        raise ErroreFlow(f"non riesco a scrivere «{percorso}»: {e.strerror or e}", "scegli un percorso scrivibile con --out, oppure togli --out per avere la pagina su stdout", PRECONDIZIONE) from None
    return str(file.resolve())
