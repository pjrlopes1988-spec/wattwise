/** Calendário: o plano inteiro em três vistas — semana (com navegação), mês e plano completo por semanas (spec 8.3). */
import React, { useEffect, useMemo, useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';

import { api, ComCache, Cumprimento, Feita, mensagemCumprimento, Plano, resumoFeita, Semana as SemanaJ, TreinoDia } from '../api';
import { Cartao, EtiquetaSecao, Esqueleto, Heroi, Icone, Opcoes, T } from '../componentes/base';
import { GuiaTreino } from '../componentes/GuiaTreino';
import { PlanoMudou } from '../componentes/MudancasPlano';
import { cor, coresZonas, letra, sombra } from '../tema';

const FASES: Record<string, string> = { base: 'Base', construcao: 'Construção', especifico: 'Específico', recuperacao: 'Recuperação', afinacao: 'Afinação' };
const COR_FASE: Record<string, string> = { base: '#3B82F6', construcao: '#F97316', especifico: '#EF4444', recuperacao: '#22C55E', afinacao: '#A855F7' };
const SEM = ['DOM', 'SEG', 'TER', 'QUA', 'QUI', 'SEX', 'SÁB'];
const CAB_MES = ['S', 'T', 'Q', 'Q', 'S', 'S', 'D'];
const MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
const COR_TIPO: Record<string, string> = { recuperacao: coresZonas[0], resistencia: coresZonas[1], tempo: coresZonas[2], sweetspot: coresZonas[2],
  forca: coresZonas[3], limiar: coresZonas[3], vo2max: coresZonas[4], anaerobio: coresZonas[5], teste: coresZonas[4], prova: coresZonas[6] };
const ROT_TIPO: Record<string, string> = { recuperacao: 'Recuperação', resistencia: 'Resistência', tempo: 'Tempo', sweetspot: 'Sweet spot',
  forca: 'Força', limiar: 'Limiar', vo2max: 'VO2máx', anaerobio: 'Anaeróbio', teste: 'Teste', prova: 'Prova' };

type Vista = 'semana' | 'mes' | 'plano';

function somaDias(iso: string, n: number) {
  const d = new Date(iso + 'T12:00:00Z');
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
const diaSem = (iso: string) => new Date(iso + 'T12:00:00Z').getUTCDay();
const curta = (iso: string) => `${Number(iso.slice(8))} ${MESES[Number(iso.slice(5, 7)) - 1].slice(0, 3)}`;
const principal = (t: TreinoDia | undefined) => t?.opcoes[0];

export function Semana({ atleta, abrirGaleria }: { atleta: number; abrirGaleria: () => void }) {
  const [r, setR] = useState<ComCache<Plano> | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [vista, setVista] = useState<Vista>('semana');
  const [iSemana, setISemana] = useState<number | null>(null);
  const [mes, setMes] = useState<string | null>(null);          // "AAAA-MM"
  const [diaAberto, setDiaAberto] = useState<string | null>(null);
  const recarregar = () => api.planoComCache(atleta).then(setR).catch((e) => setErro(e.message));
  useEffect(() => { recarregar(); }, [atleta]);

  const hoje = new Date().toISOString().slice(0, 10);
  const porDia = useMemo(() => {
    const m: Record<string, TreinoDia> = {};
    r?.dados.semanas.forEach((s) => s.treinos.forEach((t) => { m[t.data] = t; }));
    return m;
  }, [r]);

  if (erro) return <T estilo={{ padding: 20 }}>{erro}</T>;
  if (!r) return <View style={{ padding: 20, gap: 14 }}><Esqueleto altura={44} /><Esqueleto altura={170} escuro /><Esqueleto altura={360} /></View>;

  const semanas = r.dados.semanas;
  const atual = Math.max(0, semanas.findIndex((x) => x.inicio <= hoje && hoje < somaDias(x.inicio, 7)));
  const is = iSemana ?? atual;
  const provas = Object.values(porDia).filter((t) => t.papel === 'prova').sort((a, b) => a.data.localeCompare(b.data));
  const abrirDia = (d: string) => setDiaAberto(diaAberto === d ? null : d);
  const indisp = new Set(r.dados.indisponiveis ?? []);

  return (
    <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 16, gap: 14 }}>
      <View style={{ minHeight: 44, justifyContent: 'flex-end' }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 22 }}>Calendário</T>
          <Pressable accessibilityRole="button" onPress={abrirGaleria}
            style={[{ minHeight: 40, paddingHorizontal: 14, borderRadius: 20, backgroundColor: cor.superficie, justifyContent: 'center' }, sombra]}>
            <T estilo={{ fontFamily: letra.semi, fontSize: 12.5 }}>Galeria de treinos</T>
          </Pressable>
        </View>
        <T estilo={{ fontSize: 12, color: cor.tinta2 }}>
          Plano de {curta(r.dados.inicio)} a {curta(r.dados.fim)} · {semanas.length} semanas
          {provas.length ? ` · próxima prova: ${principal(provas[0])?.nome ?? ''} (${curta(provas[0].data)})` : ''}
        </T>
      </View>
      <Opcoes rotulo="Vista" valores={['semana', 'mes', 'plano'] as Vista[]} valor={vista} aoMudar={(v) => { setVista(v); setDiaAberto(null); }}
        rotulos={{ semana: 'Semana', mes: 'Mês', plano: 'Plano' }} />
      {r.dados.mudou ? <PlanoMudou key={r.dados.mudou.em + r.dados.mudou.total} atleta={atleta} m={r.dados.mudou} /> : null}

      {vista === 'semana' ? <VistaSemana inicioPlano={r.dados.inicio} forca={r.dados.forca ?? {}} atleta={atleta} indisp={indisp} mudancas={(r.dados.mudancas ?? []).length} recarregar={recarregar} feitas={r.dados.feitas ?? {}} cumprimento={r.dados.cumprimento ?? {}} s={semanas[is]} total={semanas.length} hoje={hoje} porDia={porDia} diaAberto={diaAberto} abrirDia={abrirDia}
        anterior={is > 0 ? () => { setISemana(is - 1); setDiaAberto(null); } : undefined}
        seguinte={is < semanas.length - 1 ? () => { setISemana(is + 1); setDiaAberto(null); } : undefined} /> : null}

      {vista === 'mes' ? <VistaMes mes={mes ?? hoje.slice(0, 7)} setMes={(m) => { setMes(m); setDiaAberto(null); }} inicio={r.dados.inicio} fim={r.dados.fim}
        hoje={hoje} porDia={porDia} diaAberto={diaAberto} abrirDia={abrirDia} /> : null}

      {vista === 'plano' ? <VistaPlano semanas={semanas} atual={atual} porDia={porDia}
        abrir={(i) => { setISemana(i); setVista('semana'); setDiaAberto(null); }} /> : null}

      <Legenda />
    </ScrollView>
  );
}

