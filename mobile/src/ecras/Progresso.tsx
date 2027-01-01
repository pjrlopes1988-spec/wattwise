/** Progresso (D-089): o que o atleta fez — forma real, semanas, curva de potência, recordes, zonas e bem-estar —
 *  e, no fim, a condição prevista pelo plano (gráfico 1 da spec 8.4). Só mostra; os cálculos são do motor. */
import React, { useEffect, useState } from 'react';
import { Pressable, ScrollView, useWindowDimensions, View } from 'react-native';
import Svg, { Circle, Line, Polyline, Rect } from 'react-native-svg';

import { api, ComCache, Faixa, Plano, Progresso as ProgressoJ, ResumoMensal, ROT_RESULTADO, Tendencia } from '../api';
import { Cartao, EtiquetaSecao, Esqueleto, Heroi, T } from '../componentes/base';
import { cor, coresZonas, letra } from '../tema';

const ROXO = '#A855F7';
const FAIXAS: Record<Faixa, [string, string, string]> = {   // nome, cor, explicação
  transicao: ['Muito fresco', '#60A5FA', 'Descansaste muito: a condição começa a descer.'],
  fresco: ['Fresco', '#34D399', 'Pronto para um treino duro ou uma prova.'],
  neutra: ['Equilibrado', cor.lima, 'Treino e descanso em equilíbrio.'],
  otima: ['A construir', '#FBBF24', 'Cansaço produtivo: é assim que a condição sobe.'],
  risco: ['Muito cansaço acumulado', '#F87171', 'Muita carga seguida: confirma com as tuas sensações e dá prioridade à recuperação.'],
  a_calibrar: ['A calibrar', cor.heroiMuted, 'Com mais semanas de voltas, a frescura fica fiável.'],
};
const NOMES_ZONAS = ['Recuperação', 'Resistência', 'Tempo', 'Limiar', 'VO2máx', 'Anaeróbio', 'Neuromuscular'];

