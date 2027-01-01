/** Ecrã "Hoje": responde a "o que faço hoje?" em 2 segundos (spec 8.1). */
import React, { useCallback, useEffect, useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';
import Svg, { Circle, Polyline, Rect } from 'react-native-svg';

import { api, Avaliacao, ComCache, EventoNivel, Execucao, Hoje as HojeJ, mensagemCumprimento, resumoFeita, ROT_RESULTADO, ROT_TIPO, Treino } from '../api';
import { Blocos, Botao, Cartao, EtiquetaSecao, Esqueleto, Heroi, Icone, Logo, T } from '../componentes/base';
import { GuiaTreino } from '../componentes/GuiaTreino';
import { CartaoProntidao } from '../componentes/Prontidao';
import { CartaoBalanco, CartaoProva } from '../componentes/DiaProva';
import { CartaoForca, CartaoMobilidade } from '../componentes/Forca';
import { AvisoEstimulo, AvisoFTP, AvisoFC, CARGA_APROX, AvisoRegresso, CartaoPropostaFTP, MarcarParagem } from '../componentes/Autonomia';
import { cor, letra, sombra } from '../tema';

const ESTADOS = {
  verde: { palavra: 'Pronto · plano mantido', fundo: '#22C55E', icone: 'check' as const },
  amarelo: { palavra: 'Atenção · dia mais leve', fundo: cor.aviso, icone: 'aviso' as const },
  vermelho: { palavra: 'Recuperar · dia leve', fundo: '#F87171', icone: 'lua' as const },
  bloqueado: { palavra: 'Não treinar hoje', fundo: '#F87171', icone: 'alarme' as const },
};

const DIAS = ['Domingo', 'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado'];
const MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
function dataLonga(iso: string) {
  const d = new Date(iso + 'T12:00:00');
  return `${DIAS[d.getDay()]}, ${d.getDate()} de ${MESES[d.getMonth()]}`;
}

function alvoPrincipal(t: Treino): string {
  const trab = t.passos.filter((p) => !p.rampa && (p.pct_min + p.pct_max) / 2 >= 76);
  return (trab[0] ?? t.passos[Math.floor(t.passos.length / 2)])?.alvo.split(' (')[0] ?? '';
}

export function Hoje({ atleta, data, abrirManha, abrirGaleria }:
  { atleta: number; data?: string; abrirManha: () => void; abrirGaleria: (estado: HojeJ['estado']) => void }) {
  const [r, setR] = useState<ComCache<HojeJ> | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [escolha, setEscolha] = useState<'outdoor' | 'indoor'>('outdoor');
  const [verPlano, setVerPlano] = useState(false);
  const [exec, setExec] = useState<Execucao | null>(null);
  const temVolta = !!r?.dados.feitas?.length;
  useEffect(() => {
    if (!temVolta) { setExec(null); return; }
    api.execucao(atleta, data).then(setExec).catch(() => setExec(null));
  }, [atleta, data, temVolta, r?.dados.feitas?.length]);

  const carregar = useCallback(async () => {
    try {
      setErro(null);
      setR(await api.hojeComCache(atleta, data));
    } catch (e) { setErro((e as Error).message); }
  }, [atleta, data]);
  useEffect(() => { carregar(); }, [carregar]);

  if (erro) return <View style={{ padding: 20, gap: 12 }}><T>Não foi possível carregar o treino de hoje.</T><T estilo={{ color: cor.tinta2 }}>{erro}</T><Botao texto="Tentar outra vez" aoTocar={carregar} /></View>;
  if (!r) return <View style={{ padding: 20, gap: 14 }}><Esqueleto altura={44} /><Esqueleto altura={260} escuro /><Esqueleto altura={110} /><Esqueleto altura={110} /></View>;

  const h = r.dados;
  const est = ESTADOS[h.estado];
  const opcoes = h.treino?.opcoes ?? [];
  const sel = opcoes.find((o) => o.ambiente === escolha) ?? opcoes[0];
  const cump = h.cumprimento ? mensagemCumprimento(h.cumprimento, h.estado) : null;
  const ocultar = !!h.cumprimento && h.cumprimento.codigo !== 'aquem' && !verPlano;   // treino de hoje já feito

  async function escolher(amb: 'outdoor' | 'indoor') {
    setEscolha(amb);
    try { await api.escolha(atleta, amb, h.data); } catch { /* sem rede: fica no telemóvel e sincroniza depois */ }
  }

  return (
    <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 16, gap: 14 }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', minHeight: 44 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <Logo tamanho={34} />
          <View>
            <T estilo={{ fontFamily: letra.titulo, fontSize: 17 }}>Hoje</T>
            <T estilo={{ fontSize: 12, color: cor.tinta2, fontFamily: letra.medio }}>{dataLonga(h.data)}</T>
          </View>
        </View>
        <Pressable accessibilityRole="button" onPress={abrirManha}
          style={[{ flexDirection: 'row', alignItems: 'center', gap: 6, minHeight: 44, paddingHorizontal: 14, borderRadius: 22, backgroundColor: cor.superficie }, sombra]}>
          <Icone nome={h.dados_em_falta.includes('questionario') ? 'lua' : 'check'} cor={h.dados_em_falta.includes('questionario') ? cor.tinta : cor.ok} tamanho={15} espessura={2.4} />
          <T estilo={{ fontFamily: letra.semi, fontSize: 12.5 }}>{h.dados_em_falta.includes('questionario') ? 'Responder à manhã' : h.prontidao?.sensacoes?.fonte === 'intervals' ? 'Do relógio · mudar' : 'Manhã respondida'}</T>
        </Pressable>
      </View>

      {r.offline ? <T estilo={{ fontSize: 12.5, color: cor.avisoTexto, backgroundColor: cor.avisoFundo, padding: 10, borderRadius: 12 }}>Sem rede: a mostrar o plano guardado.</T> : null}
      {h.regresso ? <AvisoRegresso r={h.regresso} /> : null}
      {h.proposta_ftp ? <CartaoPropostaFTP atleta={atleta} p={h.proposta_ftp} aoResponder={carregar} /> : null}
      {h.aviso_ftp && !h.proposta_ftp ? <AvisoFTP de={h.aviso_ftp.de} para={h.aviso_ftp.para} /> : null}
      {h.aviso_fc ? <AvisoFC a={h.aviso_fc} /> : null}
      {h.estimulo ? <AvisoEstimulo e={h.estimulo} /> : null}
      {h.balanco_prova ? <CartaoBalanco atleta={atleta} b={h.balanco_prova} aoMudar={carregar} /> : null}
      {h.prova ? <CartaoProva atleta={atleta} p={h.prova} aoMudar={carregar} /> : null}
      {h.prontidao ? <CartaoProntidao p={h.prontidao} h={h} /> : null}

      {h.feitas?.length ? (
        <Cartao estilo={{ gap: 8 }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Icone nome="check" cor={cor.ok} tamanho={16} espessura={2.6} />
            <EtiquetaSecao>{h.feitas.length > 1 ? 'VOLTAS FEITAS HOJE' : 'VOLTA FEITA HOJE'}</EtiquetaSecao>
          </View>
          {h.feitas.map((f) => (
            <View key={f.id} style={{ gap: 2 }}>
              <T estilo={{ fontFamily: letra.negrito, fontSize: 15 }}>
                {new Date(f.inicio).toLocaleTimeString('pt-PT', { hour: '2-digit', minute: '2-digit' })} · {resumoFeita(f)}
              </T>
              {f.carga_aproximada ? <T estilo={{ fontSize: 12, color: cor.tinta3 }}>≈ {CARGA_APROX[f.carga_aproximada]}</T> : null}
              {f.aviso_fc ? <T estilo={{ fontSize: 12.5, lineHeight: 18, color: cor.avisoTexto }}>
                A tua FC pediu mais do que a potência explica (carga pela FC {f.carga_fc}, pela potência {f.carga}).
                Calor, cansaço, pouca água ou pouco sono fazem isto. Se acontecer muitas vezes, confirma a tua FC limiar no Perfil.
              </T> : null}
            </View>
          ))}
          {cump ? (
            <View style={{ gap: 4, padding: 10, borderRadius: 12, backgroundColor: cump.alerta ? cor.avisoFundo : cor.okFundo }}>
              <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5, color: cump.alerta ? cor.avisoTexto : cor.ok }}>{cump.alerta ? '⚠ ' : '✓ '}{cump.titulo}</T>
              <T estilo={{ fontSize: 12.5, lineHeight: 18, color: cor.tinta }}>{cump.texto}</T>
            </View>
          ) : null}
          {exec?.intervalos.length ? <IntervaloAIntervalo e={exec} /> : null}
          <ComoCorreu atleta={atleta} volta={exec?.volta_id ?? [...h.feitas].sort((x, y) => (y.carga ?? 0) - (x.carga ?? 0))[0].id}
            rpe={(h.feitas.find((f) => f.id === exec?.volta_id) ?? h.feitas[0]).rpe ?? null}
            avaliacao={h.avaliacao ?? null} evento={h.evento ?? null} aoResponder={carregar} />
        </Cartao>
      ) : null}

      {ocultar ? (
        <Heroi>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6, alignSelf: 'flex-start', height: 28, paddingHorizontal: 10, borderRadius: 14, backgroundColor: cor.lima }}>
            <Icone nome="check" cor={cor.tinta} tamanho={15} espessura={2.4} />
            <T estilo={{ fontFamily: letra.negrito, fontSize: 12 }}>Feito</T>
          </View>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 30, color: '#FFFFFF', letterSpacing: -0.5 }}>Treino de hoje feito</T>
          <View style={{ flexDirection: 'row', borderTopWidth: 1, borderTopColor: cor.heroiLinha, paddingTop: 10 }}>
            {[['CARGA FEITA', String(h.cumprimento!.carga_feita)], ['PLANEADA', String(h.cumprimento!.carga_planeada)],
              ['CUMPRIDO', h.cumprimento!.pct != null ? `${h.cumprimento!.pct}%` : '—']].map(([k, v]) => (
              <View key={k} style={{ flex: 1, gap: 1 }}>
                <EtiquetaSecao claro>{k}</EtiquetaSecao>
                <T estilo={{ fontFamily: letra.tituloBold, fontSize: 17, color: '#FFFFFF' }}>{v}</T>
              </View>
            ))}
          </View>
          <T estilo={{ fontSize: 13, lineHeight: 19, color: cor.heroiSuave }}>Agora é recuperar: come, hidrata-te e dorme bem. Amanhã o plano já conta com o que fizeste.</T>
          {h.treino ? (
            <Pressable accessibilityRole="button" onPress={() => setVerPlano(true)} style={{ minHeight: 36, justifyContent: 'center' }}>
              <T estilo={{ color: cor.lima, fontFamily: letra.semi, fontSize: 13 }}>Ver o treino que estava planeado</T>
            </Pressable>
          ) : null}
        </Heroi>
      ) : (
      <>
      <Heroi>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6, height: 28, paddingHorizontal: 10, borderRadius: 14, backgroundColor: est.fundo }}>
            <Icone nome={est.icone} cor={cor.tinta} tamanho={15} espessura={2.4} />
            <T estilo={{ fontFamily: letra.negrito, fontSize: 12 }}>{est.palavra}</T>
          </View>
          {h.treino?.prioridade ? <T estilo={{ color: cor.heroiMuted, fontSize: 12 }}>Prova {h.treino.prioridade}</T> : null}
        </View>

        {h.estado === 'bloqueado' ? (
          <T estilo={{ color: '#FFFFFF', fontSize: 17, lineHeight: 24, fontFamily: letra.semi }}>{h.explicacao}</T>
        ) : sel ? (
          <>
            <View>
              <T estilo={{ fontFamily: letra.titulo, fontSize: 34, color: '#FFFFFF', letterSpacing: -1 }}>{sel.nome}</T>
              <T estilo={{ fontSize: 14, color: cor.heroiSuave }}>{sel.subtitulo || sel.tipo}</T>
            </View>
            <Blocos passos={sel.passos} altura={54} />
            <View style={{ flexDirection: 'row', borderTopWidth: 1, borderTopColor: cor.heroiLinha, paddingTop: 10 }}>
              {[['DURAÇÃO', `${sel.minutos} min`], ['CARGA', String(Math.round(sel.carga))], ['ALVO', alvoPrincipal(sel)]].map(([k, v]) => (
                <View key={k} style={{ flex: 1, gap: 1 }}>
                  <EtiquetaSecao claro>{k}</EtiquetaSecao>
                  <T estilo={{ fontFamily: letra.tituloBold, fontSize: 17, color: '#FFFFFF' }} numberOfLines={1}>{v}</T>
                </View>
              ))}
            </View>
            <T estilo={{ fontSize: 13, lineHeight: 19, color: cor.heroiSuave }}>{h.explicacao}</T>
          </>
        ) : (
          <>
            <T estilo={{ fontFamily: letra.titulo, fontSize: 30, color: '#FFFFFF' }}>Descanso</T>
            <T estilo={{ fontSize: 13, lineHeight: 19, color: cor.heroiSuave }}>{h.explicacao}</T>
          </>
        )}
      </Heroi>

      {h.aviso_troca ? <T estilo={{ fontSize: 12.5, color: cor.avisoTexto, backgroundColor: cor.avisoFundo, padding: 10, borderRadius: 12 }}>{h.aviso_troca}</T> : null}
      {h.trocado ? (
        <Cartao estilo={{ gap: 8 }}>
          <EtiquetaSecao>ESCOLHESTE ESTE TREINO</EtiquetaSecao>
          <T estilo={{ fontSize: 13, color: cor.tinta2, lineHeight: 19 }}>
            A app tinha proposto {h.treino_proposto?.opcoes[0] ? `${h.treino_proposto.opcoes[0].nome} (${h.treino_proposto.opcoes[0].subtitulo || h.treino_proposto.opcoes[0].tipo}, ${h.treino_proposto.opcoes[0].minutos} min)` : 'descanso'}.
            O plano dos próximos dias ajusta-se ao que fizeres.
          </T>
          <Botao secundario texto="Voltar ao treino proposto" aoTocar={async () => {
            try { await api.desfazerTroca(atleta); await carregar(); } catch (e) { setErro((e as Error).message); }
          }} />
        </Cartao>
      ) : null}

      {opcoes.length > 1 ? (
        <View style={{ gap: 8 }}>
          <EtiquetaSecao>ESCOLHE A VERSÃO</EtiquetaSecao>
          <View style={{ flexDirection: 'row', gap: 10 }}>
            {opcoes.map((o) => {
              const ativo = o.ambiente === escolha;
              return (
                <Pressable key={o.ambiente} accessibilityRole="radio" accessibilityState={{ checked: ativo }} onPress={() => escolher(o.ambiente)}
                  style={[{ flex: 1, padding: 14, borderRadius: 20, backgroundColor: cor.superficie, gap: 4, borderWidth: 2,
                    borderColor: ativo ? cor.tinta : 'transparent' }, sombra]}>
                  <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
                    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
                      <Icone nome={o.ambiente === 'indoor' ? 'casa' : 'bicicleta'} tamanho={17} />
                      <T estilo={{ fontFamily: letra.negrito, fontSize: 13 }}>{o.ambiente === 'indoor' ? 'Indoor' : 'Outdoor'}</T>
                    </View>
                    <View style={{ width: 22, height: 22, borderRadius: 11, alignItems: 'center', justifyContent: 'center',
                      backgroundColor: ativo ? cor.lima : 'transparent', borderWidth: ativo ? 0 : 1.5, borderColor: '#D1D5DB' }}>
                      {ativo ? <Icone nome="check" tamanho={12} espessura={3.5} /> : null}
                    </View>
                  </View>
                  <T estilo={{ fontFamily: letra.tituloBold, fontSize: 17 }}>{alvoPrincipal(o)}</T>
                  <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{o.ambiente === 'indoor' ? 'fixo · modo ERG' : 'intervalo · estrada'}</T>
                </Pressable>
              );
            })}
          </View>
        </View>
      ) : null}

      {h.estado !== 'bloqueado' && h.treino?.papel !== 'prova' ? (
        <Botao secundario icone="sinc" texto={h.trocado ? 'Escolher outro treino' : 'Mudar treino'} aoTocar={() => abrirGaleria(h.estado)} />
      ) : null}

      {sel && h.treino?.papel !== 'prova' ? (
        <Botao icone="descarregar" texto={sel.ambiente === 'indoor' ? 'Enviar para o rolo (ZWO)' : 'Descarregar o treino (ZWO)'}
          aoTocar={() => api.descarregarTreino(atleta, h.data, 'zwo', sel.ambiente).catch((e) => setErro((e as Error).message))} />
      ) : null}

      {sel?.guia && h.estado !== 'bloqueado' ? (
        <Cartao><EtiquetaSecao>O TREINO DE HOJE</EtiquetaSecao><GuiaTreino guia={sel.guia} /></Cartao>
      ) : null}
      </>
      )}

      <CartaoForca atleta={atleta} data={h.data} f={h.forca} adiada={h.forca_adiada} aoMudar={carregar} />
      {h.mobilidade ? <CartaoMobilidade atleta={atleta} data={h.data} m={h.mobilidade} aoMudar={carregar} /> : null}
      <MarcarParagem atleta={atleta} regresso={h.regresso} hoje={h.data} aoMudar={carregar} />

      {h.frescura_pct !== null ? (
        <Cartao>
          <EtiquetaSecao>FRESCURA</EtiquetaSecao>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 14 }}>
            <View>
              <T estilo={{ fontFamily: letra.titulo, fontSize: 26 }}>{h.frescura_pct > 0 ? '+' : ''}{Math.round(h.frescura_pct)}%</T>
              {h.frescura != null ? <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{h.frescura > 0 ? '+' : ''}{Math.round(h.frescura)} pontos</T> : null}
              <T estilo={{ fontSize: 12, fontFamily: letra.semi, color: h.frescura_pct < -30 ? cor.avisoTexto : cor.ok }}>
                {h.frescura_pct < -30 ? 'muito cansaço acumulado' : h.frescura_pct < -10 ? 'a construir' : h.frescura_pct < 5 ? 'equilibrado' : 'fresco'}
              </T>
            </View>
            <Svg width={200} height={40} accessibilityLabel={`Frescura ${Math.round(h.frescura_pct)}%`}>
              <Rect x={0} y={8} width={200} height={24} rx={4} fill={cor.okFundo} />
              <Circle cx={Math.max(6, Math.min(194, 100 + h.frescura_pct * 2))} cy={20} r={6} fill={cor.tinta} />
              <Polyline points="100,4 100,36" stroke="#9CA3AF" strokeWidth={1} />
            </Svg>
          </View>
          <T estilo={{ fontSize: 11.5, color: cor.tinta3, lineHeight: 16, paddingTop: 6 }}>
            Condição menos Fadiga. As faixas são uma orientação de treino, não uma medição do corpo: confirma com as tuas sensações.
          </T>
        </Cartao>
      ) : null}
    </ScrollView>
  );
}

