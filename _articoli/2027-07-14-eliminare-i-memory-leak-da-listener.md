---
layout: code
title: "Eliminare i Memory Leak da Listener"
date: 2027-07-14 12:00:00
sintesi: >
  I listener e i callback registrati in oggetti Singleton o statici sono una causa comune di memory leak. Se un oggetto "Short-Lived" si registra presso un oggetto "Long-Lived" e non si deregistra, non verrà mai rimosso dal GC. L'uso di WeakReference p
tech: "java"
serie: "gc"
tags: ["java", "garbage collector", "pattern matching"]
pdf_file: "eliminare-i-memory-leak-da-listener.pdf"
---

## Esigenza Reale
Evitare che le sessioni utente rimangano in memoria per sempre a causa di notifiche o eventi non rimossi.

## Analisi Tecnica
**Problema:** Accumulo progressivo di oggetti "morti" nell'heap che non possono essere rimossi perché ancora referenziati da un dispatcher globale.

**Perché:** Uso riferimenti deboli (WeakReference). Ho scelto di permettere al GC di fare il suo lavoro anche se ho dimenticato una deregistrazione manuale, garantendo la pulizia automatica dei listener obsoleti.

## Esempio Implementativo

```java
/* Il **Problema:** un EventBus singleton mantiene riferimenti forti ai listener. Se
    un oggetto Session si registra ma non si deregistra (es. per un'eccezione o
    un bug), rimane in memoria per sempre. */
@Component public class EventBus {
    // SBAGLIATO: riferimento forte impedisce al GC di raccogliere i listener
        private final List<EventListener> strongListeners = new
        CopyOnWriteArrayList<>()
    ;
    public void register(EventListener listener) {
        strongListeners.add(listener);
        // Leak! Se il chiamante non chiama unregister(), l'oggetto non viene
            mai raccolto
    }
}
/* SOLUZIONE 1: WeakReference — il listener viene raccolto dal GC quando non è
    più referenziato altrove. */
@Component public class WeakEventBus {
    private final List<WeakReference<EventListener>> weakListeners = new
        CopyOnWriteArrayList<>();
    public void register(EventListener listener) {
        weakListeners.add(new WeakReference<>(listener));
    }
    public void publish(Event event) {
        // Itero rimuovendo automaticamente i riferimenti scaduti (listener già
            raccolti dal GC) weakListeners.removeIf(ref ->
        {
            EventListener listener = ref.get();
            if (listener == null) {
                return true;
                // Rimuovo il riferimento morto
            }
            listener.onEvent(event);
            return false;
        }
        );
    }
}
/* SOLUZIONE 2: WeakHashMap — le entry vengono rimosse automaticamente quando la
    chiave non è più referenziata. Ideale per mappare oggetti a listener senza
    doversi preoccupare della deregistrazione. */
@Component public class SessionEventDispatcher {
    // La chiave (UserSession) è tenuta con WeakReference: quando la sessione
        scade, // l'entry viene rimossa automaticamente al prossimo GC cycle
        private final Map<UserSession, SessionListener> listeners =
        Collections.synchronizedMap(new WeakHashMap<>())
    ;
    public void registerSession(UserSession session, SessionListener listener) {
        listeners.put(session, listener);
        // Nessuna deregistrazione manuale necessaria
    }
    public void notifyAll(SessionEvent event) {
        // Le sessioni scadute sono già state rimosse automaticamente dal GC
            listeners.forEach((session, listener) ->
        {
            try {
                listener.onSessionEvent(event);
            }
            catch (Exception e) {
                log.error("Errore nel listener per sessione {
                }
                ", session.getId(), e);
            }
        }
        );
    }
}
/* SOLUZIONE 3: pattern Closeable con deregistrazione automatica — la soluzione
    più esplicita e sicura. */
@Component public class StrongEventBus {
    private final List<EventListener> listeners = new CopyOnWriteArrayList<>();
    /* Restituisco un'istanza Closeable che deregistra automaticamente il
        listener quando viene chiusa. Usabile in un try-with-resources per
        garantire la deregistrazione anche in caso di eccezione. */
    public Closeable register(EventListener listener) {
        listeners.add(listener);
        return () -> listeners.remove(listener);
        // Lambda che rimuove il listener
    }
}
/* Nel chiamante, uso try-with-resources per garantire la deregistrazione: */
@Service public class OrderProcessingService {
    @Autowired private StrongEventBus eventBus;
    public void processOrder(Order order) {
        try (Closeable registration = eventBus.register(event ->
            handleOrderEvent(order, event))) {
            // Il listener è attivo solo per la durata di questo blocco
                doProcessOrder(order)
            ;
        }
        // Al termine del try, il listener viene automaticamente deregistrato
    }
}
/* Rilevo i leak di listener in produzione tramite heap dump e Eclipse MAT: */
// jcmd <PID> GC.heap_dump filename=heap.hprof // In MAT: Leak Suspects > cerco
    classi con molte istanze che non dovrebbero esistere // Oppure: OQL query:
    SELECT * FROM java.util.EventListener WHERE ... /* In Spring Boot, verifico
    i leak di listener con un test che forza il GC e controlla che le istanze
    siano state raccolte: */ @Test public void verifyNoListenerLeak() throws
    Exception
{
    WeakEventBus bus = new WeakEventBus();
    // Creo il listener in uno scope separato per permettere al GC di
        raccoglierlo
    {
        EventListener shortLivedListener = event -> {
        }
        ;
        bus.register(shortLivedListener);
        assertEquals(1, bus.getListenerCount());
    }
    // Forzo il GC e verifico che il listener sia stato rimosso System.gc()
    ;
    Thread.sleep(100);
    // Do tempo al GC di completare assertEquals(0, bus.getListenerCount(),
        "Leak rilevato: il listener non è stato rimosso dopo il GC")
    ;
}
```
