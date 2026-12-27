/* Interfaccia "Linee": tema, ricerca, note già lette, copia del codice.
   Le pagine sono complete anche senza questo file: qui aggiungo solo le comodità. */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const { base, indice: indirizzoIndice } = document.body.dataset;
  const memoria = {
    leggi(k) { try { return localStorage.getItem(k); } catch { return null; } },
    scrivi(k, v) { try { localStorage.setItem(k, v); } catch { /* memoria non disponibile: la scelta vale per la pagina */ } },
  };

  /* ---------- Tema ---------- */
  const radice = document.documentElement;
  const etichettaTema = () => { $('tema').textContent = radice.dataset.theme === 'dark' ? 'Tema chiaro' : 'Tema scuro'; };
  $('tema').addEventListener('click', () => {
    radice.dataset.theme = radice.dataset.theme === 'dark' ? 'light' : 'dark';
    memoria.scrivi('theme', radice.dataset.theme);
    etichettaTema();
  });
  etichettaTema();

  /* ---------- Note già lette: il pallino si riempie, come una fermata passata ---------- */
  function leggiLette() {
    try {
      const salvate = JSON.parse(memoria.leggi('note-lette'));
      return new Set(Array.isArray(salvate) ? salvate : []);
    } catch { return new Set(); }
  }
  const lette = leggiLette();
  const aperta = document.querySelector('[data-leggo]');
  if (aperta) {
    lette.add(aperta.dataset.leggo);
    memoria.scrivi('note-lette', JSON.stringify([...lette]));
  }
  function segnaLette(contenitore) {
    contenitore.querySelectorAll('[data-nota]').forEach((a) => {
      if (!lette.has(a.dataset.nota)) return;
      a.classList.add('letta');
      const quando = a.querySelector('time');
      if (quando) quando.append(', letta');
    });
  }
  segnaLette(document);

  const riprendi = $('riprendi');
  if (riprendi) {
    const serie = [...$('serie').querySelectorAll('[data-nota]')];
    const prossima = serie.find((a) => !lette.has(a.dataset.nota));
    if (!prossima) riprendi.textContent = 'Serie completata: rileggi dalla prima';
    else if (serie.some((a) => lette.has(a.dataset.nota))) {
      riprendi.href = prossima.href;
      riprendi.textContent = 'Riprendi da dove eri';
    }
  }

  /* Nel percorso a fianco porto in vista la nota aperta, senza muovere la pagina */
  const fianco = document.querySelector('.fianco');
  const corrente = fianco && fianco.querySelector('[aria-current]');
  if (corrente) fianco.scrollTop = corrente.offsetTop - fianco.clientHeight / 2;

  /* ---------- Copia del codice ---------- */
  document.querySelectorAll('.corpo div.highlighter-rouge').forEach((blocco) => {
    const codice = blocco.querySelector('.rouge-code pre') || blocco.querySelector('code');
    const scorrevole = blocco.querySelector('.highlight');
    scorrevole.tabIndex = 0;
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = 'Copia';
    b.setAttribute('aria-live', 'polite');
    b.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(codice.textContent);
        b.textContent = 'Copiato';
      } catch {
        /* Senza permesso sugli appunti seleziono il testo: basta Ctrl+C. */
        getSelection().selectAllChildren(codice);
        b.textContent = 'Premi Ctrl+C';
      }
      setTimeout(() => { b.textContent = 'Copia'; }, 2000);
    });
    blocco.append(b);
  });

  /* ---------- Ricerca ---------- */
  const campo = $('ricerca');
  const risultati = $('risultati');
  const pagina = $('pagina');
  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
  /* Il testo dell'indice arriva dall'HTML delle note: sciolgo le entità (&amp;, &lt;…) */
  const sciogli = (t) => new DOMParser().parseFromString(t, 'text/html').documentElement.textContent;
  /* Normalizzo carattere per carattere: le posizioni restano quelle del testo originale */
  const semplifica = (t) => Array.from(String(t), (c) => {
    const senzaAccento = c.normalize('NFD')[0].toLowerCase();
    return senzaAccento.length === c.length ? senzaAccento : c;
  }).join('');
  const parole = (q) => semplifica(q).split(/\s+/).filter(Boolean);

  let indice = null;
  let richiesta = null;
  /* Scarico l'indice una volta sola, quando serve; se fallisce, la prossima ricerca riprova. */
  function carica() {
    richiesta = richiesta || fetch(indirizzoIndice)
      .then((r) => { if (!r.ok) throw new Error(`indice non disponibile (${r.status})`); return r.json(); })
      .then((note) => {
        indice = note.map((n) => {
          const testo = sciogli(n.testo);
          return { ...n, testo, piano: semplifica(`${n.titolo} ${testo} ${n.tag}`), titoloPiano: semplifica(n.titolo) };
        });
      })
      .catch((errore) => { richiesta = null; throw errore; });
    return richiesta;
  }

  function evidenzia(testo, p) {
    const piano = semplifica(testo);
    const segni = new Uint8Array(testo.length);
    p.forEach((w) => {
      for (let i = piano.indexOf(w); i >= 0; i = piano.indexOf(w, i + w.length)) segni.fill(1, i, i + w.length);
    });
    let out = '';
    for (let i = 0; i < testo.length;) {
      let j = i;
      while (j < testo.length && segni[j] === segni[i]) j++;
      const pezzo = esc(testo.slice(i, j));
      out += segni[i] ? `<mark>${pezzo}</mark>` : pezzo;
      i = j;
    }
    return out;
  }

  function mostra(html) {
    risultati.innerHTML = html;
    risultati.hidden = false;
    pagina.hidden = true;
  }
  /* Tengo il testo cercato nella cronologia: tornando indietro da una nota ritrovo i risultati */
  const ricorda = (q) => history.replaceState({ ...history.state, q }, '');
  function chiudi() {
    campo.value = '';
    ricorda('');
    risultati.hidden = true;
    pagina.hidden = false;
  }

  async function cerca() {
    const q = campo.value.trim();
    if (!q) { chiudi(); return; }
    ricorda(q);
    if (!indice) {
      mostra('<div class="intro"><h1 role="status">Cerco…</h1></div>');
      try {
        await carica();
      } catch {
        mostra('<div class="intro"><h1 role="status">La ricerca non è disponibile</h1><p>Controlla la connessione e riprova a scrivere. La mappa continua a funzionare.</p></div>');
        return;
      }
      /* Mentre aspettavo il testo può essere cambiato: riparto da quello attuale */
      if (campo.value.trim() !== q) { cerca(); return; }
    }
    const p = parole(q);
    const nelTitolo = (n) => (p.every((w) => n.titoloPiano.includes(w)) ? 0 : 1);
    const trovate = indice.filter((n) => p.every((w) => n.piano.includes(w))).sort((a, b) => nelTitolo(a) - nelTitolo(b));
    mostra(trovate.length
      ? `<div class="intro"><h1 role="status">${trovate.length} ${trovate.length === 1 ? 'nota' : 'note'} con «${esc(q)}»</h1></div>
        <ul class="percorso sciolto">${trovate.map((n) => `<li><a href="${esc(encodeURI(base + n.url.slice(1)))}" class="l-${esc(n.area)}" data-nota="${esc(n.url)}"><i></i><b>${evidenzia(n.titolo, p)}</b><time>${esc(n.data)}</time><span>${evidenzia(n.testo, p)}</span></a></li>`).join('')}</ul>`
      : `<div class="intro"><h1 role="status">Nessuna nota con «${esc(q)}»</h1><p>Prova una parola sola, per esempio «indice», «token» o «cache».</p></div>
        <button type="button" class="azione" id="azzera">Chiudi la ricerca</button>`);
    segnaLette(risultati);
  }

  campo.addEventListener('focus', () => { carica().catch(() => { /* l'errore lo mostro quando si cerca davvero */ }); }, { once: true });
  campo.addEventListener('input', cerca);
  risultati.addEventListener('click', (e) => { if (e.target.id === 'azzera') { chiudi(); campo.focus(); } });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !risultati.hidden) { chiudi(); campo.focus(); }
    /* Il tasto "/" porta alla ricerca, come nei siti di documentazione */
    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) {
      e.preventDefault();
      campo.focus();
    }
  });
  addEventListener('pageshow', () => {
    const q = campo.value.trim() || (history.state && history.state.q);
    if (q) { campo.value = q; cerca(); }
  });
})();
