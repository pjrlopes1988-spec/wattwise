/** Subscrição (D-085): cartão no Perfil e ecrã quando os 14 dias grátis acabam. Pagamento numa página do Stripe. */
import React, { useEffect, useState } from 'react';
import { TextInput, View } from 'react-native';

import { Acesso, api, Plano$ } from '../api';
import { Botao, Cartao, EtiquetaSecao, Heroi, T } from './base';
import { AvisoErro, LigacoesLegais } from './formulario';
import { cor, letra } from '../tema';

const euros = (v: number, moeda: string) => v.toLocaleString('pt-PT', { style: 'currency', currency: moeda.toUpperCase() });
const dataPT = (iso: string) => new Date(iso).toLocaleDateString('pt-PT', { day: 'numeric', month: 'long', year: 'numeric' });
const irPara = (url: string) => { if (typeof window !== 'undefined') window.location.href = url; };

function Planos({ escuro }: { escuro?: boolean }) {
  const [planos, setPlanos] = useState<Plano$[] | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [aAbrir, setAAbrir] = useState<string | null>(null);
  useEffect(() => { api.planos().then(setPlanos).catch((e) => setErro((e as Error).message)); }, []);
  const mensal = planos?.find((p) => p.plano === 'mensal');
  return (
    <View style={{ gap: 10 }}>
      {(planos ?? []).map((p) => {
        const poupa = p.plano === 'anual' && mensal ? Math.round((1 - p.valor / (mensal.valor * 12)) * 100) : 0;
        return (
          <Botao key={p.plano} secundario={escuro || p.plano === 'mensal'}
            texto={aAbrir === p.plano ? 'A abrir o pagamento…' :
              `${p.plano === 'anual' ? 'Anual' : 'Mensal'}: ${euros(p.valor, p.moeda)} / ${p.plano === 'anual' ? 'ano' : 'mês'}${poupa > 0 ? ` (poupas ${poupa}%)` : ''}`}
            desativado={!!aAbrir}
            aoTocar={async () => {
              setErro(null); setAAbrir(p.plano);
              try { irPara((await api.subscrever(p.plano)).url); } catch (e) { setErro((e as Error).message); setAAbrir(null); }
            }} />
        );
      })}
      {!planos && !erro ? <T estilo={{ color: escuro ? cor.heroiSuave : cor.tinta2, fontSize: 13 }}>A carregar os preços…</T> : null}
      <AvisoErro texto={erro} />
      <T estilo={{ fontSize: 11.5, color: escuro ? cor.heroiMuted : cor.tinta2, lineHeight: 17 }}>
        Pagamento seguro pelo Stripe: os dados do cartão não passam pela Wattwise. Cancelas quando quiseres e mantens o acesso até ao fim do período pago.
      </T>
    </View>
  );
}


/** Código de acesso grátis do treinador (D-123): quem já tem conta escreve-o aqui, uma vez. */
function UsarCodigo({ escuro }: { escuro?: boolean }) {
  const [aberto, setAberto] = useState(false);
  const [codigo, setCodigo] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);
  const recarregar = () => { if (typeof window !== 'undefined') window.location.reload(); };
  if (aviso) {
    return (
      <View style={{ gap: 8 }}>
        <T estilo={{ fontSize: 13, lineHeight: 19, color: cor.avisoTexto, backgroundColor: cor.avisoFundo, padding: 10, borderRadius: 12 }}>{aviso}</T>
        <Botao secundario texto="Continuar" aoTocar={recarregar} />
      </View>
    );
  }
  if (!aberto) {
    return <Botao secundario texto="Tenho um código do treinador" aoTocar={() => setAberto(true)} />;
  }
  return (
    <View style={{ gap: 8 }}>
      <TextInput value={codigo} onChangeText={setCodigo} autoCapitalize="characters" placeholder="ex.: EQUIPA2027" accessibilityLabel="Código do treinador"
        placeholderTextColor="#9CA3AF"
        style={{ minHeight: 46, borderRadius: 12, paddingHorizontal: 14, fontSize: 16, fontFamily: letra.semi,
          backgroundColor: escuro ? '#FFFFFF' : cor.fundo, color: cor.tinta }} />
      <Botao texto={aEnviar ? 'A confirmar…' : 'Usar o código'} desativado={aEnviar || !codigo.trim()} aoTocar={async () => {
        setErro(null); setAEnviar(true);
        try {
          const r = await api.usarCodigo(codigo.trim());
          if (r.aviso) setAviso(r.aviso); else recarregar();
        } catch (e) { setErro((e as Error).message); } finally { setAEnviar(false); }
      }} />
      <AvisoErro texto={erro} />
    </View>
  );
}

