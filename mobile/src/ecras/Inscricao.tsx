/** Primeiro perfil do atleta, feito pelo próprio depois de criar conta (D-078). Os cálculos e a validação são do servidor. */
import React, { useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';

import { api, DISC_CURTA } from '../api';
import { EscolhaObjetivo } from '../componentes/Objetivo';
import { Botao, Cartao, EtiquetaSecao, Opcoes, T } from '../componentes/base';
import { abrirPagina, AvisoErro, Caixa, Campo, dataISO } from '../componentes/formulario';
import { cor, letra } from '../tema';

const NIVEIS = ['iniciante', 'intermedio', 'avancado', 'competicao'];
const ROT_NIVEL = { iniciante: 'Iniciante', intermedio: 'Intermédio', avancado: 'Avançado', competicao: 'Competição' };
const DESC_NIVEL: Record<string, string> = {
  iniciante: 'Pedalo há pouco tempo ou sem treino estruturado.', intermedio: 'Treino com regularidade e faço algumas provas.',
  avancado: 'Treino estruturado há vários anos.', competicao: 'Compito a sério e treino quase todos os dias.',
};
const DISCIPLINAS = ['estrada', 'btt_xco', 'btt_maratona', 'contrarrelogio', 'cronoescalada', 'gravel'];
const ROT_DISC = DISC_CURTA;
const DIAS = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo'];
const MINUTOS = [0, 60, 90, 120, 180, 240];
const ROT_MIN = { 0: '—', 60: '1h', 90: '1h30', 120: '2h', 180: '3h', 240: '4h' };
const IDADE_CONSENTIMENTO_PROPRIO = 14;   // igual a config/motor.yaml (perfil.idade_consentimento_proprio); o servidor confirma

function idade(iso: string): number {
  const n = new Date(iso + 'T00:00:00'), h = new Date();
  return h.getFullYear() - n.getFullYear() - (h.getMonth() < n.getMonth() || (h.getMonth() === n.getMonth() && h.getDate() < n.getDate()) ? 1 : 0);
}
const numero = (t: string) => (t.trim() ? Number(t.replace(',', '.')) : null);

export function Inscricao({ aoCriar, sair }: { aoCriar: () => void; sair: () => void }) {
  const [nome, setNome] = useState('');
  const [nasc, setNasc] = useState('');
  const [sexo, setSexo] = useState<'M' | 'F' | null>(null);
  const [peso, setPeso] = useState('');
  const [nivel, setNivel] = useState('intermedio');
  const [disc, setDisc] = useState('estrada');
  const [objetivo, setObjetivo] = useState('saude');
  const [disp, setDisp] = useState([60, 90, 0, 90, 60, 180, 240]);
  const [pot, setPot] = useState(true);
  const [rolo, setRolo] = useState(false);
  const [cinta, setCinta] = useState(true);
  const [ftp, setFtp] = useState('');
  const [fcMax, setFcMax] = useState('');
  const [consent, setConsent] = useState(false);
  const [responsavel, setResponsavel] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);

  const iso = dataISO(nasc);
  const menor = iso !== null && idade(iso) < IDADE_CONSENTIMENTO_PROPRIO;

  async function enviar() {
    setErro(null);
    if (!nome.trim() || !iso || !sexo || !numero(peso)) { setErro('Preenche o nome, a data de nascimento (dia/mês/ano), o sexo e o peso.'); return; }
    const maior = Math.max(...disp);
    const dia_longo = maior > 0 ? disp.lastIndexOf(maior) : null;
    const perfil: Record<string, unknown> = {
      nome: nome.trim(), data_nascimento: iso, sexo, peso_kg: numero(peso), nivel, disciplina: disc, objetivo: { tipo: objetivo },
      disponibilidade: disp, dia_longo, equipamento: { potenciometro: pot, rolo_inteligente: rolo, cinta_fc: cinta },
      consentimento_responsavel: menor && responsavel,
    };
    if (numero(ftp)) perfil.ftp = { valor: numero(ftp), fonte: 'atleta' };
    if (numero(fcMax)) perfil.fc_max = { valor: numero(fcMax), fonte: 'atleta' };
    setAEnviar(true);
    try { await api.criar(perfil, consent); aoCriar(); }
    catch (e) { setErro((e as Error).message); }
    finally { setAEnviar(false); }
  }

  return (
    <ScrollView contentContainerStyle={{ padding: 20, paddingTop: 16, gap: 14 }} keyboardShouldPersistTaps="handled">
      <View style={{ gap: 4 }}>
        <T estilo={{ fontFamily: letra.titulo, fontSize: 24 }}>Vamos conhecer-te</T>
        <T estilo={{ color: cor.tinta2, lineHeight: 20 }}>Com isto a Wattwise faz o teu primeiro plano. Podes mudar tudo mais tarde no Perfil.</T>
      </View>

      <Cartao estilo={{ gap: 12, padding: 16 }}>
        <EtiquetaSecao>SOBRE TI</EtiquetaSecao>
        <Campo rotulo="Nome" value={nome} onChangeText={setNome} autoComplete="name" placeholder="O teu nome" />
        <Campo rotulo="Data de nascimento" value={nasc} onChangeText={setNasc} placeholder="dia/mês/ano, ex.: 28/08/1988" keyboardType="numbers-and-punctuation" />
        <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Sexo</T>
          <Opcoes rotulo="Sexo" valores={['M', 'F']} valor={sexo} aoMudar={(v) => setSexo(v as 'M' | 'F')} rotulos={{ M: 'Masculino', F: 'Feminino' }} /></View>
        <Campo rotulo="Peso (kg)" value={peso} onChangeText={setPeso} keyboardType="decimal-pad" placeholder="70" />
      </Cartao>

      <Cartao estilo={{ gap: 10, padding: 16 }}>
        <EtiquetaSecao>PARA QUE QUERES USAR A WATTWISE?</EtiquetaSecao>
        <EscolhaObjetivo valor={objetivo} aoMudar={setObjetivo} comProva={false} />
        <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 17 }}>Tens uma prova em vista? Junta-a depois no Perfil: o plano organiza-se por ela.</T>
      </Cartao>

      <Cartao estilo={{ gap: 12, padding: 16 }}>
        <EtiquetaSecao>O TEU CICLISMO</EtiquetaSecao>
        <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Nível</T>
          {[NIVEIS.slice(0, 2), NIVEIS.slice(2)].map((fila) => (
            <Opcoes key={fila[0]} rotulo="Nível" valores={fila} valor={fila.includes(nivel) ? nivel : null} aoMudar={setNivel} rotulos={ROT_NIVEL} />
          ))}
          <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{DESC_NIVEL[nivel]}</T></View>
        <View style={{ gap: 6 }}><T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Disciplina principal</T>
          <Opcoes rotulo="Disciplina" valores={DISCIPLINAS} valor={disc} aoMudar={setDisc} rotulos={ROT_DISC} colunas={3} /></View>
      </Cartao>

      <Cartao estilo={{ gap: 10, padding: 16 }}>
        <EtiquetaSecao>TEMPO PARA TREINAR</EtiquetaSecao>
        <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>Quanto tempo tens, em média, em cada dia da semana? O dia com mais tempo fica para a volta longa.</T>
        {DIAS.map((d, i) => (
          <View key={d} style={{ gap: 5 }}>
            <T estilo={{ fontFamily: letra.semi, fontSize: 13 }}>{d}</T>
            <Opcoes rotulo={d} valores={MINUTOS} valor={disp[i]} rotulos={ROT_MIN}
              aoMudar={(v) => setDisp(disp.map((x, j) => (j === i ? v : x)))} />
          </View>
        ))}
      </Cartao>

      <Cartao estilo={{ gap: 6, padding: 16 }}>
        <EtiquetaSecao>EQUIPAMENTO</EtiquetaSecao>
        <Caixa marcada={pot} aoMudar={setPot}>Tenho medidor de potência (pedais, pedaleiro ou rolo)</Caixa>
        <Caixa marcada={rolo} aoMudar={setRolo}>Tenho rolo inteligente (treinos indoor)</Caixa>
        <Caixa marcada={cinta} aoMudar={setCinta}>Tenho cinta de frequência cardíaca</Caixa>
      </Cartao>

      <Cartao estilo={{ gap: 12, padding: 16 }}>
        <EtiquetaSecao>SE SOUBERES (OPCIONAL)</EtiquetaSecao>
        <Campo rotulo="FTP (W)" value={ftp} onChangeText={setFtp} keyboardType="number-pad" placeholder="ex.: 250"
          ajuda="Se não souberes, a Wattwise calcula-o a partir das tuas voltas." />
        <Campo rotulo="Frequência cardíaca máxima (bpm)" value={fcMax} onChangeText={setFcMax} keyboardType="number-pad" placeholder="ex.: 185" />
      </Cartao>

      <Cartao estilo={{ gap: 8, padding: 16 }}>
        <Caixa marcada={consent} aoMudar={setConsent}>
          Autorizo a Wattwise a tratar os meus dados de treino e de saúde (frequência cardíaca, variabilidade cardíaca, sono, peso) só para me
          dar o treino adequado. Posso retirar esta autorização e apagar tudo quando quiser.
        </Caixa>
        <Pressable accessibilityRole="link" onPress={() => abrirPagina('/privacidade')} style={{ minHeight: 36, justifyContent: 'center', paddingLeft: 34 }}>
          <T estilo={{ fontSize: 12.5, color: cor.tinta2, fontFamily: letra.semi, textDecorationLine: 'underline' }}>Ler a política de privacidade</T>
        </Pressable>
        {menor ? (
          <Caixa marcada={responsavel} aoMudar={setResponsavel}>
            Tenho menos de {IDADE_CONSENTIMENTO_PROPRIO} anos: o meu pai, a minha mãe ou o meu responsável legal leu isto e autoriza.
          </Caixa>
        ) : null}
      </Cartao>

      <AvisoErro texto={erro} />
      <Botao texto={aEnviar ? 'A preparar o teu plano…' : 'Criar o meu plano'} aoTocar={enviar}
        desativado={aEnviar || !consent || (menor && !responsavel)} />
      <Botao secundario texto="Sair" aoTocar={sair} />
    </ScrollView>
  );
}
