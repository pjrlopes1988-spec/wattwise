/** Cartão "Como acordaste": o que o motor usou hoje, vindo do relógio (Intervals.icu) ou da resposta (D-112). */
import React from 'react';
import { View } from 'react-native';

import { Hoje, ProntidaoJ } from '../api';
import { Cartao, EtiquetaSecao, T } from './base';
import { cor, letra } from '../tema';

const QUAL = ['', 'ótima', 'boa', 'razoável', 'má'];
const EST: Record<string, { txt: string; cor: string }> = {
  normal: { txt: 'no teu normal', cor: cor.ok }, dentro: { txt: 'no teu normal', cor: cor.ok },
  abaixo: { txt: 'abaixo do normal', cor: cor.avisoTexto }, acima: { txt: 'acima do normal', cor: cor.avisoTexto },
  a_calibrar: { txt: 'a aprender o teu normal', cor: cor.tinta3 }, sem_dados_recentes: { txt: 'sem dados recentes', cor: cor.tinta3 },
};

function Linha({ rotulo, valor, nota, corNota }: { rotulo: string; valor: string; nota?: string; corNota?: string }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'baseline', gap: 8 }}>
      <T estilo={{ width: 92, fontSize: 12.5, color: cor.tinta2 }}>{rotulo}</T>
      <T estilo={{ fontFamily: letra.semi, fontSize: 14 }}>{valor}</T>
      {nota ? <T estilo={{ fontSize: 12, color: corNota ?? cor.tinta3, flexShrink: 1 }}>{nota}</T> : null}
    </View>
  );
}

export function CartaoProntidao({ p, h }: { p: ProntidaoJ; h: Hoje }) {
  const s = p.sensacoes;
  const temAlgo = p.sono.horas != null || p.sono.qualidade != null || p.vfc || p.fc_repouso || s;
  if (!temAlgo) return null;
  // só diz "do teu relógio" quando algum valor veio mesmo do Intervals.icu (o questionário manual não conta)
  const doRelogio = p.sono.fonte === 'intervals' || s?.fonte === 'intervals' || p.vfc?.fonte === 'intervals' || p.fc_repouso?.fonte === 'intervals';
  const mudou = h.estado === 'amarelo' || h.estado === 'vermelho';
  const est = (e?: string) => (e ? EST[e] : undefined);
  const sens = s ? [
    s.cansaco != null && s.cansaco >= 4 ? 'cansado' : null, s.dores != null && s.dores >= 4 ? 'com dores' : null,
    s.stress != null && s.stress >= 4 ? 'com stress' : null, s.humor != null && s.humor <= 2 ? 'em baixo' : null,
  ].filter(Boolean) : [];
  return (
    <Cartao estilo={{ gap: 8 }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <EtiquetaSecao>COMO ACORDASTE</EtiquetaSecao>
        {doRelogio ? <T estilo={{ fontSize: 11, color: cor.tinta3 }}>do teu relógio, via Intervals.icu</T> : null}
      </View>
      {p.sono.horas != null || p.sono.qualidade != null ? (
        <Linha rotulo="Sono" valor={p.sono.horas != null ? `${String(p.sono.horas).replace('.', ',')} h` : '—'}
          nota={p.sono.qualidade ? `qualidade ${QUAL[p.sono.qualidade]}` : undefined}
          corNota={p.sono.qualidade === 4 ? cor.avisoTexto : undefined} />
      ) : null}
      {p.vfc ? <Linha rotulo="VFC" valor={p.vfc.ms != null ? `${Math.round(p.vfc.ms)} ms` : '—'} nota={est(p.vfc.estado)?.txt} corNota={est(p.vfc.estado)?.cor} /> : null}
      {p.fc_repouso ? <Linha rotulo="FC repouso" valor={p.fc_repouso.bpm != null ? `${Math.round(p.fc_repouso.bpm)} bpm` : '—'}
        nota={est(p.fc_repouso.estado)?.txt} corNota={est(p.fc_repouso.estado)?.cor} /> : null}
      {s ? <Linha rotulo="Sensações" valor={sens.length ? sens.join(', ') : 'bem'} nota={s.fonte === 'intervals' ? 'registadas no Intervals' : undefined}
        corNota={cor.tinta3} /> : null}
      <T estilo={{ fontSize: 12.5, lineHeight: 18, color: mudou ? cor.avisoTexto : cor.tinta2, fontFamily: mudou ? letra.semi : letra.corpo }}>
        {mudou ? 'Por isto, ajustámos o treino de hoje.' : 'Está tudo dentro do normal: o treino fica como planeado.'}
        {s?.fonte === 'intervals' ? ' Se te sentes diferente, responde à manhã: a tua resposta manda.' : ''}
      </T>
    </Cartao>
  );
}
