/** Área do treinador: os atletas que treinas no Intervals.icu e o estado de cada um hoje (D-075). */
import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, Share, TextInput, View } from 'react-native';

import { api, ComCache, ErroApi, LinhaPainel, Painel, DISC_CURTA } from '../api';
import { resumoSinc } from './Perfil';
import { Botao, Cartao, EtiquetaSecao, Esqueleto, Heroi, Icone, Opcoes, T } from '../componentes/base';
import { cor, letra, sombra } from '../tema';

const ESTADO = {
  verde: { palavra: 'Pronto', fundo: '#22C55E' },
  amarelo: { palavra: 'Atenção', fundo: cor.aviso },
  vermelho: { palavra: 'Recuperar', fundo: '#F87171' },
  bloqueado: { palavra: 'Não treinar', fundo: '#F87171' },
};
const NIVEIS = ['iniciante', 'intermedio', 'avancado', 'competicao'];
const ROT_NIVEL = { iniciante: 'Inic.', intermedio: 'Interm.', avancado: 'Avanç.', competicao: 'Compet.' };
const DISCIPLINAS = ['estrada', 'btt_xco', 'btt_maratona', 'contrarrelogio', 'cronoescalada', 'gravel'];
const ROT_DISC = DISC_CURTA;

function haQuanto(iso: string | null, hoje: string): string {
  if (!iso) return 'sem voltas';
  const d = Math.round((new Date(hoje + 'T12:00:00').getTime() - new Date(iso + 'T12:00:00').getTime()) / 86400000);
  return d <= 0 ? 'hoje' : d === 1 ? 'ontem' : `há ${d} dias`;
}

function Selo({ estado }: { estado: LinhaPainel['estado'] }) {
  if (!estado) return null;
  const e = ESTADO[estado];
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 5, height: 24, paddingHorizontal: 9, borderRadius: 12, backgroundColor: e.fundo }}>
      <T estilo={{ fontFamily: letra.negrito, fontSize: 11.5 }}>{e.palavra}</T>
    </View>
  );
}

