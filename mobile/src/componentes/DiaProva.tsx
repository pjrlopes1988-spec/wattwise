/** Dia de prova (D-113): plano de ritmo, aquecimento e alimentação antes; balanço depois. */
import React, { useState } from 'react';
import { Pressable, View } from 'react-native';

import { api, BalancoPendente, BalancoProva, DISC_CURTA, ProvaDia } from '../api';
import { Botao, Cartao, EtiquetaSecao, Heroi, Opcoes, T } from './base';
import { AvisoErro } from './formulario';
import { cor, letra } from '../tema';

const DURACOES: [string, number][] = [['20 min', 1 / 3], ['30 min', 0.5], ['45 min', 0.75], ['1 h', 1], ['1h30', 1.5], ['2 h', 2],
  ['3 h', 3], ['4 h', 4], ['5 h', 5], ['6 h+', 6]];

function quando(dias: number) {
  return dias === 0 ? 'HOJE' : dias === 1 ? 'AMANHÃ' : `DAQUI A ${dias} DIAS`;
}

function Chip({ texto, sel, aoTocar }: { texto: string; sel: boolean; aoTocar: () => void }) {
  return (
    <Pressable accessibilityRole="button" accessibilityState={{ selected: sel }} onPress={aoTocar}
      style={{ minHeight: 40, paddingHorizontal: 14, borderRadius: 20, justifyContent: 'center', backgroundColor: sel ? cor.tinta : cor.fundo }}>
      <T estilo={{ fontFamily: letra.semi, fontSize: 13, color: sel ? cor.lima : cor.tinta }}>{texto}</T>
    </Pressable>
  );
}