// ------------------------------------------------------------ semana
function VistaSemana({ inicioPlano, s, total, hoje, porDia, diaAberto, abrirDia, anterior, seguinte, feitas, cumprimento, atleta, indisp, mudancas, recarregar, forca }:
  { inicioPlano: string; forca: Record<string, { nome: string; minutos: number }>; atleta: number; indisp: Set<string>; mudancas: number; recarregar: () => Promise<unknown>; feitas: Record<string, Feita[]>; cumprimento: Record<string, Cumprimento | null>; s: SemanaJ; total: number; hoje: string; porDia: Record<string, TreinoDia>; diaAberto: string | null; abrirDia: (d: string) => void;
    anterior?: () => void; seguinte?: () => void }) {
  const dias = Array.from({ length: 7 }, (_, i) => somaDias(s.inicio, i));
  const max = Math.max(1, ...dias.map((d) => Math.max(0, ...(porDia[d]?.opcoes.map((o) => o.carga) ?? [0]))));
  return (
    <>
      <Navegacao titulo={`Semana ${s.numero} de ${total}`} sub={`${curta(dias[0])} – ${curta(dias[6])} · ${FASES[s.fase] ?? s.fase}`}
        anterior={anterior} seguinte={seguinte} />
      <Heroi>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
          <View><EtiquetaSecao claro>CARGA PLANEADA</EtiquetaSecao>
            <T estilo={{ fontFamily: letra.titulo, fontSize: 30, color: cor.lima }}>{s.carga_planeada}</T></View>
          <View style={{ alignItems: 'flex-end' }}><EtiquetaSecao claro>CONDIÇÃO NO FIM</EtiquetaSecao>
            <T estilo={{ fontFamily: letra.tituloBold, fontSize: 18, color: '#FFFFFF' }}>{Math.round(s.condicao_fim)}</T></View>
        </View>
        <View style={{ flexDirection: 'row', gap: 6, alignItems: 'flex-end', height: 80 }}>
          {dias.map((d) => {
            const c = Math.max(0, ...(porDia[d]?.opcoes.map((o) => o.carga) ?? [0]));
            return (
              <View key={d} style={{ flex: 1, alignItems: 'center', gap: 6 }}>
                <View style={{ width: '70%', height: Math.max(4, (c / max) * 56), borderRadius: 6,
                  backgroundColor: d === hoje ? '#FFFFFF' : d < hoje ? cor.lima : '#3A414C', opacity: c ? 1 : 0.35 }} />
                <T estilo={{ fontSize: 11, fontFamily: letra.negrito, color: d === hoje ? '#FFFFFF' : cor.heroiMuted }}>{SEM[diaSem(d)][0]}</T>
              </View>
            );
          })}
        </View>
      </Heroi>
      {(s.notas_atleta ?? []).map((n) => <T key={n} estilo={{ fontSize: 12.5, color: cor.tinta2, lineHeight: 18 }}>{n}</T>)}
      <Cartao estilo={{ gap: 0, paddingVertical: 4 }}>
        {dias.map((d, i) => {
          const t = porDia[d];
          const o = principal(t);
          return (
            <View key={d} style={{ borderTopWidth: i ? 1 : 0, borderTopColor: cor.linha }}>
              <Pressable accessibilityRole="button" accessibilityLabel={`Dia ${curta(d)}`} onPress={() => (o || d >= hoje) && abrirDia(d)}
                style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 52 }}>
                <View style={{ width: 38, alignItems: 'center' }}>
                  <T estilo={{ fontSize: 10.5, color: cor.tinta2, fontFamily: letra.negrito }}>{SEM[diaSem(d)]}</T>
                  <T estilo={{ fontFamily: letra.tituloBold, fontSize: 18 }}>{Number(d.slice(8))}</T>
                </View>
                <View style={{ width: 4, height: 32, borderRadius: 2, backgroundColor: o ? COR_TIPO[o.tipo] ?? cor.neutro : cor.neutro }} />
                <View style={{ flex: 1 }}>
                  <T estilo={{ fontFamily: letra.negrito, fontSize: 14.5 }}>{o ? o.nome : indisp.has(d) ? 'Não posso treinar' : d < inicioPlano ? 'Antes do plano' : 'Descanso'}</T>
                  <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{o ? `${o.subtitulo || ROT_TIPO[o.tipo] || o.tipo} · ${o.minutos} min${t.opcoes.length > 1 ? ' · outdoor ou indoor' : ''}` : d < inicioPlano ? 'O plano começou a ' + curta(inicioPlano) : 'Sem treino'}</T>
                  {forca[d] ? <T estilo={{ fontSize: 12, color: '#7C2D12', fontFamily: letra.semi }}>+ {forca[d].nome} · {forca[d].minutos} min</T> : null}
                  {(feitas[d] ?? []).map((f) => (
                    <T key={f.id} estilo={{ fontSize: 12, color: cor.ok, fontFamily: letra.semi }}>✓ Feito: {resumoFeita(f)}</T>
                  ))}
                  {cumprimento[d] && mensagemCumprimento(cumprimento[d]!).alerta ? (
                    <T estilo={{ fontSize: 12, color: cor.avisoTexto, fontFamily: letra.semi }}>
                      ⚠ {mensagemCumprimento(cumprimento[d]!).titulo}{cumprimento[d]!.pct != null ? ` (${cumprimento[d]!.pct}%)` : ''}
                    </T>
                  ) : null}
                </View>
                {d === hoje ? <Selo texto="Hoje" fundo={cor.tinta} letraCor={cor.lima} /> : null}
                {t?.prioridade ? <Selo texto={`Prova ${t.prioridade}`} fundo="#EDE9FE" letraCor="#4C1D95" /> : null}
              </Pressable>
              {diaAberto === d && t ? <Detalhe t={t} /> : null}
              {diaAberto === d && d >= hoje ? (
                <MexerDia atleta={atleta} dia={d} t={t} dias={dias} porDia={porDia} hoje={hoje} indisp={indisp}
                  mudancas={mudancas} aoMudar={async () => { await recarregar(); }} />
              ) : null}
            </View>
          );
        })}
      </Cartao>
    </>
  );
}