function Adicionar({ linha, aoAdicionar }: { linha: LinhaPainel; aoAdicionar: (id: number, n: number) => void }) {
  const [nivel, setNivel] = useState('intermedio');
  const [disc, setDisc] = useState('estrada');
  const [consent, setConsent] = useState(false);
  const [faltam, setFaltam] = useState<string[]>([]);
  const [nasc, setNasc] = useState('');
  const [sexo, setSexo] = useState<string | null>(null);
  const [peso, setPeso] = useState('');
  const [aEnviar, setAEnviar] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  async function enviar() {
    setErro(null); setAEnviar(true);
    const corpo: Record<string, unknown> = { consentimento_confirmado: consent, nivel, disciplina: disc };
    if (nasc) corpo.data_nascimento = nasc;
    if (sexo) corpo.sexo = sexo;
    if (peso) corpo.peso_kg = Number(peso.replace(',', '.'));
    try {
      const r = await api.adicionarDoIntervals(linha.intervals_id!, corpo);
      aoAdicionar(r.id, r.sincronizacao.importadas);
    } catch (e) {
      const d = e instanceof ErroApi ? (e.detalhe as { faltam?: string[] } | undefined) : undefined;
      if (d?.faltam) setFaltam(d.faltam);
      setErro((e as Error).message);
    } finally { setAEnviar(false); }
  }

  const campo = { minHeight: 44, borderRadius: 12, backgroundColor: cor.fundo, paddingHorizontal: 12, fontFamily: letra.corpo, fontSize: 15, color: cor.tinta };
  return (
    <View style={{ gap: 12, borderTopWidth: 1, borderTopColor: cor.linha, paddingTop: 12 }}>
      <T estilo={{ fontSize: 12.5, color: cor.tinta2, lineHeight: 18 }}>
        Nome, sexo, data de nascimento, peso, FTP e FC vêm do Intervals. Só falta isto:
      </T>
      <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13 }}>Nível</T>
        <Opcoes rotulo="Nível" valores={NIVEIS} valor={nivel} aoMudar={setNivel} rotulos={ROT_NIVEL} /></View>
      <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13 }}>Disciplina principal</T>
        <Opcoes rotulo="Disciplina" valores={DISCIPLINAS} valor={disc} aoMudar={setDisc} rotulos={ROT_DISC} colunas={3} /></View>
      {faltam.includes('data_nascimento') ? (
        <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13 }}>Data de nascimento</T>
          <TextInput accessibilityLabel="Data de nascimento" placeholder="AAAA-MM-DD" value={nasc} onChangeText={setNasc} style={campo} /></View>
      ) : null}
      {faltam.includes('sexo') ? (
        <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13 }}>Sexo</T>
          <Opcoes rotulo="Sexo" valores={['M', 'F']} valor={sexo} aoMudar={setSexo} rotulos={{ M: 'Masculino', F: 'Feminino' }} /></View>
      ) : null}
      {faltam.includes('peso_kg') ? (
        <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13 }}>Peso (kg)</T>
          <TextInput accessibilityLabel="Peso em kg" keyboardType="decimal-pad" placeholder="70" value={peso} onChangeText={setPeso} style={campo} /></View>
      ) : null}
      <Pressable accessibilityRole="checkbox" accessibilityState={{ checked: consent }} onPress={() => setConsent(!consent)}
        style={{ flexDirection: 'row', gap: 10, alignItems: 'flex-start', minHeight: 44 }}>
        <View style={{ width: 24, height: 24, borderRadius: 7, marginTop: 1, alignItems: 'center', justifyContent: 'center',
          backgroundColor: consent ? cor.tinta : 'transparent', borderWidth: consent ? 0 : 1.5, borderColor: '#9CA3AF' }}>
          {consent ? <Icone nome="check" cor={cor.lima} tamanho={14} espessura={3.2} /> : null}
        </View>
        <T estilo={{ flex: 1, fontSize: 13, lineHeight: 19 }}>
          O atleta deu-me consentimento para a Wattwise tratar os seus dados de treino e de saúde.
        </T>
      </Pressable>
      {erro ? <T estilo={{ backgroundColor: cor.perigoFundo, color: cor.perigoTexto, padding: 10, borderRadius: 12, fontSize: 13 }}>{erro}</T> : null}
      <Botao icone="mais" texto={aEnviar ? 'A importar as voltas…' : 'Adicionar e importar voltas'} aoTocar={enviar} desativado={!consent || aEnviar} />
    </View>
  );
}

