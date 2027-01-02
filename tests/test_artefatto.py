"""Prove di «flow artefatto quadro».

Comportamento atteso preso da docs/disegno.md, sezione 9, e dalla issue 5: una
pagina in un solo file, senza risorse esterne, con i lavori dati in ingresso;
in testa quelli che aspettano Mattia.
"""
import json
import re
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from tests.aiuto import lancia

from flow import artefatto
from flow.notion import Lavoro

ADESSO = datetime(2026, 12, 20, 12, 50)


def lavoro(id_, fase, attesa="nessuna", cambiato="2026-12-20", **altro):
    return Lavoro(id=id_, nome=altro.pop("nome", id_.replace("-", " ").capitalize()), fase=fase, attesa=attesa, cambiato=cambiato, **altro)


LAVORI = [
    lavoro("microvm", "vibe", sessione="M231", cambiato="2026-12-03"),
    lavoro("decisione", "vibe", "Mattia", url="https://notion.finta/decisione"),
    lavoro("golem", "aim", "Mattia", cambiato="2026-12-16"),
    lavoro("scala-prove", "aim", "quota"),
    lavoro("artefatti", "implement", issue="https://github.com/o/r/issues/5", sessione="M244"),
    lavoro("posta", "implement", "altro lavoro"),
    lavoro("revisore", "no-mistake", "Mattia", cambiato="2026-12-18", pr="https://github.com/o/r/pull/214", repository="o/r"),
    lavoro("vecchio", "unito"),
    lavoro("buttato", "scartato", "Mattia"),
]


class NotionFisso:
    def __init__(self, lavori):
        self.lavori = lavori

    def elenco(self, fase=""):
        return list(self.lavori)


