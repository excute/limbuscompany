/**
 * app.js — client-side logic for 림버스 컴퍼니 정보 뷰어
 *
 * Data sources (relative paths from docs/):
 *   ../data/json/gift-basic-7-keywords-r60.json
 *   ../data/json/gift-other-keywords-r86.json
 *   ../data/json/gift-themed-r283.json
 *   ../data/json/dungeon-7-r152.json
 */

'use strict';

// ── Data ────────────────────────────────────────────────────────────────────

const DATA_SOURCES = {
  basic:  '../data/json/gift-basic-7-keywords-r60.json',
  other:  '../data/json/gift-other-keywords-r86.json',
  themed: '../data/json/gift-themed-r283.json',
};

const DUNGEON_SOURCE = '../data/json/dungeon-7-r152.json';

let giftsByDataset = { basic: [], other: [], themed: [] };
let allGifts = [];
let dungeonPacks = [];

// ── Fetch helpers ────────────────────────────────────────────────────────────

async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Failed to load ${url}: ${res.status}`);
  return res.json();
}

async function loadAll() {
  const [basic, other, themed, dungeon] = await Promise.all([
    fetchJSON(DATA_SOURCES.basic),
    fetchJSON(DATA_SOURCES.other),
    fetchJSON(DATA_SOURCES.themed),
    fetchJSON(DUNGEON_SOURCE),
  ]);

  giftsByDataset = { basic, other, themed };
  allGifts = [...basic, ...other, ...themed];
  dungeonPacks = dungeon;

  populateCategoryFilter();
  populateDungeonFloorFilters();
  renderGifts();
  renderDungeon();
}

// ── Tab switching ────────────────────────────────────────────────────────────

document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(s => s.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add('active');
  });
});

// ── Gift filters ─────────────────────────────────────────────────────────────

function populateCategoryFilter() {
  const categories = [...new Set(allGifts.map(g => g.category).filter(Boolean))].sort();
  const sel = document.getElementById('gift-category');
  categories.forEach(c => {
    const opt = document.createElement('option');
    opt.value = c;
    opt.textContent = c;
    sel.appendChild(opt);
  });
}

function getGiftFilters() {
  return {
    search:     document.getElementById('gift-search').value.trim().toLowerCase(),
    grade:      document.getElementById('gift-grade').value,
    category:   document.getElementById('gift-category').value,
    difficulty: document.getElementById('gift-difficulty').value,
    synth:      document.getElementById('gift-synth').value,
    dataset:    document.getElementById('gift-dataset').value,
  };
}

function filterGifts(filters) {
  let pool;
  if (filters.dataset === 'all') {
    pool = allGifts;
  } else {
    pool = giftsByDataset[filters.dataset] || [];
  }

  return pool.filter(g => {
    if (filters.search && !g.name.toLowerCase().includes(filters.search)) return false;
    if (filters.grade && String(g.grade) !== filters.grade) return false;
    if (filters.category && g.category !== filters.category) return false;
    if (filters.difficulty) {
      const hasLevel = g.tags.some(t => t === `획득 카드팩: ${filters.difficulty}`);
      if (!hasLevel) return false;
    }
    if (filters.synth === 'yes' && !g.tags.includes('합성 획득')) return false;
    if (filters.synth === 'no' && g.tags.includes('합성 획득')) return false;
    return true;
  });
}

function renderGifts() {
  const filters = getGiftFilters();
  const results = filterGifts(filters);
  const container = document.getElementById('gift-list');
  const countEl = document.getElementById('gift-count');

  countEl.textContent = `${results.length}개 표시`;

  if (results.length === 0) {
    container.innerHTML = '<div class="empty-state">조건에 맞는 기프트가 없습니다.</div>';
    return;
  }

  container.innerHTML = results.map(g => buildGiftCard(g)).join('');
}

function buildGiftCard(g) {
  const gradeClass = `grade-${g.grade}`;

  const tags = g.tags.map(t => {
    if (t === '합성 획득') return `<span class="tag tag-synth">합성 획득</span>`;
    if (t === '합성 재료') return `<span class="tag tag-synth">합성 재료</span>`;
    if (t === '획득 카드팩: 일반') return `<span class="tag tag-pack-normal">일반</span>`;
    if (t === '획득 카드팩: 하드') return `<span class="tag tag-pack-hard">하드</span>`;
    if (t === '획득 카드팩: 익스트림') return `<span class="tag tag-pack-extreme">익스트림</span>`;
    if (t.startsWith('획득 한정 카드팩:')) {
      const packName = t.replace('획득 한정 카드팩:', '').trim();
      return `<span class="tag tag-limited" title="${packName}">한정: ${packName}</span>`;
    }
    return `<span class="tag">${esc(t)}</span>`;
  }).join('');

  const eventStr = g.event.length
    ? `<div class="gift-event">🔗 ${esc(g.event.join(' / '))}</div>`
    : '';

  const allCond = [...g.ally_conditions, ...g.opponent_conditions];
  const allEff  = [...g.ally_effects, ...g.opponent_effects];

  const condStr = allCond.length
    ? `<div class="gift-conditions">조건: <span>${esc(allCond.join(', '))}</span></div>`
    : '';
  const effStr = allEff.length
    ? `<div class="gift-effects">효과: <span>${esc(allEff.join(', '))}</span></div>`
    : '';

  return `