export function CartaoSubscricao({ acesso }: { acesso: Acesso }) {
  const [erro, setErro] = useState<string | null>(null);
  if (!acesso.stripe || acesso.estado === 'livre') return null;
  return (
    <Cartao estilo={{ gap: 10 }}>
      <EtiquetaSecao>SUBSCRIÇÃO</EtiquetaSecao>
      {acesso.estado === 'isento' && !acesso.oferta ? <T>A tua conta não paga subscrição.</T> : null}
      {acesso.estado === 'isento' && acesso.oferta ? (
        <>
          <T estilo={{ lineHeight: 20 }}>Acesso oferecido pelo treinador: não pagas subscrição.</T>
          {acesso.renova ? (
            <>
              <T estilo={{ fontSize: 13, lineHeight: 19, color: cor.avisoTexto, backgroundColor: cor.avisoFundo, padding: 10, borderRadius: 12 }}>
                Ainda tens uma subscrição paga ativa: cancela-a para não voltares a ser cobrado.
              </T>
              <Botao secundario texto="Gerir subscrição (cancelar)" aoTocar={async () => {
                try { irPara((await api.gerirSubscricao()).url); } catch (e) { setErro((e as Error).message); }
              }} />
              <AvisoErro texto={erro} />
            </>
          ) : null}
        </>
      ) : null}
      {acesso.estado === 'experiencia' ? (
        <>
          <T estilo={{ lineHeight: 20 }}>
            Estás nos dias grátis: falta{acesso.dias_restantes === 1 ? '' : 'm'} <T estilo={{ fontFamily: letra.negrito }}>{acesso.dias_restantes} dia{acesso.dias_restantes === 1 ? '' : 's'}</T> (até {dataPT(acesso.fim!)}).
            Se subscreveres agora, só pagas quando os dias grátis acabarem.
          </T>
          <Planos />
          <UsarCodigo />
        </>
      ) : null}
      {acesso.estado === 'ativa' ? (
        <>
          <T estilo={{ lineHeight: 20 }}>
            Subscrição ativa.{acesso.fim ? (acesso.renova ? ` Renova a ${dataPT(acesso.fim)}.` : ` Cancelada: tens acesso até ${dataPT(acesso.fim)}.`) : ''}
          </T>
          <Botao secundario texto="Gerir subscrição (cartão, faturas, cancelar)" aoTocar={async () => {
            try { irPara((await api.gerirSubscricao()).url); } catch (e) { setErro((e as Error).message); }
          }} />
          <AvisoErro texto={erro} />
          <UsarCodigo />
        </>
      ) : null}
      {acesso.estado === 'expirada' ? (<><T>Os dias grátis acabaram. Subscreve para continuares a receber o teu treino.</T><Planos /><UsarCodigo /></>) : null}
    </Cartao>
  );
}

export function EcraSubscrever() {
  return (
    <View style={{ padding: 20, paddingTop: 16, gap: 14 }}>
      <Heroi>
        <EtiquetaSecao claro>OS 14 DIAS GRÁTIS ACABARAM</EtiquetaSecao>
        <T estilo={{ fontFamily: letra.titulo, fontSize: 26, color: '#FFFFFF', lineHeight: 32 }}>Continua a treinar com a Wattwise</T>
        <T estilo={{ color: cor.heroiSuave, lineHeight: 20 }}>
          O treino de cada dia ajustado ao teu descanso, o plano até às tuas provas, a galeria de treinos e o envio para o Intervals.icu.
        </T>
        <Planos escuro />
        <UsarCodigo escuro />
      </Heroi>
      <T estilo={{ fontSize: 12.5, color: cor.tinta2, lineHeight: 18, textAlign: 'center' }}>
        Os teus dados continuam guardados: no Perfil podes vê-los, exportá-los ou apagar a conta.
      </T>
      <LigacoesLegais />
    </View>
  );
}
