/** Peças de formulário partilhadas: campo de texto com rótulo, caixa de confirmação e aviso de erro. */
import React from 'react';
import { Linking, Pressable, TextInput, View } from 'react-native';

import { BASE } from '../api';
import { cor, letra } from '../tema';
import { Icone, T } from './base';

export const estiloCampo = { minHeight: 46, borderRadius: 12, backgroundColor: cor.fundo, paddingHorizontal: 12, fontFamily: letra.corpo, fontSize: 15, color: cor.tinta };

export function Campo({ rotulo, ajuda, ...props }: { rotulo: string; ajuda?: string } & React.ComponentProps<typeof TextInput>) {
  return (
    <View style={{ gap: 6 }}>
      <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>{rotulo}</T>
      <TextInput accessibilityLabel={rotulo} placeholderTextColor="#9CA3AF" style={estiloCampo} {...props} />
      {ajuda ? <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{ajuda}</T> : null}
    </View>
  );
}

export function Caixa({ marcada, aoMudar, children }: { marcada: boolean; aoMudar: (v: boolean) => void; children: React.ReactNode }) {
  return (
    <Pressable accessibilityRole="checkbox" accessibilityState={{ checked: marcada }} onPress={() => aoMudar(!marcada)}
      style={{ flexDirection: 'row', gap: 10, alignItems: 'flex-start', minHeight: 44 }}>
      <View style={{ width: 24, height: 24, borderRadius: 7, marginTop: 1, alignItems: 'center', justifyContent: 'center',
        backgroundColor: marcada ? cor.tinta : 'transparent', borderWidth: marcada ? 0 : 1.5, borderColor: '#9CA3AF' }}>
        {marcada ? <Icone nome="check" cor={cor.lima} tamanho={14} espessura={3.2} /> : null}
      </View>
      <T estilo={{ flex: 1, fontSize: 13, lineHeight: 19 }}>{children}</T>
    </Pressable>
  );
}

export function AvisoErro({ texto }: { texto: string | null }) {
  if (!texto) return null;
  return <T estilo={{ backgroundColor: cor.perigoFundo, color: cor.perigoTexto, padding: 10, borderRadius: 12, fontSize: 13 }}>{texto}</T>;
}

/** "28/08/1988" ou "28-08-1988" → "1988-08-28" (null se a data não existir) */
export function dataISO(t: string): string | null {
  const m = /^\s*(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\s*$/.exec(t);
  if (!m) return null;
  const [d, mes, a] = [Number(m[1]), Number(m[2]), Number(m[3])];
  const x = new Date(Date.UTC(a, mes - 1, d));
  return x.getUTCDate() === d && x.getUTCMonth() === mes - 1 ? x.toISOString().slice(0, 10) : null;
}

/** "2027-05-10" → "10/05/2027" */
export const dataPT = (iso: string) => iso.split('-').reverse().join('/');

/** Ligações à política de privacidade e aos termos (páginas públicas do servidor, D-084). */
export function abrirPagina(caminho: '/privacidade' | '/termos') {
  const url = `${BASE}${caminho}`;
  if (typeof window !== 'undefined' && typeof window.open === 'function') window.open(url, '_blank', 'noopener');
  else Linking.openURL(url);
}

export function LigacoesLegais({ centro = true }: { centro?: boolean }) {
  return (
    <View style={{ flexDirection: 'row', gap: 18, justifyContent: centro ? 'center' : 'flex-start' }}>
      {([['/privacidade', 'Política de privacidade'], ['/termos', 'Termos de utilização']] as const).map(([c, n]) => (
        <Pressable key={c} accessibilityRole="link" onPress={() => abrirPagina(c)} style={{ minHeight: 40, justifyContent: 'center' }}>
          <T estilo={{ fontSize: 12.5, color: cor.tinta2, fontFamily: letra.semi, textDecorationLine: 'underline' }}>{n}</T>
        </Pressable>
      ))}
    </View>
  );
}