<div class="gift-card">
  <div class="gift-card-header">
    <div class="gift-name">${esc(g.name)}</div>
    <div class="grade-badge ${gradeClass}">${g.grade}</div>
  </div>
  <div class="gift-meta">
    <span class="tag tag-category">${esc(g.category)}</span>
    ${tags}
  </div>
  ${eventStr}
  ${condStr}
  ${effStr}
</div>`.trim();
}

// ── Dungeon ───────────────────────────────────────────────────────────────────

function populateDungeonFloorFilters() {
  const normalFloors = [...new Set(dungeonPacks.map(p => p.normal_floors))].sort(floorSort);
  const hardFloors   = [...new Set(dungeonPacks.map(p => p.hard_floors))].sort(floorSort);

  populateSelect('dungeon-normal-floor', normalFloors);
  populateSelect('dungeon-hard-floor', hardFloors);
}

function populateSelect(id, values) {
  const sel = document.getElementById(id);
  values.forEach(v => {
    const opt = document.createElement('option');
    opt.value = v;
    opt.textContent = v;
    sel.appendChild(opt);
  });
}

function floorSort(a, b) {
  if (a === '없음') return 1;
  if (b === '없음') return -1;
  const numA = parseInt(a) || 0;
  const numB = parseInt(b) || 0;
  return numA - numB;
}

function renderDungeon() {
  const search = document.getElementById('dungeon-search').value.trim().toLowerCase();
  const normalFilter = document.getElementById('dungeon-normal-floor').value;
  const hardFilter   = document.getElementById('dungeon-hard-floor').value;

  let results = dungeonPacks.filter(p => {
    if (search && !p.name.toLowerCase().includes(search)) return false;
    if (normalFilter && p.normal_floors !== normalFilter) return false;
    if (hardFilter && p.hard_floors !== hardFilter) return false;
    return true;
  });

  document.getElementById('dungeon-count').textContent = `${results.length}개 표시`;

  const tbody = document.getElementById('dungeon-tbody');
  if (results.length === 0) {
    tbody.innerHTML = '<tr><td colspan="3" class="empty-state">조건에 맞는 카드팩이 없습니다.</td></tr>';
    return;
  }

  tbody.innerHTML = results.map(p => {
    const normalClass = p.normal_floors === '없음' ? 'floor-none' : 'floor-normal';
    const hardClass   = p.hard_floors === '없음'   ? 'floor-none' : 'floor-hard';
    return `<tr>
      <td>${esc(p.name)}</td>
      <td class="${normalClass}">${esc(p.normal_floors)}</td>
      <td class="${hardClass}">${esc(p.hard_floors)}</td>
    </tr>`;
  }).join('');
}

// ── Utilities ─────────────────────────────────────────────────────────────────

function esc(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// ── Event listeners ───────────────────────────────────────────────────────────

['gift-search', 'gift-grade', 'gift-category', 'gift-difficulty', 'gift-synth', 'gift-dataset'].forEach(id => {
  document.getElementById(id).addEventListener('input', renderGifts);
});

['dungeon-search', 'dungeon-normal-floor', 'dungeon-hard-floor'].forEach(id => {
  document.getElementById(id).addEventListener('input', renderDungeon);
});

// ── Init ──────────────────────────────────────────────────────────────────────

loadAll().catch(err => {
  console.error('Failed to load data:', err);
  document.getElementById('gift-list').innerHTML =
    `<div class="empty-state">데이터를 불러오지 못했습니다: ${esc(err.message)}</div>`;
});
