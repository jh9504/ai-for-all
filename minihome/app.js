/* 나의 미니홈피 — 모든 데이터는 localStorage 에 저장됩니다. */
(() => {
  'use strict';

  const KEY = 'my-minihome-v1';
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  const pad = (n) => String(n).padStart(2, '0');
  const ymd = (d = new Date()) => `${d.getFullYear()}.${pad(d.getMonth() + 1)}.${pad(d.getDate())}`;
  const isNew = (dateStr) => dateStr && dateStr.slice(0, 10) === ymd();

  const MOODS = ['행복 ♡', '설렘 >_<', '평온 :)', '심심 -_-', '우울 ㅠㅠ', '피곤 zZ', '신남 ^0^'];
  const FACES = ['🐰', '🐻', '🐱', '🐶', '🐥', '🐸', '🐼', '🦊'];
  const SKINS = { sky: '#8fb4d9', pink: '#f2a7c3', mint: '#86cfae', night: '#6a6fb0' };

  /* ───────── 상태 ───────── */
  const defaults = () => ({
    title: '♡ 나의 작은 방에 놀러오세요 ♡',
    nickname: '하늘별',
    info: '(♀) 1999.03.21',
    intro: '오늘도 좋은 하루 ☆\n다녀가실 땐 방명록\n한 줄 남겨주세요~',
    mood: MOODS[0],
    photo: null,
    skin: 'sky',
    visits: { total: 1203, today: 0, date: '' },
    history: [
      { y: '2026', t: '미니홈피 오픈 ★' },
      { y: '2025', t: '대학 졸업' },
      { y: '2024', t: '첫 해외여행' },
    ],
    friends: [
      { name: '구름빵', rel: '단짝' },
      { name: '초코칩', rel: '동생' },
      { name: '바람결', rel: '동아리' },
    ],
    ilchon: [
      { name: '구름빵', text: '우리 하늘이 홈피 오픈 축하해~ ♡' },
      { name: '초코칩', text: '언니 사진 좀 올려줘ㅋㅋ' },
    ],
    diary: [
      { id: uid(), date: ymd() + ' 21:10', mood: MOODS[2], text: '미니홈피를 열었다!\n방도 꾸미고 BGM도 골랐다. 앞으로 여기다 하루를 적어야지.' },
    ],
    photos: [],
    guest: [
      { id: uid(), name: '바람결', face: '🐻', text: '일촌 신청하고 갑니다~ 방 너무 예쁘다!', secret: false, date: ymd() + ' 18:42' },
    ],
    avatar: { x: 52, y: 84 },
  });

  let S;
  try { S = Object.assign(defaults(), JSON.parse(localStorage.getItem(KEY) || 'null') || {}); }
  catch { S = defaults(); }

  const save = () => {
    try { localStorage.setItem(KEY, JSON.stringify(S)); }
    catch { toast('저장 공간이 부족해요. 사진을 몇 장 지워주세요.'); }
  };

  const toast = (msg) => {
    const t = $('#toast');
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => t.classList.remove('show'), 1800);
  };

  /* 방문자 카운터: 하루 1회만 증가(세션 기준) */
  (function countVisit() {
    const today = ymd();
    if (S.visits.date !== today) { S.visits.date = today; S.visits.today = 0; }
    if (!sessionStorage.getItem(KEY + '-seen')) {
      S.visits.today += 1; S.visits.total += 1;
      sessionStorage.setItem(KEY + '-seen', '1');
    }
    save();
  })();

  /* ───────── 왼쪽 프로필 ───────── */
  const defaultFace = `
    <svg viewBox="0 0 100 100" aria-hidden="true">
      <circle cx="50" cy="50" r="48" fill="#fde8ef"/>
      <path d="M18 52 Q18 14 50 14 Q82 14 82 52 L82 70 L72 52 L28 52 L18 70 Z" fill="#6b4a3a"/>
      <circle cx="50" cy="55" r="26" fill="#ffe0c8"/>
      <path d="M26 48 Q34 26 54 30 Q70 32 74 48 Q60 38 42 42 Z" fill="#6b4a3a"/>
      <circle cx="41" cy="57" r="3.2" fill="#333"/><circle cx="59" cy="57" r="3.2" fill="#333"/>
      <circle cx="35" cy="65" r="4" fill="#ffb3c6" opacity=".7"/><circle cx="65" cy="65" r="4" fill="#ffb3c6" opacity=".7"/>
      <path d="M45 67 Q50 72 55 67" stroke="#c0566f" stroke-width="2.2" fill="none" stroke-linecap="round"/>
    </svg>`;

  function renderLeft() {
    document.body.className = S.skin === 'sky' ? '' : 'skin-' + S.skin;
    $('#hpTitle').textContent = S.title;
    $('#today').textContent = S.visits.today;
    $('#total').textContent = S.visits.total.toLocaleString();
    $('#profilePhoto').innerHTML = S.photo ? `<img src="${S.photo}" alt="프로필 사진">` : defaultFace;
    $('#introText').textContent = S.intro;
    $('#nickText').textContent = S.nickname;
    $('#infoText').textContent = S.info;
    $('#moodSel').innerHTML = MOODS.map((m) => `<option ${m === S.mood ? 'selected' : ''}>${esc(m)}</option>`).join('');
    $('#historyList').innerHTML = S.history.map((h) => `<li>${esc(h.y)} · ${esc(h.t)}</li>`).join('');
    $('#waveSel').innerHTML = '<option value="">♣ 일촌 파도타기</option>' +
      S.friends.map((f) => `<option>${esc(f.name)} (${esc(f.rel)})</option>`).join('');
  }

  $('#moodSel').addEventListener('change', (e) => { S.mood = e.target.value; save(); toast('오늘의 기분: ' + S.mood); });
  $('#waveSel').addEventListener('change', (e) => {
    if (!e.target.value) return;
    toast(`🌊 ${e.target.value.split(' ')[0]}님 홈피로 파도타기~ (데모)`);
    e.target.value = '';
  });
  $('#hpTitle').addEventListener('click', () => {
    const v = prompt('홈피 제목을 입력하세요', S.title);
    if (v !== null && v.trim()) { S.title = v.trim().slice(0, 40); save(); renderLeft(); }
  });

  /* ───────── 탭 ───────── */
  let current = 'home';
  $('#tabs').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-tab]');
    if (!b) return;
    go(b.dataset.tab);
  });
  function go(tab, opts) {
    current = tab;
    $$('#tabs button').forEach((b) => b.classList.toggle('on', b.dataset.tab === tab));
    const c = $('#content');
    c.innerHTML = '';
    c.scrollTop = 0;
    PAGES[tab](c, opts || {});
  }

  /* ───────── 미니룸 ───────── */
  const roomSVG = `
  <svg viewBox="0 0 400 230" preserveAspectRatio="none" aria-label="미니룸">
    <defs>
      <pattern id="wp" width="16" height="16" patternUnits="userSpaceOnUse">
        <rect width="16" height="16" fill="#fff6f0"/><circle cx="8" cy="8" r="1.6" fill="#f6c9d4"/>
      </pattern>
      <pattern id="fl" width="24" height="12" patternUnits="userSpaceOnUse">
        <rect width="24" height="12" fill="#e9c99d"/><path d="M0 11.5H24M12 0V12" stroke="#d6b07f" stroke-width="1"/>
      </pattern>
    </defs>
    <!-- 벽/바닥 -->
    <polygon points="60,0 340,0 340,140 60,140" fill="url(#wp)"/>
    <polygon points="0,0 60,0 60,140 0,230" fill="#f5e2da"/>
    <polygon points="340,0 400,0 400,230 340,140" fill="#f5e2da"/>
    <polygon id="floor" points="60,140 340,140 400,230 0,230" fill="url(#fl)"/>
    <path d="M60 140H340" stroke="#c99f70" stroke-width="2"/>
    <!-- 창문 -->
    <rect x="150" y="22" width="100" height="70" rx="3" fill="#bfe3ff" stroke="#fff" stroke-width="5"/>
    <path d="M200 22V92M150 57H250" stroke="#fff" stroke-width="3"/>
    <circle cx="228" cy="40" r="8" fill="#fff6a8"/>
    <path d="M140 18H260" stroke="#e58fae" stroke-width="4" stroke-linecap="round"/>
    <path d="M142 20 Q150 60 146 96 L140 96 Z M258 20 Q250 60 254 96 L260 96 Z" fill="#f7b6c9"/>
    <!-- 액자 -->
    <rect x="86" y="34" width="38" height="30" fill="#fff" stroke="#b58b62" stroke-width="3"/>
    <path d="M92 58 L102 46 L110 54 L114 50 L120 58 Z" fill="#9fd39b"/>
    <!-- 책장 -->
    <rect x="276" y="52" width="46" height="90" fill="#c58f5c"/>
    <rect x="280" y="58" width="38" height="24" fill="#a8744a"/><rect x="280" y="88" width="38" height="24" fill="#a8744a"/><rect x="280" y="116" width="38" height="22" fill="#a8744a"/>
    <rect x="283" y="62" width="5" height="20" fill="#e77"/><rect x="289" y="64" width="5" height="18" fill="#7ad"/><rect x="295" y="60" width="6" height="22" fill="#fd6"/><rect x="304" y="66" width="5" height="16" fill="#9c7"/>
    <rect x="284" y="94" width="10" height="18" fill="#c9a0ff"/><circle cx="308" cy="104" r="7" fill="#7fc9a8"/>
    <!-- 침대 -->
    <polygon points="18,170 110,170 124,200 4,200" fill="#fff"/>
    <polygon points="4,200 124,200 124,214 4,214" fill="#e8a0b4"/>
    <polygon points="30,172 108,172 120,198 20,198" fill="#ffc7d6"/>
    <rect x="22" y="150" width="8" height="54" fill="#b07e55"/>
    <ellipse cx="44" cy="174" rx="16" ry="6" fill="#fff" stroke="#f0cbd5"/>
    <!-- 러그 -->
    <ellipse cx="212" cy="196" rx="70" ry="18" fill="#bfe0d0" opacity=".9"/>
    <ellipse cx="212" cy="196" rx="56" ry="13" fill="none" stroke="#fff" stroke-dasharray="4 3"/>
    <!-- 책상 + 컴퓨터 -->
    <rect x="300" y="160" width="86" height="8" fill="#c58f5c"/>
    <rect x="306" y="168" width="6" height="42" fill="#a8744a"/><rect x="374" y="168" width="6" height="42" fill="#a8744a"/>
    <rect x="320" y="128" width="44" height="30" rx="2" fill="#e6e6e6" stroke="#999"/>
    <rect x="324" y="132" width="36" height="21" fill="#6fb0e8"/>
    <path d="M330 148 L338 140 L344 146 L348 142 L356 150" stroke="#fff" fill="none"/>
    <rect x="337" y="158" width="10" height="3" fill="#999"/>
    <!-- 화분 -->
    <path d="M128 132 L146 132 L142 150 L132 150 Z" fill="#d9774f"/>
    <path d="M137 132 Q124 110 128 98 Q136 112 137 132 Q140 104 152 96 Q150 116 137 132" fill="#5fb36f"/>
  </svg>`;

  const avatarSVG = `
    <svg viewBox="0 0 36 54">
      <ellipse cx="18" cy="52" rx="11" ry="2.5" fill="rgba(0,0,0,.15)"/>
      <rect x="11" y="40" width="5" height="11" rx="2" fill="#4a5a8a"/><rect x="20" y="40" width="5" height="11" rx="2" fill="#4a5a8a"/>
      <rect x="8" y="26" width="20" height="17" rx="5" fill="#ffd166"/>
      <circle cx="18" cy="16" r="11" fill="#ffe0c8"/>
      <path d="M6 17 Q6 3 18 3 Q30 3 30 17 Q26 9 18 10 Q10 9 6 17Z" fill="#6b4a3a"/>
      <path d="M6 15 L4 30 L9 24 Z M30 15 L32 30 L27 24 Z" fill="#6b4a3a"/>
      <circle cx="14" cy="17" r="1.6" fill="#333"/><circle cx="22" cy="17" r="1.6" fill="#333"/>
      <path d="M15.5 21 Q18 23 20.5 21" stroke="#c0566f" stroke-width="1.2" fill="none"/>
    </svg>`;

  const SAYINGS = ['안녕~ 놀러왔어? ^^', '오늘 날씨 좋다 ☀', '방명록 남겨줘!', '이 BGM 좋지? ♪', '심심해~', '사진첩 구경해봐 :)'];

  function mountRoom(box) {
    box.innerHTML = roomSVG + `<div class="avatar" id="avatar">${avatarSVG}</div><div class="speech" id="speech"></div><span class="hint">바닥을 클릭하면 이동해요</span>`;
    const av = $('#avatar', box), sp = $('#speech', box);
    const place = () => {
      av.style.left = sp.style.left = S.avatar.x + '%';
      av.style.top = sp.style.top = S.avatar.y + '%';
    };
    place();
    const say = (msg) => { sp.textContent = msg; sp.style.opacity = 1; clearTimeout(say._t); say._t = setTimeout(() => (sp.style.opacity = 0), 2500); };
    say(SAYINGS[Math.floor(Math.random() * SAYINGS.length)]);

    $('#floor', box).style.cursor = 'pointer';
    box.addEventListener('click', (e) => {
      const r = box.getBoundingClientRect();
      const x = ((e.clientX - r.left) / r.width) * 100;
      const y = ((e.clientY - r.top) / r.height) * 100;
      if (e.target.id !== 'floor') { say(SAYINGS[Math.floor(Math.random() * SAYINGS.length)]); return; }
      S.avatar = { x: Math.max(4, Math.min(96, x)), y: Math.max(66, Math.min(98, y)) };
      av.classList.add('walk');
      place();
      clearTimeout(mountRoom._t);
      mountRoom._t = setTimeout(() => av.classList.remove('walk'), 900);
      save();
    });
  }

  /* ───────── 페이지들 ───────── */
  const PAGES = {
    home(c) {
      const recentDiary = S.diary.slice(0, 4);
      const recentGuest = S.guest.slice(0, 4);
      c.innerHTML = `
        <div class="sec">
          <div class="sec-title">Updated news <small>${ymd()}</small></div>
          <div class="news">
            <ul>${recentDiary.length ? recentDiary.map((d) => `<li><span>[다이어리] ${esc(d.text.split('\n')[0])}${isNew(d.date) ? '<i class="new">N</i>' : ''}</span><span class="dim">${esc(d.date.slice(5, 10))}</span></li>`).join('') : '<li class="dim">아직 글이 없어요</li>'}
                ${recentGuest.slice(0, 2).map((g) => `<li><span>[방명록] ${g.secret ? '비밀글입니다' : esc(g.text)}${isNew(g.date) ? '<i class="new">N</i>' : ''}</span><span class="dim">${esc(g.date.slice(5, 10))}</span></li>`).join('')}</ul>
            <div class="stat-grid">
              <div>다이어리 <b>${S.diary.length}</b></div><div>사진첩 <b>${S.photos.length}</b></div>
              <div>방명록 <b>${S.guest.length}</b></div><div>일촌 <b>${S.friends.length}</b></div>
            </div>
          </div>
        </div>
        <div class="sec">
          <div class="sec-title">Mini Room</div>
          <div class="room" id="room"></div>
        </div>
        <div class="sec ilchon">
          <div class="sec-title">일촌평</div>
          <form class="row" id="ilForm">
            <input type="text" id="ilName" placeholder="이름" style="width:80px" maxlength="10" required>
            <input type="text" id="ilText" class="grow" placeholder="일촌평을 남겨주세요" maxlength="60" required>
            <button class="btn primary">확인</button>
          </form>
          <ul>${S.ilchon.map((i, n) => `<li>· ${esc(i.text)} <span class="who">(${esc(i.name)})</span> <button class="x" data-il="${n}" title="삭제">✕</button></li>`).join('')}</ul>
        </div>`;
      mountRoom($('#room', c));
      $('#ilForm', c).addEventListener('submit', (e) => {
        e.preventDefault();
        S.ilchon.unshift({ name: $('#ilName', c).value.trim(), text: $('#ilText', c).value.trim() });
        save(); go('home');
      });
      c.addEventListener('click', (e) => {
        const b = e.target.closest('[data-il]');
        if (b) { S.ilchon.splice(+b.dataset.il, 1); save(); go('home'); }
      });
    },

    profile(c) {
      c.innerHTML = `
        <div class="sec">
          <div class="sec-title">프로필 수정</div>
          <form id="pf" class="form-grid">
            <label>닉네임</label><input type="text" name="nickname" maxlength="12" value="${esc(S.nickname)}">
            <label>정보</label><input type="text" name="info" maxlength="24" value="${esc(S.info)}">
            <label>소개글</label><textarea name="intro" rows="4" maxlength="150">${esc(S.intro)}</textarea>
            <label>프로필 사진</label>
            <div class="row"><input type="file" accept="image/*" id="pfPhoto" class="grow"> ${S.photo ? '<button type="button" class="btn" id="pfDel">기본으로</button>' : ''}</div>
            <label>스킨</label>
            <div class="skins">${Object.entries(SKINS).map(([k, v]) => `<button type="button" class="skin-chip ${S.skin === k ? 'on' : ''}" data-skin="${k}" style="background:${v}" title="${k}"></button>`).join('')}</div>
            <span></span><div><button class="btn primary">저장</button></div>
          </form>
        </div>
        <div class="sec">
          <div class="sec-title">히스토리 <small>왼쪽 HISTORY에 표시돼요</small></div>
          <form class="row" id="hf">
            <input type="text" id="hy" placeholder="연도" style="width:60px" maxlength="4" required>
            <input type="text" id="ht" class="grow" placeholder="있었던 일" maxlength="20" required>
            <button class="btn">추가</button>
          </form>
          <ul style="padding-left:16px">${S.history.map((h, i) => `<li>${esc(h.y)} · ${esc(h.t)} <button class="x" data-h="${i}">✕</button></li>`).join('')}</ul>
        </div>
        <div class="sec">
          <div class="sec-title">일촌 관리</div>
          <form class="row" id="ff">
            <input type="text" id="fn" placeholder="일촌 이름" class="grow" maxlength="10" required>
            <input type="text" id="fr" placeholder="일촌명 (예: 단짝)" style="width:120px" maxlength="10" required>
            <button class="btn">일촌 맺기</button>
          </form>
          <ul style="padding-left:16px">${S.friends.map((f, i) => `<li>${esc(f.name)} <span class="dim">(${esc(f.rel)})</span> <button class="x" data-f="${i}">✕</button></li>`).join('')}</ul>
        </div>`;

      const f = $('#pf', c);
      f.addEventListener('submit', (e) => {
        e.preventDefault();
        S.nickname = f.nickname.value.trim() || S.nickname;
        S.info = f.info.value.trim();
        S.intro = f.intro.value;
        save(); renderLeft(); toast('프로필을 저장했어요 ♡');
      });
      $('#pfPhoto', c).addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;
        S.photo = await shrink(file, 360);
        save(); renderLeft(); go('profile'); toast('프로필 사진 변경 완료!');
      });
      c.addEventListener('click', (e) => {
        const t = e.target;
        if (t.id === 'pfDel') { S.photo = null; save(); renderLeft(); go('profile'); }
        if (t.dataset.skin) { S.skin = t.dataset.skin; save(); renderLeft(); go('profile'); }
        if (t.dataset.h) { S.history.splice(+t.dataset.h, 1); save(); renderLeft(); go('profile'); }
        if (t.dataset.f) { S.friends.splice(+t.dataset.f, 1); save(); renderLeft(); go('profile'); }
      });
      $('#hf', c).addEventListener('submit', (e) => {
        e.preventDefault();
        S.history.unshift({ y: $('#hy', c).value.trim(), t: $('#ht', c).value.trim() });
        S.history.sort((a, b) => b.y.localeCompare(a.y));
        save(); renderLeft(); go('profile');
      });
      $('#ff', c).addEventListener('submit', (e) => {
        e.preventDefault();
        S.friends.push({ name: $('#fn', c).value.trim(), rel: $('#fr', c).value.trim() });
        save(); renderLeft(); go('profile'); toast('일촌을 맺었어요!');
      });
    },

    diary(c, opts) {
      const now = new Date();
      const y = opts.y ?? now.getFullYear(), m = opts.m ?? now.getMonth();
      const first = new Date(y, m, 1).getDay();
      const days = new Date(y, m + 1, 0).getDate();
      const prefix = `${y}.${pad(m + 1)}.`;
      const has = new Set(S.diary.filter((d) => d.date.startsWith(prefix)).map((d) => +d.date.slice(8, 10)));
      let cal = ['일', '월', '화', '수', '목', '금', '토'].map((d) => `<div class="h">${d}</div>`).join('');
      cal += '<div></div>'.repeat(first);
      for (let d = 1; d <= days; d++) {
        const today = y === now.getFullYear() && m === now.getMonth() && d === now.getDate();
        cal += `<div class="d ${has.has(d) ? 'has' : ''} ${today ? 'today' : ''}" ${has.has(d) ? `data-day="${prefix}${pad(d)}"` : ''}>${d}</div>`;
      }
      c.innerHTML = `
        <div class="sec">
          <div class="sec-title">
            <span><button class="link" id="prevM">◀</button> ${y}.${pad(m + 1)} <button class="link" id="nextM">▶</button></span>
            <small>색칠된 날을 누르면 그날 일기로 이동</small>
          </div>
          <div class="calendar">${cal}</div>
        </div>
        <div class="sec">
          <div class="sec-title">오늘의 일기</div>
          <form id="df">
            <textarea id="dt" placeholder="오늘 하루는 어땠나요?" maxlength="1000" required></textarea>
            <div class="row" style="margin-top:6px;justify-content:flex-end">
              <span class="dim">기분</span>
              <select id="dm" class="f" style="width:auto">${MOODS.map((mo) => `<option ${mo === S.mood ? 'selected' : ''}>${esc(mo)}</option>`).join('')}</select>
              <button class="btn primary">등록</button>
            </div>
          </form>
        </div>
        <div id="dlist">${S.diary.length ? S.diary.map((d) => `
          <div class="diary-item" data-date="${esc(d.date.slice(0, 10))}">
            <div class="meta"><span>${esc(d.date)} · ${esc(d.mood)}</span><button class="x" data-del="${d.id}">삭제</button></div>
            <p>${esc(d.text)}</p>
          </div>`).join('') : '<div class="empty">첫 일기를 써보세요 ✎</div>'}</div>`;

      $('#prevM', c).onclick = () => go('diary', { y: m === 0 ? y - 1 : y, m: (m + 11) % 12 });
      $('#nextM', c).onclick = () => go('diary', { y: m === 11 ? y + 1 : y, m: (m + 1) % 12 });
      $('#df', c).addEventListener('submit', (e) => {
        e.preventDefault();
        const d = new Date();
        S.diary.unshift({ id: uid(), date: `${ymd(d)} ${pad(d.getHours())}:${pad(d.getMinutes())}`, mood: $('#dm', c).value, text: $('#dt', c).value.trim() });
        save(); go('diary'); toast('일기를 저장했어요');
      });
      c.addEventListener('click', (e) => {
        const del = e.target.dataset.del;
        if (del && confirm('이 일기를 지울까요?')) { S.diary = S.diary.filter((d) => d.id !== del); save(); go('diary', { y, m }); }
        const day = e.target.dataset.day;
        if (day) {
          const el = $(`.diary-item[data-date="${day}"]`, c);
          if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash'); }
        }
      });
    },

    photo(c) {
      c.innerHTML = `
        <div class="sec">
          <div class="sec-title">사진첩 <small>${S.photos.length}장</small></div>
          <form class="row" id="phf">
            <input type="file" id="phFile" accept="image/*" multiple>
            <input type="text" id="phCap" class="grow" placeholder="사진 제목 (선택)" maxlength="30">
            <button class="btn primary">올리기</button>
          </form>
        </div>
        ${S.photos.length ? `<div class="album">${S.photos.map((p) => `
          <div class="photo-card">
            <img src="${p.src}" alt="${esc(p.caption)}" data-zoom="${p.id}">
            <div class="cap"><span title="${esc(p.caption)}">${esc(p.caption || '제목 없음')}</span><button class="x" data-del="${p.id}">✕</button></div>
            <div class="dim">${esc(p.date)}</div>
          </div>`).join('')}</div>` : '<div class="empty">📷 추억을 올려보세요</div>'}`;

      $('#phf', c).addEventListener('submit', async (e) => {
        e.preventDefault();
        const files = [...$('#phFile', c).files];
        if (!files.length) { toast('사진을 골라주세요'); return; }
        const cap = $('#phCap', c).value.trim();
        for (const f of files) S.photos.unshift({ id: uid(), src: await shrink(f, 800), caption: cap, date: ymd() });
        save(); go('photo'); toast(`${files.length}장 업로드 완료!`);
      });
      c.addEventListener('click', (e) => {
        const del = e.target.dataset.del, zoom = e.target.dataset.zoom;
        if (del && confirm('이 사진을 지울까요?')) { S.photos = S.photos.filter((p) => p.id !== del); save(); go('photo'); }
        if (zoom) {
          const lb = document.createElement('div');
          lb.className = 'lightbox';
          lb.innerHTML = `<img src="${e.target.src}" alt="">`;
          lb.onclick = () => lb.remove();
          document.body.appendChild(lb);
        }
      });
    },

    guest(c) {
      c.innerHTML = `
        <form class="guest-form" id="gf">
          <div class="row" style="margin-bottom:6px">
            <input type="text" id="gn" placeholder="이름" style="width:100px" maxlength="10" required>
            <select id="gface" class="f" style="width:auto">${FACES.map((f) => `<option>${f}</option>`).join('')}</select>
            <label class="dim"><input type="checkbox" id="gs"> 비밀로 하기</label>
          </div>
          <textarea id="gt" placeholder="방명록을 남겨주세요 ^^" maxlength="300" required></textarea>
          <div style="text-align:right;margin-top:6px"><button class="btn primary">확인</button></div>
        </form>
        ${S.guest.length ? S.guest.map((g, i) => `
          <div class="gb">
            <div class="head"><span>No.${S.guest.length - i} <b>${esc(g.name)}</b></span><span>${esc(g.date)} <button class="x" data-del="${g.id}">삭제</button></span></div>
            <div class="body">
              <div class="face">${esc(g.face)}</div>
              <div class="text ${g.secret ? 'secret' : ''}">${g.secret ? '🔒 비밀글입니다. (홈피 주인만 볼 수 있어요)' : esc(g.text)}</div>
            </div>
          </div>`).join('') : '<div class="empty">첫 방명록의 주인공이 되어주세요!</div>'}`;

      $('#gface', c).selectedIndex = Math.floor(Math.random() * FACES.length);
      $('#gf', c).addEventListener('submit', (e) => {
        e.preventDefault();
        const d = new Date();
        S.guest.unshift({
          id: uid(), name: $('#gn', c).value.trim(), face: $('#gface', c).value,
          text: $('#gt', c).value.trim(), secret: $('#gs', c).checked,
          date: `${ymd(d)} ${pad(d.getHours())}:${pad(d.getMinutes())}`,
        });
        save(); go('guest'); toast('방명록 감사해요 ♡');
      });
      c.addEventListener('click', (e) => {
        const del = e.target.dataset.del;
        if (del && confirm('이 방명록을 지울까요?')) { S.guest = S.guest.filter((g) => g.id !== del); save(); go('guest'); }
      });
    },
  };

  /* 이미지를 줄여서 dataURL 로 (localStorage 용량 절약) */
  function shrink(file, max) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      const url = URL.createObjectURL(file);
      img.onload = () => {
        const k = Math.min(1, max / Math.max(img.width, img.height));
        const cv = document.createElement('canvas');
        cv.width = Math.round(img.width * k); cv.height = Math.round(img.height * k);
        cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
        URL.revokeObjectURL(url);
        resolve(cv.toDataURL('image/jpeg', 0.82));
      };
      img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('이미지를 읽을 수 없어요')); toast('이미지를 읽을 수 없어요'); };
      img.src = url;
    });
  }

  /* ───────── BGM: Web Audio 로 만든 8bit 자작곡 ───────── */
  const BGM = (() => {
    // [음(MIDI), 길이(8분음표 단위)]  0 = 쉼표
    const melody = [
      [72,1],[76,1],[79,2],[77,1],[76,1],[74,2], [72,1],[74,1],[76,1],[79,1],[77,4],
      [76,1],[77,1],[79,2],[81,1],[79,1],[77,2], [76,1],[74,1],[72,1],[74,1],[76,4],
      [72,1],[76,1],[79,2],[84,1],[83,1],[81,2], [79,1],[77,1],[76,1],[77,1],[79,4],
      [81,1],[79,1],[77,1],[76,1],[74,2],[71,2], [72,6],[0,2],
    ];
    const bass = [48, 45, 41, 43, 48, 45, 41, 43, 48, 52, 53, 55, 53, 50, 48, 48];
    const tempo = 0.19; // 8분음표 길이(초)
    let ctx, timer, playing = false, master;

    const hz = (n) => 440 * Math.pow(2, (n - 69) / 12);
    function note(type, n, t, dur, vol) {
      if (!n) return;
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.type = type; o.frequency.value = hz(n);
      g.gain.setValueAtTime(vol, t);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur * 0.95);
      o.connect(g).connect(master);
      o.start(t); o.stop(t + dur);
    }
    function schedule(start) {
      let t = start;
      for (const [n, l] of melody) { note('square', n, t, l * tempo, 0.06); t += l * tempo; }
      const loopLen = t - start;
      bass.forEach((n, i) => {
        const bt = start + i * (loopLen / bass.length);
        note('triangle', n, bt, loopLen / bass.length, 0.12);
      });
      return loopLen;
    }
    function loop(at) {
      const len = schedule(at);
      timer = setTimeout(() => loop(at + len), (at + len - ctx.currentTime - 0.3) * 1000);
    }
    return {
      toggle() {
        playing = !playing;
        if (playing) {
          ctx = new (window.AudioContext || window.webkitAudioContext)();
          master = ctx.createGain(); master.gain.value = 0.7; master.connect(ctx.destination);
          loop(ctx.currentTime + 0.05);
        } else {
          clearTimeout(timer); ctx.close(); ctx = null; // 예약된 음까지 한 번에 정리
        }
        return playing;
      },
    };
  })();

  $('#bgmBtn').addEventListener('click', () => {
    const on = BGM.toggle();
    $('#bgmBtn').textContent = on ? '❚❚' : '▶';
    $('.bgm').classList.toggle('playing', on);
  });

  $('#resetBtn').addEventListener('click', () => {
    if (!confirm('모든 기록(일기, 사진, 방명록)을 지우고 처음 상태로 돌릴까요?')) return;
    localStorage.removeItem(KEY);
    S = defaults(); save(); renderLeft(); go('home'); toast('초기화했어요');
  });

  renderLeft();
  go('home');
})();