class Pagina(unittest.TestCase):
    def setUp(self):
        self.vuota = Path(tempfile.mkdtemp())
        self.dati, self.html = artefatto.quadro(LAVORI, ADESSO, self.vuota)

    def test_un_solo_file_senza_risorse_esterne(self):
        self.assertTrue(self.html.startswith("<!DOCTYPE html>"))
        for vietato in ("<link", "@import", " src=", "<iframe", "<img"):
            self.assertNotIn(vietato, self.html)
        for url in re.findall(r"url\(([^)]*)\)", self.html):
            self.assertTrue(url.startswith("data:"), url)
        senza_rimandi = re.sub(r'<a href="https?://[^"]*">', "<a>", self.html)
        self.assertNotIn("http", senza_rimandi)

    def test_contiene_i_lavori_aperti_e_non_quelli_chiusi(self):
        for nome in ("Microvm", "Decisione", "Golem", "Scala prove", "Artefatti", "Posta", "Revisore"):
            self.assertIn(nome, self.html)
        self.assertNotIn("Vecchio", self.html)
        self.assertNotIn("Buttato", self.html)
        self.assertEqual(self.dati["aperti"], 7)
        self.assertEqual(self.dati["per_fase"], {"vibe": 2, "aim": 2, "implement": 2, "no-mistake": 1})

    def test_in_testa_chi_aspetta_mattia_dal_piu_vecchio(self):
        self.assertEqual(self.dati["in_attesa"], ["golem", "revisore", "decisione"])
        palco = self.html[self.html.index('class="palco"'):self.html.index('class="fasce"')]
        self.assertLess(palco.index("Golem"), palco.index("Revisore"))
        self.assertLess(palco.index("Revisore"), palco.index("Decisione"))
        self.assertIn("<b>1</b> / 3", self.html)
        self.assertIn("7 lavori aperti · 3 aspettano te", self.html)
        self.assertIn("Aspetta una tua scelta.", palco)
        self.assertIn("ultimo cambio: 16 dic", palco)
        self.assertNotIn("giorni", palco)
        self.assertIn("ultimo cambio: oggi", palco)
        self.assertIn('href="https://github.com/o/r/pull/214">PR #214</a>', palco)

    def test_con_la_data_d_inizio_la_carta_dice_da_quanto_aspetta(self):
        """Con «Attesa dal» la frase dice da quanto; senza, resta l'ultimo cambio, che non e' l'inizio (issue 17)."""
        casi = {"2026-12-20": "da oggi.", "2026-12-19": "da ieri.", "2026-12-16": "da 4 giorni."}
        for inizio, atteso in casi.items():
            with self.subTest(inizio):
                _, html = artefatto.quadro([lavoro("a", "aim", "Mattia", cambiato="2026-12-20", attesa_dal=inizio)], ADESSO, self.vuota)
                palco = html[html.index('class="palco"'):html.index('class="fasce"')]
                self.assertIn(f"Aspetta una tua scelta {atteso}", palco)
                self.assertNotIn("ultimo cambio", palco)
        for inizio in ("2026-12-25", "ieri"):
            with self.subTest(inizio):
                _, html = artefatto.quadro([lavoro("a", "aim", "Mattia", attesa_dal=inizio)], ADESSO, self.vuota)
                self.assertIn("Aspetta una tua scelta.", html)
                self.assertIn("ultimo cambio: oggi", html)

    def test_in_testa_va_chi_aspetta_da_piu_tempo_non_chi_e_cambiato_prima(self):
        lavori = [
            lavoro("toccato-ieri", "aim", "Mattia", cambiato="2026-12-19", attesa_dal="2026-12-10"),
            lavoro("fermo", "aim", "Mattia", cambiato="2026-12-12", attesa_dal="2026-12-12"),
        ]
        dati, _ = artefatto.quadro(lavori, ADESSO, self.vuota)
        self.assertEqual(dati["in_attesa"], ["toccato-ieri", "fermo"])

    def test_nelle_fasce_il_colore_dice_l_attesa(self):
        fasce = self.html[self.html.index('<div class="fasce"'):]
        self.assertIn('class="card tu sel" data-id="golem"', fasce)
        self.assertIn('class="card quota" data-id="scala-prove"', fasce)
        self.assertIn('class="card altro" data-id="posta"', fasce)
        self.assertIn('class="card" data-id="artefatti"', fasce)
        self.assertIn('<a href="#a-golem">', fasce)
        self.assertIn("aspetta la quota", fasce)

    def test_id_vuoti_o_ripetuti_restano_lavori_distinti(self):
        righe = [
            lavoro("", "aim", "Mattia", cambiato="2026-12-01", nome="Uno", pagina="p1"),
            lavoro("", "aim", "Mattia", cambiato="2026-12-02", nome="Due", pagina="p2"),
            lavoro("", "aim", nome="Tre"),
            lavoro("doppio", "vibe", "Mattia", nome="Quattro"),
            lavoro("doppio", "vibe", "Mattia", nome="Cinque"),
        ]
        _, html = artefatto.quadro(righe, ADESSO, self.vuota)
        ancore = re.findall(r' id="(a-[^"]*)"', html)
        self.assertEqual(len(set(ancore)), 4)
        fasce = html[html.index('<div class="fasce"'):html.index('<script>')]
        self.assertEqual(sorted(re.findall(r'href="#(a-[^"]*)"', fasce)), sorted(ancore))
        self.assertEqual(len(set(re.findall(r'data-id="([^"]*)"', fasce))), 5)
        self.assertEqual(fasce.count(" sel"), 1)

    def test_il_testo_dei_lavori_non_diventa_codice(self):
        cattivo = lavoro("x", "aim", "Mattia", nome='<script>alert(1)</script>', url="javascript:alert(1)", pr='javascript:alert(2)\nhttps://e.it/pull/7"><b>')
        _, html = artefatto.quadro([cattivo], ADESSO, self.vuota)
        self.assertNotIn("<script>alert", html)
        self.assertNotIn("javascript:", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn('7"><b>', html)

    def test_un_solo_lavoro_in_attesa_non_ha_frecce(self):
        _, html = artefatto.quadro([lavoro("solo", "aim", "Mattia")], ADESSO, self.vuota)
        self.assertIn("<b>1</b> / 1", html)
        self.assertNotIn("<button", html)
        self.assertIn("1 lavoro aperto · 1 aspetta te", html)

    def test_stati_vuoti(self):
        dati, html = artefatto.quadro([], ADESSO, self.vuota)
        self.assertIn("Nessun lavoro aperto", html)
        self.assertNotIn('class="palco"', html)
        self.assertEqual(html.count("nessun lavoro</p>"), 4)
        self.assertEqual(dati["in_attesa"], [])
        _, html = artefatto.quadro([lavoro("a", "vibe")], ADESSO, self.vuota)
        self.assertIn("Nessun lavoro aspetta te", html)

    def test_un_lavoro_senza_fase_vale_vibe(self):
        dati, html = artefatto.quadro([lavoro("nuovo", "", attesa="Mattia")], ADESSO, self.vuota)
        self.assertEqual(dati["per_fase"]["vibe"], 1)
        self.assertEqual(dati["in_attesa"], ["nuovo"])
        self.assertIn("È in brainstorming.", html)

    def test_senza_script_la_barra_resta_e_il_contatore_no(self):
        self.assertIn(".js .palco{scrollbar-width:none}", self.html)
        self.assertIn(".conta{display:none", self.html)
        self.assertIn('<h2 id="attesa" class="sr">Aspettano te</h2>', self.html)

    def test_i_caratteri_presenti_finiscono_dentro_la_pagina(self):
        self.assertNotIn("@font-face", self.html)
        (self.vuota / "newsreader-600.woff2").write_bytes(b"finto")
        _, html = artefatto.quadro(LAVORI, ADESSO, self.vuota)
        self.assertEqual(html.count("@font-face"), 1)
        self.assertIn("font-family:'Newsreader';font-weight:600", html)
        self.assertIn("url(data:font/woff2;base64,ZmludG8=)", html)


class Comando(unittest.TestCase):
    def flow(self, *argv):
        return lancia(list(argv), servizi={"notion": NotionFisso(LAVORI), "adesso": ADESSO})

    def test_stampa_la_pagina_su_stdout(self):
        codice, out, err = self.flow("artefatto", "quadro")
        self.assertEqual((codice, err), (0, ""))
        self.assertTrue(out.startswith("<!DOCTYPE html>"))
        self.assertIn("generato il 20 dicembre 2026, 12:50", out)

    def test_out_scrive_il_file_e_dice_che_cosa_ha_fatto(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "quadro.html"
            codice, out, _ = self.flow("artefatto", "quadro", "--out", str(file))
            self.assertEqual(codice, 0)
            self.assertIn("7 lavori aperti, 3 aspettano Mattia", out)
            self.assertIn("Golem", file.read_text(encoding="utf-8"))
            dati = json.loads(self.flow("artefatto", "quadro", "--out", str(file), "--json")[1])
            self.assertEqual(dati["out"], str(file.resolve()))
            self.assertNotIn("html", dati)

    def test_json_senza_out_porta_la_pagina(self):
        dati = json.loads(self.flow("artefatto", "quadro", "--json")[1])
        self.assertTrue(dati["html"].startswith("<!DOCTYPE html>"))
        self.assertEqual(dati["soggetto"], "quadro")

    def test_out_non_scrivibile_esce_tre_con_il_rimedio(self):
        codice, _, err = self.flow("artefatto", "quadro", "--out", "/nonesiste/cartella/q.html")
        self.assertEqual(codice, 3)
        self.assertIn("rimedio:", err)

    def test_out_vuoto_esce_tre_senza_stampare_la_pagina(self):
        codice, out, err = self.flow("artefatto", "quadro", "--out", "")
        self.assertEqual((codice, out), (3, ""))
        self.assertIn("rimedio:", err)

    def test_soggetti_previsti_escono_tre_e_citano_la_issue(self):
        for soggetto in (["lavoro", "x"], ["doctor"]):
            codice, _, err = self.flow("artefatto", *soggetto)
            self.assertEqual(codice, 3)
            self.assertIn("/issues/5", err)

    def test_soggetto_sconosciuto_o_argomento_in_piu_esce_due(self):
        for argv in (["boh"], ["quadro", "extra"], []):
            codice, _, err = self.flow("artefatto", *argv)
            self.assertEqual(codice, 2, argv)
        self.assertIn("quadro", self.flow("artefatto", "boh")[2])


if __name__ == "__main__":
    unittest.main()