/** Convite para o atleta entrar com a própria conta, e treinos no calendário pela chave do treinador (D-091). */
function AcessoAtleta({ a, aoMudar, souEu }: { a: LinhaPainel; aoMudar: () => void; souEu?: () => void }) {
  const [url, setUrl] = useState<string | null>(null);
  const [copiado, setCopiado] = useState(false);
  const [aMudar, setAMudar] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const id = a.wattwise_id!;
  async function convidar() {
    setErro(null);
    try { setUrl((await api.convidar(id)).url); setCopiado(false); } catch (e) { setErro((e as Error).message); }
  }
  async function copiar() {
    if (!url) return;
    try {
      const nav = (globalThis as { navigator?: { clipboard?: { writeText: (t: string) => Promise<void> } } }).navigator;
      if (nav?.clipboard) { await nav.clipboard.writeText(url); setCopiado(true); }
      else await Share.share({ message: `Entra na Wattwise com este convite: ${url}` });
    } catch { /* o atleta pode copiar à mão */ }
  }
  async function calendario(ativo: boolean) {
    setErro(null); setAMudar(true);
    try {
      const r = await api.calendarioTreinador(id, ativo);
      if (r.erro_envio) setErro(r.erro_envio);
      aoMudar();
    } catch (e) { setErro((e as Error).message); } finally { setAMudar(false); }
  }
  const chip = (texto: string, aoTocar: () => void, ativo = false, desativado = false) => (
    <Pressable accessibilityRole="button" onPress={aoTocar} disabled={desativado}
      style={{ minHeight: 36, paddingHorizontal: 12, borderRadius: 18, justifyContent: 'center',
        backgroundColor: ativo ? cor.tinta : cor.fundo, opacity: desativado ? 0.5 : 1 }}>
      <T estilo={{ fontSize: 12.5, fontFamily: letra.semi, color: ativo ? cor.lima : cor.tinta }}>{texto}</T>
    </Pressable>
  );
  return (
    <View style={{ gap: 6 }}>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
        {a.tem_conta ? <T estilo={{ fontSize: 12.5, color: cor.okTexto, fontFamily: letra.semi }}>✓ Tem conta</T>
          : chip(url ? 'Novo convite' : 'Convidar', convidar)}
        {!a.tem_conta && souEu ? chip('Este sou eu', async () => {
          setErro(null);
          try { await api.souEu(id); souEu(); } catch (e) { setErro((e as Error).message); }
        }) : null}
        {a.intervals_id ? chip(aMudar ? 'A enviar…' : a.calendario_treinador ? '✓ Treinos no Intervals' : 'Enviar treinos para o Intervals',
          () => calendario(!a.calendario_treinador), !!a.calendario_treinador, aMudar) : null}
      </View>
      {a.calendario_treinador && !erro ? <T estilo={{ fontSize: 12, color: a.erro_envio ? cor.perigo : cor.tinta2 }}>
        {a.erro_envio ?? (a.ultimo_envio ? 'Calendário do Intervals atualizado. Carrega outra vez para deixar de enviar.' : 'À espera do primeiro envio.')}</T> : null}
      {url ? (
        <View style={{ backgroundColor: cor.fundo, borderRadius: 12, padding: 10, gap: 6 }}>
          <T estilo={{ fontSize: 12, color: cor.tinta2 }}>Envia esta ligação a {a.nome?.split(' ')[0] ?? 'este atleta'}. Serve uma vez e vale 7 dias.</T>
          <T selectable estilo={{ fontSize: 12.5, fontFamily: letra.medio }}>{url}</T>
          {chip(copiado ? '✓ Copiada' : 'Copiar ligação', copiar)}
        </View>
      ) : null}
      {erro ? <T estilo={{ fontSize: 12, color: cor.perigo }}>{erro}</T> : null}
    </View>
  );
}

