/* 미니룸 그림, 캐릭터, 8bit BGM — app.js 에서 window.ART 로 사용 */
window.ART = (() => {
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
  return { roomSVG, avatarSVG, SAYINGS, BGM };
})();
