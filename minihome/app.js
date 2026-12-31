/* 나의 미니홈피
 * - claude.ai 아티팩트로 열면: 공유 저장소(db)를 사용. 주인만 꾸미고 글을 쓰고, 방문자는 구경.
 *   방명록·일촌평은 쓰기 권한이 있는 사람(초대된 친구)이 남길 수 있음.
 * - 파일로 직접 열면: 이 브라우저(localStorage)에만 저장되는 혼자 쓰기 모드.
 */
{
  const KEY = 'my-minihome-v1';
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  const pad = (n) => String(n).padStart(2, '0');
  const ymd = (d = new Date()) => `${d.getFullYear()}.${pad(d.getMonth() + 1)}.${pad(d.getDate())}`;
  const stamp = (d = new Date()) => `${ymd(d)} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  const isNew = (s) => s && s.slice(0, 10) === ymd();
  const { roomSVG, avatarSVG, SAYINGS, BGM } = window.ART;

  const MOODS = ['행복 ♡', '설렘 >_<', '평온 :)', '심심 -_-', '우울 ㅠㅠ', '피곤 zZ', '신남 ^0^'];
  const FACES = ['🐰', '🐻', '🐱', '🐶', '🐥', '🐸', '🐼', '🦊'];
  const SKINS = { sky: '#8fb4d9', pink: '#f2a7c3', mint: '#86cfae', night: '#6a6fb0' };
  const PROFILE_KEYS = ['title', 'nickname', 'info', 'intro', 'mood', 'skin', 'history', 'friends', 'avatar', 'photo', 'photoId'];

  /* ───────── 상태 ───────── */
  const defaults = () => ({
    title: '♡ 나의 작은 방에 놀러오세요 ♡',
    nickname: '하늘별',
    info: '(♀) 1999.03.21',
    intro: '오늘도 좋은 하루 ☆\n다녀가실 땐 방명록\n한 줄 남겨주세요~',
    mood: MOODS[0],
    skin: 'sky',
    photo: null, // 혼자 쓰기 모드: dataURL
    photoId: null, // 공유 모드: 업로드한 파일 id
    history: [{ y: '2026', t: '미니홈피 오픈 ★' }],
    friends: [],
    avatar: { x: 52, y: 84 },
    visits: { total: 0, today: 0, date: '' },
    diary: [], photos: [], guest: [], ilchon: [],
  });

  let S = defaults();
  const M = { mode: 'loading', owner: false, canWrite: false, db: null, assets: null };

  /* ───────── 저장 계층 ───────── */
  const saveLocal = () => {
    if (M.mode !== 'local') return;
    try { localStorage.setItem(KEY, JSON.stringify(S)); }
    catch { toast('저장 공간이 부족해요. 사진을 몇 장 지워주세요.'); }
  };
  const profileData = () => Object.fromEntries(PROFILE_KEYS.map((k) => [k, S[k] ?? null]));

  async function saveProfile() {
    if (M.mode === 'local') return saveLocal();
    if (M.mode !== 'db' || !M.owner) return;
    try { await M.db.doc('home/profile').set(profileData()); }
    catch (e) { toast('저장하지 못했어요: ' + (e?.message || e)); }
  }
  async function addItem(col, item) {
    item = { id: uid(), createdAt: Date.now(), ...item };
    if (M.mode === 'local') { S[col].unshift(item); saveLocal(); return true; }
    try { await M.db.doc(`${col}/${item.id}`).set(item); return true; }
    catch (e) { toast('남기지 못했어요 (쓰기 권한이 없을 수 있어요)'); return false; }
  }
  async function removeItem(col, id) {
    if (M.mode === 'local') { S[col] = S[col].filter((x) => x.id !== id); saveLocal(); return; }
    try { await M.db.doc(`${col}/${id}`).delete(); }
    catch { toast('지우지 못했어요'); }
  }
  const canEdit = () => M.mode === 'local' || (M.mode === 'db' && M.owner);
  const canPost = () => M.mode === 'local' || (M.mode === 'db' && (M.owner || M.canWrite));
  const imgSrc = (o) => (o.assetId ? '/_blob/' + encodeURIComponent(o.assetId) : o.src || '');

  /* 이미지 축소: 혼자 쓰기 모드는 dataURL, 공유 모드는 업로드 후 id */
  function shrinkCanvas(file, max) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      const url = URL.createObjectURL(file);
      img.onload = () => {
        const k = Math.min(1, max / Math.max(img.width, img.height));
        const cv = document.createElement('canvas');
        cv.width = Math.round(img.width * k); cv.height = Math.round(img.height * k);
        cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
        URL.revokeObjectURL(url);
        resolve(cv);
      };
      img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('이미지를 읽을 수 없어요')); };
      img.src = url;
    });
  }
  async function storeImage(file, max) {
    const cv = await shrinkCanvas(file, max);
    if (M.mode === 'local') return { src: cv.toDataURL('image/jpeg', 0.82) };
    if (!M.assets) throw new Error('사진을 올릴 권한이 없어요');
    const blob = await new Promise((r) => cv.toBlob(r, 'image/jpeg', 0.85));
    const res = await M.assets.upload(blob);
    return { assetId: res.id };
  }

  /* ───────── 작은 UI 도구 ───────── */
  function toast(msg) {
    const t = $('#toast');
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => t.classList.remove('show'), 2000);
  }
  // confirm/prompt 대신 쓰는 페이지 안 대화상자
  function ask(msg, { input = null, ok = '확인' } = {}) {
    return new Promise((resolve) => {
      const d = $('#dlg');
      $('#dlgMsg').textContent = msg;
      const inp = $('#dlgInput');
      inp.hidden = input === null;
      inp.value = input ?? '';
      $('#dlgOk').textContent = ok;
      d.hidden = false;
      (input === null ? $('#dlgOk') : inp).focus();
      const done = (v) => { d.hidden = true; $('#dlgOk').onclick = $('#dlgCancel').onclick = inp.onkeydown = null; resolve(v); };
      $('#dlgOk').onclick = () => done(input === null ? true : inp.value);
      $('#dlgCancel').onclick = () => done(input === null ? false : null);
      inp.onkeydown = (e) => { if (e.key === 'Enter') done(inp.value); if (e.key === 'Escape') done(null); };
    });
  }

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
    document.body.className = (S.skin === 'sky' ? '' : 'skin-' + S.skin) + (canEdit() ? ' can-edit' : '') + (M.mode === 'local' ? ' local' : '');
    $('#hpTitle').textContent = S.title;
    $('#hpTitle').title = canEdit() ? '클릭해서 제목 수정' : '';
    $('#today').textContent = S.visits.today || 0;
    $('#total').textContent = (S.visits.total || 0).toLocaleString();
    const src = S.photoId ? '/_blob/' + encodeURIComponent(S.photoId) : S.photo;
    $('#profilePhoto').innerHTML = src ? `<img src="${esc(src)}" alt="프로필 사진">` : defaultFace;
    $('#introText').textContent = S.intro;
    $('#nickText').textContent = S.nickname;
    $('#infoText').textContent = S.info;
    const mood = $('#moodSel');
    mood.innerHTML = [...new Set([S.mood, ...MOODS])].map((m) => `<option ${m === S.mood ? 'selected' : ''}>${esc(m)}</option>`).join('');
    mood.disabled = !canEdit();
    $('#historyList').innerHTML = S.history.map((h) => `<li>${esc(h.y)} · ${esc(h.t)}</li>`).join('');
    $('#waveSel').innerHTML = '<option value="">♣ 일촌 파도타기</option>' +
      S.friends.map((f) => `<option>${esc(f.name)} (${esc(f.rel)})</option>`).join('');
    const badge = $('#modeBadge');
    badge.textContent = { local: '혼자 쓰기 모드 · 이 브라우저에만 저장', loading: '불러오는 중…', db: M.owner ? '주인 모드 · 꾸미고 글 쓰기 가능' : (M.canWrite ? '방문 중 · 방명록을 남길 수 있어요' : '방문 중 · 구경만 할 수 있어요'), off: '로그인하면 홈피 내용을 볼 수 있어요' }[M.mode];
  }

  $('#moodSel').addEventListener('change', (e) => { S.mood = e.target.value; saveProfile(); toast('오늘의 기분: ' + S.mood); });
  $('#waveSel').addEventListener('change', (e) => {
    if (!e.target.value) return;
    toast(`🌊 ${e.target.value.split(' (')[0]}님 홈피로 파도타기~ (데모)`);
    e.target.value = '';
  });
  $('#hpTitle').addEventListener('click', async () => {
    if (!canEdit()) return;
    const v = await ask('홈피 제목을 입력하세요', { input: S.title });
    if (v !== null && v.trim()) { S.title = v.trim().slice(0, 40); saveProfile(); renderLeft(); }
  });

  /* ───────── 탭 ───────── */
  let current = 'home', currentOpts = {};
  $('#tabs').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-tab]');
    if (b) go(b.dataset.tab);
  });
  function go(tab, opts = {}) {
    current = tab; currentOpts = opts;
    $$('#tabs button').forEach((b) => b.classList.toggle('on', b.dataset.tab === tab));
    const old = $('#content');
    const c = old.cloneNode(false); // 이전 이벤트 리스너 정리
    old.replaceWith(c);
    PAGES[tab](c, opts);
  }
  // 다른 사람이 글을 남기면 화면 갱신 (입력 중이면 미뤘다가 나중에)
  let pending = false;
  function refresh() {
    renderLeft();
    const a = document.activeElement;
    if (a && $('#content').contains(a) && /INPUT|TEXTAREA|SELECT/.test(a.tagName) && a.value) { pending = true; return; }
    pending = false;
    const top = $('#content').scrollTop;
    go(current, currentOpts);
    $('#content').scrollTop = top;
  }
  document.addEventListener('focusout', () => setTimeout(() => {
    if (pending && !$('#content').contains(document.activeElement)) refresh();
  }, 0));

  /* ───────── 미니룸 ───────── */
  function mountRoom(box) {
    box.innerHTML = roomSVG + `<div class="avatar" id="avatar">${avatarSVG}</div><div class="speech" id="speech"></div><span class="hint">바닥을 클릭하면 이동해요</span>`;
    const av = $('#avatar', box), sp = $('#speech', box);
    const pos = { ...S.avatar };
    const place = () => { av.style.left = sp.style.left = pos.x + '%'; av.style.top = sp.style.top = pos.y + '%'; };
    place();
    const say = (msg) => { sp.textContent = msg; sp.style.opacity = 1; clearTimeout(say._t); say._t = setTimeout(() => (sp.style.opacity = 0), 2500); };
    const rand = () => SAYINGS[Math.floor(Math.random() * SAYINGS.length)];
    say(rand());
    $('#floor', box).style.cursor = 'pointer';
    box.addEventListener('click', (e) => {
      if (e.target.id !== 'floor') { say(rand()); return; }
      const r = box.getBoundingClientRect();
      pos.x = Math.max(4, Math.min(96, ((e.clientX - r.left) / r.width) * 100));
      pos.y = Math.max(66, Math.min(98, ((e.clientY - r.top) / r.height) * 100));
      av.classList.add('walk'); place();
      clearTimeout(mountRoom._t);
      mountRoom._t = setTimeout(() => {
        av.classList.remove('walk');
        if (canEdit()) { S.avatar = { ...pos }; saveProfile(); } // 주인이 옮긴 자리만 저장
      }, 900);
    });
  }

  const readOnlyNote = (what) => `<p class="dim ro-note">${what}</p>`;

  /* ───────── 페이지들 ───────── */
  const PAGES = {
    home(c) {
      const news = [
        ...S.diary.slice(0, 4).map((d) => ({ t: `[다이어리] ${d.text.split('\n')[0]}`, d: d.date })),
        ...S.guest.slice(0, 2).map((g) => ({ t: `[방명록] ${g.secret ? '비밀글입니다' : g.text}`, d: g.date })),
      ];
      c.innerHTML = `
        <div class="sec">
          <div class="sec-title">Updated news <small>${ymd()}</small></div>
          <div class="news">
            <ul>${news.length ? news.map((n) => `<li><span>${esc(n.t)}${isNew(n.d) ? '<i class="new">N</i>' : ''}</span><span class="dim">${esc((n.d || '').slice(5, 10))}</span></li>`).join('') : '<li class="dim">아직 새 소식이 없어요</li>'}</ul>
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
          ${canPost() ? `<form class="row" id="ilForm">
            <input type="text" id="ilName" placeholder="이름" style="width:80px" maxlength="10" required>
            <input type="text" id="ilText" class="grow" placeholder="일촌평을 남겨주세요" maxlength="60" required>
            <button class="btn primary">확인</button>
          </form>` : readOnlyNote('일촌평은 홈피 주인이 초대한 친구만 남길 수 있어요.')}
          <ul>${S.ilchon.length ? S.ilchon.map((i) => `<li>· ${esc(i.text)} <span class="who">(${esc(i.name)})</span> ${canEdit() ? `<button class="x" data-del="${esc(i.id)}" title="삭제">✕</button>` : ''}</li>`).join('') : '<li class="dim">첫 일촌평을 기다리는 중 ♡</li>'}</ul>
        </div>`;
      mountRoom($('#room', c));
      $('#ilForm', c)?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const ok = await addItem('ilchon', { name: $('#ilName', c).value.trim(), text: $('#ilText', c).value.trim() });
        if (ok) { $('#ilText', c).value = ''; refreshLocal(); }
      });
      c.addEventListener('click', async (e) => {
        const id = e.target.dataset.del;
        if (id && await ask('이 일촌평을 지울까요?', { ok: '지우기' })) { await removeItem('ilchon', id); refreshLocal(); }
      });
    },

    profile(c) {
      const lists = `
        <div class="sec">
          <div class="sec-title">히스토리</div>
          ${canEdit() ? `<form class="row" id="hf">
            <input type="text" id="hy" placeholder="연도" style="width:60px" maxlength="4" required>
            <input type="text" id="ht" class="grow" placeholder="있었던 일" maxlength="20" required>
            <button class="btn">추가</button>
          </form>` : ''}
          <ul style="padding-left:16px">${S.history.map((h, i) => `<li>${esc(h.y)} · ${esc(h.t)} ${canEdit() ? `<button class="x" data-h="${i}">✕</button>` : ''}</li>`).join('') || '<li class="dim">아직 없어요</li>'}</ul>
        </div>
        <div class="sec">
          <div class="sec-title">일촌</div>
          ${canEdit() ? `<form class="row" id="ff">
            <input type="text" id="fn" placeholder="일촌 이름" class="grow" maxlength="10" required>
            <input type="text" id="fr" placeholder="일촌명 (예: 단짝)" style="width:120px" maxlength="10" required>
            <button class="btn">일촌 맺기</button>
          </form>` : ''}
          <ul style="padding-left:16px">${S.friends.map((f, i) => `<li>${esc(f.name)} <span class="dim">(${esc(f.rel)})</span> ${canEdit() ? `<button class="x" data-f="${i}">✕</button>` : ''}</li>`).join('') || '<li class="dim">아직 일촌이 없어요</li>'}</ul>
        </div>`;

      if (!canEdit()) {
        c.innerHTML = `
          <div class="sec">
            <div class="sec-title">프로필</div>
            <div class="form-grid">
              <label>닉네임</label><div>${esc(S.nickname)}</div>
              <label>정보</label><div>${esc(S.info)}</div>
              <label>소개글</label><div style="white-space:pre-wrap">${esc(S.intro)}</div>
              <label>오늘 기분</label><div>${esc(S.mood)}</div>
            </div>
          </div>${lists}`;
        return;
      }

      const hasPhoto = S.photo || S.photoId;
      c.innerHTML = `
        <div class="sec">
          <div class="sec-title">프로필 수정</div>
          <form id="pf" class="form-grid">
            <label for="pfNick">닉네임</label><input type="text" id="pfNick" maxlength="12" value="${esc(S.nickname)}">
            <label for="pfInfo">정보</label><input type="text" id="pfInfo" maxlength="24" value="${esc(S.info)}">
            <label for="pfIntro">소개글</label><textarea id="pfIntro" rows="4" maxlength="150">${esc(S.intro)}</textarea>
            <label for="pfPhoto">프로필 사진</label>
            <div class="row"><input type="file" accept="image/*" id="pfPhoto" class="grow"> ${hasPhoto ? '<button type="button" class="btn" id="pfDel">기본으로</button>' : ''}</div>
            <label>스킨</label>
            <div class="skins">${Object.entries(SKINS).map(([k, v]) => `<button type="button" class="skin-chip ${S.skin === k ? 'on' : ''}" data-skin="${k}" style="background:${v}" title="${k}" aria-label="${k} 스킨"></button>`).join('')}</div>
            <span></span><div><button class="btn primary">저장</button></div>
          </form>
        </div>${lists}`;

      $('#pf', c).addEventListener('submit', (e) => {
        e.preventDefault();
        S.nickname = $('#pfNick', c).value.trim() || S.nickname;
        S.info = $('#pfInfo', c).value.trim();
        S.intro = $('#pfIntro', c).value;
        saveProfile(); renderLeft(); toast('프로필을 저장했어요 ♡');
      });
      $('#pfPhoto', c).addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;
        try {
          toast('사진 올리는 중…');
          const r = await storeImage(file, 360);
          S.photo = r.src || null; S.photoId = r.assetId || null;
          saveProfile(); renderLeft(); go('profile'); toast('프로필 사진 변경 완료!');
        } catch (err) { toast(err.message || '사진을 올리지 못했어요'); }
      });
      c.addEventListener('click', (e) => {
        const t = e.target;
        const upd = () => { saveProfile(); renderLeft(); go('profile'); };
        if (t.id === 'pfDel') { S.photo = S.photoId = null; upd(); }
        if (t.dataset.skin) { S.skin = t.dataset.skin; upd(); }
        if (t.dataset.h) { S.history = S.history.filter((_, i) => i !== +t.dataset.h); upd(); }
        if (t.dataset.f) { S.friends = S.friends.filter((_, i) => i !== +t.dataset.f); upd(); }
      });
      $('#hf', c).addEventListener('submit', (e) => {
        e.preventDefault();
        S.history = [{ y: $('#hy', c).value.trim(), t: $('#ht', c).value.trim() }, ...S.history].sort((a, b) => b.y.localeCompare(a.y));
        saveProfile(); renderLeft(); go('profile');
      });
      $('#ff', c).addEventListener('submit', (e) => {
        e.preventDefault();
        S.friends = [...S.friends, { name: $('#fn', c).value.trim(), rel: $('#fr', c).value.trim() }];
        saveProfile(); renderLeft(); go('profile'); toast('일촌을 맺었어요!');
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
            <span><button class="link" id="prevM" aria-label="이전 달">◀</button> ${y}.${pad(m + 1)} <button class="link" id="nextM" aria-label="다음 달">▶</button></span>
            <small>색칠된 날을 누르면 그날 일기로 이동</small>
          </div>
          <div class="calendar">${cal}</div>
        </div>
        ${canEdit() ? `<div class="sec">
          <div class="sec-title">오늘의 일기</div>
          <form id="df">
            <textarea id="dt" placeholder="오늘 하루는 어땠나요?" maxlength="1000" required></textarea>
            <div class="row" style="margin-top:6px;justify-content:flex-end">
              <span class="dim">기분</span>
              <select id="dm" class="f" style="width:auto">${MOODS.map((mo) => `<option ${mo === S.mood ? 'selected' : ''}>${esc(mo)}</option>`).join('')}</select>
              <button class="btn primary">등록</button>
            </div>
          </form>
        </div>` : ''}
        <div>${S.diary.length ? S.diary.map((d) => `
          <div class="diary-item" data-date="${esc(d.date.slice(0, 10))}">
            <div class="meta"><span>${esc(d.date)} · ${esc(d.mood)}</span>${canEdit() ? `<button class="x" data-del="${esc(d.id)}">삭제</button>` : ''}</div>
            <p>${esc(d.text)}</p>
          </div>`).join('') : '<div class="empty">아직 일기가 없어요 ✎</div>'}</div>`;

      $('#prevM', c).onclick = () => go('diary', { y: m === 0 ? y - 1 : y, m: (m + 11) % 12 });
      $('#nextM', c).onclick = () => go('diary', { y: m === 11 ? y + 1 : y, m: (m + 1) % 12 });
      $('#df', c)?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const ok = await addItem('diary', { date: stamp(), mood: $('#dm', c).value, text: $('#dt', c).value.trim() });
        if (ok) { $('#dt', c).value = ''; toast('일기를 저장했어요'); refreshLocal(); }
      });
      c.addEventListener('click', async (e) => {
        const del = e.target.dataset.del;
        if (del && await ask('이 일기를 지울까요?', { ok: '지우기' })) { await removeItem('diary', del); refreshLocal(); }
        const day = e.target.dataset.day;
        const el = day && $(`.diary-item[data-date="${day}"]`, c);
        if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash'); }
      });
    },

    photo(c) {
      c.innerHTML = `
        <div class="sec">
          <div class="sec-title">사진첩 <small>${S.photos.length}장</small></div>
          ${canEdit() ? `<form class="row" id="phf">
            <input type="file" id="phFile" accept="image/*" multiple>
            <input type="text" id="phCap" class="grow" placeholder="사진 제목 (선택)" maxlength="30">
            <button class="btn primary">올리기</button>
          </form>` : ''}
        </div>
        ${S.photos.length ? `<div class="album">${S.photos.map((p) => `
          <div class="photo-card">
            <img src="${esc(imgSrc(p))}" alt="${esc(p.caption)}" data-zoom="1" loading="lazy">
            <div class="cap"><span title="${esc(p.caption)}">${esc(p.caption || '제목 없음')}</span>${canEdit() ? `<button class="x" data-del="${esc(p.id)}" aria-label="사진 삭제">✕</button>` : ''}</div>
            <div class="dim">${esc(p.date)}</div>
          </div>`).join('')}</div>` : '<div class="empty">📷 아직 사진이 없어요</div>'}`;

      $('#phf', c)?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const files = [...$('#phFile', c).files];
        if (!files.length) { toast('사진을 골라주세요'); return; }
        const cap = $('#phCap', c).value.trim();
        let n = 0;
        for (const f of files) {
          try {
            toast(`올리는 중… (${n + 1}/${files.length})`);
            const r = await storeImage(f, 900);
            if (await addItem('photos', { ...r, caption: cap, date: ymd() })) n++;
          } catch (err) { toast(err.message || '사진을 올리지 못했어요'); }
        }
        if (n) { toast(`${n}장 업로드 완료!`); refreshLocal(); }
      });
      c.addEventListener('click', async (e) => {
        const del = e.target.dataset.del;
        if (del && await ask('이 사진을 지울까요?', { ok: '지우기' })) {
          const p = S.photos.find((x) => x.id === del);
          await removeItem('photos', del);
          if (p?.assetId && M.assets) M.assets.delete(p.assetId).catch(() => {});
          refreshLocal();
        }
        if (e.target.dataset.zoom) {
          const lb = document.createElement('div');
          lb.className = 'lightbox';
          const im = document.createElement('img');
          im.src = e.target.src; im.alt = '';
          lb.appendChild(im);
          lb.onclick = () => lb.remove();
          document.body.appendChild(lb);
        }
      });
    },

    guest(c) {
      c.innerHTML = `
        ${canPost() ? `<form class="guest-form" id="gf">
          <div class="row" style="margin-bottom:6px;flex-wrap:wrap">
            <input type="text" id="gn" placeholder="이름" style="width:100px" maxlength="10" required>
            <select id="gface" class="f" style="width:auto" aria-label="아이콘">${FACES.map((f) => `<option>${f}</option>`).join('')}</select>
            <label class="dim"><input type="checkbox" id="gs"> 비밀로 하기</label>
          </div>
          <textarea id="gt" placeholder="방명록을 남겨주세요 ^^" maxlength="300" required></textarea>
          <div style="text-align:right;margin-top:6px"><button class="btn primary">확인</button></div>
        </form>` : `<div class="guest-form">${readOnlyNote('방명록은 홈피 주인이 초대한 친구만 남길 수 있어요. 구경은 자유롭게 하세요 ♡')}</div>`}
        ${S.guest.length ? S.guest.map((g, i) => `
          <div class="gb">
            <div class="head"><span>No.${S.guest.length - i} <b>${esc(g.name)}</b></span><span>${esc(g.date)} ${canEdit() ? `<button class="x" data-del="${esc(g.id)}">삭제</button>` : ''}</span></div>
            <div class="body">
              <div class="face">${esc(g.face)}</div>
              <div class="text ${g.secret && !canEdit() ? 'secret' : ''}">${g.secret ? (canEdit() ? '🔒 ' + esc(g.text) : '🔒 비밀글입니다. (홈피 주인만 볼 수 있어요)') : esc(g.text)}</div>
            </div>
          </div>`).join('') : '<div class="empty">첫 방명록의 주인공이 되어주세요!</div>'}`;

      const face = $('#gface', c);
      if (face) face.selectedIndex = Math.floor(Math.random() * FACES.length);
      $('#gf', c)?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const ok = await addItem('guest', {
          name: $('#gn', c).value.trim(), face: $('#gface', c).value,
          text: $('#gt', c).value.trim(), secret: $('#gs', c).checked, date: stamp(),
        });
        if (ok) { $('#gt', c).value = ''; toast('방명록 감사해요 ♡'); refreshLocal(); }
      });
      c.addEventListener('click', async (e) => {
        const del = e.target.dataset.del;
        if (del && await ask('이 방명록을 지울까요?', { ok: '지우기' })) { await removeItem('guest', del); refreshLocal(); }
      });
    },
  };
  // 혼자 쓰기 모드는 즉시 다시 그림. 공유 모드는 db 구독이 알아서 다시 그림.
  const refreshLocal = () => { if (M.mode === 'local') refresh(); };

  /* ───────── BGM ───────── */
  $('#bgmBtn').addEventListener('click', () => {
    let on = false;
    try { on = BGM.toggle(); } catch { toast('이 브라우저에서는 소리를 낼 수 없어요'); }
    $('#bgmBtn').textContent = on ? '❚❚' : '▶';
    $('#bgmBtn').setAttribute('aria-label', on ? 'BGM 멈춤' : 'BGM 재생');
    $('.bgm').classList.toggle('playing', on);
  });

  $('#resetBtn').addEventListener('click', async () => {
    if (!await ask('이 브라우저에 저장된 기록(일기, 사진, 방명록)을 모두 지우고 처음 상태로 돌릴까요?', { ok: '초기화' })) return;
    try { localStorage.removeItem(KEY); } catch {}
    S = sampleLocal(); saveLocal(); refresh(); toast('초기화했어요');
  });

  /* ───────── 시작 ───────── */
  // 혼자 쓰기 모드에서만 쓰는 예시 내용
  function sampleLocal() {
    const s = defaults();
    s.visits = { total: 0, today: 0, date: '' };
    s.friends = [{ name: '구름빵', rel: '단짝' }, { name: '초코칩', rel: '동생' }];
    s.ilchon = [{ id: uid(), name: '구름빵', text: '홈피 오픈 축하해~ ♡' }];
    s.diary = [{ id: uid(), date: stamp(), mood: MOODS[2], text: '미니홈피를 열었다!\n방도 꾸미고 BGM도 골랐다.' }];
    s.guest = [{ id: uid(), name: '초코칩', face: '🐻', text: '일촌 신청하고 갑니다~ 방 너무 예쁘다!', secret: false, date: stamp() }];
    return s;
  }

  function startLocal() {
    M.mode = 'local';
    try { S = Object.assign(sampleLocal(), JSON.parse(localStorage.getItem(KEY) || 'null') || {}); } catch { S = sampleLocal(); }
    const today = ymd();
    if (S.visits.date !== today) S.visits = { ...S.visits, date: today, today: 0 };
    try {
      if (!sessionStorage.getItem(KEY + '-seen')) { S.visits.today++; S.visits.total++; sessionStorage.setItem(KEY + '-seen', '1'); }
    } catch {}
    saveLocal(); refresh();
  }

  async function startShared() {
    const timer = setTimeout(() => { if (M.mode === 'loading') { M.mode = 'off'; refresh(); } }, 15000);
    const [db, user] = await Promise.all([window.claude.use('db'), window.claude.use('user')]);
    clearTimeout(timer);
    if (!db) { M.mode = 'off'; refresh(); return; }
    M.db = db;
    M.owner = (await user?.isOwner?.()) ?? false;
    const cw = await user?.can?.('data.write');
    M.canWrite = M.owner || cw !== false; // null = 알 수 없음 → 일단 입력창을 보여주고 실패하면 안내
    M.assets = M.owner ? await window.claude.use('assets') : null;
    M.mode = 'db';
    refresh();

    const onErr = () => toast('일부 내용을 불러오지 못했어요');
    db.doc('home/profile').onSnapshot((snap) => {
      if (snap.exists) {
        const d = snap.data() || {};
        for (const k of PROFILE_KEYS) if (d[k] !== undefined && d[k] !== null) S[k] = d[k];
        if (!d.photoId) S.photoId = null;
      }
      refresh();
    }, onErr);
    for (const col of ['diary', 'photos', 'guest', 'ilchon']) {
      db.collection(col).orderBy('createdAt', 'desc').limit(300).onSnapshot((snap) => {
        S[col] = snap.docs.map((d) => ({ ...d.data(), id: d.id ?? d.data().id }));
        refresh();
      }, onErr);
    }
    let counted = false;
    db.doc('stats/visits').onSnapshot(async (snap) => {
      const v = snap.exists ? { ...snap.data() } : { total: 0, today: 0, date: '' };
      if (v.date !== ymd()) { v.today = 0; v.date = ymd(); }
      S.visits = v;
      renderLeft();
      // 방문자 수: 주인이 아닌, 쓰기 권한이 있는 방문자의 첫 방문(세션당 1회)만 셈
      if (counted || snap.metadata?.fromCache || M.owner || !M.canWrite) return;
      counted = true;
      let seen = false;
      try { seen = !!sessionStorage.getItem(KEY + '-seen'); sessionStorage.setItem(KEY + '-seen', '1'); } catch {}
      if (!seen) db.doc('stats/visits').set({ total: (v.total || 0) + 1, today: (v.today || 0) + 1, date: v.date }).catch(() => {});
    }, () => {});
  }

  renderLeft();
  go('home');
  if (window.claude?.use) startShared().catch(() => { M.mode = 'off'; refresh(); });
  else startLocal();
}
