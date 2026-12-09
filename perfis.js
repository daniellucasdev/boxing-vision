/* Perfis: 4 colunas alinhadas, mesma estrutura, um diferencial em evidência (o rótulo). */
(async function () {
  'use strict';
  const perfis = await (await fetch('data/perfis.json')).json();
  const METRICAS = [
    ['ataques_por_min', 'Ataques por minuto', 1],
    ['golpes_por_s_ataque', 'Golpes por segundo em ataque', 2],
    ['golpes_por_sequencia', 'Golpes por sequência', 2],
    ['pct_tempo_ataque', 'Tempo em ataque', 1, '%'],
    ['pct_tempo_defesa', 'Tempo em defesa', 1, '%'],
    ['pct_tempo_deslocamento', 'Tempo em deslocamento', 1, '%'],
    ['pct_tempo_pausa', 'Tempo em pausa', 1, '%'],
    ['n_ataque', 'Ataques por round', 1],
    ['n_defesa', 'Defesas por round', 1],
    ['n_deslocamento', 'Deslocamentos por round', 1],
    ['n_pausa', 'Pausas por round', 1],
    ['razao_trabalho_descanso', 'Razão trabalho / descanso', 2],
  ];
  const fmt = (v, d) => v == null ? '—' : Number(v).toLocaleString('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d });
  const ref = perfis[0].referencia || {};
  document.getElementById('ref').innerHTML = `
    <span>Referência: <b class="mono">${ref.n_rounds_base ?? '—'}</b> rounds · ${ref.sexo ?? ''} ${ref.categoria ?? ''}</span>
    <span>Fonte das anotações: <b>${perfis[0].fonte}</b></span>
    <span>Rótulos: regras com evidência · texto: Claude a partir do JSON</span>`;

  document.getElementById('grade').innerHTML = perfis.map((p) => {
    const m = p.medias || {}, pct = p.percentis || {};
    const rotulos = (p.rotulos || []).map((r) => {
      const ev = Object.entries(r.evidencia || {}).map(([k, v]) => `${k.replace(/_/g, ' ')} = ${typeof v === 'number' ? fmt(v, 1) : v}`).join(' · ');
      return `<span class="rotulo-chip">${r.rotulo}</span><div class="evidencia">${ev}</div>`;
    }).join('') || '<span class="rotulo-chip sem">sem rótulo</span><div class="evidencia">nenhuma regra disparou com os dados atuais</div>';
    const metricas = METRICAS.map(([k, nome, d, un]) => {
      const v = m[k], q = pct[k];
      const barra = q == null
        ? '<div class="p"><span></span><span>sem referência na base</span></div>'
        : `<div class="barra"><i style="width:${q}%"></i><b style="left:calc(${q}% - 1px)"></b></div><div class="p"><span>p0</span><span>percentil <b style="color:var(--fg)">${q}</b> de 100</span><span>p100</span></div>`;
      return `<div class="metrica"><span class="nome">${nome}</span><span class="valor">${fmt(v, d)}${un ? `<small>${un}</small>` : ''}</span>${barra}</div>`;
    }).join('');
    const rounds = (p.rounds || []).map((r) => {
      const x = r.metricas || {};
      return `<tr><td class="num">R${r.round}</td><td class="num">${fmt(x.ataques_por_min, 1)}</td><td class="num">${fmt(x.pct_tempo_ataque, 0)}%</td><td class="num">${fmt(x.pct_tempo_pausa, 0)}%</td><td class="num">${fmt(x.n_pausa, 0)}</td></tr>`;
    }).join('');
    const avisos = (p.rounds || []).reduce((s, r) => s + (r.avisos || []).length, 0);
    const fad = p.fadiga_r1_r3_pct;
    return `<article class="perfil">
      <div class="topo">
        <h3>${p.atleta}</h3>
        <div class="quem">${p.pais} · ${p.categoria} · ${(p.lutas || []).join(' · ')}</div>
        <div class="rotulos">${rotulos}</div>
      </div>
      <div class="metricas">${metricas}</div>
      <div class="rounds-t">
        <table><thead><tr><th>Round</th><th class="num">atak/min</th><th class="num">% atk</th><th class="num">% pausa</th><th class="num">pausas</th></tr></thead><tbody>${rounds}</tbody></table>
        <div class="nota small">Variação dos ataques/min do R1 ao R3: <b class="mono">${fad == null ? '—' : fmt(fad, 1) + '%'}</b> · ${avisos} aviso${avisos === 1 ? '' : 's'} de trecho sem ação marcada.</div>
      </div>
      ${p.relatorio_html ? `<details class="resumo"><summary>Relatório em texto</summary><div class="relatorio">${p.relatorio_html}</div></details>` : ''}
    </article>`;
  }).join('');
})().catch((e) => { document.getElementById('grade').innerHTML = '<div class="aviso">erro ao carregar: ' + e.message + '</div>'; });
