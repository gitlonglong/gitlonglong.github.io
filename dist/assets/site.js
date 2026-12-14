(() => {
  'use strict';

  const select = document.getElementById('topic-filter');
  const papers = [...document.querySelectorAll('.paper')];
  const groups = document.querySelectorAll('.authorship-group');
  document.querySelector('.topic-control').hidden = false;

  function filterPapers() {
    let visible = 0;
    for (const paper of papers) {
      paper.hidden = select.value !== 'all' && paper.dataset.category !== select.value;
      if (!paper.hidden) visible++;
    }
    for (const group of groups) {
      group.hidden = !group.querySelector('.paper:not([hidden])');
      const note = group.querySelector('.equal-note');
      if (note) note.hidden = !group.querySelector('.paper:not([hidden]) sup');
    }
    document.getElementById('result-count').textContent = visible + (visible === 1 ? ' paper' : ' papers');
  }
  select.addEventListener('change', () => {
    filterPapers();
    // Retire a stale paper anchor before a queued hashchange can undo the filter.
    if (document.getElementById(location.hash.slice(1))?.matches('.paper[hidden]')) {
      history.replaceState(history.state, '', '#publications');
    }
  });
  filterPapers();

  // A link from News or a shared URL must work even when a topic is selected.
  function revealPaper(hash) {
    const paper = document.getElementById(hash.slice(1));
    if (paper?.matches('.paper[hidden]')) {
      select.value = 'all';
      filterPapers();
      paper.scrollIntoView();
    }
  }
  document.querySelectorAll('.news-item a').forEach(link => {
    link.addEventListener('click', () => revealPaper(link.hash));
  });
  window.addEventListener('hashchange', () => revealPaper(location.hash));
  revealPaper(location.hash);

  const dialog = document.getElementById('figure-dialog');
  if (dialog.showModal) {
    document.querySelectorAll('.paper-visual').forEach(link => {
      link.addEventListener('click', event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const img = link.querySelector('img').cloneNode();
        img.loading = 'eager';
        document.getElementById('figure-image').replaceChildren(img);
        document.getElementById('figure-title').textContent = link.closest('.paper').querySelector('.paper-title').textContent;
        dialog.showModal();
      });
    });
    dialog.addEventListener('click', event => {
      if (event.target === dialog) dialog.close();
    });
  }

  document.querySelectorAll('.copy-button').forEach(button => {
    button.hidden = false;
    const detail = button.closest('details');
    const pre = detail.querySelector('pre');
    const status = detail.querySelector('.copy-status');
    detail.addEventListener('toggle', () => { status.textContent = ''; });
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent);
        status.textContent = 'Copied';
      } catch {
        const range = document.createRange();
        range.selectNodeContents(pre);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        status.textContent = 'Text selected — press Ctrl/Cmd+C';
      }
    });
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || dialog.open) return;
    const citation = event.target.closest('.citation[open]');
    if (citation) {
      citation.open = false;
      citation.querySelector('summary').focus();
    }
  });
})();
