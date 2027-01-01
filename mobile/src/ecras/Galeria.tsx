/** Galeria de treinos: toda a biblioteca, com filtros. Em modo "escolher", troca o treino de hoje (D-081). */
import React, { useEffect, useMemo, useState } from 'react';
import { Pressable, ScrollView, TextInput, View } from 'react-native';

import { api, Hoje as HojeJ, TreinoGaleria, DISC_CURTA } from '../api';
import { Blocos, Botao, Cartao, Esqueleto, Icone, Opcoes, T } from '../componentes/base';
import { AvisoErro, estiloCampo } from '../componentes/formulario';
import { GuiaTreino } from '../componentes/GuiaTreino';
import { cor, coresZonas, letra, sombra } from '../tema';

const TIPOS: [string, string, string][] = [
  ['todos', 'Todos', cor.tinta], ['recuperacao', 'Recuperação', coresZonas[0]], ['resistencia', 'Resistência', coresZonas[1]],
  ['tempo', 'Tempo', coresZonas[2]], ['sweetspot', 'Sweet spot', coresZonas[2]], ['forca', 'Força', coresZonas[3]],
  ['limiar', 'Limiar', coresZonas[3]], ['vo2max', 'VO2máx', coresZonas[4]], ['anaerobio', 'Anaeróbio', coresZonas[5]], ['teste', 'Teste', coresZonas[4]],
];
const ROT_TIPO = Object.fromEntries(TIPOS.map(([k, n]) => [k, n]));
const LEVES = ['recuperacao', 'resistencia'];
const DURACOES = [0, 45, 60, 90, 120];
const ROT_DUR = { 0: 'Todas', 45: '≤ 45′', 60: '≤ 1h', 90: '≤ 1h30', 120: '≤ 2h' };

