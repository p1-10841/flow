# Bozza: le skill vibe e aim con flow

Le skill vive stanno in agents-kit e non sono state toccate. Qui c'è solo che cosa cambierebbe.

## vibe

Dal 1 gennaio 2027 il vibe non passa da `flow`: lo scrive lo strumento del registro dei vibe, su Notion.
La skill `vibe` non chiama `flow`. Quando il vibe è concluso:

| Passo | Comando |
|---|---|
| Vedere i vibe conclusi senza lavoro | `flow vibe pronti` |
| Far nascere il lavoro | `flow lavoro apri <id> --vibe <indirizzo del vibe>` |
| Rileggere il vibe mentre si scrive l'aim | `flow vibe leggi <id>` |

## aim

| Oggi | Con flow |
|---|---|
| Scheda `traguardo.md` di sei righe | `aim.md`: fatto quando, prova, vincoli, budget, onde, sequenza e parallelo (decisione di Mattia, M212) |
| `atelier-ai put <id> --stato pronta` | `flow aim registra <id> --aim aim.md` |
| La riga da incollare cita il percorso della scheda | Una issue-intento per onda: `flow aim issue <id> --repo … --onda N --titolo … --intento …` |
| `atelier-ai take` e voce di backlog | `flow implement prendi <owner/nome>#<N>` |
| `atelier-ai close` | `flow implement chiudi <owner/nome>#<N>` |

## Passaggio

1. Prima il token di Notion e una prova vera su un lavoro piccolo.
2. Poi un ramo di agents-kit con le due skill aggiornate.
3. Che cosa fare delle voci già nel registro Atelier e nel backlog di meta lo decide Mattia: questa bozza non migra nulla.