export function Atletas({ abrir, souEu }: { abrir: (id: number, nome: string) => void; souEu?: () => void }) {
  const [p, setP] = useState<ComCache<Painel> | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [aberto, setAberto] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [aLigar, setALigar] = useState<number | null>(null);
  const [aAtualizar, setAAtualizar] = useState(false);
  /** Botão atualizar: vai buscar as voltas novas ao Intervals de todos os atletas e recarrega a lista. */
  async function atualizar() {
    setAAtualizar(true); setMsg(null);
    try {
      const r = await api.sincronizarTodos();
      const n = Object.values(r).reduce((x, y) => x + y.importadas, 0);
      const erros = Object.values(r).filter((y) => y.erro).length;
      const strava = Object.values(r).reduce((x, y) => x + (y.strava ?? 0), 0);
      await carregar();
      const h = new Date().toLocaleTimeString('pt-PT', { hour: '2-digit', minute: '2-digit' });
      setMsg(`Atualizado às ${h}. ${n === 1 ? '1 volta nova' : `${n} voltas novas`}${erros ? ` · ${erros} com erro no Intervals` : ''}${strava ? ` · ${strava} vindas do Strava não podem entrar (o Strava não deixa partilhar o ficheiro)` : ''}.`);
    } catch (e) { setMsg((e as Error).message); await carregar(); } finally { setAAtualizar(false); }
  }

  const carregar = useCallback(async () => {
    try { setErro(null); setP(await api.painelComCache()); } catch (e) { setErro((e as Error).message); }
  }, []);
  useEffect(() => { carregar(); }, [carregar]);

  if (erro) return <View style={{ padding: 20, gap: 12 }}><T>Não foi possível carregar os atletas.</T><T estilo={{ color: cor.tinta2 }}>{erro}</T><Botao texto="Tentar outra vez" aoTocar={carregar} /></View>;
  if (!p) return <View style={{ padding: 20, gap: 14 }}><Esqueleto altura={44} /><Esqueleto altura={120} escuro /><Esqueleto altura={90} /><Esqueleto altura={90} /></View>;

  const { atletas, data, aviso } = p.dados;
  const naWattwise = atletas.filter((a) => a.wattwise_id !== null);
  const porAdicionar = atletas.filter((a) => a.wattwise_id === null);
  const semIntervals = naWattwise.filter((a) => !a.intervals_id);
  const conta = (e: string) => naWattwise.filter((a) => a.estado === e).length;

  return (
    <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 16, gap: 14 }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', minHeight: 44 }}>
        <T estilo={{ fontFamily: letra.titulo, fontSize: 22 }}>Os meus atletas</T>
        <Pressable accessibilityRole="button" accessibilityLabel="Atualizar" onPress={atualizar} disabled={aAtualizar}
          style={[{ width: 44, height: 44, borderRadius: 22, backgroundColor: cor.superficie, alignItems: 'center', justifyContent: 'center' }, sombra]}>
          {aAtualizar ? <ActivityIndicator color={cor.tinta} /> : <Icone nome="sinc" tamanho={19} espessura={2.2} />}
        </Pressable>
      </View>

      {p.offline ? <T estilo={{ fontSize: 12.5, color: cor.avisoTexto, backgroundColor: cor.avisoFundo, padding: 10, borderRadius: 12 }}>Sem rede: a mostrar a última lista guardada.</T> : null}
      {aviso ? <T estilo={{ fontSize: 12.5, color: cor.avisoTexto, backgroundColor: cor.avisoFundo, padding: 10, borderRadius: 12 }}>{aviso}</T> : null}
      {msg ? <T estilo={{ fontSize: 12.5, color: cor.okTexto, backgroundColor: cor.okFundo, padding: 10, borderRadius: 12 }}>{msg}</T> : null}

      <Heroi>
        <EtiquetaSecao claro>HOJE</EtiquetaSecao>
        <View style={{ flexDirection: 'row' }}>
          {([['verde', 'prontos'], ['amarelo', 'atenção'], ['vermelho', 'recuperar']] as const).map(([e, rot]) => (
            <View key={e} style={{ flex: 1, gap: 2 }}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 7 }}>
                <View style={{ width: 10, height: 10, borderRadius: 5, backgroundColor: ESTADO[e].fundo }} />
                <T estilo={{ fontFamily: letra.titulo, fontSize: 28, color: '#FFFFFF' }}>{conta(e) + (e === 'vermelho' ? conta('bloqueado') : 0)}</T>
              </View>
              <T estilo={{ fontSize: 12.5, color: cor.heroiSuave }}>{rot}</T>
            </View>
          ))}
        </View>
      </Heroi>

      {naWattwise.length ? <EtiquetaSecao>NA WATTWISE · {naWattwise.length}</EtiquetaSecao> : null}
      {naWattwise.map((a) => (
        <Pressable key={`w${a.wattwise_id}`} accessibilityRole="button" accessibilityLabel={`Abrir ${a.nome}`} onPress={() => abrir(a.wattwise_id!, a.nome ?? '')}>
          <Cartao estilo={{ gap: 6 }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
              <T estilo={{ flex: 1, fontFamily: letra.negrito, fontSize: 15.5 }} numberOfLines={1}>{a.nome}</T>
              <Selo estado={a.estado} />
              <Icone nome="seta" cor="#9CA3AF" tamanho={16} espessura={2.2} />
            </View>
            <T estilo={{ fontSize: 13, color: cor.tinta2 }} numberOfLines={1}>
              {a.treino_hoje ? `Hoje: ${a.treino_hoje}` : 'Hoje: descanso'}{a.intervals_id ? '' : ' · sem Intervals'}
              {a.vfc === 'ok' ? ' · VFC ✓' : a.vfc === 'a_calibrar' ? ' · VFC a calibrar' : ' · sem VFC'}
            </T>
            <AcessoAtleta a={a} aoMudar={carregar} souEu={souEu} />
            {a.cumprimento_7d ? <ResumoCumprimento r={a.cumprimento_7d} /> : null}
            <View style={{ flexDirection: 'row', borderTopWidth: 1, borderTopColor: cor.linha, paddingTop: 8, marginTop: 2 }}>
              {[['CONDIÇÃO', a.condicao !== null ? String(Math.round(a.condicao)) : '—'],
                ['FRESCURA', a.frescura_pct !== null ? `${a.frescura_pct > 0 ? '+' : ''}${Math.round(a.frescura_pct)}%` : '—'],
                ['CARGA 7 DIAS', a.carga_7d !== null ? String(Math.round(a.carga_7d)) : '—'],
                ['ÚLTIMA VOLTA', haQuanto(a.ultima_volta, data)]].map(([k, v]) => (
                <View key={k} style={{ flex: 1, gap: 1 }}>
                  <T estilo={{ fontFamily: letra.negrito, fontSize: 9.5, letterSpacing: 0.6, color: cor.tinta2 }}>{k}</T>
                  <T estilo={{ fontFamily: letra.tituloBold, fontSize: 14.5 }} numberOfLines={1}>{v}</T>
                </View>
              ))}
            </View>
          </Cartao>
        </Pressable>
      ))}

      {porAdicionar.length ? <EtiquetaSecao>NO INTERVALS, POR ADICIONAR · {porAdicionar.length}</EtiquetaSecao> : null}
      {porAdicionar.map((a) => (
        <Cartao key={`i${a.intervals_id}`}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
            <View style={{ flex: 1 }}>
              <T estilo={{ fontFamily: letra.negrito, fontSize: 15.5 }}>{a.nome}</T>
              <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>Autorizou-te no Intervals · {a.intervals_id}</T>
            </View>
            {aberto !== a.intervals_id ? (
              <Pressable accessibilityRole="button" onPress={() => setAberto(a.intervals_id)}
                style={{ minHeight: 44, paddingHorizontal: 14, borderRadius: 22, backgroundColor: cor.tinta, alignItems: 'center', justifyContent: 'center', flexDirection: 'row', gap: 6 }}>
                <Icone nome="mais" cor={cor.lima} tamanho={16} espessura={2.4} />
                <T estilo={{ color: '#FFFFFF', fontFamily: letra.negrito, fontSize: 13 }}>Adicionar</T>
              </Pressable>
            ) : null}
          </View>
          {aberto !== a.intervals_id && semIntervals.length ? (
            <View style={{ gap: 6, marginTop: 10, borderTopWidth: 1, borderTopColor: cor.linha, paddingTop: 10 }}>
              <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>Já criou conta na Wattwise? Liga-o ao perfil dele:</T>
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
                {semIntervals.map((w) => (
                  <Pressable key={w.wattwise_id} accessibilityRole="button" disabled={aLigar !== null}
                    onPress={async () => {
                      setALigar(w.wattwise_id); setMsg(null);
                      try {
                        await api.ligarPerfilAoIntervals(w.wattwise_id!, a.intervals_id!);
                        const r = await api.sincronizar(w.wattwise_id!);
                        setMsg(`${w.nome} ligado ao Intervals. ${resumoSinc(r)}`); carregar();
                      } catch (e) { setMsg((e as Error).message); } finally { setALigar(null); }
                    }}
                    style={{ minHeight: 36, paddingHorizontal: 12, borderRadius: 18, justifyContent: 'center', backgroundColor: cor.fundo }}>
                    <T estilo={{ fontSize: 12.5, fontFamily: letra.semi }}>{aLigar === w.wattwise_id ? 'A ligar e a importar…' : `É o perfil de ${w.nome}`}</T>
                  </Pressable>
                ))}
              </View>
            </View>
          ) : null}
          {aberto === a.intervals_id ? (
            <Adicionar linha={a} aoAdicionar={(_, n) => { setAberto(null); setMsg(`${a.nome} adicionado. Importadas ${n} voltas.`); carregar(); }} />
          ) : null}
        </Cartao>
      ))}

      {!atletas.length ? (
        <Cartao><T estilo={{ color: cor.tinta2, lineHeight: 20 }}>
          Ainda não há atletas. Cada atleta, no Intervals, adiciona-te como treinador e autoriza as apps do treinador em Settings → Apps.
        </T></Cartao>
      ) : null}

      <EmailTeste />
    </ScrollView>
  );
}

