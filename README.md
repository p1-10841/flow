# flow

La CLI del metodo di lavoro di Mattia: `vibe` → `aim` → `implement` ⇄ `no-mistake`.

Il nome `flow` l'ha deciso Mattia il 19 dicembre 2026.

## Che cosa fa

Tiene lo stato di un lavoro mentre attraversa le quattro fasi, e fa i passaggi di fase con un comando solo:

- `vibe` sta nel registro dei vibe di Notion, che un altro strumento scrive: `flow` lo legge soltanto, e fa nascere un lavoro da un vibe concluso;
- `aim` resta scritto in Notion, sotto la riga del lavoro;
- `attesa` dice chi o che cosa un lavoro aspetta, e da quando;
- `implement` e `no-mistake` restano scritti in GitHub: issue, rami, richieste di unione, commenti;
- `doctor` trova ciò che è rimasto a metà o non registrato;
- `artefatto quadro` stampa una pagina HTML, in un file solo, con i lavori aperti per fase e quelli che aspettano una scelta.

Vale per ogni famiglia di agenti (Claude, Codex, Pi, Antigravity). Non fa domande e non ha interfacce interattive.

## Stato

In costruzione, a onde. Il disegno è in [docs/disegno.md](docs/disegno.md); le onde sono le issue del repository.

## Uso

```sh
bin/flow -h
bin/flow doctor
bin/flow artefatto quadro --out quadro.html
```

Serve Python 3.11 o più recente. Non servono pacchetti Python aggiuntivi.

## Prove

```sh
python3 -m unittest discover -s tests -t .
```

## Rami

- `main`: stabile.
- `develop`: integrazione. I rami di lavoro si staccano da qui e ci tornano con una richiesta di unione, dopo il gate `no-mistakes`.

## Accesso a Notion

Per configurare l'accesso tramite una variabile d'ambiente o un file cifrato, segui la [guida al token di Notion](docs/notion-token.md).