const num = (x: number, casas = 0) => x.toFixed(casas).replace('.', ',');
function duracao(s: number) { return s < 60 ? `${s} s` : s < 3600 ? `${s / 60} min` : `${s / 3600} h`; }
function horas(h: number) { const m = Math.round(h * 60); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, '0')}`; }
function dataCurta(iso: string) { const [, m, d] = iso.split('-'); return `${Number(d)}/${Number(m)}`; }

/** Linha de uma série num quadro L×A (escala comum dada). */
function pontos(vals: number[], L: number, A: number, mn: number, mx: number) {
  const n = Math.max(1, vals.length - 1);
  return vals.map((v, i) => `${((i / n) * (L - 8) + 4).toFixed(1)},${(A - 6 - ((v - mn) / (mx - mn || 1)) * (A - 14)).toFixed(1)}`).join(' ');
}

export function Progresso({ atleta }: { atleta: number }) {
  const [g, setG] = useState<ComCache<ProgressoJ> | null>(null);
  const [p, setP] = useState<ComCache<Plano> | null>(null);
  const [erro, setErro] = useState(false);
  const { width } = useWindowDimensions();
  useEffect(() => {
    api.progressoComCache(atleta).then(setG).catch(() => setErro(true));
    api.planoComCache(atleta).then(setP).catch(() => {});
  }, [atleta]);
  if (!g) return erro
    ? <View style={{ padding: 20 }}><Cartao><T>Não foi possível carregar o progresso. Tenta de novo daqui a pouco.</T></Cartao></View>
    : <View style={{ padding: 20, gap: 14 }}><Esqueleto altura={44} /><Esqueleto altura={240} escuro /><Esqueleto altura={180} /></View>;

  const d = g.dados;
  const L = Math.min(width, 760) - 40 - 36;   // largura útil dentro do herói
  const semVoltas = d.semanas.every((s) => s.voltas === 0) && !d.forma.agora;

  return (
    <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 16, gap: 14 }}>
      <T estilo={{ fontFamily: letra.titulo, fontSize: 22, minHeight: 44, textAlignVertical: 'bottom' }}>Progresso</T>
      {g.offline ? <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>Sem ligação: estes são os últimos dados guardados.</T> : null}
      {semVoltas ? (
        <Cartao><T estilo={{ fontFamily: letra.negrito }}>Ainda não há voltas</T>
          <T estilo={{ color: cor.tinta2, lineHeight: 20 }}>Liga o Intervals.icu no Perfil ou carrega um ficheiro FIT. Depois das primeiras voltas aparecem aqui a tua forma, as semanas, os recordes e as zonas.</T>
        </Cartao>
      ) : null}
      {!semVoltas ? <ResumoDoMes atleta={atleta} pesoKg={d.peso_kg} /> : null}
      <Forma d={d} L={L} />
      <Semanas d={d} L={L + 8} />
      <Cumprimento d={d} L={L + 8} />
      <Recordes d={d} />
      <Curva d={d} />
      <Zonas d={d} />
      <BemEstar d={d} />
      <View style={{ flexDirection: 'row', gap: 10 }}>
        <Cartao estilo={{ flex: 1 }}><EtiquetaSecao>FTP</EtiquetaSecao>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 20 }}>{d.ftp ? `${Math.round(d.ftp)} W` : '—'}</T>
          <T estilo={{ fontSize: 11.5, color: cor.tinta3 }}>{d.ftp ? `${num(d.ftp / d.peso_kg, 1)} W/kg` : 'por definir'}</T></Cartao>
        <Cartao estilo={{ flex: 1 }}><EtiquetaSecao>eFTP DOS TREINOS</EtiquetaSecao>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 20 }}>{d.eftp ? `${d.eftp} W` : '—'}</T>
          <T estilo={{ fontSize: 11.5, color: cor.tinta3 }}>{d.eftp ? `${num(d.eftp / d.peso_kg, 1)} W/kg, pelos teus esforços` : 'a calibrar'}</T>
          {d.eftp_faixa ? <T estilo={{ fontSize: 11.5, color: cor.tinta3 }}>entre {d.eftp_faixa[0]} e {d.eftp_faixa[1]} W</T> : null}</Cartao>
      </View>
      {p ? <PlanoPrevisto p={p.dados} L={L + 8} /> : null}
    </ScrollView>
  );
}

// ------------------------------------------------------------ forma real
function Forma({ d, L }: { d: ProgressoJ; L: number }) {
  const a = d.forma.agora;
  if (!a) return null;
  const dias = d.forma.dias;
  const A = 130;
  const mx = Math.max(10, ...dias.map((x) => Math.max(x.condicao, x.fadiga)));
  const mn = Math.max(0, Math.min(...dias.map((x) => Math.min(x.condicao, x.fadiga))) - 5);
  const [nome, c, expl] = FAIXAS[a.faixa];
  const fr = Number(num(a.condicao)) - Number(num(a.fadiga));   // condição − fadiga, tal como aparecem

  const subida = dias.length > 7 ? a.condicao - dias[dias.length - 8].condicao : null;
  return (
    <Heroi>
      <EtiquetaSecao claro>A TUA FORMA HOJE</EtiquetaSecao>
      <View style={{ flexDirection: 'row', gap: 18, flexWrap: 'wrap' }}>
        <Numero rotulo="Condição" valor={num(a.condicao)} cor={cor.lima}
          nota={subida === null ? undefined : `${subida >= 0 ? '+' : ''}${num(subida, 1)} em 7 dias`} />
        <Numero rotulo="Fadiga" valor={num(a.fadiga)} cor={ROXO} />
        <Numero rotulo="Frescura" valor={`${fr >= 0 ? '+' : ''}${fr}`} cor={c} nota={nome} />
      </View>
      <Svg width={L} height={A} accessibilityLabel={`Condição e fadiga nos últimos ${dias.length} dias`}>
        {[0.25, 0.5, 0.75].map((f) => <Line key={f} x1={0} x2={L} y1={A * f} y2={A * f} stroke={cor.heroiLinha} />)}
        <Polyline points={pontos(dias.map((x) => x.fadiga), L, A, mn, mx)} fill="none" stroke={ROXO} strokeWidth={1.8} opacity={0.85} />
        <Polyline points={pontos(dias.map((x) => x.condicao), L, A, mn, mx)} fill="none" stroke={cor.lima} strokeWidth={2.8} />
      </Svg>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
        <T estilo={{ fontSize: 11.5, color: cor.heroiMuted }}>{dataCurta(dias[0].data)}</T>
        <T estilo={{ fontSize: 11.5, color: cor.heroiMuted }}>hoje</T>
      </View>
      <T estilo={{ fontSize: 13, color: cor.heroiSuave, lineHeight: 19 }}>
        <T estilo={{ color: c, fontFamily: letra.negrito, fontSize: 13 }}>{nome}. </T>{expl} A condição (verde) é o que construíste nas
        últimas 6 semanas; a fadiga (roxo), o cansaço dos últimos 7 dias; a frescura é a diferença entre as duas. São estimativas a partir da carga dos treinos: orientam, mas as tuas sensações contam.
        {' '}Corrida e ginásio (do Intervals) contam só na fadiga: cansam, mas não fazem subir a condição de ciclismo.
      </T>
      {d.incerteza_condicao_pct ? (
        <T estilo={{ fontSize: 12.5, color: cor.heroiSuave, lineHeight: 18 }}>
          ≈ A tua condição está entre {num(a.condicao * (1 - d.incerteza_condicao_pct / 100))} e {num(a.condicao * (1 + d.incerteza_condicao_pct / 100))}:
          parte da carga das últimas semanas é aproximada (FTP estimado ou antigo, voltas só com FC ou só pela sensação).
          Um teste de FTP torna-a mais certa.
        </T>
      ) : null}
    </Heroi>
  );
}

function Numero({ rotulo, valor, cor: c, nota }: { rotulo: string; valor: string; cor: string; nota?: string }) {
  return (
    <View style={{ minWidth: 86 }}>
      <T estilo={{ fontSize: 12, color: cor.heroiMuted, fontFamily: letra.medio }}>{rotulo}</T>
      <T estilo={{ fontFamily: letra.titulo, fontSize: 28, color: c }}>{valor}</T>
      {nota ? <T estilo={{ fontSize: 11.5, color: cor.heroiSuave }}>{nota}</T> : null}
    </View>
  );
}

// ------------------------------------------------------------ semanas
function Semanas({ d, L }: { d: ProgressoJ; L: number }) {
  const s = d.semanas;
  if (s.every((x) => x.voltas === 0)) return null;
  const esta = s[s.length - 1];
  const ant = s.slice(-5, -1);
  const media = ant.reduce((t, x) => t + x.horas, 0) / Math.max(1, ant.length);
  const mx = Math.max(1, ...s.map((x) => x.horas));
  const A = 110, gap = 6, w = (L - gap * (s.length - 1)) / s.length;
  return (
    <Cartao estilo={{ gap: 10, padding: 18 }}>
      <EtiquetaSecao>AS TUAS SEMANAS</EtiquetaSecao>
      <View style={{ flexDirection: 'row', gap: 18, flexWrap: 'wrap' }}>
        <Mini rotulo="Esta semana" valor={horas(esta.horas)} nota={`${esta.voltas} ${esta.voltas === 1 ? 'volta' : 'voltas'} · carga ${num(esta.carga)}`} />
        <Mini rotulo="Média das 4 anteriores" valor={horas(media)} />
      </View>
      <Svg width={L} height={A} accessibilityLabel="Horas de treino por semana nas últimas 12 semanas">
        {s.map((x, i) => {
          const h = Math.max(x.horas > 0 ? 3 : 0, (x.horas / mx) * (A - 4));
          return <Rect key={x.inicio} x={i * (w + gap)} y={A - h} width={w} height={h} rx={4}
            fill={i === s.length - 1 ? cor.tinta : '#C7CDD6'} />;
        })}
      </Svg>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
        <T estilo={{ fontSize: 11.5, color: cor.tinta2 }}>semana de {dataCurta(s[0].inicio)}</T>
        <T estilo={{ fontSize: 11.5, color: cor.tinta2 }}>esta semana</T>
      </View>
    </Cartao>
  );
}

/** Carga feita vs proposta, semana a semana (D-102). Verde dentro da margem de "cumprido", amarelo fora. */
function Cumprimento({ d, L }: { d: ProgressoJ; L: number }) {
  const s = d.cumprimento_semanas ?? [];
  if (!s.length) return null;
  const esta = s[s.length - 1];
  const atual = esta.inicio === segundaDe(d.hoje);
  const ant = s.slice(atual ? -5 : -4, atual ? -1 : undefined).filter((x) => x.pct !== null);
  const media = ant.length ? Math.round(ant.reduce((t, x) => t + (x.pct ?? 0), 0) / ant.length) : null;
  const A = 110, gap = 6, n = Math.max(s.length, 4), w = (L - gap * (n - 1)) / n, topo = 150;
  const [lo, hi] = d.limites_cumprimento ?? [90, 115];
  const bom = (p: number | null) => p !== null && p >= lo && p <= hi;
  const linha = A - (100 / topo) * (A - 4);
  const contas = [esta.cumpridos ? `${esta.cumpridos} ${esta.cumpridos === 1 ? 'cumprido' : 'cumpridos'}` : null, esta.aquem ? `${esta.aquem} aquém` : null,
    esta.acima ? `${esta.acima} acima` : null, esta.falhados ? `${esta.falhados} ${esta.falhados === 1 ? 'falhado' : 'falhados'}` : null,
    esta.no_descanso ? `${esta.no_descanso} no descanso` : null].filter(Boolean).join(' · ');
  return (
    <Cartao estilo={{ gap: 10, padding: 18 }}>
      <EtiquetaSecao>CUMPRIMENTO DO PLANO</EtiquetaSecao>
      <View style={{ flexDirection: 'row', gap: 18, flexWrap: 'wrap' }}>
        <Mini rotulo={atual ? 'Esta semana' : `Semana de ${dataCurta(esta.inicio)}`} valor={esta.pct !== null ? `${esta.pct}%` : '—'}
          nota={`carga ${esta.feita} de ${esta.planeada}${contas ? ` · ${contas}` : ''}`} />
        {media !== null ? <Mini rotulo={`Média das ${ant.length} anteriores`} valor={`${media}%`} /> : null}
      </View>
      <Svg width={L} height={A} accessibilityLabel="Percentagem da carga planeada feita em cada semana">
        <Rect x={0} y={linha} width={L} height={1} fill="#9CA3AF" />
        {s.map((x, i) => {
          const h = x.pct === null ? 0 : Math.max(3, (Math.min(x.pct, topo) / topo) * (A - 4));
          return <Rect key={x.inicio} x={i * (w + gap)} y={A - h} width={w} height={h} rx={4} fill={bom(x.pct) ? cor.ok : cor.aviso} />;
        })}
      </Svg>
      <T estilo={{ fontSize: 11.5, color: cor.tinta2, lineHeight: 16 }}>
        A linha é 100 % do planeado. Verde: entre {lo} % e {hi} %. Amarelo: abaixo ou acima. Só contam os dias desde o início do plano.
      </T>
    </Cartao>
  );
}
function segundaDe(iso: string) {
  const d = new Date(`${iso}T12:00:00Z`); d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
  return d.toISOString().slice(0, 10);
}

function Mini({ rotulo, valor, nota }: { rotulo: string; valor: string; nota?: string }) {
  return (
    <View>
      <T estilo={{ fontSize: 12, color: cor.tinta2, fontFamily: letra.medio }}>{rotulo}</T>
      <T estilo={{ fontFamily: letra.titulo, fontSize: 22 }}>{valor}</T>
      {nota ? <T estilo={{ fontSize: 12, color: cor.tinta3 }}>{nota}</T> : null}
    </View>
  );
}

// ------------------------------------------------------------ resumo mensal (D-111)
function Variacao({ agora, antes, unidade }: { agora: number; antes: number; unidade: string }) {
  if (!antes) return null;
  const pct = Math.round(((agora - antes) / antes) * 100);
  if (pct === 0) return <T estilo={{ fontSize: 12, color: cor.tinta3 }}>igual ao mês anterior</T>;
  return (
    <T estilo={{ fontSize: 12, fontFamily: letra.semi, color: pct > 0 ? cor.ok : cor.tinta2 }}>
      {pct > 0 ? '▲' : '▼'} {Math.abs(pct)}% <T estilo={{ fontSize: 12, color: cor.tinta3 }}>(antes {Number.isInteger(antes) ? antes : num(antes, 1)}{unidade ? ` ${unidade}` : ''})</T>
    </T>
  );
}

function ResumoDoMes({ atleta, pesoKg }: { atleta: number; pesoKg: number }) {
  const [r, setR] = useState<ResumoMensal | null>(null);
  const [mes, setMes] = useState<string | undefined>(undefined);
  useEffect(() => { api.resumoMensal(atleta, mes).then(setR).catch(() => setR(null)); }, [atleta, mes]);
  if (!r) return null;
  const i = r.meses.indexOf(r.mes);
  const anterior = i < r.meses.length - 1 ? r.meses[i + 1] : null;
  const seguinte = i > 0 ? r.meses[i - 1] : null;
  const seta = (m: string | null, txt: string, rot: string) => (
    <Pressable accessibilityRole="button" accessibilityLabel={rot} disabled={!m} onPress={() => m && setMes(m)}
      style={{ width: 40, height: 40, borderRadius: 20, alignItems: 'center', justifyContent: 'center', backgroundColor: m ? cor.fundo : 'transparent' }}>
      <T estilo={{ fontSize: 18, color: m ? cor.tinta : cor.linha }}>{txt}</T>
    </Pressable>
  );
  const ses = Object.entries(r.sessoes).filter(([, n]) => n > 0);
  return (
    <Cartao estilo={{ gap: 12 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
        {seta(anterior, '‹', 'Mês anterior')}
        <View style={{ flex: 1, alignItems: 'center' }}>
          <EtiquetaSecao>{r.em_curso ? 'ESTE MÊS, ATÉ AGORA' : 'RESUMO DO MÊS'}</EtiquetaSecao>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 18 }}>{r.nome.charAt(0).toUpperCase() + r.nome.slice(1)}</T>
        </View>
        {seta(seguinte, '›', 'Mês seguinte')}
      </View>
      {r.voltas === 0 ? <T estilo={{ color: cor.tinta2 }}>Sem voltas neste mês.</T> : (
        <>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 18 }}>
            <View><Mini rotulo="Horas" valor={`${num(r.horas, 1)} h`} /><Variacao agora={r.horas} antes={r.anterior.horas} unidade="h" /></View>
            <View><Mini rotulo="Voltas" valor={String(r.voltas)} /><Variacao agora={r.voltas} antes={r.anterior.voltas} unidade="" /></View>
            <View><Mini rotulo="Carga" valor={String(r.carga)} /><Variacao agora={r.carga} antes={r.anterior.carga} unidade="" /></View>
            {r.eftp_fim ? <Mini rotulo="FTP estimado" valor={`${r.eftp_fim} W`}
              nota={r.eftp_inicio ? `começou em ${r.eftp_inicio} W · ${num(r.eftp_fim / pesoKg, 1)} W/kg` : `${num(r.eftp_fim / pesoKg, 1)} W/kg`} /> : null}
          </View>
          {r.destaques.length ? (
            <View style={{ gap: 6 }}>
              {r.destaques.map((x) => <T key={x} estilo={{ fontSize: 13.5, lineHeight: 19 }}>• {x}</T>)}
            </View>
          ) : null}
          {r.cumprimento?.pct != null || ses.length ? (
            <T estilo={{ fontSize: 12.5, color: cor.tinta2, lineHeight: 18 }}>
              {r.cumprimento?.pct != null ? `Plano: ${r.cumprimento.cumpridos} dia${r.cumprimento.cumpridos === 1 ? '' : 's'} cumprido${r.cumprimento.cumpridos === 1 ? '' : 's'}, ${r.cumprimento.aquem} aquém, ${r.cumprimento.falhados} falhado${r.cumprimento.falhados === 1 ? '' : 's'}. ` : ''}
              {ses.length ? `Sessões de qualidade: ${ses.map(([k, n]) => `${n} ${ROT_RESULTADO[k as keyof typeof ROT_RESULTADO] ?? k}`).join(', ')}.` : ''}
            </T>
          ) : null}
        </>
      )}
      {r.projecao ? (
        <View style={{ padding: 12, borderRadius: 14, backgroundColor: '#F7FFE0', borderWidth: 1, borderColor: '#D9F99D', gap: 2 }}>
          <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>A este ritmo, chegas a {r.projecao.prova} com cerca de {r.projecao.ftp} W</T>
          <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 17 }}>
            Hoje: {r.projecao.ftp_agora} W. É uma estimativa pela tendência das últimas semanas, com limite, e só se continuares a cumprir o plano.
          </T>
        </View>
      ) : null}
    </Cartao>
  );
}

// ------------------------------------------------------------ recordes
function Recordes({ d }: { d: ProgressoJ }) {
  if (!d.recordes.length) return null;
  return (
    <Cartao estilo={{ gap: 10, padding: 18, backgroundColor: '#F7FFE0', borderWidth: 1, borderColor: '#D9F99D' }}>
      <EtiquetaSecao>RECORDES NOS ÚLTIMOS {d.dias_recordes} DIAS</EtiquetaSecao>
      {d.recordes.map((r) => (
        <View key={r.duracao_s} style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
          <View style={{ width: 54, height: 40, borderRadius: 10, backgroundColor: cor.tinta, alignItems: 'center', justifyContent: 'center' }}>
            <T estilo={{ color: cor.lima, fontFamily: letra.negrito, fontSize: 13 }}>{duracao(r.duracao_s)}</T>
          </View>
          <View style={{ flex: 1 }}>
            <T estilo={{ fontFamily: letra.negrito, fontSize: 16 }}>{Math.round(r.potencia)} W
              <T estilo={{ color: cor.ok, fontFamily: letra.negrito, fontSize: 13 }}>  +{Math.round(r.potencia - r.anterior)} W</T></T>
            <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{num(r.potencia / d.peso_kg, 1)} W/kg · a {dataCurta(r.data)} · antes: {Math.round(r.anterior)} W</T>
          </View>
        </View>
      ))}
    </Cartao>
  );
}

// ------------------------------------------------------------ curva de potência
function Curva({ d }: { d: ProgressoJ }) {
  if (d.curva.every((c) => c.atual === null && c.anterior === null)) return null;
  const mx = Math.max(1, ...d.curva.map((c) => Math.max(c.atual ?? 0, c.anterior ?? 0)));
  return (
    <Cartao estilo={{ gap: 12, padding: 18 }}>
      <EtiquetaSecao>OS TEUS MELHORES ESFORÇOS</EtiquetaSecao>
      <T estilo={{ fontSize: 12.5, color: cor.tinta2, marginTop: -4 }}>Últimos {d.janela_curva_dias} dias, comparados com os {d.janela_curva_dias} anteriores</T>
      {d.curva.map((c) => {
        const dif = c.atual !== null && c.anterior ? (c.atual - c.anterior) / c.anterior * 100 : null;
        return (
          <View key={c.duracao_s} style={{ gap: 4 }}>
            <View style={{ flexDirection: 'row', alignItems: 'baseline' }}>
              <T estilo={{ width: 58, fontFamily: letra.semi, color: cor.tinta2 }}>{duracao(c.duracao_s)}</T>
              <T estilo={{ fontFamily: letra.negrito, fontSize: 16, flex: 1 }}>{c.atual !== null ? `${Math.round(c.atual)} W` : '—'}
                {c.atual !== null ? <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>  {num(c.atual / d.peso_kg, 1)} W/kg</T> : null}</T>
              {dif !== null ? <T estilo={{ fontFamily: letra.negrito, fontSize: 12.5, color: dif >= 0 ? cor.ok : cor.perigo }}>
                {dif >= 0 ? '▲' : '▼'} {num(Math.abs(dif))}%</T> : null}
            </View>
            <View style={{ height: 8, borderRadius: 4, backgroundColor: cor.linha, marginLeft: 58 }}>
              {c.anterior ? <View style={{ position: 'absolute', height: 8, borderRadius: 4, width: `${(c.anterior / mx) * 100}%`, backgroundColor: '#D1D5DB' }} /> : null}
              {c.atual ? <View style={{ position: 'absolute', height: 8, borderRadius: 4, width: `${(c.atual / mx) * 100}%`, backgroundColor: cor.tinta, opacity: 0.9 }} /> : null}
            </View>
          </View>
        );
      })}
      <T estilo={{ fontSize: 11.5, color: cor.tinta2 }}>Barra escura: agora · cinzenta: período anterior</T>
    </Cartao>
  );
}

// ------------------------------------------------------------ zonas
function Zonas({ d }: { d: ProgressoJ }) {
  const z = d.zonas;
  const tot = z.segundos.reduce((a, b) => a + b, 0);
  if (!tot) return null;
  const pct = (s: number) => (s / tot) * 100;
  const tres: [string, number, string][] = [['Baixa', z.baixa_s, coresZonas[1]], ['Limiar', z.limiar_s, coresZonas[3]], ['Alta', z.alta_s, coresZonas[5]]];
  return (
    <Cartao estilo={{ gap: 12, padding: 18 }}>
      <EtiquetaSecao>COMO TREINASTE · {z.dias} DIAS</EtiquetaSecao>
      <View style={{ flexDirection: 'row', height: 18, borderRadius: 9, overflow: 'hidden' }} accessibilityLabel="Tempo em cada zona de potência">
        {z.segundos.map((s, i) => s > 0 ? <View key={i} style={{ flex: s, backgroundColor: coresZonas[i] }} /> : null)}
      </View>
      <View style={{ gap: 6 }}>
        {z.segundos.map((s, i) => (
          <View key={i} style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <View style={{ width: 10, height: 10, borderRadius: 3, backgroundColor: coresZonas[i] }} />
            <T estilo={{ flex: 1, fontSize: 13 }}>Z{i + 1} {NOMES_ZONAS[i]}</T>
            <T estilo={{ fontSize: 13, color: cor.tinta2 }}>{horas(s / 3600)}</T>
            <T estilo={{ width: 40, textAlign: 'right', fontFamily: letra.semi, fontSize: 13 }}>{num(pct(s))}%</T>
          </View>
        ))}
      </View>
      <View style={{ flexDirection: 'row', gap: 8 }}>
        {tres.map(([n, s, c]) => (
          <View key={n} style={{ flex: 1, backgroundColor: cor.fundo, borderRadius: 12, padding: 10, borderTopWidth: 3, borderTopColor: c }}>
            <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{n}</T>
            <T estilo={{ fontFamily: letra.titulo, fontSize: 18 }}>{num(pct(s))}%</T>
          </View>
        ))}
      </View>
      <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 18 }}>
        Em {z.voltas} {z.voltas === 1 ? 'volta' : 'voltas'} com potência. A maior parte do tempo em intensidade baixa, com pouco mas bom trabalho alto, é o que faz evoluir a maioria dos ciclistas.
      </T>
    </Cartao>
  );
}

// ------------------------------------------------------------ bem-estar
function BemEstar({ d }: { d: ProgressoJ }) {
  type Item = [string, Tendencia, string, number, boolean];   // nome, dados, unidade, casas, "subir é bom"
  const todos: Item[] = [
    ['VFC', d.bem_estar.rmssd, 'ms', 0, true], ['FC repouso', d.bem_estar.fc_repouso, 'bpm', 0, false],
    ['FC no sono', d.bem_estar.fc_sono, 'bpm', 0, false], ['Sono', d.bem_estar.sono_h, 'h', 1, true]];
  const itens = todos.filter(([n, t]) => n !== 'FC no sono' || t.media_7d !== null);   // só aparece se o relógio a medir
  if (itens.every(([, t]) => t.media_7d === null)) return null;
  const largura = itens.length === 4 ? '48%' : undefined;
  return (
    <Cartao estilo={{ gap: 12, padding: 18 }}>
      <EtiquetaSecao>RECUPERAÇÃO</EtiquetaSecao>
      <View style={{ flexDirection: 'row', gap: 8, flexWrap: 'wrap', justifyContent: 'space-between' }}>
        {itens.map(([n, t, u, casas, sobeBom]) => {
          const dif = t.media_7d !== null && t.media_28d ? t.media_7d - t.media_28d : null;
          const bom = dif === null || Math.abs(dif) < (casas ? 0.15 : 1) ? null : (dif > 0) === sobeBom;
          const vals = t.serie.map(([, x]) => x);
          const mn = Math.min(...vals), mx = Math.max(...vals);
          return (
            <View key={n} style={{ flex: largura ? undefined : 1, width: largura, backgroundColor: cor.fundo, borderRadius: 12, padding: 10, gap: 2 }}>
              <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{n}</T>
              <T estilo={{ fontFamily: letra.titulo, fontSize: 18 }}>{t.media_7d !== null ? num(t.media_7d, casas) : '—'}
                <T estilo={{ fontSize: 11.5, color: cor.tinta2 }}> {u}</T></T>
              {dif !== null ? <T estilo={{ fontSize: 11.5, fontFamily: letra.semi, color: bom === null ? cor.tinta2 : bom ? cor.ok : cor.perigo }}>
                {num(Math.abs(dif), casas) === num(0, casas) ? 'estável' : `${dif > 0 ? '+' : '−'}${num(Math.abs(dif), casas)} vs 28 d`}</T>
                : <T estilo={{ fontSize: 11.5, color: cor.tinta2 }}>média 7 dias</T>}
              {vals.length > 1 ? (
                <Svg width="100%" height={26} viewBox="0 0 100 26" preserveAspectRatio="none">
                  <Polyline points={pontos(vals, 100, 26, mn - 0.01, mx + 0.01)} fill="none" stroke={cor.tinta3} strokeWidth={1.6} />
                </Svg>
              ) : null}
            </View>
          );
        })}
      </View>
      <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 18 }}>Média dos últimos 7 dias, comparada com a de 28 dias (28 d). VFC a subir e FC de repouso (ou no sono) a descer costumam indicar boa recuperação.</T>
    </Cartao>
  );
}

// ------------------------------------------------------------ plano
function PlanoPrevisto({ p, L }: { p: Plano; L: number }) {
  const sem = p.semanas;
  if (!sem.length) return null;
  const vals = [sem[0].condicao_fim - 5, ...sem.map((s) => s.condicao_fim)];
  const mx = Math.max(10, ...vals);
  const A = 100;
  const pts = pontos(vals, L, A, 0, mx);
  const ultimo = pts.split(' ').pop()!.split(',').map(Number);
  return (
    <Cartao estilo={{ gap: 10, padding: 18 }}>
      <EtiquetaSecao>CONDIÇÃO PREVISTA PELO PLANO</EtiquetaSecao>
      <T estilo={{ fontFamily: letra.titulo, fontSize: 26 }}>{Math.round(vals[vals.length - 1])}
        <T estilo={{ fontSize: 14, color: cor.tinta2, fontFamily: letra.medio }}>  no fim do plano</T></T>
      <Svg width={L} height={A} accessibilityLabel="Condição prevista semana a semana">
        <Line x1={0} y1={A - 1} x2={L} y2={A - 1} stroke={cor.neutro} />
        <Polyline points={pts} fill="none" stroke={cor.tinta} strokeWidth={2.4} strokeDasharray="6 4" />
        <Circle cx={ultimo[0]} cy={ultimo[1]} r={5} fill={ROXO} />
      </Svg>
      <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 18 }}>O que o plano prevê se cumprires os treinos até ao teu objetivo.</T>
    </Cartao>
  );
}