// ------------------------------------------------------------ mês
function VistaMes({ mes, setMes, inicio, fim, hoje, porDia, diaAberto, abrirDia }:
  { mes: string; setMes: (m: string) => void; inicio: string; fim: string; hoje: string; porDia: Record<string, TreinoDia>;
    diaAberto: string | null; abrirDia: (d: string) => void }) {
  const [a, m] = mes.split('-').map(Number);
  const primeiro = `${mes}-01`;
  const nDias = new Date(Date.UTC(a, m, 0)).getUTCDate();
  const desloc = (diaSem(primeiro) + 6) % 7;                  // semana começa à segunda
  const celulas: (string | null)[] = [...Array(desloc).fill(null), ...Array.from({ length: nDias }, (_, i) => somaDias(primeiro, i))];
  while (celulas.length % 7) celulas.push(null);
  const mover = (n: number) => { const d = new Date(Date.UTC(a, m - 1 + n, 1)); setMes(d.toISOString().slice(0, 7)); };
  const temAntes = primeiro > inicio.slice(0, 7) + '-01', temDepois = `${mes}-${nDias}` < fim;
  const t = diaAberto ? porDia[diaAberto] : undefined;
  const cargaMes = celulas.reduce((soma, d) => soma + (d && porDia[d] ? principal(porDia[d])?.carga ?? 0 : 0), 0);

  return (
    <>
      <Navegacao titulo={`${MESES[m - 1][0].toUpperCase()}${MESES[m - 1].slice(1)} ${a}`} sub={`Carga planeada no mês: ${Math.round(cargaMes)}`}
        anterior={temAntes ? () => mover(-1) : undefined} seguinte={temDepois ? () => mover(1) : undefined} />
      <Cartao estilo={{ padding: 10, gap: 4 }}>
        <View style={{ flexDirection: 'row' }}>
          {CAB_MES.map((c, i) => <T key={i} estilo={{ flex: 1, textAlign: 'center', fontSize: 11, fontFamily: letra.negrito, color: cor.tinta2 }}>{c}</T>)}
        </View>
        {Array.from({ length: celulas.length / 7 }, (_, f) => (
          <View key={f} style={{ flexDirection: 'row', gap: 4 }}>
            {celulas.slice(f * 7, f * 7 + 7).map((d, i) => {
              if (!d) return <View key={i} style={{ flex: 1 }} />;
              const td = porDia[d], o = principal(td), prova = td?.papel === 'prova';
              const fora = d < inicio || d > fim;
              return (
                <Pressable key={d} accessibilityRole="button" accessibilityLabel={`Dia ${curta(d)}${o ? `: ${o.nome}` : ''}`}
                  onPress={() => td && abrirDia(d)}
                  style={{ flex: 1, minHeight: 58, borderRadius: 10, padding: 4, gap: 3, opacity: fora ? 0.4 : 1,
                    backgroundColor: prova ? '#EDE9FE' : diaAberto === d ? cor.neutro : cor.fundo,
                    borderWidth: d === hoje ? 2 : 0, borderColor: cor.tinta }}>
                  <T estilo={{ fontSize: 12, fontFamily: d === hoje ? letra.negrito : letra.semi }}>{Number(d.slice(8))}</T>
                  {o ? <View style={{ height: 6, borderRadius: 3, backgroundColor: COR_TIPO[o.tipo] ?? cor.neutro }} /> : null}
                  {o ? <T estilo={{ fontSize: 9.5, color: prova ? '#4C1D95' : cor.tinta2, fontFamily: prova ? letra.negrito : letra.corpo }} numberOfLines={1}>
                    {prova ? `Prova ${td.prioridade ?? ''}` : `${o.minutos}′`}</T> : null}
                </Pressable>
              );
            })}
          </View>
        ))}
      </Cartao>
      {t ? <Cartao><T estilo={{ fontSize: 12, color: cor.tinta2, fontFamily: letra.negrito }}>{SEM[diaSem(t.data)]} {curta(t.data)}</T><Detalhe t={t} /></Cartao>
        : <T estilo={{ fontSize: 12, color: cor.tinta2, textAlign: 'center' }}>Toca num dia para veres o treino.</T>}
    </>
  );
}