function Seccao({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return (
    <View style={{ gap: 6 }}>
      <T estilo={{ fontFamily: letra.negrito, fontSize: 12, letterSpacing: 0.6, color: cor.heroiSuave }}>{titulo}</T>
      {children}
    </View>
  );
}

const Item = ({ t }: { t: string }) => <T estilo={{ color: '#FFFFFF', fontSize: 13.5, lineHeight: 19 }}>• {t}</T>;

export function CartaoProva({ atleta, p, aoMudar }: { atleta: number; p: ProvaDia; aoMudar: () => void }) {
  const [aberto, setAberto] = useState(p.dias <= 2);
  const [erro, setErro] = useState<string | null>(null);
  const g = p.guia, r = g.ritmo, a = g.alimentacao;
  async function duracao(h: number) {
    setErro(null);
    try { await api.duracaoProva(atleta, p.nome, p.data, h); aoMudar(); } catch (e) { setErro((e as Error).message); }
  }
  const titulo = p.etapas > 1 ? `${p.nome} · etapa ${p.etapa}/${p.etapas}` : p.nome;
  return (
    <Heroi estilo={{ gap: 14 }}>
      <View style={{ gap: 2 }}>
        <EtiquetaSecao claro>{`A TUA PROVA · ${quando(p.dias)}`}</EtiquetaSecao>
        <T estilo={{ color: '#FFFFFF', fontFamily: letra.titulo, fontSize: 22 }}>{titulo}</T>
        <T estilo={{ color: cor.heroiSuave, fontSize: 12.5 }}>
          Prova {p.prioridade} · {DISC_CURTA[p.disciplina as keyof typeof DISC_CURTA] ?? p.disciplina}{p.descricao ? ` · ${p.descricao}` : ''} · {g.horas >= 1 ? `${String(Math.round(g.horas * 10) / 10).replace('.', ',')} h` : `${Math.round(g.horas * 60)} min`}{p.duracao_estimada ? ' (estimada)' : ''}
        </T>
      </View>
      {p.duracao_estimada ? (
        <View style={{ gap: 8 }}>
          <T estilo={{ color: '#FFFFFF', fontSize: 13.5 }}>Quanto tempo esperas demorar? O ritmo e a comida dependem disso.</T>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
            {DURACOES.map(([t, h]) => <Chip key={t} texto={t} sel={false} aoTocar={() => duracao(h)} />)}
          </View>
          <AvisoErro texto={erro} />
        </View>
      ) : null}
      {p.licao_anterior ? (
        <View style={{ padding: 12, borderRadius: 14, backgroundColor: 'rgba(212,255,58,0.12)' }}>
          <T estilo={{ color: cor.lima, fontFamily: letra.negrito, fontSize: 12.5 }}>DA ÚLTIMA PROVA</T>
          <T estilo={{ color: '#FFFFFF', fontSize: 13.5, lineHeight: 19 }}>{p.licao_anterior}</T>
        </View>
      ) : null}
      <Seccao titulo="RITMO">
        {r.alvo ? (
          <>
            <T estilo={{ color: cor.lima, fontFamily: letra.titulo, fontSize: 30 }}>{r.alvo} W</T>
            <T estilo={{ color: '#FFFFFF', fontSize: 13.5, lineHeight: 19 }}>
              Entre {r.faixa?.[0]} e {r.faixa?.[1]} W durante a prova. Nos primeiros 2–3 min, no máximo {r.partida_max} W; em subida ou vento contra até {r.subidas_max} W.
            </T>
          </>
        ) : r.np_min ? (
          <T estilo={{ color: '#FFFFFF', fontSize: 13.5, lineHeight: 19 }}>
            Potência normalizada esperada: {r.np_min}–{r.np_max} W. Nas subidas longas da 1.ª metade, não passes de <T estilo={{ color: cor.lima, fontFamily: letra.negrito }}>{r.subidas_max} W</T>.
          </T>
        ) : null}
        {(aberto ? r.conselhos : r.conselhos.slice(0, 1)).map((c) => <Item key={c} t={c} />)}
      </Seccao>
      {aberto ? (
        <>
          <Seccao titulo={`AQUECIMENTO · ${g.aquecimento.minutos} MIN`}>
            {g.aquecimento.blocos.map((b) => <Item key={b} t={b} />)}
            <T estilo={{ color: cor.heroiSuave, fontSize: 12.5 }}>Acaba {g.aquecimento.terminar_antes_min} min antes da partida.</T>
          </Seccao>
          <Seccao titulo="ALIMENTAÇÃO">
            {a.carga_dias_antes_g ? <Item t={`Nos 2 dias antes: ${a.carga_dias_antes_g[0]}–${a.carga_dias_antes_g[1]} g de hidratos por dia (massa, arroz, pão, batata).`} /> : null}
            <Item t={`Refeição ${a.antes_horas} h antes, com cerca de ${a.antes_g} g de hidratos e pouca gordura e fibra.`} />
            {a.durante_g_h ? (
              <Item t={`Durante: ${a.durante_g_h} g de hidratos por hora, ${a.total_g} g no total (cerca de ${a.geis} géis ou o equivalente em barras e bebida).`} />
            ) : <Item t="Durante: com esta duração não precisas de comer; basta água ou bebida desportiva." />}
            <Item t={`Beber ${a.liquidos_ml_h[0]}–${a.liquidos_ml_h[1]} ml por hora${a.bidoes > 1 ? ` (cerca de ${a.bidoes} bidões)` : ''}.`} />
            {a.conselhos.map((c) => <Item key={c} t={c} />)}
          </Seccao>
          {p.dias <= 2 ? (
            <Seccao titulo="ANTES DE SAIR">
              {g.checklist.map((c) => <Item key={c} t={c} />)}
            </Seccao>
          ) : null}
        </>
      ) : null}
      <Pressable accessibilityRole="button" onPress={() => setAberto(!aberto)} style={{ minHeight: 40, justifyContent: 'center' }}>
        <T estilo={{ color: cor.lima, fontFamily: letra.semi, fontSize: 13.5 }}>{aberto ? 'Mostrar menos' : 'Ver o plano de prova completo'}</T>
      </Pressable>
    </Heroi>
  );
}

const SENS = { 1: 'Muito mal', 2: 'Mal', 3: 'Razoável', 4: 'Bem', 5: 'Muito bem' };

export function CartaoBalanco({ atleta, b, aoMudar }: { atleta: number; b: BalancoPendente; aoMudar: () => void }) {
  const [sens, setSens] = useState<number | null>(null);
  const [probs, setProbs] = useState<string[]>([]);
  const [res, setRes] = useState<BalancoProva | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);
  if (res) {
    return (
      <Cartao estilo={{ gap: 8 }}>
        <EtiquetaSecao>{`BALANÇO · ${b.nome.toUpperCase()}`}</EtiquetaSecao>
        {res.frases.map((f) => <T key={f} estilo={{ fontSize: 13.5, lineHeight: 19 }}>• {f}</T>)}
        {res.licao ? (
          <View style={{ padding: 12, borderRadius: 14, backgroundColor: '#F7FFE0', borderWidth: 1, borderColor: '#D9F99D' }}>
            <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>Para a próxima</T>
            <T estilo={{ fontSize: 13.5, lineHeight: 19 }}>{res.licao}</T>
          </View>
        ) : null}
        <T estilo={{ fontSize: 12, color: cor.tinta2 }}>Vamos lembrar-te disto no plano da próxima prova.</T>
        <Botao secundario texto="Fechar" aoTocar={aoMudar} />
      </Cartao>
    );
  }
  return (
    <Cartao estilo={{ gap: 12 }}>
      <EtiquetaSecao>{`COMO CORREU A PROVA? · ${b.nome.toUpperCase()}`}</EtiquetaSecao>
      {b.volta ? (
        <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>
          Encontrámos a tua volta: {b.volta.minutos} min{b.volta.potencia_media ? `, ${Math.round(b.volta.potencia_media)} W de média` : ''}.
        </T>
      ) : <T estilo={{ fontSize: 12.5, color: cor.tinta2 }}>Ainda não temos a volta da prova; podes responder na mesma.</T>}
      <Opcoes rotulo="Como correu" valores={[1, 2, 3, 4, 5]} valor={sens} aoMudar={setSens} rotulos={SENS} />
      <T estilo={{ fontFamily: letra.semi, fontSize: 13 }}>Aconteceu alguma destas?</T>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
        {Object.entries(b.problemas).map(([k, t]) => (
          <Chip key={k} texto={t} sel={probs.includes(k)} aoTocar={() => setProbs(probs.includes(k) ? probs.filter((x) => x !== k) : [...probs, k])} />
        ))}
      </View>
      <AvisoErro texto={erro} />
      <Botao texto={aEnviar ? 'A analisar…' : 'Ver o balanço'} desativado={!sens || aEnviar} aoTocar={async () => {
        setErro(null); setAEnviar(true);
        try { setRes(await api.balancoProva(atleta, { nome: b.nome, data: b.data, sensacao: sens!, problemas: probs })); }
        catch (e) { setErro((e as Error).message); } finally { setAEnviar(false); }
      }} />
    </Cartao>
  );
}
