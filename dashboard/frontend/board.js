// Ready-orders board for a TV by the counter. Shows pickup numbers only.
{
  const POLL_MS = 3000;
  const $ = (id) => document.getElementById(id);
  let shownReady = null, audio = null, soundOn = false;

  function chime() {
    if (!soundOn || !audio) return;
    const t0 = audio.currentTime;
    [660, 880].forEach((f, i) => {
      const o = audio.createOscillator(), g = audio.createGain(), t = t0 + i * 0.22;
      o.frequency.value = f; g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.3, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.5);
      o.connect(g).connect(audio.destination); o.start(t); o.stop(t + 0.55);
    });
  }

  function list(el, items, fresh = new Set()) {
    el.innerHTML = items.length
      ? items.map((x) => `<span class="n ${fresh.has(x.no) ? "new" : ""}">${Number(x.no)}</span>`).join("")
      : `<span class="empty">—</span>`;
  }

  async function load() {
    try {
      const b = await Api.board();
      const ready = new Set(b.ready.map((x) => x.no));
      const fresh = new Set(shownReady ? [...ready].filter((n) => !shownReady.has(n)) : []);
      list($("l-prep"), b.preparing);
      list($("l-almost"), b.almost_ready);
      list($("l-ready"), b.ready, fresh);
      if (fresh.size) chime();
      shownReady = ready;
      $("status").textContent = "بيتحدّث تلقائياً";
      $("status").className = "";
    } catch {
      $("status").textContent = "ما في اتصال بالسيرفر، بنحاول مرة ثانية…";
      $("status").className = "offline";
    }
  }

  function tick() { $("clock").textContent = new Date().toLocaleTimeString("ar-JO", { hour: "2-digit", minute: "2-digit" }); }

  $("sound").addEventListener("click", () => {
    audio = audio || new (window.AudioContext || window.webkitAudioContext)();
    audio.resume(); soundOn = !soundOn;
    $("sound").textContent = soundOn ? "🔔 الصوت شغّال" : "🔔 شغّل الصوت";
    if (soundOn) chime();
  });

  tick(); setInterval(tick, 10000);
  load(); setInterval(load, POLL_MS);
}
