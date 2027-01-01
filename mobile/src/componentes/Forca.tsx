/** Força e mobilidade (D-114): sessões no Hoje e a escolha no Perfil. */
import React, { useState } from 'react';
import { Pressable, View } from 'react-native';

import { api, RotinaMobilidade, SessaoForca } from '../api';
import { Cartao, EtiquetaSecao, Opcoes, T } from './base';
import { cor, letra } from '../tema';
import { Boneco } from './Boneco';

function BotaoFeito({ feito, aoTocar }: { feito: boolean; aoTocar: () => void }) {
  return (
    <Pressable accessibilityRole="checkbox" accessibilityState={{ checked: feito }} onPress={aoTocar}
      style={{ minHeight: 40, paddingHorizontal: 14, borderRadius: 20, flexDirection: 'row', alignItems: 'center', gap: 6,
        backgroundColor: feito ? cor.okFundo : cor.fundo }}>
      <T estilo={{ fontFamily: letra.semi, fontSize: 13, color: feito ? cor.okTexto : cor.tinta }}>{feito ? '✓ Feito' : 'Marcar como feito'}</T>
    </Pressable>
  );
}

function Exercicio({ id, nome, dica, direita }: { id: string; nome: string; dica: string; direita: string }) {
  const [ver, setVer] = useState(false);
  return (
    <Pressable accessibilityRole="button" accessibilityHint="Mostra como se faz" onPress={() => setVer(!ver)}
      style={{ paddingVertical: 8, borderTopWidth: 1, borderTopColor: cor.linha, flexDirection: 'row', gap: 10, alignItems: 'center' }}>
      <Boneco id={id} largura={ver ? 96 : 60} />
      <View style={{ flex: 1, gap: 3 }}>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', gap: 10 }}>
          <T estilo={{ flex: 1, fontFamily: letra.semi, fontSize: 14 }}>{nome}</T>
          <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>{direita}</T>
        </View>
        {ver ? <T estilo={{ fontSize: 12.5, color: cor.tinta2, lineHeight: 18 }}>{dica}</T> : null}
      </View>
    </Pressable>
  );
}

export function CartaoForca({ atleta, data, f, adiada, aoMudar }:
  { atleta: number; data: string; f: SessaoForca | null | undefined; adiada: string | null | undefined; aoMudar: () => void }) {
  if (adiada) {
    return (
      <Cartao estilo={{ gap: 4 }}>
        <EtiquetaSecao>FORÇA</EtiquetaSecao>
        <T estilo={{ fontSize: 13.5, lineHeight: 19, color: cor.tinta2 }}>{adiada}</T>
      </Cartao>
    );
  }
  if (!f) return null;
  return (
    <Cartao estilo={{ gap: 8 }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <EtiquetaSecao>{f.local === 'casa' ? 'FORÇA · EM CASA' : 'FORÇA · GINÁSIO'}</EtiquetaSecao>
        <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{f.minutos} min</T>
      </View>
      <T estilo={{ fontFamily: letra.titulo, fontSize: 18 }}>{f.nome}</T>
      <T estilo={{ fontSize: 12.5, color: cor.tinta2, lineHeight: 18 }}>
        Esforço {f.esforco}. Descanso de {f.descanso_s >= 60 ? `${f.descanso_s / 60} min` : `${f.descanso_s} s`} entre séries.
        {f.reduzida ? ' Hoje com menos uma série: os teus sinais pedem um dia mais leve.' : ''} Faz depois da bicicleta ou noutra altura do dia. Toca num exercício para ver como se faz.
      </T>
      <View>{f.exercicios.map((e) => <Exercicio key={e.id} id={e.id} nome={e.nome} dica={e.dica} direita={e.prescricao} />)}</View>
      <BotaoFeito feito={f.feito} aoTocar={async () => { await api.forcaFeito(atleta, data, 'forca', !f.feito); aoMudar(); }} />
    </Cartao>
  );
}

export function CartaoMobilidade({ atleta, data, m, aoMudar }: { atleta: number; data: string; m: RotinaMobilidade; aoMudar: () => void }) {
  const [aberto, setAberto] = useState(m.tipo === 'longa');
  return (
    <Cartao estilo={{ gap: 8 }}>
      <Pressable accessibilityRole="button" onPress={() => setAberto(!aberto)} style={{ gap: 2 }}>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
          <EtiquetaSecao>{m.tipo === 'longa' ? 'MOBILIDADE · DIA DE DESCANSO' : 'MOBILIDADE'}</EtiquetaSecao>
          <T estilo={{ fontSize: 12, color: cor.tinta2 }}>{m.minutos} min</T>
        </View>
        <T estilo={{ fontSize: 13, color: cor.tinta2, lineHeight: 18 }}>
          {m.tipo === 'longa' ? 'Sem bicicleta hoje: uma rotina mais completa para a anca, costas e pernas.' : 'Rotina curta, depois de pedalar ou antes de dormir.'}
          {aberto ? '' : ' Toca para ver.'}
        </T>
      </Pressable>
      {aberto ? <View>{m.exercicios.map((e) => <Exercicio key={e.id} id={e.id} nome={e.nome} dica={e.dica} direita={`${e.segundos} s`} />)}</View> : null}
      <BotaoFeito feito={m.feito} aoTocar={async () => { await api.forcaFeito(atleta, data, 'mobilidade', !m.feito); aoMudar(); }} />
    </Cartao>
  );
}

const LOCAL = { nao: 'Não', casa: 'Em casa', ginasio: 'Ginásio' };

export function PreferenciaForca({ atleta, local, mob, aoMudar }:
  { atleta: number; local: 'casa' | 'ginasio' | null | undefined; mob: boolean | undefined; aoMudar: () => void }) {
  const [erro, setErro] = useState<string | null>(null);
  const valor = local ?? 'nao';
  async function guardar(l: 'casa' | 'ginasio' | null, m: boolean) {
    setErro(null);
    try { await api.prefForca(atleta, l, m); aoMudar(); } catch (e) { setErro((e as Error).message); }
  }
  return (
    <Cartao estilo={{ gap: 12 }}>
      <EtiquetaSecao>FORÇA E MOBILIDADE</EtiquetaSecao>
      <View style={{ gap: 7 }}>
        <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Treino de força</T>
        <Opcoes rotulo="Força" valores={['nao', 'casa', 'ginasio']} valor={valor} rotulos={LOCAL}
          aoMudar={(v) => guardar(v === 'nao' ? null : (v as 'casa' | 'ginasio'), mob ?? true)} />
        <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 17 }}>
          Mais sessões na base (2 por semana), manutenção na construção (1), ativação leve antes das provas e nada nas semanas de recuperação.
          Nunca na véspera de um treino intenso nem nos dias antes de uma prova. As 2 primeiras semanas são de adaptação.
        </T>
      </View>
      <View style={{ gap: 7 }}>
        <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Mobilidade diária</T>
        <Opcoes rotulo="Mobilidade" valores={['sim', 'nao']} valor={mob === false ? 'nao' : 'sim'} rotulos={{ sim: 'Sim', nao: 'Não' }}
          aoMudar={(v) => guardar(local ?? null, v === 'sim')} />
        <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 17 }}>8 min nos dias com bicicleta, 20 min nos dias de descanso.</T>
      </View>
      {erro ? <T estilo={{ color: cor.perigo, fontSize: 12.5 }}>{erro}</T> : null}
    </Cartao>
  );
}
