/** Perfil: provas A–D, escolhas do atleta (onde treina, ciclos, intensidade) e acesso ao FTP (spec 8.3). */
import React, { useEffect, useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';

import { Acesso, api, AtletaJ } from '../api';
import { CartaoSubscricao } from '../componentes/Subscricao';
import { Botao, Cartao, EtiquetaSecao, Esqueleto, Icone, Opcoes, T } from '../componentes/base';
import { AvisoErro, Campo, dataISO, dataPT, LigacoesLegais } from '../componentes/formulario';
import { cor, letra } from '../tema';

const SELO: Record<string, [string, string]> = { A: [cor.tinta, cor.lima], B: ['#1D4ED8', '#FFFFFF'], C: ['#15803D', '#FFFFFF'], D: ['#E5E7EB', '#374151'] };
const PRIORIDADE: Record<string, string> = {
  A: 'Objetivo principal: o plano inteiro prepara-te para esta prova.',
  B: 'Importante: descansas uns dias antes, sem parar o plano.',
  C: 'Para competir sem afinar: só um dia leve antes.',
  D: 'Prova-treino: conta como um treino duro.',
};

function NovaProva({ atleta, aoGuardar, cancelar }: { atleta: number; aoGuardar: () => void; cancelar: () => void }) {
  const [nome, setNome] = useState('');
  const [data, setData] = useState('');
  const [prio, setPrio] = useState('A');
  const [dias, setDias] = useState(1);
  const [horas, setHoras] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);

  async function guardar() {
    const iso = dataISO(data);
    if (!nome.trim() || !iso) { setErro('Escreve o nome e a data (dia/mês/ano).'); return; }
    const h = horas.trim() ? Number(horas.replace(',', '.')) : null;
    const prova: Record<string, unknown> = { nome: nome.trim(), prioridade: prio, data: iso, duracao_h: h };
    if (dias > 1) {
      const d0 = new Date(iso + 'T12:00:00Z');
      prova.etapas = Array.from({ length: dias }, (_, i) => ({
        data: new Date(d0.getTime() + i * 86400000).toISOString().slice(0, 10), duracao_h: h, descricao: `Etapa ${i + 1}`,
      }));
    }
    setErro(null); setAEnviar(true);
    try { await api.novaProva(atleta, prova); aoGuardar(); }
    catch (e) { setErro((e as Error).message); }
    finally { setAEnviar(false); }
  }

  return (
    <View style={{ gap: 12, borderTopWidth: 1, borderTopColor: cor.linha, paddingTop: 12 }}>
      <Campo rotulo="Nome da prova" value={nome} onChangeText={setNome} placeholder="ex.: Granfondo da Serra" />
      <Campo rotulo="Data (1.º dia)" value={data} onChangeText={setData} placeholder="dia/mês/ano" keyboardType="numbers-and-punctuation" />
      <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Prioridade</T>
        <Opcoes rotulo="Prioridade" valores={['A', 'B', 'C', 'D']} valor={prio} aoMudar={setPrio} />
        <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{PRIORIDADE[prio]}</T></View>
      <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Dias de prova</T>
        <Opcoes rotulo="Dias de prova" valores={[1, 2, 3, 4, 5, 6, 7]} valor={dias} aoMudar={setDias} />
        <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{dias > 1 ? `Prova por etapas: ${dias} dias seguidos.` : 'Prova de um dia.'}</T></View>
      <Campo rotulo={dias > 1 ? 'Duração de cada etapa (horas, opcional)' : 'Duração (horas, opcional)'} value={horas}
        onChangeText={setHoras} keyboardType="decimal-pad" placeholder="ex.: 3,5" />
      <AvisoErro texto={erro} />
      <Botao icone="mais" texto={aEnviar ? 'A refazer o plano…' : 'Guardar prova'} aoTocar={guardar} desativado={aEnviar} />
      <Botao secundario texto="Cancelar" aoTocar={cancelar} />
    </View>
  );
}

const NIVEL: Record<string, string> = { iniciante: 'Iniciante', intermedio: 'Intermédio', avancado: 'Avançado', competicao: 'Competição' };

