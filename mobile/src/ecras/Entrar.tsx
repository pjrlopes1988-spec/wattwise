/** Entrada na Wattwise: criar conta ou entrar com email e palavra-passe (D-078). */
import React, { useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';

import { api, ErroApi } from '../api';
import { Botao, Cartao, Heroi, Logo, T } from '../componentes/base';
import { AvisoErro, Campo, LigacoesLegais } from '../componentes/formulario';
import { cor, letra } from '../tema';

export function Entrar({ aoEntrar, codigoRecuperar }: { aoEntrar: () => void; codigoRecuperar?: string | null }) {
  const [modo, setModo] = useState<'criar' | 'entrar' | 'recuperar' | 'nova'>(codigoRecuperar ? 'nova' : 'criar');
  const [info, setInfo] = useState<string | null>(null);
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [codigo, setCodigo] = useState('');
  const [pedeCodigo, setPedeCodigo] = useState(false);
  const [gratis, setGratis] = useState('');
  const [temGratis, setTemGratis] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);

  async function enviar() {
    setErro(null); setAEnviar(true);
    try {
      if (modo === 'recuperar') { setInfo((await api.recuperarSenha(email)).mensagem); return; }
      if (modo === 'nova') {
        await api.novaSenha(codigoRecuperar ?? '', senha);
        if (typeof window !== 'undefined' && window.history) window.history.replaceState(null, '', '/');
      } else if (modo === 'criar') await api.inscrever(email, senha, codigo, gratis.trim());
      else await api.entrar(email, senha);
      aoEntrar();
    } catch (e) {
      if (e instanceof ErroApi && e.estado === 403 && modo === 'criar') setPedeCodigo(true);
      setErro(e instanceof ErroApi ? e.message : 'Sem ligação ao servidor. Tenta outra vez.');
    } finally { setAEnviar(false); }
  }

  const criar = modo === 'criar';
  const voltar = () => { setModo('entrar'); setErro(null); setInfo(null); };
  if (modo === 'recuperar' || modo === 'nova') {
    const nova = modo === 'nova';
    return (
      <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 28, gap: 16 }} keyboardShouldPersistTaps="handled">
        <Cartao estilo={{ gap: 14, padding: 18 }}>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 22 }}>{nova ? 'Escolhe uma nova palavra-passe' : 'Esqueceste-te da palavra-passe?'}</T>
          <T estilo={{ color: cor.tinta2, lineHeight: 20 }}>
            {nova ? 'Depois de guardares, entras logo e as sessões abertas noutros aparelhos terminam.'
              : 'Escreve o email da tua conta. Enviamos-te uma ligação para escolheres uma nova.'}
          </T>
          {nova ? <Campo rotulo="Nova palavra-passe" value={senha} onChangeText={setSenha} secureTextEntry autoComplete="new-password"
            ajuda="Pelo menos 10 caracteres." onSubmitEditing={enviar} />
            : <Campo rotulo="Email" value={email} onChangeText={setEmail} autoCapitalize="none" autoComplete="email" keyboardType="email-address" placeholder="nome@exemplo.pt" />}
          {info ? <T estilo={{ backgroundColor: cor.avisoFundo, color: cor.avisoTexto, padding: 10, borderRadius: 12, fontSize: 13 }}>{info}</T> : null}
          <AvisoErro texto={erro} />
          {!info ? <Botao texto={aEnviar ? 'Um momento…' : nova ? 'Guardar e entrar' : 'Enviar ligação'} aoTocar={enviar}
            desativado={aEnviar || (nova ? !senha : !email)} /> : null}
          <Botao secundario texto="Voltar à entrada" aoTocar={voltar} />
        </Cartao>
      </ScrollView>
    );
  }
  return (
    <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 28, gap: 16 }} keyboardShouldPersistTaps="handled">
      <Heroi estilo={{ gap: 8 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <Logo tamanho={40} fundo={null} />
          <T estilo={{ fontFamily: letra.titulo, fontSize: 30, color: '#FFFFFF' }}>watt<T estilo={{ fontFamily: letra.titulo, fontSize: 30, color: cor.lima }}>wise</T></T>
        </View>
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
        {criar && temGratis ? <Campo rotulo="Código do treinador" value={gratis} onChangeText={setGratis} autoCapitalize="characters"
          placeholder="ex.: EQUIPA2027" ajuda="Com o código do teu treinador, a Wattwise fica grátis. Só o escreves agora: depois entras só com email e palavra-passe." /> : null}
        {criar && !temGratis ? (
          <Pressable accessibilityRole="button" onPress={() => setTemGratis(true)} style={{ minHeight: 36, justifyContent: 'center' }}>
            <T estilo={{ color: cor.tinta2, fontFamily: letra.semi, textDecorationLine: 'underline', fontSize: 13.5 }}>Tens um código do treinador?</T>
          </Pressable>
        ) : null}
        <AvisoErro texto={erro} />
        <Botao texto={aEnviar ? 'Um momento…' : criar ? 'Criar conta' : 'Entrar'} aoTocar={enviar} desativado={aEnviar || !email || !senha} />
        {!criar ? (
          <Pressable accessibilityRole="button" onPress={() => { setModo('recuperar'); setErro(null); }} style={{ minHeight: 40, alignItems: 'center', justifyContent: 'center' }}>
            <T estilo={{ color: cor.tinta2, fontFamily: letra.semi, textDecorationLine: 'underline' }}>Esqueci-me da palavra-passe</T>
          </Pressable>
        ) : null}
      </Cartao>
      <T estilo={{ fontSize: 12, color: cor.tinta2, textAlign: 'center', lineHeight: 18 }}>
        Os teus dados de treino e de saúde ficam em servidores na União Europeia e só tu os vês. Podes apagar a conta e todos os dados quando quiseres.
        {criar ? ' Ao criares a conta aceitas os termos de utilização.' : ''}
      </T>
      <LigacoesLegais />
    </ScrollView>
  );
}
