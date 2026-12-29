/** O atleta abre o convite do treinador (/?convite=CÓDIGO) e cria a conta ligada ao perfil que já existe (D-091). */
import React, { useEffect, useState } from 'react';
import { ScrollView, View } from 'react-native';

import { api, ErroApi } from '../api';
import { Botao, Cartao, Heroi, Logo, T } from '../componentes/base';
import { AvisoErro, Caixa, Campo, LigacoesLegais } from '../componentes/formulario';
import { cor, letra } from '../tema';

export function Convite({ codigo, aoEntrar, ignorar }: { codigo: string; aoEntrar: () => void; ignorar: () => void }) {
  const [nome, setNome] = useState<string | null>(null);
  const [invalido, setInvalido] = useState<string | null>(null);
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [consent, setConsent] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);

  useEffect(() => {
    api.verConvite(codigo).then((r) => setNome(r.nome))
      .catch((e) => setInvalido(e instanceof ErroApi ? e.message : 'Sem ligação ao servidor. Tenta outra vez.'));
  }, [codigo]);

  async function aceitar() {
    setErro(null); setAEnviar(true);
    try {
      await api.aceitarConvite(codigo, email, senha);
      if (typeof window !== 'undefined' && window.history) window.history.replaceState(null, '', '/');
      aoEntrar();
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Sem ligação ao servidor. Tenta outra vez.');
    } finally { setAEnviar(false); }
  }

  return (
    <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 28, gap: 16 }} keyboardShouldPersistTaps="handled">
      <Heroi estilo={{ gap: 8 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <Logo tamanho={40} fundo={null} />
          <T estilo={{ fontFamily: letra.titulo, fontSize: 30, color: '#FFFFFF' }}>watt<T estilo={{ fontFamily: letra.titulo, fontSize: 30, color: cor.lima }}>wise</T></T>
        </View>
        <T estilo={{ color: '#FFFFFF', fontFamily: letra.negrito, fontSize: 18 }}>
          {nome ? `Olá ${nome}, o teu treinador convidou-te` : 'O teu treinador convidou-te'}
        </T>
        <T estilo={{ color: cor.heroiMuted, fontSize: 14.5, lineHeight: 21 }}>
          O teu perfil já está pronto, com as voltas do Intervals.icu e o plano. Cria a tua conta para veres o treino de cada dia, o calendário e o teu progresso.
        </T>
      </Heroi>

      {invalido ? (
        <Cartao estilo={{ gap: 12, padding: 18 }}>
          <T estilo={{ fontFamily: letra.negrito }}>Este convite não funciona</T>
          <T estilo={{ color: cor.tinta2, lineHeight: 20 }}>{invalido}</T>
          <Botao secundario texto="Ir para a entrada" aoTocar={ignorar} />
        </Cartao>
      ) : (
        <Cartao estilo={{ gap: 14, padding: 18 }}>
          <Campo rotulo="O teu email" value={email} onChangeText={setEmail} autoCapitalize="none" autoComplete="email" keyboardType="email-address" placeholder="nome@exemplo.pt" />
          <Campo rotulo="Escolhe uma palavra-passe" value={senha} onChangeText={setSenha} secureTextEntry autoComplete="new-password"
            ajuda="Pelo menos 10 caracteres. É com ela que entras daqui para a frente." />
          <Caixa marcada={consent} aoMudar={setConsent}>
            Autorizo a Wattwise a tratar os meus dados de treino e de saúde (frequência cardíaca, variabilidade cardíaca, sono, peso) só para me
            dar o treino adequado. Posso retirar esta autorização e apagar tudo quando quiser.
          </Caixa>
          <AvisoErro texto={erro} />
          <Botao texto={aEnviar ? 'Um momento…' : 'Criar a minha conta'} aoTocar={aceitar} desativado={aEnviar || !email || !senha || !consent || !nome} />
          <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 18 }}>
            Ao criares a conta aceitas os termos de utilização. Os teus dados de treino e de saúde ficam em servidores na União Europeia.
          </T>
        </Cartao>
      )}
      <LigacoesLegais />
    </ScrollView>
  );
}
