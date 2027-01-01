/** O atleta treina sozinho: regresso após paragem (D-106), FTP automático (D-107) e estagnação (D-108). */
import React, { useState } from 'react';
import { Pressable, View } from 'react-native';

import { AvisoFC as AvisoFC_J, api, EstimuloJ, PropostaFTP, Regresso, ROT_TIPO } from '../api';
import { cor, letra } from '../tema';
import { Botao, Cartao, EtiquetaSecao, Opcoes, T } from './base';
import { AvisoErro, Campo, dataISO, dataPT } from './formulario';

const MOTIVO: Record<string, string> = { doenca: 'Doença', lesao: 'Lesão', pausa: 'Pausa' };
const curta = (iso: string) => dataPT(iso).slice(0, 5);

function Caixa({ fundo, texto, titulo, children }: { fundo: string; texto: string; titulo: string; children?: React.ReactNode }) {
  return (
    <View style={{ gap: 6, padding: 14, borderRadius: 16, backgroundColor: fundo }}>
      <T estilo={{ fontFamily: letra.negrito, fontSize: 14, color: texto }}>{titulo}</T>
      {children}
    </View>
  );
}

export function AvisoRegresso({ r }: { r: Regresso }) {
  if (r.fase === 'parado') {
    return (
      <Caixa fundo={cor.avisoFundo} texto={cor.avisoTexto} titulo={`${MOTIVO[r.motivo]}: estás parado até ${curta(r.fim)}`}>
        <T estilo={{ fontSize: 12.5, lineHeight: 18 }}>
          Sem treino nestes dias. Quando voltares, a Wattwise começa devagar: {r.total} dias de regresso antes do plano normal.
          {r.motivo !== 'pausa' ? ' Se ainda não estiveres bem no último dia, prolonga a paragem.' : ''}
        </T>
      </Caixa>
    );
  }
  const leve = r.fase === 'leve';
  return (
    <Caixa fundo={cor.okFundo} texto={cor.ok} titulo={`Regresso · dia ${r.dia} de ${r.total}`}>
      <T estilo={{ fontSize: 12.5, lineHeight: 18 }}>
        {leve
          ? 'Hoje só rolar leve, sem intensidade. O corpo ainda está a recuperar da paragem.'
          : 'A intensidade volta, mas um pouco mais fácil do que antes. A carga da semana também está mais baixa.'}
        {r.motivo !== 'pausa' ? ' Se os sintomas voltarem, pára e marca outra vez a paragem.' : ''}
      </T>
    </Caixa>
  );
}

const MOTIVO_FTP: Record<PropostaFTP['motivo'], string> = {
  novo_esforco: 'Pelos teus esforços mais fortes das últimas voltas.',
  subida_confirmada: 'Confirmado por mais do que uma volta ou pelos treinos de limiar que tens cumprido.',
  subida_limitada_aguarda_confirmacao: 'Os teus esforços indicam mais, mas por agora sobe só um pouco. Se outra volta confirmar, propõe-se o resto.',
  sem_esforcos_recentes: 'Há semanas sem esforços fortes: o valor estimado desceu devagar.',
  ftp_desatualizado: 'Há semanas sem esforços a fundo, por isso não dá para saber se o teu FTP ainda está certo.',
  diferenca_grande: 'Os teus esforços recentes ficam bem abaixo do teu FTP. Pode ser só por não teres ido a fundo, ou o FTP estar alto.',
};

