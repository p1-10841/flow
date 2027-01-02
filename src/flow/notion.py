"""Cliente di Notion: la tabella «Lavori» e i documenti di un lavoro.

Parla con l'API di Notion via HTTP, con la sola libreria standard. Il token
arriva dal chiamante e non compare mai in un errore o in un valore restituito.
Forma delle chiamate: Context7 /websites/developers_notion_guides, versione
2026-03-11, Markdown v2 (letto il 19 dicembre 2026); schema di una sorgente dati
letto e aggiornato con GET e PATCH /v1/data_sources/{id} (letto il 2 gennaio 2027).

Il registro dei vibe e' un'altra sorgente dati, che flow legge soltanto.
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field

from flow.errori import PRECONDIZIONE, SERVIZIO, ErroreFlow

BASE = "https://api.notion.com"
VERSIONE = "2026-03-11"
NOME_TABELLA = "Lavori"
FASI = ("vibe", "aim", "implement", "no-mistake", "unito", "chiuso", "scartato")
ATTESE = ("nessuna", "Mattia", "quota", "altro lavoro")
AGENTI = ("claude", "codex", "pi", "antigravity")
DOCUMENTI = ("aim.md",)
GRADO_CONCLUSO = "Vibe concluso"
STATO_SCARTATO = "Scartata"

# nome della proprieta' -> tipo in Notion
SCHEMA = {
    "Nome": "title",
    "Id": "rich_text",
    "Fase": "select",
    "Attesa": "select",
    "Attesa dal": "date",
    "Vibe": "url",
    "Repository": "rich_text",
    "Issue": "rich_text",
    "PR": "rich_text",
    "Agente": "select",
    "Sessione": "rich_text",
    "Aperto": "date",
    "Cambiato": "date",
}
OPZIONI = {"Fase": FASI, "Attesa": ATTESE, "Agente": AGENTI}
CAMPI = {  # proprieta' -> attributo di Lavoro
    "Nome": "nome", "Id": "id", "Fase": "fase", "Attesa": "attesa", "Attesa dal": "attesa_dal", "Vibe": "vibe", "Repository": "repository", "Issue": "issue",
    "PR": "pr", "Agente": "agente", "Sessione": "sessione", "Aperto": "aperto", "Cambiato": "cambiato",
}


@dataclass
class Lavoro:
    pagina: str = ""
    url: str = ""
    id: str = ""
    nome: str = ""
    fase: str = ""
    attesa: str = ""
    attesa_dal: str = ""
    vibe: str = ""
    repository: str = ""
    issue: str = ""
    pr: str = ""
    agente: str = ""
    sessione: str = ""
    aperto: str = ""
    cambiato: str = ""
    documenti: list = field(default_factory=list)

    def come_dati(self) -> dict:
        d = asdict(self)
        d["issue"] = [r for r in self.issue.splitlines() if r.strip()]
        d["pr"] = [r for r in self.pr.splitlines() if r.strip()]
        return d


def _http(metodo: str, url: str, intestazioni: dict, corpo: bytes | None) -> tuple[int, bytes]:
    richiesta = urllib.request.Request(url, data=corpo, method=metodo, headers=intestazioni)
    try:
        with urllib.request.urlopen(richiesta, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ErroreFlow(f"Notion non risponde: {getattr(e, 'reason', e)}", "controlla la rete e rilancia lo stesso comando", SERVIZIO) from e


def _in_notion(tipo: str, valore: str) -> dict:
    if tipo == "title":
        return {"title": [{"text": {"content": valore}}]}
    if tipo == "rich_text":
        return {"rich_text": [{"text": {"content": valore}}] if valore else []}
    if tipo == "select":
        return {"select": {"name": valore} if valore else None}
    if tipo == "date":
        return {"date": {"start": valore} if valore else None}
    if tipo == "url":
        return {"url": valore or None}
    raise ValueError(tipo)


def id_pagina(riferimento: str) -> str:
    """I 32 caratteri esadecimali di una pagina, da un id o da un indirizzo di Notion; stringa vuota se non ci sono."""
    coda = riferimento.strip().split("?")[0].split("#")[0].rstrip("/").rsplit("/", 1)[-1]
    m = re.search(r"([0-9a-f]{32})$", coda.replace("-", "").lower())
    return m.group(1) if m else ""


def _senza_trattini(identificativo: str) -> str:
    return identificativo.replace("-", "").strip().lower()


@dataclass
class Vibe:
    pagina: str = ""
    url: str = ""
    titolo: str = ""
    grado: str = ""
    stato: str = ""

    @property
    def concluso(self) -> bool:
        return self.grado == GRADO_CONCLUSO and self.stato != STATO_SCARTATO


def _da_notion(tipo: str, prop: dict) -> str:
    if tipo in ("title", "rich_text"):
        return "".join(p.get("plain_text") or p.get("text", {}).get("content", "") for p in prop.get(tipo) or [])
    if tipo == "select":
        return (prop.get("select") or {}).get("name", "")
    if tipo == "date":
        return (prop.get("date") or {}).get("start", "")
    if tipo == "url":
        return prop.get("url") or ""
    return ""


class Notion:
    def __init__(self, token: str, pagina_madre: str, tabella: str = "", trasporto=_http, registro: str = ""):
        self._token = token
        self.pagina_madre = pagina_madre
        self._tabella = tabella
        self._registro = registro.strip()
        self._trasporto = trasporto

    # --- trasporto -------------------------------------------------------

    def _chiama(self, metodo: str, percorso: str, corpo: dict | None = None, query: dict | None = None, registro: bool = False) -> dict:
        url = BASE + percorso + ("?" + urllib.parse.urlencode(query) if query else "")
        intestazioni = {"Authorization": f"Bearer {self._token}", "Notion-Version": VERSIONE, "Content-Type": "application/json"}
        stato, grezzo = self._trasporto(metodo, url, intestazioni, json.dumps(corpo).encode() if corpo is not None else None)
        try:
            dati = json.loads(grezzo or b"{}")
        except json.JSONDecodeError:
            dati = {}
        if 200 <= stato < 300:
            return dati
        messaggio = dati.get("message") or f"risposta {stato}"
        if stato == 401:
            raise ErroreFlow("Notion rifiuta il token", "Mattia controlla FLOW_NOTION_TOKEN: docs/notion-token.md", PRECONDIZIONE)
        if registro and stato in (400, 404):
            raise ErroreFlow(
                f"il registro dei vibe non risponde a {metodo} {percorso}: {messaggio}",
                "controlla il link del vibe, che notion.registro sia l'id della sorgente dati del registro, con la colonna «Grado», e che la pagina del registro sia condivisa con il collegamento flow: docs/notion-token.md",
                PRECONDIZIONE,
            )
        if stato == 404:
            raise ErroreFlow(
                f"Notion non trova l'oggetto di {metodo} {percorso}: {messaggio}",
                "la pagina «Lavori» va condivisa con il collegamento flow, e notion.pagina_madre deve essere il suo id: docs/notion-token.md",
                PRECONDIZIONE,
            )
        if stato == 400 and "is not a property that exists" in messaggio:
            raise ErroreFlow(f"alla tabella «Lavori» manca una colonna: {messaggio}", "flow notion prepara", PRECONDIZIONE)
        if stato == 429:
            raise ErroreFlow("Notion chiede di rallentare (429)", "aspetta un minuto e rilancia lo stesso comando", SERVIZIO)
        raise ErroreFlow(f"Notion ha risposto {stato} a {metodo} {percorso}: {messaggio}", "rilancia lo stesso comando; se si ripete, flow doctor", SERVIZIO)

    def _figli(self, pagina: str) -> list[dict]:
        esiti, cursore = [], None
        while True:
            q = {"page_size": 100, **({"start_cursor": cursore} if cursore else {})}
            r = self._chiama("GET", f"/v1/blocks/{pagina}/children", query=q)
            esiti += r.get("results", [])
            cursore = r.get("next_cursor")
            if not r.get("has_more") or not cursore:
                return esiti

    # --- tabella ---------------------------------------------------------

    def cerca_tabella(self) -> str:
        """Id della sorgente dati «Lavori» sotto la pagina madre, oppure stringa vuota."""
        if self._tabella:
            return self._tabella
        for blocco in self._figli(self.pagina_madre):
            if blocco.get("type") == "child_database" and blocco.get("child_database", {}).get("title") == NOME_TABELLA:
                sorgenti = self._chiama("GET", f"/v1/databases/{blocco['id']}").get("data_sources") or []
                if sorgenti:
                    self._tabella = sorgenti[0]["id"]
                    return self._tabella
        return ""

    def tabella(self) -> str:
        trovata = self.cerca_tabella()
        if not trovata:
            raise ErroreFlow("sotto la pagina madre non c'e' la tabella «Lavori»", "flow notion prepara", PRECONDIZIONE)
        return trovata

    def prepara_tabella(self) -> tuple[str, bool]:
        """Crea la tabella se manca. Restituisce (id della sorgente dati, creata adesso)."""
        gia = self.cerca_tabella()
        if gia:
            return gia, False
        proprieta = {nome: self._colonna(nome) for nome in SCHEMA}
        r = self._chiama(
            "POST",
            "/v1/databases",
            {
                "parent": {"type": "page_id", "page_id": self.pagina_madre},
                "title": [{"type": "text", "text": {"content": NOME_TABELLA}}],
                "initial_data_source": {"properties": proprieta},
            },
        )
        sorgenti = r.get("data_sources") or []
        if not sorgenti:
            raise ErroreFlow("Notion ha creato la tabella ma non ha detto la sua sorgente dati", "rilancia: flow notion prepara", SERVIZIO)
        self._tabella = sorgenti[0]["id"]
        return self._tabella, True

    @staticmethod
    def _colonna(nome: str) -> dict:
        tipo = SCHEMA[nome]
        return {tipo: {"options": [{"name": o} for o in OPZIONI[nome]]} if tipo == "select" else {}}

    def colonne_mancanti(self) -> list[str]:
        """Le colonne di SCHEMA che la tabella non ha ancora, nell'ordine di SCHEMA."""
        presenti = self._chiama("GET", f"/v1/data_sources/{self.tabella()}").get("properties") or {}
        return [nome for nome in SCHEMA if nome not in presenti]

    def aggiungi_colonne(self, nomi: list[str]) -> None:
        """Aggiunge colonne alla tabella; quelle che ci sono gia' non vengono nominate, quindi restano come sono."""
        self._chiama("PATCH", f"/v1/data_sources/{self.tabella()}", {"properties": {nome: self._colonna(nome) for nome in nomi}})

    # --- lavori ----------------------------------------------------------

    def _lavoro(self, pagina: dict) -> Lavoro:
        props = pagina.get("properties", {})
        lavoro = Lavoro(pagina=pagina.get("id", ""), url=pagina.get("url", ""))
        for nome, tipo in SCHEMA.items():
            setattr(lavoro, CAMPI[nome], _da_notion(tipo, props.get(nome, {})))
        return lavoro

    def _interroga(self, filtro: dict | None) -> list[Lavoro]:
        esiti, cursore = [], None
        while True:
            corpo = {"page_size": 100, "result_type": "page"}
            if filtro:
                corpo["filter"] = filtro
            if cursore:
                corpo["start_cursor"] = cursore
            r = self._chiama("POST", f"/v1/data_sources/{self.tabella()}/query", corpo)
            esiti += [self._lavoro(p) for p in r.get("results", []) if p.get("object", "page") == "page"]
            cursore = r.get("next_cursor")
            if not r.get("has_more") or not cursore:
                return esiti

    def trova(self, id_lavoro: str) -> Lavoro | None:
        trovati = [l for l in self._interroga({"property": "Id", "rich_text": {"equals": id_lavoro}}) if l.id == id_lavoro]
        if len(trovati) > 1:
            raise ErroreFlow(
                f"nella tabella «Lavori» ci sono {len(trovati)} righe con Id «{id_lavoro}»",
                "tieni una riga sola in Notion (le altre vanno nel cestino), poi rilancia",
                PRECONDIZIONE,
            )
        return trovati[0] if trovati else None

    def elenco(self, fase: str = "") -> list[Lavoro]:
        return self._interroga({"property": "Fase", "select": {"equals": fase}} if fase else None)

    def crea(self, campi: dict) -> Lavoro:
        props = {nome: _in_notion(SCHEMA[nome], valore) for nome, valore in campi.items()}
        r = self._chiama("POST", "/v1/pages", {"parent": {"type": "data_source_id", "data_source_id": self.tabella()}, "properties": props})
        return self._lavoro(r)

    def aggiorna(self, pagina: str, campi: dict) -> Lavoro:
        props = {nome: _in_notion(SCHEMA[nome], valore) for nome, valore in campi.items()}
        return self._lavoro(self._chiama("PATCH", f"/v1/pages/{pagina}", {"properties": props}))

    # --- registro dei vibe (sola lettura) --------------------------------

    def registro(self) -> str:
        if not self._registro:
            raise ErroreFlow(
                "notion.registro e' vuota: flow non sa dove sono i vibe",
                'scrivi in config.toml, sezione [notion]: registro = "<id della sorgente dati del registro>"; la pagina del registro va condivisa con il collegamento flow',
                PRECONDIZIONE,
            )
        return self._registro

    @staticmethod
    def _vibe(pagina: dict) -> Vibe:
        props = pagina.get("properties", {})
        titolo = next((_da_notion("title", p) for p in props.values() if p.get("type") == "title" or "title" in p), "")
        return Vibe(
            pagina=id_pagina(pagina.get("id", "")),
            url=pagina.get("url", ""),
            titolo=titolo,
            grado=_da_notion("select", props.get("Grado", {})),
            stato=_da_notion("select", props.get("Stato", {})),
        )

    def vibe(self, riferimento: str) -> Vibe:
        """Un vibe del registro, da un id o da un indirizzo. Rifiuta una pagina che non sta nel registro."""
        registro = self.registro()
        pagina = id_pagina(riferimento)
        if not pagina:
            raise ErroreFlow(f"«{riferimento}» non e' l'id o l'indirizzo di una pagina di Notion", "copia il link del vibe dal registro, oppure: flow vibe pronti", PRECONDIZIONE)
        r = self._chiama("GET", f"/v1/pages/{pagina}", registro=True)
        madre = r.get("parent") or {}
        if _senza_trattini(madre.get("data_source_id", "")) != _senza_trattini(registro):
            raise ErroreFlow(f"la pagina «{riferimento}» non sta nel registro dei vibe", "scegli un vibe con: flow vibe pronti", PRECONDIZIONE)
        return self._vibe(r)

    def vibe_conclusi(self) -> list[Vibe]:
        esiti, cursore = [], None
        while True:
            corpo = {"page_size": 100, "result_type": "page", "filter": {"property": "Grado", "select": {"equals": GRADO_CONCLUSO}}}
            if cursore:
                corpo["start_cursor"] = cursore
            r = self._chiama("POST", f"/v1/data_sources/{self.registro()}/query", corpo, registro=True)
            esiti += [self._vibe(p) for p in r.get("results", []) if p.get("object", "page") == "page"]
            cursore = r.get("next_cursor")
            if not r.get("has_more") or not cursore:
                return [v for v in esiti if v.concluso]

    def leggi_pagina(self, pagina: str, registro: bool = False) -> str:
        r = self._chiama("GET", f"/v1/pages/{pagina}/markdown", query={"markdown_version": "v2"}, registro=registro)
        if r.get("truncated"):
            raise ErroreFlow("Notion ha restituito la pagina tagliata", "la pagina e' troppo lunga per una lettura sola: dividila in Notion", SERVIZIO)
        return r.get("markdown", "")

    # --- documenti -------------------------------------------------------

    def documenti(self, pagina: str) -> dict:
        """Titolo -> id delle pagine figlie di un lavoro."""
        return {b["child_page"]["title"]: b["id"] for b in self._figli(pagina) if b.get("type") == "child_page"}

    def leggi_documento(self, pagina: str, titolo: str) -> str | None:
        figlia = self.documenti(pagina).get(titolo)
        if not figlia:
            return None
        return self.leggi_pagina(figlia)

    def scrivi_documento(self, pagina: str, titolo: str, markdown: str) -> str:
        """Crea o sostituisce un documento. Restituisce «creato» o «sostituito»."""
        figlia = self.documenti(pagina).get(titolo)
        if figlia:
            self._chiama("PATCH", f"/v1/pages/{figlia}/markdown", {"markdown_version": "v2", "type": "replace_content", "replace_content": {"new_str": markdown}})
            return "sostituito"
        nuova = self._chiama(
            "POST",
            "/v1/pages",
            {"markdown_version": "v2", "parent": {"page_id": pagina}, "properties": {"title": [{"text": {"content": titolo}}]}, "markdown": markdown},
        )
        if markdown.lstrip().startswith("# "):
            # Alla creazione Notion toglie dal testo il primo titolo «# ...» (provato sul servizio vero il 19 dicembre 2026);
            # alla sostituzione no: si riscrive il testo intero, cosi' il documento riletto e' uguale a quello dato.
            self._chiama("PATCH", f"/v1/pages/{nuova['id']}/markdown", {"markdown_version": "v2", "type": "replace_content", "replace_content": {"new_str": markdown}})
        return "creato"
