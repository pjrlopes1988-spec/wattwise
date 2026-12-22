/** Entrada na Wattwise: criar conta ou entrar com email e palavra-passe (D-078). */
import React, { useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';

import { api, ErroApi } from '../api';
import { Botao, Cartao, Heroi, T } from '../componentes/base';
import { AvisoErro, Campo } from '../componentes/formulario';
import { cor, letra } from '../tema';

export function Entrar({ aoEntrar }: { aoEntrar: () => void }) {
  const [modo, setModo] = useState<'criar' | 'entrar'>('criar');
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [codigo, setCodigo] = useState('');
  const [pedeCodigo, setPedeCodigo] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);

  async function enviar() {
    setErro(null); setAEnviar(true);
    try {
      if (modo === 'criar') await api.inscrever(email, senha, codigo);
      else await api.entrar(email, senha);
      aoEntrar();
    } catch (e) {
      if (e instanceof ErroApi && e.estado === 403 && modo === 'criar') setPedeCodigo(true);
      setErro(e instanceof ErroApi ? e.message : 'Sem ligação ao servidor. Tenta outra vez.');
    } finally { setAEnviar(false); }
  }

  const criar = modo === 'criar';
  return (
    <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 28, gap: 16 }} keyboardShouldPersistTaps="handled">
      <Heroi estilo={{ gap: 8 }}>
        <T estilo={{ fontFamily: letra.titulo, fontSize: 30, color: '#FFFFFF' }}>watt<T estilo={{ fontFamily: letra.titulo, fontSize: 30, color: cor.lima }}>wise</T></T>
        <T estilo={{ color: cor.heroiMuted, fontSize: 14.5, lineHeight: 21 }}>
          O teu treinador de ciclismo adaptativo. Todos os dias diz-te o treino certo, conforme o que fizeste, como dormiste e como te sentes.
        </T>
      </Heroi>

      <Cartao estilo={{ gap: 14, padding: 18 }}>
        <View accessibilityRole="tablist" style={{ flexDirection: 'row', backgroundColor: cor.fundo, borderRadius: 12, padding: 4 }}>
          {(['criar', 'entrar'] as const).map((m) => (
            <Pressable key={m} accessibilityRole="tab" accessibilityState={{ selected: modo === m }} onPress={() => { setModo(m); setErro(null); }}
              style={{ flex: 1, minHeight: 40, borderRadius: 9, alignItems: 'center', justifyContent: 'center', backgroundColor: modo === m ? cor.tinta : 'transparent' }}>
              <T estilo={{ fontFamily: letra.negrito, color: modo === m ? cor.lima : cor.tinta2 }}>{m === 'criar' ? 'Criar conta' : 'Entrar'}</T>
            </Pressable>
          ))}
        </View>
        <Campo rotulo="Email" value={email} onChangeText={setEmail} autoCapitalize="none" autoComplete="email" keyboardType="email-address" placeholder="nome@exemplo.pt" />
        <Campo rotulo="Palavra-passe" value={senha} onChangeText={setSenha} secureTextEntry autoComplete={criar ? 'new-password' : 'current-password'}
          ajuda={criar ? 'Pelo menos 10 caracteres.' : undefined} onSubmitEditing={enviar} />
        {criar && pedeCodigo ? <Campo rotulo="Código de convite" value={codigo} onChangeText={setCodigo} autoCapitalize="none"
          ajuda="Nesta fase de testes, a inscrição pede um código de convite." /> : null}
        <AvisoErro texto={erro} />
        <Botao texto={aEnviar ? 'Um momento…' : criar ? 'Criar conta' : 'Entrar'} aoTocar={enviar} desativado={aEnviar || !email || !senha} />
      </Cartao>
      <T estilo={{ fontSize: 12, color: cor.tinta2, textAlign: 'center', lineHeight: 18 }}>
        Os teus dados ficam em servidores na União Europeia e só tu os vês. Podes apagar a conta e todos os dados quando quiseres.
      </T>
    </ScrollView>
  );
}
