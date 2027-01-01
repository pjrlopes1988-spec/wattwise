/** Notificação de manhã por Web Push (D-110). Só na versão web (no iPhone: app no ecrã principal, iOS 16.4+). */
import React, { useEffect, useState } from 'react';
import { Platform, View } from 'react-native';

import { api, EstadoNotificacoes } from '../api';
import { cor, letra } from '../tema';
import { Botao, Cartao, EtiquetaSecao, Opcoes, T } from './base';
import { AvisoErro } from './formulario';

type Suporte = 'ok' | 'iphone_sem_ecra' | 'nao' | 'bloqueadas';

function suporte(): Suporte {
  if (Platform.OS !== 'web' || typeof window === 'undefined') return 'nao';
  const n = navigator as Navigator & { standalone?: boolean };
  const ios = /iPhone|iPad|iPod/.test(n.userAgent) || (n.userAgent.includes('Mac') && 'ontouchend' in document);
  const noEcra = n.standalone === true || window.matchMedia('(display-mode: standalone)').matches;
  if (ios && !noEcra) return 'iphone_sem_ecra';
  if (!('serviceWorker' in n) || !('PushManager' in window) || !('Notification' in window)) return 'nao';
  if (Notification.permission === 'denied') return 'bloqueadas';
  return 'ok';
}

function chaveBytes(b64: string): Uint8Array<ArrayBuffer> {
  const s = atob((b64 + '='.repeat((4 - (b64.length % 4)) % 4)).replace(/-/g, '+').replace(/_/g, '/'));
  const out = new Uint8Array(new ArrayBuffer(s.length));
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}

async function subscricaoAtual(): Promise<PushSubscription | null> {
  const reg = await navigator.serviceWorker.getRegistration('/');
  return reg ? reg.pushManager.getSubscription() : null;
}

export function Notificacoes({ atleta }: { atleta: number }) {
  const [estado, setEstado] = useState<EstadoNotificacoes | null>(null);
  const [aqui, setAqui] = useState(false);            // este telemóvel já está subscrito
  const [erro, setErro] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [aEnviar, setAEnviar] = useState(false);
  const sup = suporte();

  useEffect(() => {
    if (sup === 'nao') return;
    api.notificacoes(atleta).then(setEstado).catch((e) => setErro((e as Error).message));
    if (sup === 'ok') subscricaoAtual().then((s) => setAqui(!!s)).catch(() => setAqui(false));
  }, [atleta]);

  if (sup === 'nao') return null;

  async function fazer(f: () => Promise<void>) {
    setErro(null); setInfo(null); setAEnviar(true);
    try { await f(); } catch (e) { setErro((e as Error).message); } finally { setAEnviar(false); }
  }

  const ligar = () => fazer(async () => {
    // o pedido de autorização tem de vir deste toque (regra do iPhone)
    const p = await Notification.requestPermission();
    if (p !== 'granted') { setErro('Não deste autorização. Podes mudar isto nas definições de notificações do telemóvel.'); return; }
    const reg = await navigator.serviceWorker.register('/sw.js', { scope: '/' });
    await navigator.serviceWorker.ready;
    let sub: PushSubscription;
    try {
      sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: chaveBytes(estado!.chave_publica) });
    } catch {
      setErro('Este navegador não conseguiu ligar as notificações. No Android usa o Chrome; no iPhone, a Wattwise no ecrã principal.');
      return;
    }
    setEstado(await api.guardarNotificacoes(atleta, { subscricao: sub.toJSON() }));
    setAqui(true);
  });

  const desligar = () => fazer(async () => {
    const sub = await subscricaoAtual();
    if (sub) { await api.desligarNotificacoes(atleta, sub.endpoint); await sub.unsubscribe(); }
    setAqui(false);
    setEstado(await api.notificacoes(atleta));
  });

  const mudarHora = (hora: string) => fazer(async () => { setEstado(await api.guardarNotificacoes(atleta, { hora })); });
  const testar = () => fazer(async () => {
    const r = await api.testarNotificacoes(atleta);
    setInfo(r.enviadas ? 'Enviada. Deve aparecer daqui a uns segundos.' : 'Não foi possível entregar. Desliga e volta a ligar.');
  });

  return (
    <Cartao estilo={{ gap: 10 }}>
      <EtiquetaSecao>NOTIFICAÇÃO DE MANHÃ</EtiquetaSecao>
      <T estilo={{ fontSize: 13, lineHeight: 19, color: cor.tinta2 }}>
        Todas as manhãs, o treino do dia no telemóvel. Se ficou por dizer como correu o treino de ontem, lembra-te também.
        Nos dias de descanso só chega se houver alguma coisa a lembrar.
      </T>
      {sup === 'iphone_sem_ecra' ? (
        <T estilo={{ fontSize: 13, lineHeight: 19, backgroundColor: cor.avisoFundo, color: cor.avisoTexto, padding: 10, borderRadius: 12 }}>
          No iPhone, as notificações só funcionam com a Wattwise no ecrã principal (iOS 16.4 ou mais recente): no Safari, toca em
          Partilhar → "Adicionar ao ecrã principal", abre a Wattwise a partir desse ícone e volta aqui.
        </T>
      ) : null}
      {sup === 'bloqueadas' ? (
        <T estilo={{ fontSize: 13, lineHeight: 19, backgroundColor: cor.avisoFundo, color: cor.avisoTexto, padding: 10, borderRadius: 12 }}>
          As notificações da Wattwise estão bloqueadas neste telemóvel. Autoriza-as nas definições do telemóvel (ou do navegador) e volta aqui.
        </T>
      ) : null}
      {estado && sup === 'ok' ? (
        aqui ? (
          <>
            <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5, color: cor.ok }}>✓ Ligada neste telemóvel</T>
            <View style={{ gap: 6 }}>
              <T estilo={{ fontFamily: letra.negrito, fontSize: 13.5 }}>A que horas?</T>
              <Opcoes rotulo="Hora" valores={estado.horas} valor={estado.hora} aoMudar={mudarHora} />
            </View>
            <View style={{ flexDirection: 'row', gap: 10 }}>
              <View style={{ flex: 1 }}><Botao secundario texto="Enviar uma de teste" aoTocar={testar} desativado={aEnviar} /></View>
              <View style={{ flex: 1 }}><Botao secundario texto="Desligar" aoTocar={desligar} desativado={aEnviar} /></View>
            </View>
          </>
        ) : (
          <Botao icone="relogio" texto={aEnviar ? 'A ligar…' : 'Ligar notificações'} aoTocar={ligar} desativado={aEnviar} />
        )
      ) : null}
      {info ? <T estilo={{ fontSize: 12.5, color: cor.ok }}>{info}</T> : null}
      <AvisoErro texto={erro} />
    </Cartao>
  );
}
