"""Prove dei gesti vibe e aim con Notion e GitHub finti.

Comportamento atteso preso da docs/disegno.md, sezioni 3-6: un comando per
passaggio, rilanciabile senza doppioni, la fase non torna indietro, nulla si
scrive se manca una precondizione.
"""
import json
import tempfile
import unittest
from pathlib import Path

from tests.aiuto import lancia
from tests.finti import REGISTRO, GhFinto, NotionFinto

from flow.github import GitHub

REPO = "p1-10841/prova"


class Base(unittest.TestCase):
    def setUp(self):
        self.finto = NotionFinto()
        self.finto.tabelle["db0"] = "ds0"
        self.gh = GhFinto()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def file(self, nome, testo):
        p = Path(self.tmp.name) / nome
        p.write_text(testo, encoding="utf-8")
        return str(p)

    def flow(self, *argv, **ambiente):
        servizi = {"notion": self.finto.cliente(), "github": GitHub(self.gh)}
        return lancia(list(argv), ambiente, servizi=servizi)

    def ok(self, *argv, **ambiente):
        codice, out, err = self.flow(*argv, **ambiente)
        self.assertEqual(codice, 0, err or out)
        return out

    def fino_ad_aim(self):
        self.ok("lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo(), "--titolo", "Pannello")
        self.ok("aim", "registra", "pannello", "--aim", self.file("aim.md", "# Aim\n\nFatto quando: X\n"))


class Lavoro(Base):
    """Un lavoro nasce da un vibe concluso del registro, che flow legge soltanto (issue 17)."""

    def test_apri_crea_la_riga_in_fase_aim_collegata_al_vibe(self):
        vibe = self.finto.vibe_nuovo("Pannello delle PR")
        out = self.ok("lavoro", "apri", "pannello", "--vibe", vibe, "--sessione", "M9", FLOW_AGENTE="codex")
        self.assertIn("fatto:", out)
        self.assertEqual(self.finto.campo("pannello", "Nome"), "Pannello delle PR")
        self.assertEqual(self.finto.campo("pannello", "Fase"), "aim")
        self.assertEqual(self.finto.campo("pannello", "Vibe"), vibe)
        self.assertEqual(self.finto.campo("pannello", "Agente"), "codex")
        self.assertEqual(self.finto.campo("pannello", "Sessione"), "M9")
        self.assertRegex(self.finto.campo("pannello", "Aperto"), r"^\d{4}-\d\d-\d\d$")

    def test_il_titolo_dato_vince_su_quello_del_vibe_e_l_id_nudo_vale_come_l_indirizzo(self):
        vibe = self.finto.vibe_nuovo("Titolo del vibe")
        self.ok("lavoro", "apri", "pannello", "--vibe", vibe.rsplit("/", 1)[-1], "--titolo", "Titolo mio")
        self.assertEqual(self.finto.campo("pannello", "Nome"), "Titolo mio")
        self.assertEqual(self.finto.campo("pannello", "Vibe"), vibe)

    def test_apri_due_volte_non_crea_doppioni(self):
        vibe = self.finto.vibe_nuovo()
        self.ok("lavoro", "apri", "pannello", "--vibe", vibe)
        scritture = len(self.finto.scritture)
        self.assertIn("nulla e' cambiato", self.ok("lavoro", "apri", "pannello", "--vibe", vibe))
        self.assertEqual(len(self.finto.righe), 1)
        self.assertEqual(len(self.finto.scritture), scritture)

    def test_un_vibe_non_concluso_o_scartato_si_rifiuta_senza_scrivere(self):
        casi = {
            "Grado": self.finto.vibe_nuovo("Idee", grado="Idee raccolte"),
            "vuoto": self.finto.vibe_nuovo("Nota", grado=""),
            "scartato": self.finto.vibe_nuovo("Buttato", stato="Scartata"),
        }
        for atteso, vibe in casi.items():
            with self.subTest(atteso):
                codice, _, err = self.flow("lavoro", "apri", "pannello", "--vibe", vibe)
                self.assertEqual(codice, 3)
                self.assertIn(atteso, err)
        self.assertEqual(self.finto.scritture, [])

    def test_una_pagina_fuori_dal_registro_o_un_riferimento_sbagliato_si_rifiutano(self):
        self.ok("aim", "registra", "altro", "--aim", self.file("a.md", "aim\n"), "--titolo", "Altro")
        riga = next(iter(self.finto.righe))
        for riferimento, atteso in ((riga, "non e' l'id"), ("https://app.notion.com/p/" + "f" * 32, "condivisa")):
            with self.subTest(riferimento):
                codice, _, err = self.flow("lavoro", "apri", "pannello", "--vibe", riferimento)
                self.assertEqual(codice, 3)
                self.assertIn(atteso, err)
        self.assertEqual(len(self.finto.righe), 1)

    def test_da_un_vibe_nasce_un_lavoro_solo_e_un_id_non_cambia_vibe(self):
        uno, due = self.finto.vibe_nuovo("Uno"), self.finto.vibe_nuovo("Due")
        self.ok("lavoro", "apri", "pannello", "--vibe", uno)
        codice, _, err = self.flow("lavoro", "apri", "secondo", "--vibe", uno)
        self.assertEqual(codice, 4)
        self.assertIn("pannello", err)
        codice, _, err = self.flow("lavoro", "apri", "pannello", "--vibe", due)
        self.assertEqual(codice, 4)
        self.assertEqual(len(self.finto.righe), 1)
        self.assertEqual(self.finto.campo("pannello", "Vibe"), uno)

    def test_a_vuoto_non_scrive(self):
        out = self.ok("lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo(), "--a-vuoto")
        self.assertIn("a vuoto", out)
        self.assertEqual(self.finto.scritture, [])

    def test_id_non_valido_esce_due_senza_chiamare_notion(self):
        codice, _, err = self.flow("lavoro", "apri", "Pannello PR", "--vibe", "x")
        self.assertEqual(codice, 2)
        self.assertIn("minuscole", err)
        self.assertEqual(self.finto.chiamate, [])

    def test_id_o_repository_con_a_capo_finale_escono_due_senza_scrivere(self):
        codice, _, _ = self.flow("lavoro", "apri", "pannello\n", "--vibe", "x")
        self.assertEqual(codice, 2)
        self.assertEqual(self.finto.chiamate, [])
        self.fino_ad_aim()
        codice, _, _ = self.flow("aim", "issue", "pannello", "--repo", REPO + "\n", "--onda", "1", "--titolo", "t", "--intento", self.file("i.md", "x"))
        self.assertEqual(codice, 2)
        self.assertEqual(self.gh.comandi, [])

    def test_senza_agente_dichiarato_la_colonna_resta_vuota(self):
        self.ok("lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo(), CLAUDECODE="1", CLAUDE_CONFIG_DIR="/x", CODEX_HOME="/y", PI_CODING_AGENT_DIR="/z")
        self.assertEqual(self.finto.campo("pannello", "Agente"), "")

    def test_senza_registro_configurato_esce_tre_e_dice_la_voce(self):
        servizi = {"notion": self.finto.cliente(registro=""), "github": GitHub(self.gh)}
        for argv in (["lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo()], ["vibe", "pronti"]):
            with self.subTest(argv=argv):
                codice, _, err = lancia(argv, {}, servizi=servizi)
                self.assertEqual(codice, 3)
                self.assertIn("notion.registro", err)
        self.assertEqual(self.finto.scritture, [])

    def test_un_errore_sul_registro_non_manda_a_sistemare_la_tabella_lavori(self):
        vibe = self.finto.vibe_nuovo()
        casi = (
            (400, "Grado is not a property that exists.", "/query", ["vibe", "pronti"]),
            (404, "Could not find data source", "/query", ["vibe", "pronti"]),
            (404, "Could not find page", "/v1/pages/", ["lavoro", "apri", "pannello", "--vibe", vibe]),
        )
        self.ok("notion", "prepara")
        self.ok("lavoro", "apri", "letto", "--vibe", self.finto.vibe_nuovo())
        casi += ((404, "Could not find page", "/markdown", ["vibe", "leggi", "letto"]),)
        for stato, messaggio, dove, argv in casi:
            with self.subTest(stato=stato, argv=argv):
                registro = REGISTRO if dove == "/query" else ""
                self.finto.rompi = lambda m, p: (stato, {"message": messaggio}) if dove in p and registro in p else None
                codice, _, err = self.flow(*argv)
                self.assertEqual(codice, 3)
                self.assertIn("notion.registro", err)
                self.assertNotIn("flow notion prepara", err)
                self.assertNotIn("pagina_madre", err)

    def test_il_registro_scritto_senza_trattini_vale_lo_stesso(self):
        servizi = {"notion": self.finto.cliente(registro=REGISTRO.replace("-", "").upper()), "github": GitHub(self.gh)}
        codice, out, err = lancia(["lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo()], {}, servizi=servizi)
        self.assertEqual(codice, 0, err or out)


class Vibe(Base):
    def test_i_comandi_che_scrivevano_il_vibe_non_esistono_piu(self):
        for gesto in ("apri", "registra"):
            codice, _, err = self.flow("vibe", gesto, "pannello")
            self.assertEqual(codice, 2)
            self.assertIn("pronti", err)
        self.assertEqual(self.finto.chiamate, [])

    def test_leggi_stampa_il_vibe_del_lavoro_dal_registro(self):
        self.ok("lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo("Pannello", testo="Che cosa serve.\n"))
        self.assertEqual(self.ok("vibe", "leggi", "pannello"), "# Pannello\n\nChe cosa serve.\n")
        dati = json.loads(self.ok("vibe", "leggi", "pannello", "--json"))
        self.assertEqual((dati["titolo"], dati["markdown"]), ("Pannello", "Che cosa serve.\n"))
        self.assertEqual([c for c in self.finto.scritture if "/markdown" in c[1]], [])

    def test_leggi_su_un_lavoro_senza_vibe_o_assente(self):
        self.ok("aim", "registra", "diretto", "--aim", self.file("a.md", "aim\n"), "--titolo", "Diretto")
        codice, _, err = self.flow("vibe", "leggi", "diretto")
        self.assertEqual(codice, 3)
        self.assertIn("non nasce da un vibe", err)
        codice, _, err = self.flow("vibe", "leggi", "manca")
        self.assertEqual(codice, 3)
        self.assertIn("flow lavoro apri manca", err)

    def test_pronti_elenca_i_conclusi_senza_lavoro_e_dice_n_di_m(self):
        self.assertIn("Nessun vibe", self.ok("vibe", "pronti"))
        preso = self.finto.vibe_nuovo("Gia' preso")
        for titolo in ("Carta", "Alba", "Bosco"):
            self.finto.vibe_nuovo(titolo)
        self.finto.vibe_nuovo("Solo idee", grado="Idee raccolte")
        self.finto.vibe_nuovo("Buttato", stato="Scartata")
        self.ok("lavoro", "apri", "pannello", "--vibe", preso)
        dati = json.loads(self.ok("vibe", "pronti", "--json"))
        self.assertEqual((dati["totale"], [v["titolo"] for v in dati["vibe"]]), (3, ["Alba", "Bosco", "Carta"]))
        out = self.ok("vibe", "pronti", "--limit", "2")
        self.assertIn("2 di 3", out)
        self.assertIn("Altri 1", out)
        self.assertNotIn("Carta", out)
        self.assertIn("Carta", self.ok("vibe", "pronti", "--full"))
        self.assertEqual(self.flow("vibe", "pronti", "--limit", "0")[0], 2)


class Attesa(Base):
    """L'attesa porta la data in cui e' cominciata (issue 17)."""

    def setUp(self):
        super().setUp()
        self.ok("lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo())

    def test_metti_scrive_chi_e_da_quando_e_togli_svuota(self):
        from flow.fasi import oggi

        self.ok("attesa", "metti", "pannello", "--chi", "Mattia")
        self.assertEqual((self.finto.campo("pannello", "Attesa"), self.finto.campo("pannello", "Attesa dal")), ("Mattia", oggi()))
        self.assertIn(f"attesa: Mattia dal {oggi()}", self.ok("stato"))
        self.ok("attesa", "togli", "pannello")
        self.assertEqual((self.finto.campo("pannello", "Attesa"), self.finto.campo("pannello", "Attesa dal")), ("nessuna", ""))

    def test_rilanciare_non_sposta_la_data_e_cambiare_attesa_la_rinnova(self):
        self.ok("attesa", "metti", "pannello", "--chi", "Mattia")
        for props in self.finto.righe.values():
            props["Attesa dal"] = {"date": {"start": "2026-12-20"}}
        scritture = len(self.finto.scritture)
        self.assertIn("nulla e' cambiato", self.ok("attesa", "metti", "pannello", "--chi", "Mattia"))
        self.assertEqual(len(self.finto.scritture), scritture)
        self.assertEqual(self.finto.campo("pannello", "Attesa dal"), "2026-12-20")
        self.ok("attesa", "metti", "pannello", "--chi", "quota")
        self.assertNotEqual(self.finto.campo("pannello", "Attesa dal"), "2026-12-20")

    def test_un_attesa_messa_a_mano_senza_data_la_prende_da_oggi(self):
        for props in self.finto.righe.values():
            props["Attesa"] = {"select": {"name": "Mattia"}}
        self.ok("attesa", "metti", "pannello", "--chi", "Mattia")
        self.assertRegex(self.finto.campo("pannello", "Attesa dal"), r"^\d{4}-\d\d-\d\d$")

    def test_togli_senza_attesa_e_a_vuoto_non_scrivono(self):
        scritture = len(self.finto.scritture)
        self.assertIn("nulla e' cambiato", self.ok("attesa", "togli", "pannello"))
        self.assertIn("a vuoto", self.ok("attesa", "metti", "pannello", "--chi", "Mattia", "--a-vuoto"))
        self.assertEqual(len(self.finto.scritture), scritture)

    def test_valori_non_validi_e_lavoro_assente(self):
        for chi in ("nessuna", "tutti"):
            self.assertEqual(self.flow("attesa", "metti", "pannello", "--chi", chi)[0], 2)
        self.assertEqual(self.flow("attesa", "metti", "manca", "--chi", "Mattia")[0], 3)


class FaseSconosciuta(Base):
    def test_registra_su_fase_sconosciuta_esce_tre_senza_scrivere(self):
        self.ok("lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo(), "--titolo", "Pannello")
        for pid in self.finto.righe:
            self.finto.righe[pid]["Fase"] = {"select": {"name": "sospeso"}}
        scritture = len(self.finto.scritture)
        codice, out, err = self.flow("aim", "registra", "pannello", "--aim", self.file("a.md", "y\n"), "--json")
        self.assertEqual(codice, 3, err or out)
        self.assertIn("sospeso", err + out)
        self.assertEqual(len(self.finto.scritture), scritture)
        self.assertEqual(self.finto.documento("aim.md"), None)


class Aim(Base):
    def test_registra_porta_in_fase_aim_e_non_torna_indietro(self):
        self.fino_ad_aim()
        self.assertEqual(self.finto.campo("pannello", "Fase"), "aim")
        for props in self.finto.righe.values():
            props["Fase"] = {"select": {"name": "implement"}}
        self.ok("aim", "registra", "pannello", "--aim", self.file("aim.md", "# Aim\n\nRivisto tardi.\n"))
        self.assertEqual(self.finto.campo("pannello", "Fase"), "implement")
        self.assertEqual(self.finto.documento("aim.md"), "# Aim\n\nRivisto tardi.\n")

    def test_un_lavoro_puo_cominciare_da_aim_solo_con_il_titolo(self):
        a = self.file("aim.md", "# Aim\n")
        codice, _, err = self.flow("aim", "registra", "diretto", "--aim", a)
        self.assertEqual(codice, 3)
        self.assertIn("--titolo", err)
        self.assertEqual(self.finto.righe, {})
        self.ok("aim", "registra", "diretto", "--aim", a, "--titolo", "Diretto")
        self.assertEqual(self.finto.campo("diretto", "Fase"), "aim")
        self.assertEqual(self.ok("aim", "leggi", "diretto"), "# Aim\n")

    def test_issue_apre_lega_e_porta_la_riga_nascosta(self):
        self.fino_ad_aim()
        intento = self.file("i.md", "## Richiesta\n\nUna cosa.\n\n## Prova\n\nUn comando.\n")
        out = self.ok("aim", "issue", "pannello", "--repo", REPO, "--onda", "1", "--titolo", "Onda 1", "--intento", intento, "--json")
        dati = json.loads(out)
        self.assertEqual(dati["issue"]["url"], f"https://github.com/{REPO}/issues/1")
        corpo = self.gh.issue[REPO][0]["body"]
        self.assertTrue(corpo.startswith("## Richiesta"))
        self.assertTrue(corpo.rstrip().endswith("<!-- flow lavoro=pannello onda=1 -->"))
        self.assertEqual(self.finto.campo("pannello", "Repository"), REPO)
        self.assertEqual(self.finto.campo("pannello", "Issue"), f"https://github.com/{REPO}/issues/1")
        self.assertEqual(self.finto.campo("pannello", "Fase"), "aim")

    def test_issue_rilanciata_non_apre_doppioni_e_un_altra_onda_si_aggiunge(self):
        self.fino_ad_aim()
        intento = self.file("i.md", "## Richiesta\n\nUna cosa.\n")
        argv = ["aim", "issue", "pannello", "--repo", REPO, "--titolo", "Onda", "--intento", intento]
        self.ok(*argv, "--onda", "1")
        self.assertIn("nulla e' cambiato", self.ok(*argv, "--onda", "1"))
        self.assertEqual(len(self.gh.issue[REPO]), 1)
        self.ok(*argv, "--onda", "2")
        self.assertEqual(len(self.gh.issue[REPO]), 2)
        self.assertEqual(self.finto.campo("pannello", "Issue").splitlines(), [f"https://github.com/{REPO}/issues/{n}" for n in (1, 2)])
        self.assertEqual(self.finto.campo("pannello", "Repository"), REPO)

    def test_issue_rilanciata_non_apre_doppioni_se_l_elenco_di_github_e_in_ritardo(self):
        self.fino_ad_aim()
        intento = self.file("i.md", "## Richiesta\n\nUna cosa.\n")
        argv = ["aim", "issue", "pannello", "--repo", REPO, "--titolo", "Onda", "--intento", intento]
        self.ok(*argv, "--onda", "1")
        self.gh.elenco_in_ritardo = True
        self.assertIn("nulla e' cambiato", self.ok(*argv, "--onda", "1"))
        self.assertEqual(len(self.gh.issue[REPO]), 1)
        self.ok(*argv, "--onda", "2")
        self.assertEqual(len(self.gh.issue[REPO]), 2)

    def test_issue_cancellata_ma_ancora_nel_campo_non_blocca(self):
        self.fino_ad_aim()
        intento = self.file("i.md", "## Richiesta\n\nUna cosa.\n")
        argv = ["aim", "issue", "pannello", "--repo", REPO, "--titolo", "Onda", "--intento", intento]
        self.ok(*argv, "--onda", "1")
        self.gh.issue[REPO].clear()
        self.ok(*argv, "--onda", "2")
        self.assertEqual([i["number"] for i in self.gh.issue[REPO]], [2])
        self.assertEqual(self.finto.campo("pannello", "Issue").splitlines(), [f"https://github.com/{REPO}/issues/{n}" for n in (1, 2)])

    def test_un_documento_nuovo_conserva_il_primo_titolo(self):
        self.ok("lavoro", "apri", "titolato", "--vibe", self.finto.vibe_nuovo(), "--titolo", "Con titolo")
        testo = "# Il titolo\n\nIl corpo.\n"
        self.ok("aim", "registra", "titolato", "--aim", self.file("a.md", testo))
        self.assertEqual(self.finto.documento("aim.md"), testo)

    def test_issue_riprende_dopo_un_arresto_a_meta(self):
        """La issue e' stata aperta ma la riga non e' stata legata: rilanciare lega senza riaprire."""
        self.fino_ad_aim()
        intento = self.file("i.md", "## Richiesta\n\nUna cosa.\n")
        argv = ["aim", "issue", "pannello", "--repo", REPO, "--onda", "1", "--titolo", "Onda", "--intento", intento]
        self.finto.rompi = lambda metodo, percorso: (500, {"message": "guasto"}) if metodo == "PATCH" else None
        codice, _, err = self.flow(*argv)
        self.assertEqual(codice, 5)
        self.assertIn("rimedio:", err)
        self.assertEqual(len(self.gh.issue[REPO]), 1)
        self.assertEqual(self.finto.campo("pannello", "Issue"), "")
        self.finto.rompi = None
        self.ok(*argv)
        self.assertEqual(len(self.gh.issue[REPO]), 1)
        self.assertEqual(self.finto.campo("pannello", "Issue"), f"https://github.com/{REPO}/issues/1")

    def test_issue_senza_aim_o_con_ingressi_sbagliati_non_scrive(self):
        self.ok("lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo(), "--titolo", "Pannello")
        intento = self.file("i.md", "## Richiesta\n")
        base = ["aim", "issue", "pannello", "--titolo", "Onda", "--intento", intento]
        codice, _, err = self.flow(*base, "--repo", REPO, "--onda", "1")
        self.assertEqual(codice, 3)
        self.assertIn("aim registra", err)
        self.assertEqual(self.flow(*base, "--repo", "senza-barra", "--onda", "1")[0], 2)
        self.assertEqual(self.flow(*base, "--repo", REPO, "--onda", "0")[0], 2)
        self.assertEqual(self.gh.issue, {})

    def test_intento_troppo_lungo_o_gia_marcato(self):
        self.fino_ad_aim()
        lungo = self.file("l.md", "x" * 50000)
        marcato = self.file("m.md", "testo\n<!-- flow lavoro=altro onda=3 -->\n")
        for f in (lungo, marcato):
            codice, _, _ = self.flow("aim", "issue", "pannello", "--repo", REPO, "--onda", "1", "--titolo", "t", "--intento", f)
            self.assertEqual(codice, 3)
        self.assertEqual(self.gh.issue, {})

    def test_l_etichetta_gia_presente_resta_come_l_ha_lasciata_mattia(self):
        self.fino_ad_aim()
        self.gh.etichette[(REPO, "flow")] = "00ff00"
        self.ok("aim", "issue", "pannello", "--repo", REPO, "--onda", "1", "--titolo", "Onda", "--intento", self.file("i.md", "x"))
        self.assertEqual(self.gh.etichette[(REPO, "flow")], "00ff00")
        self.assertEqual(len(self.gh.issue[REPO]), 1)

    def test_gh_che_fallisce_esce_cinque(self):
        self.fino_ad_aim()
        self.gh.fallisci = True
        codice, _, err = self.flow("aim", "issue", "pannello", "--repo", REPO, "--onda", "1", "--titolo", "t", "--intento", self.file("i.md", "x"))
        self.assertEqual(codice, 5)
        self.assertIn("Not Found", err)


class Stato(Base):
    def test_elenco_vuoto_lo_dice(self):
        self.assertIn("Nessun lavoro", self.ok("stato"))

    def test_elenco_dice_n_di_m_e_rispetta_limite_e_fase(self):
        for i in range(5):
            self.ok("lavoro", "apri", f"lavoro-{i}", "--vibe", self.finto.vibe_nuovo(), "--titolo", f"Lavoro {i}")
        for props in self.finto.righe.values():
            if props["Id"]["rich_text"][0]["plain_text"] == "lavoro-3":
                props["Fase"] = {"select": {"name": "implement"}}
        out = self.ok("stato", "--limit", "2")
        self.assertIn("2 di 5 lavori", out)
        self.assertIn("Altri 3", out)
        self.assertIn("5 di 5", self.ok("stato", "--full"))
        dati = json.loads(self.ok("stato", "--fase", "implement", "--json"))
        self.assertEqual((dati["totale"], dati["lavori"][0]["id"]), (1, "lavoro-3"))
        self.assertEqual(self.flow("stato", "--limit", "0")[0], 2)

    def test_un_lavoro_mostra_documenti_e_issue(self):
        self.fino_ad_aim()
        self.ok("aim", "issue", "pannello", "--repo", REPO, "--onda", "1", "--titolo", "Onda 1", "--intento", self.file("i.md", "x"))
        out = self.ok("stato", "pannello")
        self.assertIn("documenti: aim.md", out)
        self.assertIn(f"onda 1 [open] {REPO}#1 Onda 1", out)
        dati = json.loads(self.ok("stato", "pannello", "--json"))
        self.assertEqual(dati["issue"], [f"https://github.com/{REPO}/issues/1"])


class Tabella(Base):
    def test_prepara_crea_una_volta_sola(self):
        self.finto.tabelle.clear()
        codice, _, err = self.flow("stato")
        self.assertEqual(codice, 3)
        self.assertIn("flow notion prepara", err)
        self.assertIn("a vuoto", self.ok("notion", "prepara", "--a-vuoto"))
        self.assertEqual(self.finto.tabelle, {})
        self.ok("notion", "prepara")
        self.assertIn("nulla e' cambiato", self.ok("notion", "prepara"))
        self.assertEqual(len(self.finto.tabelle), 1)
        self.ok("lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo(), "--titolo", "Pannello")

    def test_prepara_aggiunge_le_colonne_che_mancano_e_lascia_le_altre(self):
        """Una tabella nata prima dell'onda 6 non ha «Attesa dal» e «Vibe» (issue 17)."""
        self.finto.colonne["ds0"] = {"Nome", "Id", "Fase", "Attesa", "Cambiato", "Aperto", "Una colonna di Mattia"}
        self.ok("aim", "registra", "pannello", "--aim", self.file("a.md", "aim\n"), "--titolo", "Pannello")
        codice, _, err = self.flow("attesa", "metti", "pannello", "--chi", "Mattia")
        self.assertEqual(codice, 3)
        self.assertIn("flow notion prepara", err)
        self.assertIn("a vuoto", self.ok("notion", "prepara", "--a-vuoto"))
        self.assertNotIn("Vibe", self.finto.colonne["ds0"])
        out = self.ok("notion", "prepara")
        self.assertIn("Attesa dal", out)
        self.assertIn("Vibe", out)
        self.assertNotIn("Nome", out.split("colonne aggiunte")[1])
        self.assertIn("Una colonna di Mattia", self.finto.colonne["ds0"])
        self.assertIn("nulla e' cambiato", self.ok("notion", "prepara"))
        self.ok("attesa", "metti", "pannello", "--chi", "Mattia")
        self.assertEqual(self.finto.campo("pannello", "Attesa"), "Mattia")


class ErroriDiNotion(Base):
    def test_token_rifiutato_e_pagina_non_condivisa(self):
        self.finto.rompi = lambda m, p: (401, {"message": "API token is invalid."})
        codice, _, err = self.flow("stato")
        self.assertEqual(codice, 3)
        self.assertIn("FLOW_NOTION_TOKEN", err)
        self.finto.rompi = lambda m, p: (404, {"message": "Could not find block"})
        codice, _, err = self.flow("stato")
        self.assertEqual(codice, 3)
        self.assertIn("condivisa", err)

    def test_il_token_viaggia_solo_nell_intestazione_e_non_esce(self):
        self.finto.rompi = lambda m, p: (500, {"message": "guasto"})
        _, out, err = self.flow("stato", "--json")
        self.assertEqual(self.finto.token_visti, {"Bearer token-finto"})
        self.assertNotIn("token-finto", out + err)

    def test_due_righe_con_lo_stesso_id_fermano_il_comando(self):
        self.ok("lavoro", "apri", "pannello", "--vibe", self.finto.vibe_nuovo(), "--titolo", "Pannello")
        self.finto.righe["doppia"] = dict(next(iter(self.finto.righe.values())))
        codice, _, err = self.flow("aim", "registra", "pannello", "--aim", self.file("a.md", "x"))
        self.assertEqual(codice, 3)
        self.assertIn("2 righe", err)


class SenzaServizi(unittest.TestCase):
    def test_senza_token_i_comandi_di_notion_escono_tre(self):
        for argv in (["stato"], ["lavoro", "apri", "x", "--vibe", "https://app.notion.com/p/" + "0" * 32], ["notion", "prepara"]):
            with self.subTest(argv=argv):
                codice, _, err = lancia(argv)
                self.assertEqual(codice, 3)
                self.assertIn("docs/notion-token.md", err)

    def test_con_token_ma_senza_pagina_madre(self):
        codice, _, err = lancia(["stato"], {"FLOW_NOTION_TOKEN": "x"})
        self.assertEqual(codice, 3)
        self.assertIn("pagina_madre", err)


if __name__ == "__main__":
    unittest.main()
