/** Escolha do objetivo: para que usas a Wattwise? (D-117) */
import React from 'react';
import { Pressable, View } from 'react-native';

import { OBJETIVOS } from '../api';
import { T } from './base';
import { cor, letra } from '../tema';

export function EscolhaObjetivo({ valor, aoMudar, comProva, temProvas = false }:
  { valor: string; aoMudar: (id: string) => void; comProva: boolean; temProvas?: boolean }) {
  return (
    <View accessibilityRole="radiogroup" accessibilityLabel="Objetivo" style={{ gap: 6 }}>
      {OBJETIVOS.filter((o) => comProva || o.id !== 'prova').map((o) => {
        const sel = o.id === valor;
        const bloqueado = o.id === 'prova' && !temProvas;
        return (
          <Pressable key={o.id} accessibilityRole="radio" accessibilityState={{ checked: sel, disabled: bloqueado }}
            onPress={() => !bloqueado && aoMudar(o.id)}
            style={{ padding: 12, borderRadius: 14, borderWidth: 1.5, borderColor: sel ? cor.tinta : cor.linha,
              backgroundColor: sel ? cor.tinta : cor.superficie, opacity: bloqueado ? 0.55 : 1 }}>
            <T estilo={{ fontFamily: letra.negrito, fontSize: 14.5, color: sel ? cor.lima : cor.tinta }}>{o.nome}</T>
            <T estilo={{ fontSize: 12.5, lineHeight: 17, color: sel ? '#E5E7EB' : cor.tinta2 }}>
              {bloqueado ? 'Junta primeiro a prova em "As minhas provas", em baixo.' : o.desc}
            </T>
          </Pressable>
        );
      })}
    </View>
  );
}
