---
layout: code
title: "Phaser per Sincronizzazione Dinamica"
date: 2027-08-18 12:00:00
sintesi: >
  CountDownLatch e CyclicBarrier sono rigidi: il numero di thread deve essere noto in anticipo. Phaser permette a thread di registrarsi e deregistrarsi dinamicamente. È ideale per algoritmi a fasi dove il numero di partecipanti può cambiare nel tempo (
tech: "java"
serie: "concorrenza"
tags: ["java", "spring boot"]
pdf_file: "phaser-per-sincronizzazione-dinamica.pdf"
---

## Esigenza Reale
Coordinare un processo di migrazione dati dove il numero di chunk da processare viene scoperto solo durante l'esecuzione.

## Analisi Tecnica
**Problema:** Impossibilità di coordinare thread il cui numero varia dinamicamente durante le fasi di elaborazione.

**Perché:** Uso Phaser. Ho scelto questo strumento perché mi permette di aggiungere o rimuovere "party" al volo, gestendo l'avanzamento delle fasi in modo fluido e adattivo.

## Esempio Implementativo

```java
/* Creo un Phaser con 1 partecipante iniziale: il thread master che coordina la
    migrazione. I worker si registrano dinamicamente man mano che vengono
    scoperti i chunk da processare. */
public class DataMigrationOrchestrator {
    private final ExecutorService executor =
        Executors.newVirtualThreadPerTaskExecutor();
    public void migrate(DataSource source) throws InterruptedException {
        Phaser phaser = new Phaser(1) {
            // Overrido onAdvance per eseguire logica tra le fasi @Override
                protected boolean onAdvance(int phase, int registeredParties)
            {
                log.info("Fase {
                }
                completata. Partecipanti rimasti: {
                }
                ", phase, registeredParties);
                return registeredParties == 0;
                // true = phaser terminato
            }
        }
        ;
        // FASE 1: scoperta dei chunk (il numero è sconosciuto a priori)
            List<DataChunk> chunks = source.discoverChunks()
        ;
        log.info("Scoperti {
        }
        chunk da processare", chunks.size());
        // Registro e avvio un worker per ogni chunk scoperto for (DataChunk
            chunk : chunks)
        {
            phaser.register();
            // Aggiungo dinamicamente un partecipante executor.submit(() ->
            {
                try {
                    // FASE 1: validazione del chunk validateChunk(chunk)
                    ;
                    phaser.arriveAndAwaitAdvance();
                    // Aspetto che TUTTI i chunk siano validati // FASE 2:
                        trasformazione (eseguita solo dopo che tutti sono stati
                        validati) transformChunk(chunk)
                    ;
                    phaser.arriveAndAwaitAdvance();
                    // Aspetto che TUTTI siano trasformati // FASE 3: scrittura
                        sul DB di destinazione writeChunk(chunk)
                    ;
                }
                catch (Exception e) {
                    log.error("Errore nel chunk {
                    }
                    ", chunk.getId(), e);
                }
                finally {
                    phaser.arriveAndDeregister();
                    // Mi deregistro: non partecipo alle fasi successive
                }
            }
            );
        }
        // Il master arriva alla prima barriera e aspetta i worker
            phaser.arriveAndAwaitAdvance()
        ;
        // Fine fase 1: tutti i chunk validati log.info("Tutti i chunk validati.
            Avvio trasformazione...")
        ;
        phaser.arriveAndAwaitAdvance();
        // Fine fase 2: tutti i chunk trasformati log.info("Tutti i chunk
            trasformati. Avvio scrittura...")
        ;
        phaser.arriveAndDeregister();
        // Il master esce: la fase 3 è gestita solo dai worker
            log.info("Migrazione completata")
        ;
    }
}
/* Confronto con CyclicBarrier per evidenziare il vantaggio di Phaser: */
// CyclicBarrier: numero fisso di partecipanti, non modificabile CyclicBarrier
    barrier = new CyclicBarrier(10)
;
// Deve sapere 10 in anticipo // Phaser: numero variabile,
    registration/deregistration a runtime Phaser phaser = new Phaser(1)
;
phaser.register();
// Aggiungo uno phaser.register()
;
// Ne aggiungo un altro /* In Spring Boot, uso Phaser per coordinare job batch
    con partizionamento dinamico: */ @Component public class BatchJobCoordinator
{
    public void runBatchJob(List<String> tableNames) {
        Phaser phaser = new Phaser(1);
        for (String table : tableNames) {
            phaser.register();
            virtualThreadExecutor.submit(() -> {
                try {
                    backupTable(table);
                    phaser.arriveAndAwaitAdvance();
                    // Aspetto che tutti i backup siano pronti
                        verifyTable(table)
                    ;
                    // Poi verifico
                }
                finally {
                    phaser.arriveAndDeregister();
                }
            }
            );
        }
        phaser.arriveAndDeregister();
        // Il coordinator esce dalla fase
    }
}
```
