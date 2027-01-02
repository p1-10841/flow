# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

delegated: una pagina HTML autonoma (un file, nessuna risorsa esterna) generata da Python con la sola libreria standard, perché `flow` non ha dipendenze.

## Users

Un designer che delega il lavoro ad agenti di codice. Apre la pagina per sapere che cosa aspetta una sua scelta; non legge codice. La guarda anche dal telefono.

## Product Purpose

`flow` è la CLI di un metodo di lavoro a quattro fasi: `vibe`, `aim`, `implement`, `no-mistake`. `flow artefatto` produce, su richiesta, una rappresentazione leggibile delle cose della CLI. Il primo soggetto è `quadro`: i lavori per fase, con in testa quelli che aspettano il designer.

## Operating Context

La pagina è statica: mostra lo stato al momento in cui è stata generata. La CLI non pubblica; l'agente la pubblica come artefatto o la apre in un browser.

## Capabilities and Constraints

- Dati di un lavoro: nome, id, fase, attesa (`nessuna`, `Mattia`, `quota`, `altro lavoro`) e giorno in cui è cominciata, vibe di origine, repository, issue, richieste di unione, agente, sessione, giorno di apertura e di ultimo cambio.
- Un solo file, nessuna richiesta di rete, nessuno script necessario per leggere.
- Soggetti successivi, non ancora disegnati: `lavoro <id>`, `doctor`.

## Brand Commitments

La veste è quella degli artefatti del proprietario (vedi DESIGN.md): fissata da lui, non si sostituisce.

## Product Principles

1. Prima ciò che aspetta una decisione, poi il resto.
2. Il titolo è il primo elemento di ogni oggetto.
3. Un significato si mostra con il colore, non con un elemento in più.