export function CartaoPropostaFTP({ atleta, p, aoResponder }: { atleta: number; p: PropostaFTP; aoResponder: () => void }) {
  const [erro, setErro] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);
  const sobe = p.tipo === 'subida';
  if (p.tipo === 'teste') {
    return (
      <Cartao estilo={{ gap: 10 }}>
        <EtiquetaSecao>O TEU FTP PRECISA DE UM TESTE</EtiquetaSecao>
        <T estilo={{ fontFamily: letra.titulo, fontSize: 22 }}>{Math.round(p.ftp_atual)} W · estimado ~{Math.round(p.estimativa)} W</T>
        <T estilo={{ fontSize: 12.5, lineHeight: 18, color: cor.tinta2 }}>
          {MOTIVO_FTP[p.motivo]} Em vez de baixar o FTP às cegas, um teste curto confirma o valor certo. O FTP não muda sem o teu teste.
        </T>
        <AvisoErro texto={erro} />
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <View style={{ flex: 1 }}><Botao texto="Marcar teste" aoTocar={() => responder(true)} desativado={aEnviar} /></View>
          <View style={{ flex: 1 }}><Botao secundario texto="Agora não" aoTocar={() => responder(false)} desativado={aEnviar} /></View>
        </View>
      </Cartao>
    );
  }
  async function responder(aceitar: boolean) {
    setErro(null); setAEnviar(true);
    try { await api.responderFTP(atleta, aceitar); aoResponder(); } catch (e) { setErro((e as Error).message); } finally { setAEnviar(false); }
  }
  return (
    <Cartao estilo={{ gap: 10 }}>
      <EtiquetaSecao>{sobe ? 'O TEU FTP PODE SUBIR' : 'O TEU FTP PARECE TER DESCIDO'}</EtiquetaSecao>
      <T estilo={{ fontFamily: letra.titulo, fontSize: 24 }}>{Math.round(p.ftp_atual)} → {Math.round(p.ftp_proposto)} W</T>
      <T estilo={{ fontSize: 12.5, lineHeight: 18, color: cor.tinta2 }}>
        {MOTIVO_FTP[p.motivo]} Com o FTP certo, os treinos ficam na intensidade que te faz evoluir.
        {sobe ? '' : ` Se não responderes até ${curta(p.responder_ate)}, a descida aplica-se.`}
      </T>
      <AvisoErro texto={erro} />
      <View style={{ flexDirection: 'row', gap: 10 }}>
        <View style={{ flex: 1 }}><Botao texto={sobe ? 'Subir o FTP' : 'Aceitar'} aoTocar={() => responder(true)} desativado={aEnviar} /></View>
        <View style={{ flex: 1 }}><Botao secundario texto="Agora não" aoTocar={() => responder(false)} desativado={aEnviar} /></View>
      </View>
    </Cartao>
  );
}

export function AvisoFTP({ de, para }: { de: number; para: number }) {
  return (
    <Caixa fundo={cor.okFundo} texto={cor.ok} titulo={`FTP atualizado: ${Math.round(de)} → ${Math.round(para)} W`}>
      <T estilo={{ fontSize: 12.5, lineHeight: 18 }}>Os alvos dos treinos já usam o novo valor. Podes mudá-lo no Perfil.</T>
    </Caixa>
  );
}

const NOME_FC = { fc_max: 'FC máxima', fc_repouso: 'FC de repouso' } as const;

/** D-121: as estimativas de FC deram lugar ao que se mediu. */
export function AvisoFC({ a }: { a: AvisoFC_J }) {
  return (
    <Caixa fundo={cor.okFundo} texto={cor.ok} titulo="Frequência cardíaca atualizada com os teus dados">
      {a.mudancas.map((m) => (
        <T key={m.campo} estilo={{ fontSize: 12.5, lineHeight: 18 }}>
          {NOME_FC[m.campo]}: {m.de != null ? `${Math.round(m.de)} → ` : ''}{m.para} bpm
          {m.campo === 'fc_max' ? ' (a mais alta das tuas voltas)' : ' (a média das tuas medições)'}
        </T>
      ))}
      <T estilo={{ fontSize: 12.5, lineHeight: 18 }}>Era uma estimativa pela idade. As zonas e a carga por FC já usam o novo valor. Podes mudá-lo no Perfil.</T>
    </Caixa>
  );
}

/** D-121: de onde vem a incerteza da carga de uma volta. */
export const CARGA_APROX: Record<string, string> = {
  ftp_estimado: 'carga aproximada: o teu FTP é uma estimativa',
  ftp_antigo: 'carga aproximada: o FTP foi definido há mais de 3 meses',
  fc: 'carga aproximada: calculada pela FC',
  sensacao: 'carga aproximada: só pela sensação',
};