const ORD = (n: number) => `${n}.º`;
function IntervaloAIntervalo({ e }: { e: Execucao }) {
  const bons = e.intervalos.filter((x) => x.estado === 'no_alvo').length;
  return (
    <View style={{ gap: 6, paddingTop: 4 }}>
      <EtiquetaSecao>INTERVALO A INTERVALO · {bons} DE {e.intervalos.length} NO ALVO</EtiquetaSecao>
      {e.intervalos.map((x) => {
        const ok = x.estado === 'no_alvo';
        const min = Math.round(x.segundos / 60);
        const corL = ok ? cor.ok : x.estado === 'nao_feito' ? cor.perigoTexto : cor.avisoTexto;
        const frase = x.estado === 'nao_feito' ? 'não encontrado na volta'
          : x.estado === 'acima' ? `${x.media_w} W · acima do alvo`
          : x.estado === 'abaixo' ? `${x.media_w} W · abaixo do alvo${x.quebra_min ? `, caiu aos ${x.quebra_min} min` : ''}`
          : `${x.media_w} W · no alvo`;
        return (
          <View key={x.n} style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <T estilo={{ width: 18, fontFamily: letra.negrito, fontSize: 13, color: corL }}>{ok ? '✓' : x.estado === 'nao_feito' ? '✗' : '⚠'}</T>
            <View style={{ flex: 1 }}>
              <T estilo={{ fontFamily: letra.semi, fontSize: 13 }}>{ORD(x.n)} · {min} min · alvo {x.alvo_w[0]}–{x.alvo_w[1]} W</T>
              <T estilo={{ fontSize: 12.5, color: corL }}>{frase}</T>
            </View>
          </View>
        );
      })}
    </View>
  );
}