// ------------------------------------------------------------ plano completo
function VistaPlano({ semanas, atual, porDia, abrir }:
  { semanas: SemanaJ[]; atual: number; porDia: Record<string, TreinoDia>; abrir: (i: number) => void }) {
  const max = Math.max(1, ...semanas.map((s) => s.carga_planeada));
  return (
    <Cartao estilo={{ gap: 0, paddingVertical: 4 }}>
      {semanas.map((s, i) => {
        const provas = Array.from({ length: 7 }, (_, k) => porDia[somaDias(s.inicio, k)]).filter((t) => t?.papel === 'prova');
        return (
          <Pressable key={s.inicio} accessibilityRole="button" accessibilityLabel={`Semana ${s.numero}`} onPress={() => abrir(i)}
            style={{ flexDirection: 'row', alignItems: 'center', gap: 10, minHeight: 56, borderTopWidth: i ? 1 : 0, borderTopColor: cor.linha }}>
            <View style={{ width: 4, alignSelf: 'stretch', marginVertical: 8, borderRadius: 2, backgroundColor: COR_FASE[s.fase] ?? cor.neutro }} />
            <View style={{ width: 66 }}>
              <T estilo={{ fontFamily: letra.negrito, fontSize: 13 }}>Sem. {s.numero}</T>
              <T estilo={{ fontSize: 11, color: i === atual ? cor.tinta : cor.tinta2, fontFamily: i === atual ? letra.negrito : letra.corpo }}>
                {i === atual ? 'esta semana' : curta(s.inicio)}</T>
            </View>
            <View style={{ flex: 1, gap: 4 }}>
              <T estilo={{ fontSize: 12, color: cor.tinta2 }} numberOfLines={1}>
                {FASES[s.fase] ?? s.fase}{provas.length ? ` · ${provas.map((p) => `${principal(p)?.nome} (${p.prioridade})`).join(', ')}` : ''}
              </T>
              <View style={{ height: 8, borderRadius: 4, backgroundColor: cor.fundo }}>
                <View style={{ width: `${(s.carga_planeada / max) * 100}%`, height: 8, borderRadius: 4, backgroundColor: provas.length ? '#A855F7' : cor.tinta }} />
              </View>
            </View>
            <T estilo={{ width: 40, textAlign: 'right', fontFamily: letra.negrito, fontSize: 13 }}>{s.carga_planeada}</T>
            <Icone nome="seta" cor="#9CA3AF" tamanho={14} espessura={2.2} />
          </Pressable>
        );
      })}
    </Cartao>
  );
}