export function Galeria({ atleta, escolher, estado, voltar }:
  { atleta: number; escolher: boolean; estado?: HojeJ['estado']; voltar: (trocou: boolean) => void }) {
  const [lista, setLista] = useState<TreinoGaleria[] | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const recuperar = estado === 'vermelho';
  const [tipo, setTipo] = useState(recuperar ? 'recuperacao' : 'todos');
  const [amb, setAmb] = useState<'todos' | 'outdoor' | 'indoor'>('todos');
  const [dur, setDur] = useState(0);
  const [busca, setBusca] = useState('');
  const [aberto, setAberto] = useState<string | null>(null);
  const [aEscolher, setAEscolher] = useState(false);

  useEffect(() => { api.galeria().then((r) => setLista(r.dados)).catch((e) => setErro((e as Error).message)); }, []);

  const filtrados = useMemo(() => (lista ?? []).filter((t) =>
    (tipo === 'todos' || t.tipo === tipo) && (amb === 'todos' || t.ambiente === amb) && (!dur || t.minutos <= dur) &&
    (!busca.trim() || `${t.nome} ${t.subtitulo}`.toLowerCase().includes(busca.trim().toLowerCase()))), [lista, tipo, amb, dur, busca]);

  async function treinarHoje(t: TreinoGaleria) {
    setErro(null); setAEscolher(true);
    try { await api.trocar(atleta, t.id); voltar(true); }
    catch (e) { setErro((e as Error).message); }
    finally { setAEscolher(false); }
  }

  return (
    <View style={{ flex: 1 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 20, paddingTop: 16, paddingBottom: 8 }}>
        <Pressable accessibilityRole="button" accessibilityLabel="Voltar" onPress={() => voltar(false)}
          style={[{ width: 44, height: 44, borderRadius: 22, backgroundColor: cor.superficie, alignItems: 'center', justifyContent: 'center' }, sombra]}>
          <Icone nome="voltar" tamanho={18} espessura={2.4} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <T estilo={{ fontFamily: letra.titulo, fontSize: 22 }}>{escolher ? 'Mudar o treino de hoje' : 'Galeria de treinos'}</T>
          <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{lista ? `${filtrados.length} de ${lista.length} treinos` : 'A carregar…'}</T>
        </View>
      </View>

      <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 6, gap: 12 }} keyboardShouldPersistTaps="handled">
        {escolher && recuperar ? (
          <T estilo={{ backgroundColor: cor.avisoFundo, color: cor.avisoTexto, padding: 10, borderRadius: 12, fontSize: 13, lineHeight: 18 }}>
            Hoje é dia de recuperar: só podes trocar por um treino de recuperação ou de resistência.
          </T>
        ) : null}
        <TextInput accessibilityLabel="Procurar treino" placeholder="Procurar pelo nome…" placeholderTextColor="#9CA3AF"
          value={busca} onChangeText={setBusca} style={[estiloCampo, { backgroundColor: cor.superficie }]} />
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
          {TIPOS.filter(([k]) => !(escolher && recuperar) || k === 'todos' || LEVES.includes(k)).map(([k, n, c]) => {
            const sel = k === tipo;
            return (
              <Pressable key={k} accessibilityRole="radio" accessibilityState={{ checked: sel }} accessibilityLabel={`Tipo: ${n}`} onPress={() => setTipo(k)}
                style={{ flexDirection: 'row', alignItems: 'center', gap: 6, height: 36, paddingHorizontal: 12, borderRadius: 18,
                  backgroundColor: sel ? cor.tinta : cor.superficie }}>
                {k !== 'todos' ? <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: c }} /> : null}
                <T estilo={{ fontFamily: letra.negrito, fontSize: 12.5, color: sel ? cor.lima : cor.tinta }}>{n}</T>
              </Pressable>
            );
          })}
        </ScrollView>
        <Opcoes rotulo="Onde" valores={['todos', 'outdoor', 'indoor']} valor={amb}
          aoMudar={(v) => setAmb(v as typeof amb)} rotulos={{ todos: 'Todos', outdoor: 'Outdoor', indoor: 'Indoor' }} />
        <Opcoes rotulo="Duração" valores={DURACOES} valor={dur} aoMudar={setDur} rotulos={ROT_DUR} />
        <AvisoErro texto={erro} />

        {!lista ? <><Esqueleto altura={110} /><Esqueleto altura={110} /><Esqueleto altura={110} /></> : null}
        {lista && !filtrados.length ? <T estilo={{ color: cor.tinta2, textAlign: 'center', padding: 20 }}>Nenhum treino com estes filtros.</T> : null}
        {filtrados.slice(0, 80).map((t) => {
          const ab = aberto === t.id;
          const bloqueado = escolher && ((recuperar && !LEVES.includes(t.tipo)) || estado === 'bloqueado');
          return (
            <Pressable key={t.id} accessibilityRole="button" accessibilityLabel={`Treino ${t.nome}`} onPress={() => setAberto(ab ? null : t.id)}>
              <Cartao estilo={{ gap: 8, opacity: bloqueado ? 0.5 : 1 }}>
                <View style={{ flexDirection: 'row', alignItems: 'flex-start', gap: 10 }}>
                  <View style={{ flex: 1 }}>
                    <T estilo={{ fontFamily: letra.negrito, fontSize: 15.5 }}>{t.nome}</T>
                    <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{t.subtitulo || ROT_TIPO[t.tipo]}{t.disciplinas?.length ? ` · ${t.disciplinas.map((x) => DISC_CURTA[x] ?? x).join(', ')}` : ''}</T>
                  </View>
                  <View style={{ alignItems: 'flex-end', gap: 2 }}>
                    <T estilo={{ fontFamily: letra.tituloBold, fontSize: 15 }}>{t.minutos} min</T>
                    <T estilo={{ fontSize: 11, color: cor.tinta2 }}>{t.ambiente === 'indoor' ? 'Indoor' : 'Outdoor'} · carga {t.carga}</T>
                  </View>
                </View>
                <Blocos passos={t.passos} altura={34} />
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
                  <T estilo={{ fontSize: 11.5, color: cor.tinta2 }}>{ROT_TIPO[t.tipo] ?? t.tipo} · dificuldade</T>
                  {[1, 2, 3, 4, 5].map((n) => <View key={n} style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: n <= t.dificuldade ? cor.tinta : cor.neutro }} />)}
                </View>
                {ab ? (
                  <View style={{ gap: 10, borderTopWidth: 1, borderTopColor: cor.linha, paddingTop: 10 }}>
                    <GuiaTreino guia={t.guia} />
                    {escolher ? null : <T estilo={{ fontSize: 11.5, color: cor.tinta2 }}>Alvos em % do FTP: no dia, a app mostra-os em watts para ti.</T>}
                    {escolher ? (bloqueado
                      ? <T estilo={{ fontSize: 12.5, color: cor.perigoTexto }}>Hoje não: a app recomenda um treino leve.</T>
                      : <Botao icone="check" texto={aEscolher ? 'A trocar…' : 'Treinar isto hoje'} aoTocar={() => treinarHoje(t)} desativado={aEscolher} />)
                      : null}
                  </View>
                ) : null}
              </Cartao>
            </Pressable>
          );
        })}
        {filtrados.length > 80 ? <T estilo={{ color: cor.tinta2, textAlign: 'center', fontSize: 12.5 }}>A mostrar 80 de {filtrados.length}: usa os filtros para afinar.</T> : null}
      </ScrollView>
    </View>
  );
}
