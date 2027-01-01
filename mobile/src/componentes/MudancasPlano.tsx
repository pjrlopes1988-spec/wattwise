/** "Porque é que o plano mudou?" (D-115): o último ajuste ao plano, dia a dia, e o histórico. */
import React, { useState } from 'react';
import { Pressable, View } from 'react-native';

import { api, MudancaPlano } from '../api';
import { Cartao, EtiquetaSecao, T } from './base';
import { cor, letra } from '../tema';

const SEM = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
function dia(d: string) {
  const x = new Date(`${d}T12:00:00`);
  return `${SEM[x.getDay()]} ${d.slice(8)}/${d.slice(5, 7)}`;
}
const tr = (t: { nome: string; minutos: number; papel: string }) => (t.papel === 'prova' ? t.nome : `${t.nome} ${t.minutos} min`);

function Linhas({ m }: { m: MudancaPlano }) {
  return (
    <View style={{ gap: 4 }}>
      {m.mudancas.slice(0, 8).map((x) => (
        <View key={x.data} style={{ flexDirection: 'row', gap: 8 }}>
          <T estilo={{ width: 64, fontSize: 12.5, color: cor.tinta2, fontFamily: letra.semi }}>{dia(x.data)}</T>
          <T estilo={{ flex: 1, fontSize: 12.5, lineHeight: 17 }}>
            {x.antes && x.depois ? <><T estilo={{ fontSize: 12.5, color: cor.tinta3, textDecorationLine: 'line-through' }}>{tr(x.antes)}</T> → {tr(x.depois)}</>
              : x.depois ? `Novo: ${tr(x.depois)}` : `Sem treino (era ${tr(x.antes!)})`}
          </T>
        </View>
      ))}
      {m.mudancas.length > 8 ? <T estilo={{ fontSize: 12, color: cor.tinta2 }}>e mais {m.mudancas.length - 8} dias.</T> : null}
    </View>
  );
}

export function PlanoMudou({ atleta, m }: { atleta: number; m: MudancaPlano & { total: number } }) {
  const [aberto, setAberto] = useState(false);
  const [hist, setHist] = useState<MudancaPlano[] | null>(null);
  return (
    <Cartao estilo={{ gap: 8, borderWidth: 1, borderColor: '#D9F99D' }}>
      <Pressable accessibilityRole="button" onPress={() => setAberto(!aberto)} style={{ gap: 4 }}>
        <EtiquetaSecao>{`O PLANO MUDOU · ${m.em.slice(8)}/${m.em.slice(5, 7)}`}</EtiquetaSecao>
        <T estilo={{ fontSize: 14, lineHeight: 20, fontFamily: letra.semi }}>{m.texto}</T>
        <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>
          {m.mudancas.length} dia{m.mudancas.length === 1 ? '' : 's'} com mudanças{aberto ? '' : ' · toca para ver'}
        </T>
      </Pressable>
      {aberto ? (
        <>
          <Linhas m={m} />
          {m.total > 1 ? (
            hist ? (
              <View style={{ gap: 12, marginTop: 6 }}>
                {hist.slice(1).map((h, i) => (
                  <View key={i} style={{ gap: 4, borderTopWidth: 1, borderTopColor: cor.linha, paddingTop: 8 }}>
                    <T estilo={{ fontSize: 12, color: cor.tinta2, fontFamily: letra.negrito }}>{h.em.slice(8)}/{h.em.slice(5, 7)}</T>
                    <T estilo={{ fontSize: 13, lineHeight: 18 }}>{h.texto}</T>
                    <Linhas m={h} />
                  </View>
                ))}
              </View>
            ) : (
              <Pressable accessibilityRole="button" onPress={() => api.historicoPlano(atleta).then(setHist).catch(() => setHist([]))}
                style={{ minHeight: 40, justifyContent: 'center' }}>
                <T estilo={{ fontSize: 13, color: cor.tinta2, textDecorationLine: 'underline' }}>Ver as mudanças anteriores</T>
              </Pressable>
            )
          ) : null}
        </>
      ) : null}
    </Cartao>
  );
}