const ONTEM: Record<string, string> = {
  aquem: 'ficou aquém', acima: 'carga acima do planeado', treinou_no_descanso: 'treinou no dia de descanso', falhado: 'não treinou',
};
/** Últimos dias do atleta: carga cumprida e alertas (D-101). */
function ResumoCumprimento({ r }: { r: NonNullable<LinhaPainel['cumprimento_7d']> }) {
  const partes = [r.cumpridos ? `${r.cumpridos} ${r.cumpridos === 1 ? 'cumprido' : 'cumpridos'}` : null, r.aquem ? `${r.aquem} aquém` : null, r.acima ? `${r.acima} acima` : null,
    r.falhados ? `${r.falhados} ${r.falhados === 1 ? 'falhado' : 'falhados'}` : null, r.no_descanso ? `${r.no_descanso} no descanso` : null].filter(Boolean);
  const alerta = r.aquem + r.acima + r.falhados + r.no_descanso > 0;
  const ontem = r.ontem && ONTEM[r.ontem.codigo];
  const hoje = r.hoje && ONTEM[r.hoje.codigo];
  if (r.pct === null && !partes.length) return null;
  return (
    <View style={{ gap: 3, padding: 9, borderRadius: 12, backgroundColor: alerta ? cor.avisoFundo : cor.okFundo }}>
      <T estilo={{ fontSize: 12.5, fontFamily: letra.semi, color: alerta ? cor.avisoTexto : cor.ok }}>
        {r.dias} dias: {r.pct !== null ? `${r.pct}% da carga planeada` : 'sem treinos planeados'}{partes.length ? ` · ${partes.join(' · ')}` : ''}
      </T>
      {hoje ? <T estilo={{ fontSize: 12.5, color: cor.avisoTexto }}>⚠ Hoje: {hoje}{r.hoje!.pct != null ? ` (${r.hoje!.pct}%)` : ''}</T> : null}
      {ontem ? <T estilo={{ fontSize: 12.5, color: cor.avisoTexto }}>⚠ Ontem: {ontem}{r.ontem!.pct ? ` (${r.ontem!.pct}%)` : ''}</T> : null}
    </View>
  );
}