// ------------------------------------------------------------ peças
function Navegacao({ titulo, sub, anterior, seguinte }: { titulo: string; sub: string; anterior?: () => void; seguinte?: () => void }) {
  const Seta = ({ f, rot, inv }: { f?: () => void; rot: string; inv?: boolean }) => (
    <Pressable accessibilityRole="button" accessibilityLabel={rot} disabled={!f} onPress={f}
      style={[{ width: 44, height: 44, borderRadius: 22, backgroundColor: cor.superficie, alignItems: 'center', justifyContent: 'center', opacity: f ? 1 : 0.3 }, sombra]}>
      <View style={inv ? { transform: [{ scaleX: -1 }] } : undefined}><Icone nome="seta" tamanho={18} espessura={2.4} /></View>
    </Pressable>
  );
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
      <Seta f={anterior} rot="Anterior" inv />
      <View style={{ flex: 1, alignItems: 'center' }}>
        <T estilo={{ fontFamily: letra.titulo, fontSize: 17 }}>{titulo}</T>
        <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{sub}</T>
      </View>
      <Seta f={seguinte} rot="Seguinte" />
    </View>
  );
}

/** O atleta mexe no próprio plano (D-105): mudar o treino de dia (na mesma semana) e marcar dias sem poder treinar. */
function MexerDia({ atleta, dia, t, dias, porDia, hoje, indisp, mudancas, aoMudar }: {
  atleta: number; dia: string; t: TreinoDia | undefined; dias: string[]; porDia: Record<string, TreinoDia>; hoje: string;
  indisp: Set<string>; mudancas: number; aoMudar: () => Promise<void>;
}) {
  const [erro, setErro] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);
  const prova = t?.papel === 'prova';
  const alvos = dias.filter((d) => d !== dia && d >= hoje && porDia[d]?.papel !== 'prova' && !indisp.has(d));
  async function fazer(f: () => Promise<unknown>) {
    setErro(null); setAEnviar(true);
    try { await f(); await aoMudar(); } catch (e) { setErro((e as Error).message); } finally { setAEnviar(false); }
  }
  const marcado = indisp.has(dia);
  return (
    <View style={{ gap: 8, paddingBottom: 12, paddingTop: 4 }}>
      {t && !prova ? (
        <>
          <T estilo={{ fontSize: 12.5, fontFamily: letra.negrito }}>Mudar este treino para:</T>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
            {alvos.map((d) => (
              <Pressable key={d} accessibilityRole="button" accessibilityLabel={`Mudar para ${SEM[diaSem(d)]} ${curta(d)}`} disabled={aEnviar}
                onPress={() => fazer(() => api.moverTreino(atleta, dia, d))}
                style={{ minHeight: 36, paddingHorizontal: 12, borderRadius: 18, justifyContent: 'center', backgroundColor: cor.fundo }}>
                <T estilo={{ fontSize: 12.5, fontFamily: letra.semi }}>{SEM[diaSem(d)]} {Number(d.slice(8))}{porDia[d] ? ' ⇄' : ''}</T>
              </Pressable>
            ))}
          </View>
          <T estilo={{ fontSize: 11.5, color: cor.tinta2 }}>⇄ = esse dia já tem treino: os dois trocam.</T>
        </>
      ) : null}
      {!prova ? (
        <Pressable accessibilityRole="checkbox" accessibilityState={{ checked: marcado }} disabled={aEnviar}
          onPress={() => fazer(() => api.indisponiveis(atleta, marcado ? [...indisp].filter((x) => x !== dia) : [...indisp, dia]))}
          style={{ flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 40 }}>
          <View style={{ width: 20, height: 20, borderRadius: 5, borderWidth: 2, borderColor: cor.tinta, alignItems: 'center', justifyContent: 'center', backgroundColor: marcado ? cor.tinta : 'transparent' }}>
            {marcado ? <T estilo={{ color: cor.lima, fontSize: 12, fontFamily: letra.negrito }}>✓</T> : null}
          </View>
          <T estilo={{ fontSize: 13, fontFamily: letra.semi, flex: 1 }}>Não posso treinar neste dia</T>
        </Pressable>
      ) : null}
      {!prova ? <T estilo={{ fontSize: 11.5, color: cor.tinta2, lineHeight: 16 }}>
        {marcado ? 'A Wattwise tirou o treino deste dia e reorganizou a semana.' : 'Se marcares, a Wattwise passa o treino para outro dia e ajusta a semana.'}
      </T> : null}
      {mudancas > 0 ? (
        <Pressable accessibilityRole="button" disabled={aEnviar} onPress={() => fazer(() => api.desfazerMudancas(atleta))} style={{ minHeight: 32, justifyContent: 'center' }}>
          <T estilo={{ fontSize: 12.5, color: cor.tinta2, textDecorationLine: 'underline' }}>Desfazer as mudanças de dia ({mudancas})</T>
        </Pressable>
      ) : null}
      {aEnviar ? <T estilo={{ fontSize: 12, color: cor.tinta2 }}>A refazer o plano…</T> : null}
      {erro ? <T estilo={{ fontSize: 12.5, color: cor.avisoTexto }}>{erro}</T> : null}
    </View>
  );
}