export function Perfil({ atleta, abrirFTP, sair, apagarConta, oauthIntervals, proprio, acesso }:
  { atleta: number; abrirFTP: () => void; sair: () => void; apagarConta: () => Promise<void>; oauthIntervals: boolean; acesso?: Acesso;
    proprio: boolean /* o perfil é da conta que entrou (um administrador pode estar a ver outro atleta) */ }) {
  const [msgIntervals, setMsgIntervals] = useState<string | null>(null);
  const [aAdicionar, setAAdicionar] = useState(false);
  const [a, setA] = useState<AtletaJ | null>(null);
  const [confirmarApagar, setConfirmarApagar] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const carregar = () => api.atleta(atleta).then(setA).catch((e) => setErro(e.message));
  useEffect(() => { carregar(); }, [atleta]);
  if (erro) return <T estilo={{ padding: 20 }}>{erro}</T>;
  if (!a) return <View style={{ padding: 20, gap: 14 }}><Esqueleto altura={52} /><Esqueleto altura={220} /><Esqueleto altura={200} /></View>;
  const p = a.perfil;
  const iniciais = p.nome.split(' ').map((x) => x[0]).slice(0, 2).join('');

  async function mudar(campo: string, valor: unknown) {
    try { await api.preferencias(atleta, { [campo]: valor }); await carregar(); } catch (e) { setErro((e as Error).message); }
  }
  const onde = p.onde_treina ?? (a.ambientes.length > 1 ? 'ambos' : a.ambientes[0]);

  return (
    <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 16, gap: 12 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 52 }}>
        <View style={{ width: 48, height: 48, borderRadius: 24, backgroundColor: cor.tinta, alignItems: 'center', justifyContent: 'center' }}>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 18, color: cor.lima }}>{iniciais}</T>
        </View>
        <View style={{ flex: 1 }}>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 20 }}>{p.nome}</T>
          <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>{NIVEL[p.nivel] ?? p.nivel} · {p.disciplina} · FTP {p.ftp ? Math.round(p.ftp.valor) : '—'} W</T>
        </View>
      </View>

      <Cartao estilo={{ gap: 0 }}>
        <EtiquetaSecao>AS MINHAS PROVAS</EtiquetaSecao>
        {p.provas.length === 0 ? <T estilo={{ color: cor.tinta2, paddingVertical: 10 }}>Ainda sem provas. Sem provas, o plano trabalha para subir o teu FTP.</T> : null}
        {[...p.provas].sort((m, n) => m.data.localeCompare(n.data)).map((x, i) => (
          <View key={x.nome + x.data} style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 50, borderTopWidth: i ? 1 : 0, borderTopColor: cor.linha }}>
            <View style={{ width: 30, height: 30, borderRadius: 9, alignItems: 'center', justifyContent: 'center', backgroundColor: SELO[x.prioridade][0] }}>
              <T estilo={{ fontFamily: letra.titulo, fontSize: 15, color: SELO[x.prioridade][1] }}>{x.prioridade}</T>
            </View>
            <View style={{ flex: 1 }}>
              <T estilo={{ fontFamily: letra.negrito }}>{x.nome}</T>
              <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{dataPT(x.data)}{x.etapas.length ? ` · ${x.etapas.length} etapas` : x.duracao_h ? ` · ${x.duracao_h} h` : ''}</T>
            </View>
            <Pressable accessibilityRole="button" accessibilityLabel={`Apagar ${x.nome}`} hitSlop={8}
              onPress={async () => { try { await api.apagarProva(atleta, x.nome, x.data); await carregar(); } catch (e) { setErro((e as Error).message); } }}
              style={{ width: 36, height: 36, alignItems: 'center', justifyContent: 'center' }}>
              <T estilo={{ fontSize: 18, color: cor.tinta2 }}>✕</T>
            </Pressable>
          </View>
        ))}
        {aAdicionar ? <NovaProva atleta={atleta} aoGuardar={() => { setAAdicionar(false); carregar(); }} cancelar={() => setAAdicionar(false)} />
          : <View style={{ paddingTop: 8 }}><Botao secundario icone="mais" texto="Adicionar prova" aoTocar={() => setAAdicionar(true)} /></View>}
      </Cartao>

      <Cartao estilo={{ gap: 14 }}>
        <View style={{ gap: 7 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Onde vais treinar?</T>
          <Opcoes rotulo="Onde vais treinar" valores={['outdoor', 'indoor', 'ambos']} valor={onde} aoMudar={(v) => mudar('onde_treina', v)}
            rotulos={{ outdoor: 'Outdoor', indoor: 'Indoor', ambos: 'Ambos' }} /></View>
        <View style={{ gap: 7 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Ciclos de treino</T>
          <Opcoes rotulo="Ciclos" valores={['3+1', '2+1']} valor={p.ciclo ?? '3+1'} aoMudar={(v) => mudar('ciclo', v)} rotulos={{ '3+1': '3 + 1', '2+1': '2 + 1' }} /></View>
        <View style={{ gap: 7 }}><View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
          <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Intensidade que preferes</T>
          <T estilo={{ fontSize: 11.5, color: cor.tinta2 }}>1 suave · 5 agressivo</T></View>
          <Opcoes rotulo="Intensidade" valores={[1, 2, 3, 4, 5]} valor={a.intensidade} aoMudar={(v) => mudar('agressividade', v)} /></View>
      </Cartao>

      <Pressable accessibilityRole="button" onPress={abrirFTP}>
        <Cartao estilo={{ flexDirection: 'row', alignItems: 'center', minHeight: 52 }}>
          <T estilo={{ flex: 1, fontFamily: letra.semi }}>FTP e zonas</T>
          <T estilo={{ color: cor.tinta2, fontSize: 12.5 }}>{p.ftp ? `${Math.round(p.ftp.valor)} W · editar` : 'definir'}</T>
          <Icone nome="seta" cor="#9CA3AF" tamanho={16} espessura={2.2} />
        </Cartao>
      </Pressable>

      <Cartao estilo={{ gap: 10 }}>
        <EtiquetaSecao>INTERVALS.ICU</EtiquetaSecao>
        {a.intervals ? (
          <>
            <T estilo={{ lineHeight: 20 }}>
              Ligado. As voltas e os dados de bem-estar entram sozinhos.
              {a.intervals.ultima_sincronizacao ? ` Última atualização: ${new Date(a.intervals.ultima_sincronizacao).toLocaleString('pt-PT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}.` : ' A importar as tuas voltas…'}
            </T>
            {a.intervals.envia_treinos ? (
              <T estilo={{ fontSize: 13, lineHeight: 19, color: a.intervals.erro_envio ? cor.avisoTexto : cor.ok }}>
                {a.intervals.erro_envio ? `⚠ ${a.intervals.erro_envio}. Tentamos de novo daqui a pouco.`
                  : '✓ Os teus treinos dos próximos 7 dias estão no teu calendário do Intervals.icu e atualizam-se sozinhos.'}
              </T>
            ) : a.intervals.modo === 'atleta' ? (
              <T estilo={{ fontSize: 13, lineHeight: 19, color: cor.avisoTexto }}>
                Para os treinos irem para o teu calendário do Intervals.icu, desliga e volta a ligar (é preciso uma autorização nova).
              </T>
            ) : null}
            {msgIntervals ? <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>{msgIntervals}</T> : null}
            <Botao secundario icone="sinc" texto="Atualizar agora" aoTocar={async () => {
              try { const r = await api.sincronizar(atleta); setMsgIntervals(r.importadas ? `${r.importadas} voltas novas.` : 'Sem voltas novas.'); await carregar(); }
              catch (e) { setMsgIntervals((e as Error).message); }
            }} />
            <Pressable accessibilityRole="button" style={{ minHeight: 40, alignItems: 'center', justifyContent: 'center' }}
              onPress={async () => { try { await api.desligarIntervals(atleta); await carregar(); } catch (e) { setErro((e as Error).message); } }}>
              <T estilo={{ color: cor.tinta2, fontFamily: letra.semi }}>Desligar do Intervals</T>
            </Pressable>
          </>
        ) : oauthIntervals ? (
          <>
            <T estilo={{ lineHeight: 20, color: cor.tinta2 }}>
              Liga a tua conta do Intervals.icu: as voltas que lá carregares (Garmin, Wahoo, Zwift…) entram sozinhas na Wattwise,
              com a variabilidade cardíaca e o sono, e os teus treinos vão sozinhos para o teu calendário do Intervals.
            </T>
            {msgIntervals ? <T estilo={{ fontSize: 12.5, color: cor.perigoTexto }}>{msgIntervals}</T> : null}
            <Botao icone="sinc" texto="Ligar com Intervals.icu" aoTocar={async () => {
              try { const { url } = await api.ligarIntervals(); if (typeof window !== 'undefined') window.location.href = url; }
              catch (e) { setMsgIntervals((e as Error).message); }
            }} />
          </>
        ) : (
          <T estilo={{ lineHeight: 20, color: cor.tinta2 }}>A ligação ao Intervals.icu chega em breve. Até lá podes usar a Wattwise com o plano.</T>
        )}
      </Cartao>

      {acesso ? <CartaoSubscricao acesso={acesso} /> : null}

      <Cartao estilo={{ gap: 10 }}>
        <EtiquetaSecao>A MINHA CONTA</EtiquetaSecao>
        <Botao secundario texto="Terminar sessão" aoTocar={sair} />
        {proprio ? <Botao secundario icone="descarregar" texto="Exportar os meus dados"
          aoTocar={() => api.exportarDados(atleta).catch((e) => setErro((e as Error).message))} /> : null}
        <LigacoesLegais />
        {!proprio ? null : !confirmarApagar ? (
          <Pressable accessibilityRole="button" onPress={() => setConfirmarApagar(true)} style={{ minHeight: 44, justifyContent: 'center', alignItems: 'center' }}>
            <T estilo={{ color: cor.perigoTexto, fontFamily: letra.semi }}>Apagar a conta e todos os dados</T>
          </Pressable>
        ) : (
          <View style={{ gap: 10, backgroundColor: cor.perigoFundo, borderRadius: 12, padding: 12 }}>
            <T estilo={{ color: cor.perigoTexto, lineHeight: 19 }}>
              Isto apaga para sempre a tua conta, as voltas, o plano e os dados de saúde. Não dá para desfazer.
            </T>
            <Botao texto="Sim, apagar tudo" aoTocar={() => apagarConta().catch((e) => setErro((e as Error).message))} />
            <Botao secundario texto="Cancelar" aoTocar={() => setConfirmarApagar(false)} />
          </View>
        )}
      </Cartao>
    </ScrollView>
  );
}