/** Administração: confirma que o envio de emails (recuperar a palavra-passe) funciona com o servidor SMTP real. */
function EmailTeste() {
  const [estado, setEstado] = useState<'parado' | 'a_enviar'>('parado');
  const [res, setRes] = useState<{ ok: boolean; texto: string } | null>(null);
  async function testar() {
    setEstado('a_enviar'); setRes(null);
    try {
      const r = await api.emailTeste();
      setRes(r.ok
        ? { ok: true, texto: `Enviado para ${r.para}. Confirma que chegou (e a pasta de spam).` }
        : { ok: false, texto: `${r.dica ?? 'Falhou.'}\n${r.erro ?? ''}` });
    } catch (e) {
      setRes({ ok: false, texto: (e as Error).message });
    } finally { setEstado('parado'); }
  }
  return (
    <Cartao estilo={{ gap: 10 }}>
      <EtiquetaSecao>EMAIL</EtiquetaSecao>
      <T estilo={{ fontSize: 13, color: cor.tinta2, lineHeight: 19 }}>
        Envia um email de teste para o teu endereço, para confirmar que a recuperação da palavra-passe chega aos atletas.
      </T>
      <Botao secundario texto={estado === 'a_enviar' ? 'A enviar…' : 'Enviar email de teste'} aoTocar={testar} desativado={estado === 'a_enviar'} />
      {res ? (
        <T estilo={{ fontSize: 12.5, lineHeight: 18, padding: 10, borderRadius: 12,
          color: res.ok ? cor.okTexto : cor.avisoTexto, backgroundColor: res.ok ? cor.okFundo : cor.avisoFundo }}>{res.texto}</T>
      ) : null}
    </Cartao>
  );
}
