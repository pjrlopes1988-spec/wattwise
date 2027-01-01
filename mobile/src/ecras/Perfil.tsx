/** Perfil: provas A–D, escolhas do atleta (onde treina, ciclos, intensidade) e acesso ao FTP (spec 8.3). */
import React, { useEffect, useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';

import { Acesso, api, AtletaJ } from '../api';
import { CompararIntervals } from '../componentes/CompararIntervals';
import { EscolhaObjetivo } from '../componentes/Objetivo';
import { PreferenciaForca } from '../componentes/Forca';
import { Notificacoes } from '../componentes/Notificacoes';
import { DISCIPLINAS, Niveis, ROT_RESULTADO, ROT_TIPO } from '../api';
import { CartaoSubscricao } from '../componentes/Subscricao';
import { Botao, Cartao, EtiquetaSecao, Esqueleto, Icone, Opcoes, T } from '../componentes/base';
import { AvisoErro, Caixa, Campo, dataISO, dataPT, LigacoesLegais } from '../componentes/formulario';
import { cor, letra } from '../tema';

const SELO: Record<string, [string, string]> = { A: [cor.tinta, cor.lima], B: ['#1D4ED8', '#FFFFFF'], C: ['#15803D', '#FFFFFF'], D: ['#E5E7EB', '#374151'] };
const PRIORIDADE: Record<string, string> = {
  A: 'Objetivo principal: o plano inteiro prepara-te para esta prova.',
  B: 'Importante: descansas uns dias antes, sem parar o plano.',
  C: 'Para competir sem afinar: só um dia leve antes.',
  D: 'Prova-treino: conta como um treino duro.',
};

function NovaProva({ atleta, disciplina, aoGuardar, cancelar }: { atleta: number; disciplina: string; aoGuardar: () => void; cancelar: () => void }) {
  const [nome, setNome] = useState('');
  const [tipo, setTipo] = useState(disciplina);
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
    const prova: Record<string, unknown> = { nome: nome.trim(), prioridade: prio, data: iso, duracao_h: h, disciplina: tipo };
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
      <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Tipo de prova</T>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
          {Object.entries(DISCIPLINAS).map(([k, v]) => (
            <Pressable key={k} accessibilityRole="radio" accessibilityState={{ selected: tipo === k }} onPress={() => setTipo(k)}
              style={{ minHeight: 36, paddingHorizontal: 12, borderRadius: 18, justifyContent: 'center', backgroundColor: tipo === k ? cor.tinta : cor.fundo }}>
              <T estilo={{ fontSize: 12.5, fontFamily: letra.semi, color: tipo === k ? cor.lima : cor.tinta }}>{v}</T>
            </Pressable>
          ))}
        </View>
        <T estilo={{ fontSize: 12, color: cor.tinta2 }}>Nas semanas antes desta prova, os treinos são direcionados para este tipo.</T></View>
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

const DISCIPLINA = DISCIPLINAS;
const num = (t: string) => { const v = Number(t.replace(',', '.')); return t.trim() && Number.isFinite(v) ? v : null; };

/** Os meus dados: peso, FC, equipamento, nível… (D-096). O peso pode vir sozinho do Intervals. */
function MeusDados({ a, aoGuardar }: { a: AtletaJ; aoGuardar: () => Promise<void> }) {
  const p = a.perfil;
  const [aEditar, setAEditar] = useState(false);
  const [peso, setPeso] = useState(String(p.peso_kg).replace('.', ','));
  const [fcMax, setFcMax] = useState(p.fc_max ? String(Math.round(p.fc_max.valor)) : '');
  const [fcRep, setFcRep] = useState(p.fc_repouso ? String(Math.round(p.fc_repouso.valor)) : '');
  const [fcLim, setFcLim] = useState(p.fc_limiar ? String(Math.round(p.fc_limiar.valor)) : '');
  const [nivel, setNivel] = useState(p.nivel);
  const [disc, setDisc] = useState(p.disciplina);
  const [outras, setOutras] = useState<string[]>(p.outras_disciplinas ?? []);
  const [sexo, setSexo] = useState(p.sexo);
  const [nasc, setNasc] = useState(dataPT(p.data_nascimento));
  const [eq, setEq] = useState(p.equipamento);
  const [erro, setErro] = useState<string | null>(null);
  const [aGuardar, setAGuardar] = useState(false);
  const linha = (k: string, v: string) => (
    <View key={k} style={{ flexDirection: 'row', justifyContent: 'space-between', minHeight: 30, alignItems: 'center', gap: 12 }}>
      <T estilo={{ color: cor.tinta2, fontSize: 13 }}>{k}</T>
      <T estilo={{ fontFamily: letra.semi, fontSize: 13.5, flexShrink: 1, textAlign: 'right' }}>{v}</T>
    </View>
  );
  async function guardar() {
    setErro(null);
    const d = dataISO(nasc);
    if (!d) { setErro('Data de nascimento: escreve no formato dd/mm/aaaa.'); return; }
    const corpo: Record<string, unknown> = { peso_kg: num(peso), nivel, disciplina: disc, outras_disciplinas: outras.filter((x) => x !== disc), sexo, data_nascimento: d, equipamento: eq };
    if (num(fcMax) !== null) corpo.fc_max = Math.round(num(fcMax)!);
    if (num(fcRep) !== null) corpo.fc_repouso = Math.round(num(fcRep)!);
    if (num(fcLim) !== null) corpo.fc_limiar = Math.round(num(fcLim)!);
    if (corpo.peso_kg === null) { setErro('Escreve o peso em kg.'); return; }
    if (corpo.peso_kg === p.peso_kg) delete corpo.peso_kg;     // não marca o peso como escrito à mão sem o mudar
    setAGuardar(true);
    try { await api.meusDados(a.id, corpo); await aoGuardar(); setAEditar(false); }
    catch (e) { setErro((e as Error).message); } finally { setAGuardar(false); }
  }
  if (!aEditar) {
    const eqTxt = [p.equipamento.potenciometro && 'potenciómetro', p.equipamento.rolo_inteligente && 'rolo inteligente', p.equipamento.cinta_fc && 'cinta FC'].filter(Boolean).join(', ') || 'nenhum';
    return (
      <Cartao estilo={{ gap: 4 }}>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
          <EtiquetaSecao>OS MEUS DADOS</EtiquetaSecao>
          <Pressable accessibilityRole="button" onPress={() => setAEditar(true)} style={{ minHeight: 36, justifyContent: 'center', paddingHorizontal: 8 }}>
            <T estilo={{ fontFamily: letra.semi, textDecorationLine: 'underline', fontSize: 13 }}>Editar</T>
          </Pressable>
        </View>
        {linha('Peso', `${String(p.peso_kg).replace('.', ',')} kg${a.peso_intervals_em ? ` · do Intervals (${dataPT(a.peso_intervals_em)})` : ''}`)}
        {linha('FC máxima', p.fc_max ? `${Math.round(p.fc_max.valor)} bpm${p.fc_max.fonte === 'estimado' ? ' (estimada)' : ''}` : '—')}
        {linha('FC de limiar', p.fc_limiar ? `${Math.round(p.fc_limiar.valor)} bpm` : '—')}
        {linha('FC de repouso', p.fc_repouso ? `${Math.round(p.fc_repouso.valor)} bpm` : '—')}
        {linha('Nível', NIVEL[p.nivel] ?? p.nivel)}
        {linha('Disciplina', [p.disciplina, ...(p.outras_disciplinas ?? [])].map((x) => DISCIPLINA[x] ?? x).join(' + '))}
        {linha('Equipamento', eqTxt)}
      </Cartao>
    );
  }
  return (
    <Cartao estilo={{ gap: 12 }}>
      <EtiquetaSecao>OS MEUS DADOS</EtiquetaSecao>
      <Campo rotulo="Peso (kg)" value={peso} onChangeText={setPeso} keyboardType="decimal-pad"
        ajuda="Se te pesas e registas no Intervals, a Wattwise vai lá buscar o peso mais recente sozinha." />
      <View style={{ flexDirection: 'row', gap: 8 }}>
        <View style={{ flex: 1 }}><Campo rotulo="FC máxima" value={fcMax} onChangeText={setFcMax} keyboardType="number-pad" placeholder="bpm" /></View>
        <View style={{ flex: 1 }}><Campo rotulo="FC limiar" value={fcLim} onChangeText={setFcLim} keyboardType="number-pad" placeholder="bpm" /></View>
        <View style={{ flex: 1 }}><Campo rotulo="FC repouso" value={fcRep} onChangeText={setFcRep} keyboardType="number-pad" placeholder="bpm" /></View>
      </View>
      <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Nível</T>
        <Opcoes rotulo="Nível" valores={['iniciante', 'intermedio', 'avancado', 'competicao']} valor={nivel} aoMudar={setNivel} rotulos={NIVEL} /></View>
      <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Disciplina</T>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
          {Object.entries(DISCIPLINA).map(([k, v]) => (
            <Pressable key={k} accessibilityRole="radio" accessibilityState={{ selected: disc === k }} onPress={() => setDisc(k)}
              style={{ minHeight: 36, paddingHorizontal: 12, borderRadius: 18, justifyContent: 'center', backgroundColor: disc === k ? cor.tinta : cor.fundo }}>
              <T estilo={{ fontSize: 12.5, fontFamily: letra.semi, color: disc === k ? cor.lima : cor.tinta }}>{v}</T>
            </Pressable>
          ))}
        </View></View>
      <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Também fazes (opcional)</T>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
          {Object.entries(DISCIPLINA).filter(([k]) => k !== disc).map(([k, v]) => {
            const on = outras.includes(k);
            return (
              <Pressable key={k} accessibilityRole="checkbox" accessibilityState={{ checked: on }}
                onPress={() => setOutras(on ? outras.filter((x) => x !== k) : [...outras, k])}
                style={{ minHeight: 36, paddingHorizontal: 12, borderRadius: 18, justifyContent: 'center', backgroundColor: on ? cor.lima : cor.fundo }}>
                <T estilo={{ fontSize: 12.5, fontFamily: letra.semi }}>{on ? '✓ ' : ''}{v}</T>
              </Pressable>
            );
          })}
        </View>
        <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 17 }}>
          Sem provas, os treinos alternam entre as tuas disciplinas. Com provas, vão para o tipo da prova mais próxima.
        </T></View>
      <View style={{ flexDirection: 'row', gap: 10, alignItems: 'flex-end' }}>
        <View style={{ flex: 1 }}><Campo rotulo="Data de nascimento" value={nasc} onChangeText={setNasc} placeholder="dd/mm/aaaa" /></View>
        <View style={{ gap: 6, paddingBottom: 4 }}><Opcoes rotulo="Sexo" valores={['M', 'F'] as ('M' | 'F')[]} valor={sexo} aoMudar={setSexo} rotulos={{ M: 'Masc.', F: 'Fem.' }} /></View>
      </View>
      <View style={{ gap: 2 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Equipamento</T>
        <Caixa marcada={eq.potenciometro} aoMudar={(v) => setEq({ ...eq, potenciometro: v })}>Potenciómetro</Caixa>
        <Caixa marcada={eq.rolo_inteligente} aoMudar={(v) => setEq({ ...eq, rolo_inteligente: v })}>Rolo inteligente</Caixa>
        <Caixa marcada={eq.cinta_fc} aoMudar={(v) => setEq({ ...eq, cinta_fc: v })}>Cinta de frequência cardíaca</Caixa>
      </View>
      <AvisoErro texto={erro} />
      <Botao texto={aGuardar ? 'A refazer o plano…' : 'Guardar e refazer o plano'} aoTocar={guardar} desativado={aGuardar} />
      <Botao secundario texto="Cancelar" aoTocar={() => setAEditar(false)} />
    </Cartao>
  );
}

const DIAS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];

/** Resultado da atualização em palavras: o que entrou e porque é que o resto não entrou. */
export function resumoSinc(r: { importadas: number; ignoradas?: { motivo: string }[]; erros?: unknown[]; outras_atividades?: number }): string {
  const conta = (m: string) => (r.ignoradas ?? []).filter((x) => x.motivo === m).length;
  const partes = [r.importadas ? `${r.importadas} ${r.importadas === 1 ? 'volta nova' : 'voltas novas'}.` : 'Sem voltas novas.'];
  if (conta('strava')) partes.push(`${conta('strava')} chegaram ao Intervals pelo Strava, e o Strava não deixa partilhar o ficheiro da volta. Liga o Garmin, Wahoo ou Zwift diretamente ao Intervals (Settings → Connections) para as voltas novas entrarem.`);
  if (r.outras_atividades) partes.push(`${r.outras_atividades} de corrida ou ginásio: contam na tua Fadiga.`);
  if (conta('sem_ficheiro')) partes.push(`${conta('sem_ficheiro')} sem ficheiro (registo manual).`);
  if (r.erros?.length) partes.push(`${r.erros.length} com ficheiro ilegível.`);
  return partes.join(' ');
}
const hm = (min: number) => (min >= 60 ? `${Math.floor(min / 60)} h${min % 60 ? ` ${min % 60}` : ''}` : `${min} min`);

/** Horas de treino por semana, dias em que treina e dia longo; o motor reparte as horas pelos dias (D-092). */
function TempoTreino({ a, aoGuardar }: { a: AtletaJ; aoGuardar: () => Promise<void> }) {
  const disp = a.perfil.disponibilidade;
  const horasIniciais = a.horas_semana ?? Math.round(disp.reduce((x, y) => x + y, 0) / 30) / 2;
  const [horas, setHoras] = useState(horasIniciais);
  const [dias, setDias] = useState(disp.map((m, i) => (m > 0 ? i : -1)).filter((i) => i >= 0));
  const [longo, setLongo] = useState<number | null>(a.perfil.dia_longo);
  const [erro, setErro] = useState<string | null>(null);
  const [aGuardar, setAGuardar] = useState(false);
  const longoValido = longo !== null && dias.includes(longo) ? longo : dias.includes(6) ? 6 : dias.includes(5) ? 5 : dias[dias.length - 1] ?? null;
  const mudou = horas !== horasIniciais || longoValido !== a.perfil.dia_longo
    || dias.join() !== disp.map((m, i) => (m > 0 ? i : -1)).filter((i) => i >= 0).join();
  const alternar = (i: number) => setDias((d) => (d.includes(i) ? d.filter((x) => x !== i) : [...d, i].sort()));
  async function guardar() {
    setErro(null); setAGuardar(true);
    try { await api.preferencias(a.id, { horas_semana: horas, dias, dia_longo: longoValido }); await aoGuardar(); }
    catch (e) { setErro((e as Error).message); } finally { setAGuardar(false); }
  }
  const botaoRedondo = (texto: string, aoTocar: () => void, rotulo: string) => (
    <Pressable accessibilityRole="button" accessibilityLabel={rotulo} onPress={aoTocar}
      style={{ width: 44, height: 44, borderRadius: 22, backgroundColor: cor.fundo, alignItems: 'center', justifyContent: 'center' }}>
      <T estilo={{ fontFamily: letra.titulo, fontSize: 22 }}>{texto}</T>
    </Pressable>
  );
  return (
    <Cartao estilo={{ gap: 14 }}>
      <EtiquetaSecao>TEMPO PARA TREINAR</EtiquetaSecao>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 14 }}>
        {botaoRedondo('−', () => setHoras((h) => Math.max(2, Math.ceil(h) - 1)), 'Menos uma hora')}
        <View style={{ flex: 1, alignItems: 'center' }}>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 32 }}>{String(horas).replace('.', ',')} h</T>
          <T estilo={{ fontSize: 12, color: cor.tinta2 }}>por semana</T>
        </View>
        {botaoRedondo('+', () => setHoras((h) => Math.min(25, Math.floor(h) + 1)), 'Mais uma hora')}
      </View>
      <View style={{ gap: 7 }}>
        <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Dias em que podes treinar</T>
        <View style={{ flexDirection: 'row', gap: 5 }}>
          {DIAS.map((d, i) => {
            const sel = dias.includes(i);
            return (
              <Pressable key={d} accessibilityRole="checkbox" accessibilityState={{ checked: sel }} accessibilityLabel={d} onPress={() => alternar(i)}
                style={{ flex: 1, minHeight: 40, borderRadius: 10, alignItems: 'center', justifyContent: 'center', backgroundColor: sel ? cor.tinta : cor.fundo }}>
                <T estilo={{ fontSize: 12.5, fontFamily: letra.semi, color: sel ? cor.lima : cor.tinta2 }}>{d}</T>
              </Pressable>
            );
          })}
        </View>
      </View>
      <View style={{ gap: 7 }}>
        <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Dia do treino longo</T>
        <View style={{ flexDirection: 'row', gap: 5, flexWrap: 'wrap' }}>
          {dias.map((i) => (
            <Pressable key={i} accessibilityRole="radio" accessibilityState={{ selected: longoValido === i }} onPress={() => setLongo(i)}
              style={{ minWidth: 48, minHeight: 36, paddingHorizontal: 10, borderRadius: 18, alignItems: 'center', justifyContent: 'center',
                backgroundColor: longoValido === i ? cor.lima : cor.fundo }}>
              <T estilo={{ fontSize: 12.5, fontFamily: letra.semi }}>{DIAS[i]}</T>
            </Pressable>
          ))}
        </View>
      </View>
      {!mudou ? (
        <View style={{ flexDirection: 'row', borderTopWidth: 1, borderTopColor: cor.linha, paddingTop: 10 }}>
          {disp.map((m, i) => (
            <View key={i} style={{ flex: 1, alignItems: 'center', gap: 2 }}>
              <T estilo={{ fontSize: 10.5, color: cor.tinta2, fontFamily: letra.negrito }}>{DIAS[i].toUpperCase()}</T>
              <T estilo={{ fontSize: 12, fontFamily: i === a.perfil.dia_longo ? letra.tituloBold : letra.medio, color: m ? cor.tinta : cor.tinta2 }}>{m ? hm(m) : '—'}</T>
            </View>
          ))}
        </View>
      ) : null}
      {erro ? <T estilo={{ fontSize: 12.5, color: cor.perigo }}>{erro}</T> : null}
      {mudou ? <Botao texto={aGuardar ? 'A refazer o plano…' : 'Guardar e refazer o plano'} aoTocar={guardar} desativado={aGuardar || !dias.length} />
        : <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 17 }}>O motor reparte as horas pelos dias, com mais tempo ao fim de semana e no dia longo.</T>}
    </Cartao>
  );
}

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
          <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>{NIVEL[p.nivel] ?? p.nivel} · {DISCIPLINA[p.disciplina] ?? p.disciplina} · FTP {p.ftp ? Math.round(p.ftp.valor) : '—'} W</T>
        </View>
      </View>

      <Cartao estilo={{ gap: 10 }}>
        <EtiquetaSecao>O MEU OBJETIVO</EtiquetaSecao>
        <EscolhaObjetivo valor={p.objetivo?.tipo ?? 'ftp'} aoMudar={(v) => mudar('objetivo', v)} comProva temProvas={(p.provas ?? []).length > 0} />
        <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 17 }}>Com provas marcadas, o plano organiza-se sempre por elas; o objetivo muda o tipo de treinos à volta delas.</T>
      </Cartao>

      <Cartao estilo={{ gap: 0 }}>
        <EtiquetaSecao>AS MINHAS PROVAS</EtiquetaSecao>
        {p.provas.length === 0 ? <T estilo={{ color: cor.tinta2, paddingVertical: 10 }}>Ainda sem provas. Sem provas, o plano segue o teu objetivo.</T> : null}
        {[...p.provas].sort((m, n) => m.data.localeCompare(n.data)).map((x, i) => (
          <View key={x.nome + x.data} style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 50, borderTopWidth: i ? 1 : 0, borderTopColor: cor.linha }}>
            <View style={{ width: 30, height: 30, borderRadius: 9, alignItems: 'center', justifyContent: 'center', backgroundColor: SELO[x.prioridade][0] }}>
              <T estilo={{ fontFamily: letra.titulo, fontSize: 15, color: SELO[x.prioridade][1] }}>{x.prioridade}</T>
            </View>
            <View style={{ flex: 1 }}>
              <T estilo={{ fontFamily: letra.negrito }}>{x.nome}</T>
              <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{dataPT(x.data)}{x.disciplina ? ` · ${DISCIPLINA[x.disciplina] ?? x.disciplina}` : ''}{x.etapas.length ? ` · ${x.etapas.length} etapas` : x.duracao_h ? ` · ${x.duracao_h} h` : ''}</T>
            </View>
            <Pressable accessibilityRole="button" accessibilityLabel={`Apagar ${x.nome}`} hitSlop={8}
              onPress={async () => { try { await api.apagarProva(atleta, x.nome, x.data); await carregar(); } catch (e) { setErro((e as Error).message); } }}
              style={{ width: 36, height: 36, alignItems: 'center', justifyContent: 'center' }}>
              <T estilo={{ fontSize: 18, color: cor.tinta2 }}>✕</T>
            </Pressable>
          </View>
        ))}
        {aAdicionar ? <NovaProva atleta={atleta} disciplina={p.disciplina} aoGuardar={() => { setAAdicionar(false); carregar(); }} cancelar={() => setAAdicionar(false)} />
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

      <MeusDados key={JSON.stringify(a.perfil) + a.peso_intervals_em} a={a} aoGuardar={carregar} />
      <Notificacoes atleta={atleta} />
      <PreferenciaForca atleta={atleta} local={a.perfil.forca_local} mob={a.perfil.mobilidade} aoMudar={carregar} />
      <OsTeusNiveis atleta={atleta} />

      <TempoTreino key={`${a.horas_semana}-${a.perfil.disponibilidade.join()}-${a.perfil.dia_longo}`} a={a} aoGuardar={carregar} />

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
            {a.intervals.modo === 'treinador' && oauthIntervals && proprio ? (
              <View style={{ gap: 8, backgroundColor: cor.fundo, borderRadius: 12, padding: 12 }}>
                <T estilo={{ fontSize: 13, lineHeight: 19 }}>
                  Estás ligado através do teu treinador. Liga a tua própria conta do Intervals.icu: é a forma oficial,
                  só tu decides o que a Wattwise vê e os treinos vão direitos para o teu calendário.
                </T>
                <Botao icone="sinc" texto="Ligar com a minha conta do Intervals" aoTocar={async () => {
                  try { const { url } = await api.ligarIntervals(); if (typeof window !== 'undefined') window.location.href = url; }
                  catch (e) { setMsgIntervals((e as Error).message); }
                }} />
              </View>
            ) : null}
            {msgIntervals ? <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>{msgIntervals}</T> : null}
            <Botao secundario icone="sinc" texto="Atualizar agora" aoTocar={async () => {
              try { const r = await api.sincronizar(atleta); setMsgIntervals(resumoSinc(r)); await carregar(); }
              catch (e) { setMsgIntervals((e as Error).message); }
            }} />
            <CompararIntervals atleta={atleta} />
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

/** O ajuste de cada tipo de treino, pelo que o atleta tem conseguido (D-103). */
function OsTeusNiveis({ atleta }: { atleta: number }) {
  const [n, setN] = useState<Niveis | null>(null);
  useEffect(() => { api.niveis(atleta).then(setN).catch(() => setN(null)); }, [atleta]);
  if (!n) return null;
  const [lo, hi] = n.limites;
  return (
    <Cartao estilo={{ gap: 10 }}>
      <EtiquetaSecao>OS TEUS NÍVEIS</EtiquetaSecao>
      <T estilo={{ fontSize: 12.5, color: cor.tinta2, lineHeight: 18 }}>
        Depois de cada treino de qualidade, a app vê os intervalos e o teu "como correu?". Duas sessões difíceis seguidas
        baixam um nível nesse tipo de treino; duas fáceis (ou três boas) sobem um nível.
      </T>
      {n.tipos.map((t) => {
        const v = n.ajustes[t] ?? 0;
        return (
          <View key={t} style={{ flexDirection: 'row', alignItems: 'center', gap: 10, minHeight: 28 }}>
            <T estilo={{ width: 96, fontFamily: letra.semi, fontSize: 13.5 }}>{ROT_TIPO[t] ?? t}</T>
            <View style={{ flex: 1, flexDirection: 'row', gap: 4 }}>
              {Array.from({ length: hi - lo + 1 }, (_, i) => lo + i).map((k) => (
                <View key={k} style={{ flex: 1, height: 8, borderRadius: 4,
                  backgroundColor: k === 0 ? (v === 0 ? cor.tinta : '#D1D5DB') : (v < 0 && k >= v && k < 0) ? cor.aviso : (v > 0 && k <= v && k > 0) ? cor.ok : cor.fundo }} />
              ))}
            </View>
            <T estilo={{ width: 92, fontSize: 12, textAlign: 'right', color: v ? (v > 0 ? cor.ok : cor.avisoTexto) : cor.tinta2 }}>
              {v > 0 ? `+${v} mais exigente` : v < 0 ? `${v} mais fácil` : 'normal'}
            </T>
          </View>
        );
      })}
      {n.sessoes.length ? (
        <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 17 }}>
          Últimas sessões: {n.sessoes.slice(0, 4).map((x) => `${ROT_TIPO[x.tipo] ?? x.tipo} ${ROT_RESULTADO[x.resultado]} (${x.data.slice(8)}/${x.data.slice(5, 7)})`).join(' · ')}
        </T>
      ) : <T estilo={{ fontSize: 12, color: cor.tinta2 }}>Ainda sem sessões avaliadas.</T>}
    </Cartao>
  );
}
