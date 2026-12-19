const I18N = {
  ms: { hero: 'Maktabah Maftoohah — Muwatta Imam Malik', books: 'Kitab', hadiths: 'Hadis', back: 'Kembali ke Senarai Kitab' },
  en: { hero: 'Maktabah Maftoohah — Muwatta Malik', books: 'Books', hadiths: 'Hadiths', back: 'Back to Books' },
  ar: { hero: 'المكتبة المفتوحة — موطأ الإمام مالك', books: 'الكتب', hadiths: 'الأحاديث', back: 'العودة إلى الكتب' }
};

let currentLang = localStorage.getItem('mm_lang') || 'ms';
let books = [];
let searchIndex = [];

function applyLang(lang) {
  currentLang = I18N[lang] ? lang : 'ms';
  localStorage.setItem('mm_lang', currentLang);
  document.documentElement.lang = currentLang;
  document.documentElement.dir = currentLang === 'ar' ? 'rtl' : 'ltr';
  const hero = document.getElementById('heroDesc');
  if (hero) hero.textContent = I18N[currentLang].hero;
}

function bookTitle(b) {
  return (b.title && (b.title[currentLang] || b.title.en || b.title.ar)) || `Book ${b.book_number}`;
}

function renderBooks(list) {
  const container = document.getElementById('contentView');
  if (!container) return;
  if (!list.length) {
    container.innerHTML = '<p class="loading-state">No matching hadiths.</p>';
    return;
  }
  const cards = list.map((b) => `
    <article class="book-card" data-book="${b.book_number}">
      <div class="book-num">${I18N[currentLang].books} ${b.book_number + 1}</div>
      <h2 class="book-title">${bookTitle(b)}</h2>
      <p class="book-ar" dir="rtl">${(b.title && b.title.ar) || ''}</p>
      <div class="book-count">${b.hadith_count} ${I18N[currentLang].hadiths}</div>
    </article>
  `).join('');
  container.innerHTML = `<div class="books-grid">${cards}</div>`;
  container.querySelectorAll('.book-card').forEach((el) => {
    el.addEventListener('click', () => openBook(Number(el.dataset.book)));
  });
}

async function openBook(bookNumber) {
  const container = document.getElementById('contentView');
  if (!container) return;
  const file = `./data/hadiths/${String(bookNumber).padStart(2, '0')}.json`;
  const res = await fetch(file);
  const hadiths = await res.json();
  const items = hadiths.map((h) => `
    <article class="hadith-card" id="h-${h.hadith_number}">
      <div class="hadith-meta">#${h.hadith_number}</div>
      <p class="hadith-ar" dir="rtl">${h.arabic || ''}</p>
      <p class="hadith-en">${(h.translations && h.translations.en) || ''}</p>
    </article>
  `).join('');
  container.innerHTML = `<button id="backBtn" class="btn-pill" type="button">${I18N[currentLang].back}</button><div class="hadiths-list">${items}</div>`;
  document.getElementById('backBtn')?.addEventListener('click', () => renderBooks(books));
}

function handleSearch(query) {
  const q = query.trim().toLowerCase();
  if (!q) {
    renderBooks(books);
    return;
  }
  const hits = searchIndex.filter((item) =>
    String(item.hadith_number).toLowerCase().includes(q) ||
    (item.english_preview || '').toLowerCase().includes(q) ||
    (item.arabic_preview || '').includes(q)
  ).slice(0, 50);
  const container = document.getElementById('contentView');
  if (!container) return;
  const cards = hits.map((h) => `
    <article class="hadith-card">
      <div class="hadith-meta">#${h.hadith_number} — ${h.book_title_en || ''}</div>
      <p class="hadith-ar" dir="rtl">${h.arabic_preview || ''}</p>
      <p class="hadith-en">${h.english_preview || ''}</p>
    </article>
  `).join('');
  container.innerHTML = `<div class="hadiths-list">${cards || '<p class="loading-state">No results.</p>'}</div>`;
}

document.addEventListener('DOMContentLoaded', async () => {
  applyLang(currentLang);
  const themeToggle = document.getElementById('themeToggle');
  themeToggle?.addEventListener('click', () => {
    const isDark = document.body.getAttribute('data-theme') === 'dark';
    document.body.setAttribute('data-theme', isDark ? 'light' : 'dark');
    themeToggle.textContent = isDark ? '🌙' : '☀️';
  });
  for (const code of ['ms', 'en', 'ar']) {
    document.getElementById(`langBtn${code[0].toUpperCase() + code.slice(1)}`)?.addEventListener('click', () => {
      applyLang(code);
      renderBooks(books);
    });
  }
  document.getElementById('searchInput')?.addEventListener('input', (e) => handleSearch(e.target.value));
  const [bRes, sRes] = await Promise.all([fetch('./data/books.json'), fetch('./data/search-index.json')]);
  books = await bRes.json();
  searchIndex = await sRes.json();
  renderBooks(books);
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  }
});
