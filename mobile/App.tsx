/** Wattwise — app do atleta. Entrada com conta (D-078); separadores Hoje, Semana, Progresso, Perfil (spec 8.3).
 *  O separador Atletas (área do treinador) só aparece a administradores. */
import { InterTight_700Bold, InterTight_800ExtraBold } from '@expo-google-fonts/inter-tight';
import { Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold, useFonts } from '@expo-google-fonts/inter';
import { StatusBar } from 'expo-status-bar';
import React, { useEffect, useState } from 'react';
import { Pressable, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';

import { api, carregarSessao, Eu, quandoSessaoTerminar } from './src/api';
import { Icone, T } from './src/componentes/base';
import { Atletas } from './src/ecras/Atletas';
import { Convite } from './src/ecras/Convite';
import { Entrar } from './src/ecras/Entrar';
import { FTP } from './src/ecras/FTP';
import { Galeria } from './src/ecras/Galeria';
import { EcraSubscrever } from './src/componentes/Subscricao';
import { Hoje } from './src/ecras/Hoje';
import { Inscricao } from './src/ecras/Inscricao';
import { Manha } from './src/ecras/Manha';
import { Perfil } from './src/ecras/Perfil';
import { Progresso } from './src/ecras/Progresso';
import { Semana } from './src/ecras/Semana';
import { cor, letra } from './src/tema';

type Separador = 'atletas' | 'hoje' | 'semana' | 'progresso' | 'perfil';
const SEPARADORES: [Separador, string, 'grupo' | 'relogio' | 'calendario' | 'grafico' | 'pessoa'][] = [
  ['atletas', 'Atletas', 'grupo'], ['hoje', 'Hoje', 'relogio'], ['semana', 'Calendário', 'calendario'],
  ['progresso', 'Progresso', 'grafico'], ['perfil', 'Perfil', 'pessoa'],
];

const AVISOS_INTERVALS: Record<string, string> = {
  ligado: 'Intervals.icu ligado. As tuas voltas estão a entrar: daqui a um minuto vê o Progresso.',
  recusado: 'A ligação ao Intervals.icu não foi autorizada.',
  ja_ligado: 'Essa conta do Intervals.icu já está ligada a outra conta da Wattwise.',
  erro: 'Não foi possível ligar ao Intervals.icu. Tenta outra vez a partir do Perfil.',
  'pagamento:sucesso': 'Obrigado! A tua subscrição está a ser ativada (pode demorar alguns segundos).',
  'pagamento:cancelado': 'O pagamento não foi concluído. Podes subscrever quando quiseres, no Perfil.',
};
const AVISOS_BONS = ['ligado', 'pagamento:sucesso'];

// no computador, a app fica numa coluna centrada (como no telemóvel) em vez de esticada
const LARGURA_MAX = 760;

export default function App() {
  const [fontes] = useFonts({ Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold, InterTight_700Bold, InterTight_800ExtraBold });
  const [fase, setFase] = useState<'a_carregar' | 'entrar' | 'app'>('a_carregar');
  const [eu, setEu] = useState<Eu | null>(null);
  const [atleta, setAtleta] = useState<number | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [sep, setSep] = useState<Separador>('hoje');
  const [nomeAtleta, setNomeAtleta] = useState<string | null>(null);
  const [sobreposto, setSobreposto] = useState<'manha' | 'ftp' | 'galeria' | null>(null);
  const [galeria, setGaleria] = useState<{ escolher: boolean; estado?: 'verde' | 'amarelo' | 'vermelho' | 'bloqueado' }>({ escolher: false });
  const [versao, setVersao] = useState(0);   // força recarregar depois de guardar
  // ligação do email de recuperação: https://…/?recuperar=CÓDIGO (só na versão web)
  // regresso do Intervals.icu depois de "Ligar com Intervals": /?intervals=ligado|recusado|erro|ja_ligado
  // regresso do Stripe: /?pagamento=sucesso|cancelado
  const [avisoIntervals, setAvisoIntervals] = useState(() => {
    if (typeof window === 'undefined' || !window.location) return null;
    const q = new URLSearchParams(window.location.search);
    return q.get('intervals') ?? (q.get('pagamento') ? `pagamento:${q.get('pagamento')}` : null);
  });
  const [codigoRecuperar] = useState(() =>
    typeof window !== 'undefined' && window.location ? new URLSearchParams(window.location.search).get('recuperar') : null);
  // convite do treinador para um atleta: /?convite=CÓDIGO (D-091)
  const [codigoConvite, setCodigoConvite] = useState(() =>
    typeof window !== 'undefined' && window.location ? new URLSearchParams(window.location.search).get('convite') : null);

  const sairDaConta = () => { setEu(null); setAtleta(null); setNomeAtleta(null); setSep('hoje'); setSobreposto(null); setFase('entrar'); };
  async function entrarNaApp() {
    try {
      setErro(null);
      const e = await api.eu();
      setEu(e); setAtleta(e.atleta_id); setNomeAtleta(null); setSep(e.admin && e.atleta_id === null ? 'atletas' : 'hoje');
      setFase('app'); setVersao((v) => v + 1);
    } catch (e) {
      if (!(await carregarSessao())) setFase('entrar');
      else { setErro((e as Error).message); setFase('app'); }
    }
  }
  useEffect(() => {
    if (avisoIntervals && typeof window !== 'undefined' && window.history) window.history.replaceState(null, '', '/');
    quandoSessaoTerminar(sairDaConta);
    carregarSessao().then((ha) => (ha && !codigoRecuperar && !codigoConvite ? entrarNaApp() : setFase('entrar')));
    // o aviso do Stripe (webhook) chega uns segundos depois do regresso: volta a perguntar o estado
    if (avisoIntervals === 'pagamento:sucesso') [4000, 12000].forEach((ms) => setTimeout(() => api.eu().then(setEu).catch(() => {}), ms));
  }, []);
  const semAcesso = !!eu && eu.acesso.obrigatorio && eu.acesso.estado === 'expirada' && eu.atleta_id === atleta;

  if (!fontes || fase === 'a_carregar') return <View style={{ flex: 1, backgroundColor: cor.fundo }} />;
  const fechar = () => { setSobreposto(null); setVersao((v) => v + 1); };
  const abrirAtleta = (id: number, nome: string) => { setAtleta(id); setNomeAtleta(nome); setSep('hoje'); setVersao((v) => v + 1); };
  const separadores = SEPARADORES.filter(([id]) => id !== 'atletas' || eu?.admin);
  const semPerfil = fase === 'app' && eu !== null && eu.atleta_id === null && !eu.admin;
  const coluna = { flex: 1, width: '100%' as const, maxWidth: LARGURA_MAX, alignSelf: 'center' as const };

  if (fase === 'entrar' || semPerfil) {
    return (
      <SafeAreaProvider>
        <SafeAreaView style={{ flex: 1, backgroundColor: cor.fundo }}>
          <StatusBar style="dark" />
          <View style={coluna}>
            {fase === 'entrar' && codigoConvite ? <Convite codigo={codigoConvite} aoEntrar={() => { setCodigoConvite(null); entrarNaApp(); }}
              ignorar={() => { setCodigoConvite(null); if (typeof window !== 'undefined' && window.history) window.history.replaceState(null, '', '/'); }} />
              : fase === 'entrar' ? <Entrar aoEntrar={entrarNaApp} codigoRecuperar={codigoRecuperar} />
              : <Inscricao aoCriar={entrarNaApp} sair={() => api.sair().then(sairDaConta)} />}
          </View>
        </SafeAreaView>
      </SafeAreaProvider>
    );
  }

  return (
    <SafeAreaProvider>
      <SafeAreaView style={{ flex: 1, backgroundColor: cor.fundo }} edges={['top']}>
        <StatusBar style="dark" />
        <View style={coluna}>
          {erro ? <T estilo={{ padding: 20 }}>Sem ligação ao servidor: {erro}</T> : null}
          {avisoIntervals ? (
            <Pressable accessibilityRole="button" onPress={() => setAvisoIntervals(null)}
              style={{ margin: 16, marginBottom: 0, padding: 12, borderRadius: 12, backgroundColor: AVISOS_BONS.includes(avisoIntervals) ? cor.lima : cor.avisoFundo }}>
              <T estilo={{ fontFamily: letra.semi, color: AVISOS_BONS.includes(avisoIntervals) ? cor.tinta : cor.avisoTexto }}>
                {AVISOS_INTERVALS[avisoIntervals] ?? AVISOS_INTERVALS.erro}  ✕
              </T>
            </Pressable>
          ) : null}
          {atleta !== null && sobreposto === 'manha' ? <Manha atleta={atleta} voltar={fechar} /> : null}
          {atleta !== null && sobreposto === 'ftp' ? <FTP atleta={atleta} voltar={fechar} /> : null}
          {atleta !== null && sobreposto === 'galeria' ? <Galeria atleta={atleta} escolher={galeria.escolher} estado={galeria.estado}
            voltar={(trocou) => { fechar(); if (trocou) setSep('hoje'); }} /> : null}
          {sep === 'atletas' && !sobreposto ? <View style={{ flex: 1 }} key={`atletas-${versao}`}><Atletas abrir={abrirAtleta} souEu={eu?.atleta_id === null ? entrarNaApp : undefined} /></View> : null}
          {atleta !== null && !sobreposto && sep !== 'atletas' && nomeAtleta && eu?.admin ? (
            <Pressable accessibilityRole="button" onPress={() => setSep('atletas')}
              style={{ flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 40, paddingHorizontal: 20, backgroundColor: cor.tinta }}>
              <Icone nome="voltar" cor={cor.lima} tamanho={16} espessura={2.4} />
              <T estilo={{ color: '#FFFFFF', fontSize: 13, fontFamily: letra.semi, flex: 1 }} numberOfLines={1}>A ver: {nomeAtleta}</T>
              <T estilo={{ color: cor.heroiMuted, fontSize: 12 }}>todos os atletas</T>
            </Pressable>
          ) : null}
          {atleta === null && sep !== 'atletas' ? (
            <View style={{ padding: 20, gap: 12 }}>
              <T estilo={{ fontFamily: letra.titulo, fontSize: 20 }}>Escolhe um atleta</T>
              <T estilo={{ color: cor.tinta2, lineHeight: 20 }}>No separador Atletas, toca num atleta para veres o dia, a semana e o progresso dele.</T>
            </View>
          ) : null}
          {atleta !== null && !sobreposto && sep !== 'atletas' ? (
            <View style={{ flex: 1 }} key={`${sep}-${versao}`}>
              {semAcesso && (sep === 'hoje' || sep === 'semana') ? <EcraSubscrever /> : null}
              {sep === 'hoje' && !semAcesso ? <Hoje atleta={atleta} abrirManha={() => setSobreposto('manha')}
                abrirGaleria={(estado) => { setGaleria({ escolher: true, estado }); setSobreposto('galeria'); }} /> : null}
              {sep === 'semana' && !semAcesso ? <Semana atleta={atleta} abrirGaleria={() => { setGaleria({ escolher: false }); setSobreposto('galeria'); }} /> : null}
              {sep === 'progresso' ? <Progresso atleta={atleta} /> : null}
              {sep === 'perfil' ? <Perfil atleta={atleta} abrirFTP={() => setSobreposto('ftp')}
                sair={() => api.sair().then(sairDaConta)} apagarConta={() => api.apagarConta().then(sairDaConta)}
                oauthIntervals={!!eu?.intervals_oauth} proprio={eu?.atleta_id === atleta}
                acesso={eu?.atleta_id === atleta ? eu?.acesso : undefined} /> : null}
            </View>
          ) : null}
        </View>
        {!sobreposto ? (
          <SafeAreaView edges={['bottom']} style={{ backgroundColor: cor.superficie, borderTopWidth: 1, borderTopColor: cor.neutro }}>
            <View accessibilityRole="tablist" style={{ flexDirection: 'row', height: 66, width: '100%', maxWidth: LARGURA_MAX, alignSelf: 'center' }}>
              {separadores.map(([id, rot, ic]) => {
                const ativo = id === sep;
                return (
                  <Pressable key={id} accessibilityRole="tab" accessibilityState={{ selected: ativo }} onPress={() => setSep(id)}
                    style={{ flex: 1, alignItems: 'center', justifyContent: 'center', gap: 3 }}>
                    <View style={{ width: 44, height: 28, borderRadius: 14, alignItems: 'center', justifyContent: 'center', backgroundColor: ativo ? cor.lima : 'transparent' }}>
                      <Icone nome={ic} cor={ativo ? cor.tinta : cor.tinta2} tamanho={20} espessura={ativo ? 2.2 : 2} />
                    </View>
                    <T estilo={{ fontSize: 11, fontFamily: ativo ? letra.negrito : letra.semi, color: ativo ? cor.tinta : cor.tinta2 }}>{rot}</T>
                  </Pressable>
                );
              })}
            </View>
          </SafeAreaView>
        ) : null}
      </SafeAreaView>
    </SafeAreaProvider>
  );
}
