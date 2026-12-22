/** Guia do treino: para que serve, no que ajuda, como se faz, como deves sentir e dicas (D-082). */
import React from 'react';
import { View } from 'react-native';

import { Guia } from '../api';
import { EtiquetaSecao, T } from './base';
import { cor, letra } from '../tema';

function Lista({ itens, marca }: { itens: string[]; marca: string }) {
  return (
    <View style={{ gap: 5 }}>
      {itens.map((x, i) => (
        <View key={i} style={{ flexDirection: 'row', gap: 8 }}>
          <T estilo={{ fontSize: 13, lineHeight: 19, color: cor.tinta2, width: 14 }}>{marca === 'n' ? `${i + 1}.` : marca}</T>
          <T estilo={{ flex: 1, fontSize: 13.5, lineHeight: 19 }}>{x}</T>
        </View>
      ))}
    </View>
  );
}

export function GuiaTreino({ guia, compacto }: { guia: Guia; compacto?: boolean }) {
  return (
    <View style={{ gap: 12 }}>
      <T estilo={{ fontFamily: letra.negrito, fontSize: 14.5, lineHeight: 20 }}>{guia.objetivo}</T>
      <View style={{ gap: 6 }}>
        <EtiquetaSecao>NO QUE TE VAI AJUDAR</EtiquetaSecao>
        <Lista itens={guia.ajuda} marca="✓" />
      </View>
      <View style={{ gap: 6 }}>
        <EtiquetaSecao>COMO SE FAZ</EtiquetaSecao>
        <Lista itens={guia.como} marca="n" />
      </View>
      <View style={{ gap: 4 }}>
        <EtiquetaSecao>COMO TE DEVES SENTIR</EtiquetaSecao>
        <T estilo={{ fontSize: 13.5, lineHeight: 19 }}>{guia.sensacao}</T>
      </View>
      {!compacto && guia.dicas.length ? (
        <View style={{ gap: 6 }}>
          <EtiquetaSecao>DICAS</EtiquetaSecao>
          <Lista itens={guia.dicas} marca="•" />
        </View>
      ) : null}
    </View>
  );
}