export function AvisoEstimulo({ e }: { e: EstimuloJ }) {
  const foco = ROT_TIPO[e.enfase] ?? e.enfase;
  return (
    <Caixa fundo="#EEF2FF" texto="#3730A3" titulo={`Novo estímulo: mais ${foco} até ${curta(e.fim)}`}>
      <T estilo={{ fontSize: 12.5, lineHeight: 18 }}>
        Há {e.semanas} semanas que o teu FTP não sobe ({e.eftp_antes} → {e.eftp_agora} W), apesar de cumprires o plano.
        Por isso, a partir de {curta(e.inicio)} as sessões de qualidade mudam de estímulo, para o corpo voltar a adaptar-se.
        {e.teste ? ' A primeira semana começa com um teste, para confirmar o teu FTP.' : ''}
      </T>
    </Caixa>
  );
}

export function MarcarParagem({ atleta, regresso, hoje, aoMudar }: { atleta: number; regresso: Regresso | null | undefined; hoje: string; aoMudar: () => void }) {
  const [aberto, setAberto] = useState(false);
  const [motivo, setMotivo] = useState<string>('doenca');
  const [desde, setDesde] = useState(dataPT(hoje));
  const [ate, setAte] = useState(dataPT(hoje));
  const [erro, setErro] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);
  async function fazer(f: () => Promise<unknown>) {
    setErro(null); setAEnviar(true);
    try { await f(); setAberto(false); aoMudar(); } catch (e) { setErro((e as Error).message); } finally { setAEnviar(false); }
  }
  if (!aberto) {
    return (
      <View style={{ gap: 6, alignItems: 'center' }}>
        <Pressable accessibilityRole="button" onPress={() => setAberto(true)} style={{ minHeight: 40, justifyContent: 'center' }}>
          <T estilo={{ fontSize: 13, color: cor.tinta2, textDecorationLine: 'underline' }}>
            {regresso ? 'Mudar a paragem' : 'Estou doente, lesionado ou de pausa'}
          </T>
        </Pressable>
      </View>
    );
  }
  return (
    <Cartao estilo={{ gap: 12 }}>
      <EtiquetaSecao>PAREI DE TREINAR</EtiquetaSecao>
      <Opcoes rotulo="Motivo" valores={['doenca', 'lesao', 'pausa']} valor={motivo} aoMudar={setMotivo} rotulos={MOTIVO} />
      <View style={{ flexDirection: 'row', gap: 10 }}>
        <View style={{ flex: 1 }}><Campo rotulo="Desde" value={desde} onChangeText={setDesde} placeholder="dd/mm/aaaa" /></View>
        <View style={{ flex: 1 }}><Campo rotulo="Até (último dia)" value={ate} onChangeText={setAte} placeholder="dd/mm/aaaa" /></View>
      </View>
      <T estilo={{ fontSize: 12, color: cor.tinta2, lineHeight: 17 }}>
        Nesses dias não há treino. Depois, a Wattwise faz um regresso gradual: primeiro só treinos leves, depois intensidade mais baixa.
        Quanto mais tempo parado, mais longo o regresso. Se não sabes quando voltas, marca até hoje e atualiza depois.
      </T>
      <AvisoErro texto={erro} />
      <Botao texto={aEnviar ? 'A refazer o plano…' : 'Guardar'} desativado={aEnviar} aoTocar={() => {
        const i = dataISO(desde), f = dataISO(ate);
        if (!i || !f) { setErro('Escreve as datas no formato dd/mm/aaaa.'); return; }
        fazer(() => api.paragem(atleta, { inicio: i, fim: f, motivo }));
      }} />
      {regresso ? <Botao secundario texto="Apagar a paragem" desativado={aEnviar} aoTocar={() => fazer(() => api.apagarParagem(atleta))} /> : null}
      <Botao secundario texto="Cancelar" aoTocar={() => setAberto(false)} />
    </Cartao>
  );
}
