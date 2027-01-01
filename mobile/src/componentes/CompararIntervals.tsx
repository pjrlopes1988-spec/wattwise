/** "Comparar com o Intervals" (D-118): os números da Wattwise lado a lado com os do Intervals. Só lê. */
import React, { useState } from 'react';
import { View } from 'react-native';

import { api, Comparacao, LinhaComparacao } from '../api';
import { Botao, T } from './base';
import { cor, letra } from '../tema';

const n = (x: number | null | undefined, c = 0) => (x == null ? '—' : x.toFixed(c).replace('.', ','));
const FONTE: Record<string, string> = { potencia: 'potência', fc: 'FC', fc_personalizado: 'FC', rpe: 'sensação' };
const dataCurta = (d: string) => `${d.slice(8, 10)}/${d.slice(5, 7)}`;

function Linha({ x }: { x: LinhaComparacao }) {
  return (
    <View style={{ paddingVertical: 8, borderTopWidth: 1, borderTopColor: cor.linha, gap: 2 }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
        <T estilo={{ fontFamily: letra.semi, fontSize: 13 }}>{dataCurta(x.data)} · {x.minutos} min</T>
        <T estilo={{ fontFamily: letra.negrito, fontSize: 13, color: x.fora ? cor.avisoTexto : cor.okTexto }}>
          {x.fora ? (() => { const d = x.dif.carga ?? x.dif.np ?? x.dif.if_; return `${d != null && d > 0 ? '+' : ''}${n(d)}%`; })() : 'bate certo'}
        </T>
      </View>
      <T estilo={{ fontSize: 12, color: cor.tinta2 }}>
        Carga {n(x.ww.carga)} vs {n(x.iv.carga)} · NP {n(x.ww.np)} vs {n(x.iv.np)} W · IF {n(x.ww.if_, 2)} vs {n(x.iv.if_, 2)}
        {x.ww.fonte && x.ww.fonte !== 'potencia' ? ` · Wattwise por ${FONTE[x.ww.fonte] ?? x.ww.fonte}` : ''}
      </T>
      {x.fora ? x.motivos.map((m) => <T key={m} estilo={{ fontSize: 12, color: cor.tinta }}>→ {m}</T>) : null}
    </View>
  );
}

export function CompararIntervals({ atleta }: { atleta: number }) {
  const [r, setR] = useState<Comparacao | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [aVer, setAVer] = useState(false);
  const [todas, setTodas] = useState(false);
  if (!r) {
    return (
      <View style={{ gap: 6 }}>
        <Botao secundario icone="grafico" texto={aVer ? 'A comparar…' : 'Comparar com o Intervals'} aoTocar={async () => {
          setAVer(true); setErro(null);
          try { setR(await api.compararIntervals(atleta)); } catch (e) { setErro((e as Error).message); } finally { setAVer(false); }
        }} />
        {erro ? <T estilo={{ fontSize: 12.5, color: cor.perigo }}>{erro}</T> : null}
      </View>
    );
  }
  const mostrar = todas ? r.linhas : [...r.linhas.filter((x) => x.fora), ...r.linhas.filter((x) => !x.fora)].slice(0, 6);
  return (
    <View style={{ gap: 6, padding: 12, borderRadius: 14, backgroundColor: cor.fundo }}>
      <T estilo={{ fontFamily: letra.negrito, fontSize: 14 }}>Wattwise vs Intervals (últimos 90 dias)</T>
      <T estilo={{ fontSize: 13, lineHeight: 18 }}>{r.conclusao}</T>
      {r.media_abs.carga != null ? <T estilo={{ fontSize: 12, color: cor.tinta2 }}>
        Diferença média: carga {n(r.media_abs.carga, 1)}% · NP {n(r.media_abs.np, 1)}% · IF {n(r.media_abs.if_, 1)}%</T> : null}
      {r.forma ? <T estilo={{ fontSize: 12.5 }}>
        Em {dataCurta(r.forma.data)}: Condição {n(r.forma.condicao_wattwise)} vs {n(r.forma.condicao_intervals)} ·
        Fadiga {n(r.forma.fadiga_wattwise)} vs {n(r.forma.fadiga_intervals)}</T> : null}
      {r.so_no_intervals > 0 ? <T estilo={{ fontSize: 12, color: cor.tinta2 }}>
        {r.so_no_intervals} volta(s) estão só no Intervals (sem ficheiro ou ainda por importar): contam lá e não aqui.</T> : null}
      {mostrar.map((x) => <Linha key={x.data + x.minutos} x={x} />)}
      {r.linhas.length > 6 ? <Botao secundario texto={todas ? 'Mostrar menos' : `Ver as ${r.linhas.length} voltas`} aoTocar={() => setTodas(!todas)} /> : null}
      <T estilo={{ fontSize: 11.5, color: cor.tinta3 }}>Só compara; não muda nada na Wattwise nem no Intervals.</T>
    </View>
  );
}