const ESCALA: [number, number, string][] = [[1, 3, 'fácil'], [4, 6, 'moderado'], [7, 8, 'duro'], [9, 10, 'no limite']];
/** "Como correu?" de 1 a 10 depois da volta, e o que muda no nível desse tipo de treino (D-103). */
function ComoCorreu({ atleta, volta, rpe, avaliacao, evento, aoResponder }:
  { atleta: number; volta: number; rpe: number | null; avaliacao: Avaliacao | null; evento: EventoNivel | null; aoResponder: () => Promise<void> }) {
  const [valor, setValor] = useState<number | null>(rpe);
  const [aEnviar, setAEnviar] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  useEffect(() => { setValor(rpe); }, [rpe, volta]);
  async function responder(n: number) {
    setValor(n); setAEnviar(true); setErro(null);
    try { await api.sensacao(atleta, volta, n); await aoResponder(); } catch (e) { setErro((e as Error).message); } finally { setAEnviar(false); }
  }
  const rot = valor ? ESCALA.find(([a, b]) => valor >= a && valor <= b)?.[2] : null;
  return (
    <View style={{ gap: 8, paddingTop: 6, borderTopWidth: 1, borderTopColor: cor.linha }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <EtiquetaSecao>COMO CORREU?</EtiquetaSecao>
        <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{rot ? `${valor} · ${rot}` : '1 muito fácil · 10 no limite'}</T>
      </View>
      <View style={{ flexDirection: 'row', gap: 4 }}>
        {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => {
          const ativo = valor === n;
          return (
            <Pressable key={n} accessibilityRole="radio" accessibilityState={{ checked: ativo }} accessibilityLabel={`Esforço ${n} de 10`}
              disabled={aEnviar} onPress={() => responder(n)}
              style={{ flex: 1, height: 38, borderRadius: 10, alignItems: 'center', justifyContent: 'center',
                backgroundColor: ativo ? cor.tinta : cor.fundo }}>
              <T estilo={{ fontFamily: letra.negrito, fontSize: 14, color: ativo ? cor.lima : cor.tinta }}>{n}</T>
            </Pressable>
          );
        })}
      </View>
      {erro ? <T estilo={{ fontSize: 12.5, color: cor.perigoTexto }}>{erro}</T> : null}
      {avaliacao ? (
        <T estilo={{ fontSize: 12.5, lineHeight: 18, color: cor.tinta2 }}>
          Sessão de {ROT_TIPO[avaliacao.tipo]?.toLowerCase() ?? avaliacao.tipo}: <T estilo={{ fontFamily: letra.negrito, fontSize: 12.5 }}>{ROT_RESULTADO[avaliacao.resultado]}</T>.
          {evento ? (evento.delta < 0
            ? ` Duas sessões difíceis seguidas: o próximo treino de ${ROT_TIPO[evento.tipo]?.toLowerCase() ?? evento.tipo} vai ser um pouco mais fácil.`
            : ` Estás a dar conta do recado: o próximo treino de ${ROT_TIPO[evento.tipo]?.toLowerCase() ?? evento.tipo} vai ser um pouco mais exigente.`)
            : ' A app usa isto para acertar a dificuldade dos próximos treinos deste tipo.'}
        </T>
      ) : !valor ? (
        <T estilo={{ fontSize: 12.5, color: cor.tinta2, lineHeight: 18 }}>Responde para a app acertar a dificuldade dos próximos treinos.</T>
      ) : null}
    </View>
  );
}
