/* Replay por pose: esqueleto dos dois cantos + timeline de estados e golpes. Sem vídeo, sem backend. */
(async function () {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const CANTOS = ['Vermelho', 'Azul'];
  const COR = { Vermelho: '#ff4d61', Azul: '#3ab4ff' };
  const EST_COR = { ataque: '#ffb020', defesa: '#a98bff', deslocamento: '#2dd4bf', pausa: '#7a86a3' };
  const EST_ROT = { ataque: 'ataque', defesa: 'defesa', deslocamento: 'deslocamento', pausa: 'pausa' };
  // COCO-17: 0 nariz · 1 olho E · 2 olho D · 3 orelha E · 4 orelha D · 5/6 ombro · 7/8 cotovelo · 9/10 punho · 11/12 quadril · 13/14 joelho · 15/16 tornozelo
  const ESQ = [[5, 6], [5, 7], [7, 9], [6, 8], [8, 10], [5, 11], [6, 12], [11, 12], [11, 13], [13, 15], [12, 14], [14, 16], [0, 1], [0, 2], [1, 3], [2, 4]];
  const TRONCO = new Set(['5,6', '5,11', '6,12', '11,12']);
  const BRACO_L = new Set(['5,7', '7,9']), BRACO_R = new Set(['6,8', '8,10']);
  const ROUND_S = 180;

  const lutas = await (await fetch('data/lutas.json')).json();
  let li = 0, ri = 0;
  let dados = null, n = 0, fpsA = 12, t = 0, tocando = false, vel = 1, ultimoTs = null, eventoAtual = -1;
  let evRound = [];
  const segRound = { Vermelho: [], Azul: [] };

  // ---------- canvas com DPR ----------
  const cv = $('#cena'), cx = cv.getContext('2d');
  const tl = $('#timeline'), tx = tl.getContext('2d');
  // vídeo do round (transmissão original, só o round, sem áudio). Quando existe, é o relógio-mestre.
  const vid = $('#video');
  let videoOk = false;
  function ajustar(cvv, cxx) {
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = cvv.clientWidth, h = cvv.clientHeight;
    if (cvv.width !== Math.round(w * dpr) || cvv.height !== Math.round(h * dpr)) { cvv.width = Math.round(w * dpr); cvv.height = Math.round(h * dpr); }
    cxx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return [w, h];
  }

  // ---------- dados ----------
  function kp(a, c, k) { const i = ((a * 2 + c) * 17 + k) * 2; return [dados[i], dados[i + 1]]; }
  function poseOk(a, c) { return dados[((a * 2 + c) * 17) * 2] >= 0; }

  // Cada trecho de estado vai da sua marca até a próxima (em segundos do round); 'fim' fecha o último.
  function segmentos2(marcas, ini, dur) {
    const out = []; let anterior = null;  // anterior = [tLocalIni, estado]
    for (const [tm, est] of marcas) {
      if (tm < ini) { anterior = est === 'fim' ? null : [0, est]; continue; }
      if (tm >= ini + dur) break;
      if (anterior) out.push([anterior[0], tm - ini, anterior[1]]);
      anterior = est === 'fim' ? null : [tm - ini, est];
    }
    if (anterior) out.push([anterior[0], dur, anterior[1]]);
    if (out.length && out[0][0] < 0.1) out[0][0] = 0;   // primeira marca colada no gongo
    return out.filter((s) => s[1] > s[0]);
  }
  function estadoEm(segs, tl_) { for (const [a, b, e] of segs) if (tl_ >= a && tl_ < b) return e; return null; }

  function bracoNoAr(c, tl_) {
    // braço que deu golpe nos últimos 0,35 s (procura do fim pra frente: os eventos são cronológicos)
    for (let i = evRound.length - 1; i >= 0; i--) {
      const e = evRound[i];
      const te = e.t - lutas[li].rounds[ri].inicio_s;
      if (te > tl_) continue;
      if (tl_ - te > 0.35) break;
      if (e.canto === CANTOS[c]) return e.mao;
    }
    return null;
  }

  // ---------- carregamento ----------
  function tocar() {
    if (t >= n - 1) t = 0;
    tocando = true; $('#btnPlay').textContent = '❚❚';
    if (videoOk) { vid.playbackRate = vel; vid.play().catch(() => {}); }
  }
  function pausar() { tocando = false; $('#btnPlay').textContent = '▶'; vid.pause(); }

  async function carregar() {
    const L = lutas[li], R = L.rounds[ri];
    $('#carregando').hidden = false; pausar();
    videoOk = false;
    if (R.video) { vid.src = R.video; } else { vid.removeAttribute('src'); }
    vid.load();
    const buf = await (await fetch(`data/${L.nome}/r${R.round}.bin`)).arrayBuffer();
    dados = new Int16Array(buf); n = R.amostras; fpsA = R.fps_amostra; t = 0; eventoAtual = -1;
    evRound = L.eventos.filter((e) => e.t >= R.inicio_s && e.t < R.inicio_s + ROUND_S);
    for (const c of CANTOS) segRound[c] = segmentos2(L.estados[c], R.inicio_s, ROUND_S);
    $('#hudRound').textContent = 'R' + R.round;
    $('#selRound').querySelectorAll('.btn').forEach((b) => b.classList.toggle('ativo', +b.dataset.r === ri));
    renderCartoes(); renderLista(); $('#carregando').hidden = true; quadro();
  }

  const fmtT = (s) => { s = Math.max(0, s); const m = Math.floor(s / 60), ss = Math.floor(s % 60); return `${m}:${String(ss).padStart(2, '0')}`; };
  const fmtT1 = (s) => { const m = Math.floor(s / 60), ss = (s % 60).toFixed(1).padStart(4, '0'); return `${m}:${ss}`; };
  const fmtN = (v, d = 1) => v == null ? '—' : v.toLocaleString('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d });

  function renderCartoes() {
    const L = lutas[li], R = L.rounds[ri];
    CANTOS.forEach((c, i) => {
      const el = $(i === 0 ? '#cartaoV' : '#cartaoA');
      const ev = evRound.filter((e) => e.canto === c);
      const L_ = ev.filter((e) => e.mao === 'L').length, R_ = ev.length - L_;
      const segs = segRound[c];
      const tempos = { ataque: 0, defesa: 0, deslocamento: 0, pausa: 0 };
      let medido = 0; segs.forEach((s) => { tempos[s[2]] += s[1] - s[0]; medido += s[1] - s[0]; });
      const porMin = ev.length / (ROUND_S / 60);
      const slots = L.slots[i];
      el.innerHTML = `
        <span class="faixa"></span>
        <div class="quem"><b>${L.cantos[c].nome}</b><span>canto ${c} · ${L.titulo}</span></div>
        <div class="numeros">
          <div><div class="v">${ev.length}</div><div class="k">golpes no round</div></div>
          <div><div class="v">${L_}<span class="muted">/</span>${R_}</div><div class="k">esquerda / direita</div></div>
          <div><div class="v">${fmtN(porMin, 1)}</div><div class="k">golpes por minuto</div></div>
        </div>
        <div class="barra-estados">${Object.keys(tempos).map((k) => `<i style="width:${(tempos[k] / Math.max(medido, 0.01)) * 100}%;background:${EST_COR[k]}"></i>`).join('')}</div>
        <div class="t-estados">${Object.keys(tempos).map((k) => `<span><i class="sw ${k}"></i>${fmtN(tempos[k], 0)} s</span>`).join('')}
          <span class="dim">· pose presente ${fmtN(R.pose_presente_pct[i], 0)}%</span></div>
        <div class="nota small">Na luta inteira: ${slots.golpes_total} golpes (${slots.golpes_L} E / ${slots.golpes_R} D), cobertura ${slots.cobertura_pct}% dos quadros.</div>`;
    });
    $('#nEventos').textContent = `${evRound.length} golpes`;
  }

  function renderLista() {
    const R = lutas[li].rounds[ri];
    const ul = $('#listaEventos'); ul.innerHTML = '';
    evRound.forEach((e, i) => {
      const li_ = document.createElement('li');
      li_.dataset.i = i;
      li_.innerHTML = `<span class="t">${fmtT1(e.t - R.inicio_s)}</span><span class="dot" style="background:${COR[e.canto]}"></span>
        <span>${e.canto === 'Vermelho' ? 'Vermelho' : 'Azul'}${e.tipo ? ' · ' + e.tipo : ''}</span><span class="mao">${e.mao === 'L' ? 'E' : 'D'}</span>`;
      li_.addEventListener('click', () => { irPara(e.t - R.inicio_s - 0.6); });
      ul.appendChild(li_);
    });
  }

  function marcarAtual() {
    const R = lutas[li].rounds[ri]; const tl_ = t / fpsA;
    let idx = -1; for (let i = 0; i < evRound.length; i++) { if (evRound[i].t - R.inicio_s <= tl_) idx = i; else break; }
    if (idx === eventoAtual) return;
    eventoAtual = idx;
    const ul = $('#listaEventos');
    ul.querySelectorAll('li.atual').forEach((x) => x.classList.remove('atual'));
    if (idx >= 0) { const li_ = ul.querySelector(`li[data-i="${idx}"]`); if (li_) { li_.classList.add('atual'); ul.scrollTop = li_.offsetTop - ul.clientHeight / 2; } }
  }

  function irPara(amostra) {
    t = Math.max(0, Math.min(n - 1, amostra * fpsA)); quadro();
    if (videoOk) vid.currentTime = Math.min(t / fpsA, Math.max(0, (vid.duration || ROUND_S) - 0.05));
  }
  vid.addEventListener('canplay', () => {
    if (videoOk) return;                       // canplay também dispara depois de cada seek: só a 1ª vez inicializa
    videoOk = true; vid.playbackRate = vel;
    vid.currentTime = Math.min(t / fpsA, Math.max(0, (vid.duration || ROUND_S) - 0.05));
    if (tocando) vid.play().catch(() => {});
    quadro();
  });
  vid.addEventListener('error', () => { videoOk = false; quadro(); });
  vid.addEventListener('ended', () => { if (tocando) { t = n - 1; pausar(); quadro(); } });

  // ---------- desenho ----------
  function quadro() {
    const [W, H] = ajustar(cv, cx);
    cx.clearRect(0, 0, W, H);
    if (!videoOk) {
      // sem vídeo: piso do ringue estilizado, leve grade em perspectiva, só pra dar chão
      cx.strokeStyle = 'rgba(150,175,230,.06)'; cx.lineWidth = 1;
      for (let i = 1; i < 6; i++) { const y = H * 0.5 + (H * 0.5) * (i / 6) ** 1.6; cx.beginPath(); cx.moveTo(0, y); cx.lineTo(W, y); cx.stroke(); }
      cx.strokeStyle = 'rgba(150,175,230,.09)'; cx.beginPath(); cx.ellipse(W / 2, H * 0.78, W * 0.42, H * 0.17, 0, 0, Math.PI * 2); cx.stroke();
    }

    const a = Math.min(n - 1, Math.floor(t));
    const tl_ = t / fpsA;
    const semPose = [];
    for (let c = 0; c < 2; c++) {
      if (!poseOk(a, c)) { semPose.push(CANTOS[c]); continue; }
      const cor = COR[CANTOS[c]];
      const braco = bracoNoAr(c, tl_);
      const P = (k) => { const [x, y] = kp(a, c, k); return [x / 1000 * W, y / 1000 * H]; };
      const glow = braco ? 18 : 0;
      for (const [i, j] of ESQ) {
        const [x1, y1] = P(i), [x2, y2] = P(j);
        if (kp(a, c, i)[0] < 0 || kp(a, c, j)[0] < 0) continue;
        const chave = `${i},${j}`;
        const noBraco = braco === 'L' ? BRACO_L.has(chave) : braco === 'R' ? BRACO_R.has(chave) : false;
        cx.lineWidth = TRONCO.has(chave) ? 5 : 3.5;
        cx.strokeStyle = cor; cx.lineCap = 'round';
        cx.shadowBlur = noBraco ? glow : 0; cx.shadowColor = cor;
        cx.globalAlpha = noBraco ? 1 : 0.92;
        cx.beginPath(); cx.moveTo(x1, y1); cx.lineTo(x2, y2); cx.stroke();
        cx.shadowBlur = 0;
      }
      cx.globalAlpha = 1;
      for (let k = 0; k < 17; k++) {
        const [x, y] = kp(a, c, k); if (x < 0) continue;
        cx.fillStyle = cor; cx.beginPath(); cx.arc(x / 1000 * W, y / 1000 * H, k === 0 ? 6 : 3.2, 0, Math.PI * 2); cx.fill();
      }
      // rótulo com o nome do canto sobre a cabeça
      const [hx, hy] = P(0);
      const nome = lutas[li].cantos[CANTOS[c]].nome.split(' ').slice(-1)[0];
      cx.font = '600 12px "SF Mono", ui-monospace, Menlo, monospace'; cx.textAlign = 'center';
      cx.fillStyle = 'rgba(5,8,15,.7)'; const wTxt = cx.measureText(nome).width + 14;
      cx.beginPath(); cx.roundRect(hx - wTxt / 2, hy - 32, wTxt, 20, 5); cx.fill();
      cx.fillStyle = cor; cx.fillText(nome, hx, hy - 18);
    }
    $('#semPose').hidden = semPose.length === 0;
    $('#semPose').textContent = 'sem pose · ' + semPose.join(' · ');
    // HUD
    $('#relogio').textContent = fmtT(ROUND_S - tl_);
    $('#tlTempo').textContent = `${fmtT(tl_)} / 3:00`;
    const agora = $('#estadosAgora');
    agora.innerHTML = CANTOS.map((c) => { const e = estadoEm(segRound[c], tl_); return `<span class="chip"><i class="sw vermelho" style="background:${COR[c]};border-radius:50%"></i>${c === 'Vermelho' ? 'Vermelho' : 'Azul'}: <b style="color:${e ? EST_COR[e] : 'var(--dim)'}">${e ? EST_ROT[e] : 'sem marcação'}</b></span>`; }).join('');
    desenharTimeline(tl_);
    marcarAtual();
  }

  function desenharTimeline(tl_) {
    const [W, H] = ajustar(tl, tx);
    tx.clearRect(0, 0, W, H);
    const padL = 0, w = W - padL;
    const X = (s) => padL + (s / ROUND_S) * w;
    const faixa = 26, folga = 6;
    CANTOS.forEach((c, i) => {
      const y0 = folga + i * (faixa + 18 + folga);
      tx.fillStyle = '#0d1524'; tx.beginPath(); tx.roundRect(padL, y0, w, faixa, 4); tx.fill();
      for (const [a, b, e] of segRound[c]) {
        tx.fillStyle = EST_COR[e]; tx.beginPath(); tx.roundRect(X(a), y0, Math.max(1, X(b) - X(a)), faixa, 2); tx.fill();
      }
      // golpes: traços abaixo da faixa, cor do canto
      const yT = y0 + faixa + 3;
      tx.fillStyle = COR[c];
      for (const e of evRound) { if (e.canto !== c) continue; const x = X(e.t - lutas[li].rounds[ri].inicio_s); tx.fillRect(x - 0.75, yT, e.tipo ? 3 : 1.5, e.tipo ? 11 : 8); }
      // rótulo da faixa sobre um fundo escuro (as faixas coloridas passam por baixo)
      tx.font = '600 10px "SF Mono", ui-monospace, Menlo, monospace'; tx.textAlign = 'left';
      const rot = c === 'Vermelho' ? 'VERMELHO' : 'AZUL';
      tx.fillStyle = 'rgba(5,8,15,.85)'; tx.beginPath(); tx.roundRect(padL + 4, y0 + 7, tx.measureText(rot).width + 10, 13, 3); tx.fill();
      tx.fillStyle = COR[c]; tx.fillText(rot, padL + 9, y0 + 17);
    });
    // régua
    tx.fillStyle = 'rgba(132,144,171,.7)'; tx.font = '10px "SF Mono", ui-monospace, Menlo, monospace'; tx.textAlign = 'center';
    for (let s = 0; s <= ROUND_S; s += 30) { tx.fillText(fmtT(s), X(s), H - 2); }
    // cabeça de leitura
    tx.fillStyle = '#f1f5fc'; tx.fillRect(X(tl_) - 1, 0, 2, H - 14);
  }

  // ---------- loop ----------
  // O relógio do replay é sempre este (rAF); o vídeo é escravizado: corrigido só quando diverge
  // mais de 0,35 s, no máximo a cada 500 ms e nunca no meio de um seek. Num navegador normal a
  // divergência fica em ~0; se o decoder travar, o replay segue e o vídeo é puxado de volta depois.
  let ultimaCorrecao = 0;
  function laco(ts) {
    if (tocando) {
      if (ultimoTs != null) t += ((ts - ultimoTs) / 1000) * fpsA * vel;
      if (t >= n - 1) { t = n - 1; pausar(); }
      if (videoOk && !vid.seeking && ts - ultimaCorrecao > 500 && Math.abs(vid.currentTime - t / fpsA) > 0.35) {
        vid.currentTime = Math.min(t / fpsA, Math.max(0, (vid.duration || ROUND_S) - 0.05));
        ultimaCorrecao = ts;
      }
      quadro();
    }
    ultimoTs = ts; requestAnimationFrame(laco);
  }

  // ---------- controles ----------
  $('#btnPlay').addEventListener('click', () => { if (tocando) pausar(); else tocar(); });
  $('#btnVoltar').addEventListener('click', () => irPara(t / fpsA - 5));
  $('#selVel').addEventListener('click', (ev) => { const b = ev.target.closest('.btn'); if (!b) return; vel = +b.dataset.v; vid.playbackRate = vel; $('#selVel').querySelectorAll('.btn').forEach((x) => x.classList.toggle('ativo', x === b)); });
  $('#selRound').addEventListener('click', (ev) => { const b = ev.target.closest('.btn'); if (!b) return; ri = +b.dataset.r; carregar(); });
  $('#selLuta').addEventListener('change', (ev) => { li = +ev.target.value; ri = 0; carregar(); });
  const arrastar = (evv) => { const r = tl.getBoundingClientRect(); const x = Math.max(0, Math.min(1, (evv.clientX - r.left) / r.width)); irPara(x * ROUND_S); };
  let arrastando = false;
  tl.addEventListener('pointerdown', (evv) => { arrastando = true; tl.setPointerCapture(evv.pointerId); arrastar(evv); });
  tl.addEventListener('pointermove', (evv) => { if (arrastando) arrastar(evv); });
  tl.addEventListener('pointerup', () => { arrastando = false; });
  window.addEventListener('keydown', (ev) => {
    if (ev.target.tagName === 'SELECT' || ev.target.tagName === 'INPUT') return;
    if (ev.code === 'Space') { ev.preventDefault(); $('#btnPlay').click(); }
    else if (ev.key === 'ArrowLeft') irPara(t / fpsA - 2);
    else if (ev.key === 'ArrowRight') irPara(t / fpsA + 2);
    else if (['1', '2', '3'].includes(ev.key)) { ri = +ev.key - 1; carregar(); }
  });
  window.addEventListener('resize', () => quadro());

  // ---------- início ----------
  const sel = $('#selLuta');
  lutas.forEach((L, i) => { const o = document.createElement('option'); o.value = i; o.textContent = `${L.evento} · ${L.titulo} — ${L.cantos.Vermelho.nome} × ${L.cantos.Azul.nome}`; sel.appendChild(o); });
  await carregar();
  requestAnimationFrame(laco);
})().catch((e) => { document.getElementById('carregando').textContent = 'erro ao carregar: ' + e.message; });
