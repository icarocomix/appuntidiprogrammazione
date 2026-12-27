/* Funzioni condivise dai tre mock: dati, ricerca, date, tema, copia del codice. */
window.Blog = (function () {
  'use strict';

  const cronologico = window.DATI.note;
  const recenti = [...cronologico].reverse();
  const perSlug = new Map(cronologico.map((n) => [n.slug, n]));

  const AREE = {
    java: 'Java e Thymeleaf', javascript: 'JavaScript', sql: 'PostgreSQL', ia: 'IA e dati', libri: 'Libri',
  };

  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

  /* Normalizzo carattere per carattere, così le posizioni coincidono con il
     testo originale e posso evidenziare le corrispondenze anche con gli accenti. */
  const semplifica = (t) => Array.from(String(t), (c) => {
    const base = c.normalize('NFD')[0].toLowerCase();
    return base.length === c.length ? base : c;
  }).join('');

  const indice = new Map(cronologico.map((n) => [n, semplifica(
    [n.titolo, n.problema, n.sintesi, n.perche, n.autore, AREE[n.area], ...n.tag].join(' '))]));
  const parole = (q) => semplifica(q).split(/\s+/).filter(Boolean);

  /* Tutte le parole devono comparire; chi le ha nel titolo sale in cima. */
  function cerca(q, lista) {
    const p = parole(q);
    if (!p.length) return lista;
    const nelTitolo = (n) => (p.every((w) => semplifica(n.titolo).includes(w)) ? 0 : 1);
    return lista.filter((n) => p.every((w) => indice.get(n).includes(w)))
      .sort((a, b) => nelTitolo(a) - nelTitolo(b));
  }

  function evidenzia(testo, q) {
    const piano = semplifica(testo);
    const segni = new Uint8Array(testo.length);
    parole(q).forEach((w) => {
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

  const data = (iso, opzioni) => new Intl.DateTimeFormat('it-IT', opzioni || { day: 'numeric', month: 'long', year: 'numeric' })
    .format(new Date(`${iso}T12:00:00`));

  /* Tema: rispetto la scelta salvata, altrimenti quella del sistema. */
  const radice = document.documentElement;
  const memoria = {
    leggi(k) { try { return localStorage.getItem(k); } catch { return null; } },
    scrivi(k, v) { try { localStorage.setItem(k, v); } catch { /* memoria non disponibile: la scelta vale per la pagina */ } },
  };
  function applicaTema(t) {
    radice.dataset.theme = t;
    document.querySelectorAll('[data-tema]').forEach((b) => { b.textContent = t === 'dark' ? 'Tema chiaro' : 'Tema scuro'; });
  }
  applicaTema(memoria.leggi('theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
  document.querySelectorAll('[data-tema]').forEach((b) => b.addEventListener('click', () => {
    const nuovo = radice.dataset.theme === 'dark' ? 'light' : 'dark';
    memoria.scrivi('theme', nuovo);
    applicaTema(nuovo);
  }));

  function attivaCodice(contenitore) {
    contenitore.querySelectorAll('.codice').forEach((blocco) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = 'Copia';
      b.setAttribute('aria-live', 'polite');
      b.addEventListener('click', async () => {
        const codice = blocco.querySelector('code');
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
  }

  /* Slide e link di un contenuto, uguali per struttura nei tre mock. */
  function allegati(n) {
    const link = [];
    if (n.pdf) link.push(`<a href="${esc(n.pdf)}" target="_blank" rel="noopener">Apri il PDF</a>`);
    if (n.link) link.push(`<a href="${esc(n.link)}" target="_blank" rel="noopener noreferrer">${n.tipo === 'libro' ? 'Vedi il libro su Amazon' : 'Leggi la fonte originale'}</a>`);
    const slide = n.slide.length ? `<h2>Il libro in ${n.slide.length} slide</h2><div class="slide" tabindex="0" role="group" aria-label="Slide del libro">${
      n.slide.map((s, i) => `<img src="${encodeURI(s)}" alt="Slide ${i + 1} di ${n.slide.length}" width="320" height="320" loading="lazy">`).join('')}</div>` : '';
    return slide + (link.length ? `<p class="allegati">${link.join('')}</p>` : '');
  }

  /* Dopo un cambio di vista porto il focus sul titolo, per tastiera e lettori di schermo. */
  function entra(titolo, h1) {
    document.title = `${titolo} | Appunti di programmazione`;
    if (h1) { h1.tabIndex = -1; h1.focus({ preventScroll: true }); }
  }

  /* Il tasto "/" porta alla ricerca, come nei siti di documentazione. */
  function scorciatoia(campo) {
    document.addEventListener('keydown', (e) => {
      if (e.key === '/' && !e.ctrlKey && !e.metaKey && !/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) {
        e.preventDefault();
        campo.focus();
      }
    });
  }

  return { cronologico, recenti, perSlug, AREE, esc, cerca, evidenzia, data, memoria, attivaCodice, allegati, entra, scorciatoia };
})();