function Detalhe({ t }: { t: TreinoDia }) {
  return (
    <View style={{ gap: 6, paddingBottom: 10, paddingTop: 2 }}>
      {t.opcoes.map((o) => (
        <View key={o.id} style={{ gap: 2 }}>
          <T estilo={{ fontFamily: letra.negrito }}>{o.nome}{t.opcoes.length > 1 ? ` · ${o.ambiente === 'indoor' ? 'Indoor' : 'Outdoor'}` : ''}</T>
          <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>{o.subtitulo || ROT_TIPO[o.tipo]} · {o.minutos} min · carga {Math.round(o.carga)}</T>
          {o.guia ? <View style={{ marginTop: 6 }}><GuiaTreino guia={o.guia} compacto /></View>
            : o.descricao ? <T estilo={{ fontSize: 12.5, lineHeight: 18 }}>{o.descricao}</T> : null}
        </View>
      ))}
    </View>
  );
}

function Selo({ texto, fundo, letraCor }: { texto: string; fundo: string; letraCor: string }) {
  return <T estilo={{ fontSize: 11.5, fontFamily: letra.negrito, color: letraCor, backgroundColor: fundo, paddingHorizontal: 9, paddingVertical: 4, borderRadius: 10, overflow: 'hidden' }}>{texto}</T>;
}

function Legenda() {
  const itens: [string, string][] = [['Recuperação', coresZonas[0]], ['Resistência', coresZonas[1]], ['Tempo / sweet spot', coresZonas[2]],
    ['Limiar / força', coresZonas[3]], ['VO2máx', coresZonas[4]], ['Anaeróbio', coresZonas[5]], ['Prova', coresZonas[6]]];
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10, justifyContent: 'center' }}>
      {itens.map(([n, c]) => (
        <View key={n} style={{ flexDirection: 'row', alignItems: 'center', gap: 5 }}>
          <View style={{ width: 10, height: 10, borderRadius: 3, backgroundColor: c }} />
          <T estilo={{ fontSize: 11, color: cor.tinta2 }}>{n}</T>
        </View>
      ))}
    </View>
  );
}
