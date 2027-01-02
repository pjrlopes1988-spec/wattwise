/**
 * Ligação ao servidor. Os cálculos são todos feitos no servidor (spec 8.2); a app só mostra.
 * Cada leitura fica guardada no telemóvel: sem rede, a app mostra a última versão (offline).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';

export const BASE = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';

export class ErroApi extends Error {
  constructor(public estado: number, mensagem: string, public detalhe?: unknown) { super(mensagem); }
}

// ------------------------------------------------------------ sessão (D-078)
const CHAVE_SESSAO = 'wattwise:sessao';
let token: string | null = null;
let aoTerminarSessao: () => void = () => {};

export async function carregarSessao(): Promise<boolean> {
  token = await AsyncStorage.getItem(CHAVE_SESSAO).catch(() => null);
  return token !== null;
}
async function guardarSessao(t: string | null) {
  token = t;
  if (t) await AsyncStorage.setItem(CHAVE_SESSAO, t).catch(() => {});
  else {
    // ao sair, não fica nada desta pessoa no telemóvel
    const chaves = await AsyncStorage.getAllKeys().catch(() => [] as readonly string[]);
    await AsyncStorage.multiRemove(chaves.filter((k) => k.startsWith('cache:') || k.startsWith('wattwise:'))).catch(() => {});
  }
}
/** Chamado quando o servidor diz que a sessão terminou (401): a app volta ao ecrã de entrada. */
export function quandoSessaoTerminar(f: () => void) { aoTerminarSessao = f; }

async function pedir<T>(caminho: string, opcoes: RequestInit = {}): Promise<T> {
  const r = await fetch(BASE + caminho, {
    ...opcoes,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(opcoes.headers ?? {}) },
  });
  if (r.status === 401 && token && !caminho.startsWith('/sessoes')) {
    await guardarSessao(null);
    aoTerminarSessao();
  }
  if (!r.ok) {
    let msg = `Erro ${r.status}`;
    let detalhe: unknown;
    try {
      const j = await r.json(); detalhe = j.detail;
      msg = typeof j.detail === 'string' ? j.detail : (j.detail?.mensagem ?? msg);
    } catch { /* sem corpo */ }
    throw new ErroApi(r.status, msg, detalhe);
  }
  return r.status === 204 ? (undefined as T) : r.json();
}

/** Ecrã Progresso (D-089). */
export type Faixa = 'a_calibrar' | 'transicao' | 'fresco' | 'neutra' | 'otima' | 'risco';
export interface DiaForma { data: string; carga: number; condicao: number; fadiga: number; frescura: number; frescura_pct: number | null; faixa: Faixa }
export interface Tendencia { media_7d: number | null; media_28d: number | null; serie: [string, number][] }
export interface Progresso {
  hoje: string; peso_kg: number; ftp: number | null; eftp: number | null;
  eftp_faixa?: [number, number] | null; incerteza_condicao_pct?: number | null;
  forma: { agora: DiaForma | null; dias: DiaForma[] };
  semanas: { inicio: string; horas: number; carga: number; voltas: number }[];
  limites_cumprimento?: [number, number];
  cumprimento_semanas?: { inicio: string; feita: number; planeada: number; pct: number | null; cumpridos: number; aquem: number;
    acima: number; falhados: number; no_descanso: number }[];
  curva: { duracao_s: number; atual: number | null; anterior: number | null }[]; janela_curva_dias: number;
  recordes: { duracao_s: number; potencia: number; anterior: number; data: string }[]; dias_recordes: number;
  zonas: { segundos: number[]; baixa_s: number; limiar_s: number; alta_s: number; voltas: number; dias: number };
  bem_estar: Record<'rmssd' | 'fc_repouso' | 'fc_sono' | 'sono_h', Tendencia>;
}

export interface ComCache<T> { dados: T; offline: boolean; guardadoEm?: string }

/** Lê do servidor e guarda; sem rede, devolve a última cópia guardada. */
export async function comCache<T>(chave: string, ler: () => Promise<T>): Promise<ComCache<T>> {
  try {
    const dados = await ler();
    await AsyncStorage.setItem('cache:' + chave, JSON.stringify({ dados, em: new Date().toISOString() })).catch(() => {});
    return { dados, offline: false };
  } catch (e) {
    if (e instanceof ErroApi) throw e;               // o servidor respondeu com erro: não é falta de rede
    const guardado = await AsyncStorage.getItem('cache:' + chave).catch(() => null);
    if (!guardado) throw e;
    const { dados, em } = JSON.parse(guardado);
    return { dados, offline: true, guardadoEm: em };
  }
}

// ------------------------------------------------------------ tipos (subconjunto das respostas)
export interface Passo { segundos: number; pct_min: number; pct_max: number; rampa: string | null; cadencia: number[] | null; alvo: string }
export interface Treino { id: string; nome: string; subtitulo: string; titulo: string; tipo: string; ambiente: 'indoor' | 'outdoor'; minutos: number; carga: number; descricao: string; passos: Passo[]; guia?: Guia }
export interface TreinoDia { data: string; papel: string; alta_intensidade: boolean; prioridade: string | null; escolhido: boolean; opcoes: Treino[] }
export interface Sinal { codigo: string; valor: unknown; limiar: unknown; forte: boolean }
export interface Hoje {
  data: string; estado: 'verde' | 'amarelo' | 'vermelho' | 'bloqueado'; explicacao: string; procurar_medico: boolean;
  sinais: Sinal[]; dados_em_falta: string[]; regras: string[]; treino_original: TreinoDia | null; treino: TreinoDia | null;
  frescura_pct: number | null; condicao: number; frescura?: number;
  treino_proposto: TreinoDia | null; trocado: boolean; aviso_troca: string | null;
  feitas?: Feita[]; cumprimento?: Cumprimento | null; avaliacao?: Avaliacao | null; evento?: EventoNivel | null;
  regresso?: Regresso | null; proposta_ftp?: PropostaFTP | null; aviso_ftp?: { em: string; de: number; para: number } | null; aviso_fc?: AvisoFC | null;
  estimulo?: EstimuloJ | null;
  prontidao?: ProntidaoJ;
  prova?: ProvaDia | null;
  balanco_prova?: BalancoPendente | null;
  forca?: SessaoForca | null; forca_adiada?: string | null; mobilidade?: RotinaMobilidade | null;
}
/** Comparar com o Intervals (D-118). */
export interface LinhaComparacao {
  data: string; minutos: number; fora: boolean; motivos: string[];
  ww: { carga: number | null; np: number | null; if_: number | null; ftp: number | null; fonte: string | null };
  iv: { carga: number | null; np: number | null; if_: number | null; ftp: number | null };
  dif: { carga: number | null; np: number | null; if_: number | null };
}
export interface Comparacao {
  n: number; dentro: number; conclusao: string; so_no_intervals: number; linhas: LinhaComparacao[];
  media_abs: { carga: number | null; np: number | null; if_: number | null };
  forma: { data: string; condicao_wattwise: number; condicao_intervals: number; fadiga_wattwise: number; fadiga_intervals: number } | null;
}
/** Para que usas a Wattwise? (D-117) */
export const OBJETIVOS: { id: string; nome: string; desc: string }[] = [
  { id: 'saude', nome: 'Ganhar forma', desc: 'Estar em forma e com saúde, sem competir: treinos equilibrados e poucos muito duros.' },
  { id: 'ftp', nome: 'Ficar mais forte', desc: 'Subir o FTP: mais potência durante mais tempo.' },
  { id: 'peso', nome: 'Perder peso', desc: 'Mais volume aeróbio, a ritmo confortável, que gasta energia sem esgotar.' },
  { id: 'resistencia', nome: 'Aguentar voltas longas', desc: 'Pedalar mais horas com conforto: base aeróbia e dia longo.' },
  { id: 'subir', nome: 'Subir melhor', desc: 'Mais rápido nas subidas: sweet spot longo, limiar e VO2máx.' },
  { id: 'grupo', nome: 'Acompanhar o grupo', desc: 'Aguentar os esticões nas voltas de grupo: blocos curtos e duros.' },
  { id: 'recomecar', nome: 'Recomeçar a pedalar', desc: 'Depois de muito tempo parado ou a começar: 3 semanas sem intensidade e carga a subir devagar.' },
  { id: 'prova', nome: 'Preparar uma prova', desc: 'O plano organiza-se para chegares no ponto certo ao dia da prova.' },
];
/** Força e mobilidade (D-114). */
export interface SessaoForca {
  bloco: string; nome: string; minutos: number; series: number; esforco: string; descanso_s: number; local: 'casa' | 'ginasio';
  exercicios: { id: string; nome: string; dica: string; prescricao: string }[]; feito: boolean; reduzida: boolean;
}
export interface RotinaMobilidade { tipo: 'curta' | 'longa'; minutos: number; exercicios: { id: string; nome: string; dica: string; segundos: number }[]; feito: boolean }
/** Plano para o dia de prova (D-113). */
export interface GuiaProva {
  disciplina: string; horas: number; ftp: number | null;
  ritmo: { tipo: 'alvo' | 'limites'; alvo: number | null; faixa: [number, number] | null; partida_max: number | null;
    subidas_max: number | null; np_min: number | null; np_max: number | null; conselhos: string[] };
  aquecimento: { minutos: number; blocos: string[]; terminar_antes_min: number };
  alimentacao: { carga_dias_antes_g: [number, number] | null; antes_g: number; antes_horas: number; durante_g_h: number; total_g: number;
    geis: number; liquidos_ml_h: [number, number]; bidoes: number; conselhos: string[] };
  checklist: string[];
}
export interface ProvaDia {
  nome: string; prioridade: string; data: string; dias: number; etapa: number; etapas: number; descricao: string; disciplina: string;
  duracao_estimada: boolean; guia: GuiaProva; licao_anterior: string | null;
}
export interface BalancoPendente {
  nome: string; data: string; etapa: number; etapas: number; problemas: Record<string, string>;
  volta: { minutos: number; potencia_media: number | null; np: number | null } | null;
}
export interface BalancoProva { nome: string; data: string; sensacao: number; problemas: string[]; pacing: string | null; frases: string[]; licao: string | null }
/** O que o motor viu hoje: sono, VFC, FC de repouso e sensações, com a origem (D-112). */
export interface ProntidaoJ {
  sono: { horas: number | null; qualidade: number | null; fonte: 'intervals' | 'atleta' | null };
  vfc: { ms: number | null; estado: string; fonte?: 'intervals' | 'atleta' } | null;
  fc_repouso: { bpm: number | null; estado: string; fonte?: 'intervals' | 'atleta' } | null;
  sensacoes: { cansaco: number | null; dores: number | null; stress: number | null; humor: number | null; fonte: 'intervals' | 'atleta' } | null;
}
/** Resumo mensal da evolução (D-111). */
export interface ResumoMensal {
  mes: string; nome: string; em_curso: boolean; meses: string[]; voltas: number; horas: number; carga: number; dias_treino: number;
  anterior: { voltas: number; horas: number; carga: number };
  recordes: { duracao_s: number; potencia: number; anterior: number; data: string }[];
  eftp_inicio: number | null; eftp_fim: number | null;
  cumprimento: { pct: number | null; cumpridos: number; aquem: number; acima: number; falhados: number } | null;
  sessoes: Record<string, number>; destaques: string[];
  projecao: { prova: string; data: string; ftp: number; ftp_agora: number } | null;
}
/** Notificação de manhã (D-110). */
export interface EstadoNotificacoes { ativa: boolean; dispositivos: number; hora: string; horas: string[]; chave_publica: string }
/** Regresso depois de uma paragem (D-106). */
export interface Regresso { fase: 'parado' | 'leve' | 'progressivo'; dia: number; total: number; motivo: 'doenca' | 'lesao' | 'pausa'; inicio: string; fim: string }
/** Proposta de novo FTP (D-107). */
export interface PropostaFTP { criada_em: string; ftp_atual: number; ftp_proposto: number; estimativa: number; tipo: 'subida' | 'descida' | 'teste';
  motivo: 'novo_esforco' | 'subida_confirmada' | 'subida_limitada_aguarda_confirmacao' | 'sem_esforcos_recentes' | 'ftp_desatualizado' | 'diferenca_grande'; responder_ate: string }
/** Bloco de estímulo quando o FTP estagna (D-108). */
export interface EstimuloJ { inicio: string; fim: string; tipos: string[]; enfase: string; teste: boolean; eftp_antes: number; eftp_agora: number; semanas: number }
export interface Guia { objetivo: string; ajuda: string[]; como: string[]; sensacao: string; dicas: string[] }
export interface TreinoGaleria {
  id: string; nome: string; subtitulo: string; tipo: string; ambiente: 'indoor' | 'outdoor'; minutos: number; carga: number;
  dificuldade: number; descricao: string; guia: Guia; disciplinas?: string[]; passos: { segundos: number; pct_min: number; pct_max: number }[];
}
export interface Semana { numero: number; inicio: string; fase: string; carga_alvo: number; carga_planeada: number; condicao_fim: number; notas: string[]; notas_atleta?: string[]; treinos: TreinoDia[] }
export interface Plano { inicio: string; fim: string; semanas: Semana[]; feitas?: Record<string, Feita[]>; cumprimento?: Record<string, Cumprimento | null>;
  indisponiveis?: string[]; mudancas?: [string, string][]; forca?: Record<string, { bloco: string; nome: string; minutos: number }>;
  mudou?: MudancaPlano & { total: number } | null }
/** Porque é que o plano mudou? (D-115) */
export interface TreinoResumo { nome: string; tipo: string; minutos: number; papel: string }
export interface MudancaPlano { em: string; motivo: string; texto: string; mudancas: { data: string; antes: TreinoResumo | null; depois: TreinoResumo | null }[] }
/** Uma volta feita (ficheiro ou Intervals), seja ou não o treino planeado (D-099). */
export interface Feita {
  id: number; inicio: string; minutos: number; carga: number | null; intensidade: number | null;
  potencia_media: number | null; potencia_ponderada: number | null; fc_media: number | null; origem: string; rpe?: number | null;
  carga_aproximada?: 'ftp_estimado' | 'ftp_antigo' | 'fc' | 'sensacao' | null; carga_fc?: number | null; aviso_fc?: boolean;
}
export interface AvisoFC { em: string; mudancas: { campo: 'fc_max' | 'fc_repouso'; de: number | null; para: number }[] }
/** Treino feito comparado com o proposto (D-100). */
export interface Cumprimento {
  codigo: 'cumprido' | 'aquem' | 'acima' | 'descanso_leve' | 'treinou_no_descanso';
  carga_feita: number; carga_planeada: number; pct: number | null;
}
export function mensagemCumprimento(c: Cumprimento, estado?: string): { titulo: string; texto: string; alerta: boolean } {
  const recuperar = estado === 'vermelho' || estado === 'bloqueado';
  switch (c.codigo) {
    case 'cumprido':
      return { titulo: 'Treino cumprido', alerta: false,
        texto: `Carga ${c.carga_feita} de ${c.carga_planeada} planeada (${c.pct}%). Bom trabalho.` };
    case 'aquem':
      return { titulo: 'Ficou aquém do planeado', alerta: true,
        texto: `Carga ${c.carga_feita} de ${c.carga_planeada} planeada (${c.pct}%). Não faz mal: o plano dos próximos dias ajusta-se. Se foi por cansaço ou falta de tempo, diz-nos no questionário da manhã.` };
    case 'acima':
      return { titulo: 'Carga acima do planeado', alerta: true,
        texto: `Carga ${c.carga_feita} para ${c.carga_planeada} planeada (${c.pct}%).${recuperar ? ' Hoje era dia de recuperar.' : ''} O motor conta com isto e pode aliviar os próximos dias. Se amanhã te sentires pesado, responde ao questionário da manhã.` };
    case 'treinou_no_descanso':
      return { titulo: 'Era dia de descanso', alerta: true,
        texto: `Fizeste carga ${c.carga_feita}. O descanso também faz parte do treino: é quando o corpo assimila. O motor ajusta os próximos dias.` };
    default:
      return { titulo: 'Rolagem leve no dia de descanso', alerta: false, texto: `Carga ${c.carga_feita}: leve, não atrapalha a recuperação.` };
  }
}
/** Últimos dias de um atleta, para o painel do treinador (D-101). */
export interface ResumoDias {
  dias: number; pct: number | null; cumpridos: number; aquem: number; acima: number; falhados: number; no_descanso: number;
  hoje: Cumprimento | null; ontem: (Omit<Cumprimento, 'codigo'> & { codigo: Cumprimento['codigo'] | 'falhado' }) | null;
}
/** "Como correu?" e dificuldade que se ajusta (D-103). */
export interface Avaliacao { tipo: string; resultado: 'facil' | 'bem' | 'duro' | 'falhou'; no_alvo?: number; intervalos?: number; rpe?: number | null }
export interface EventoNivel { tipo: string; delta: number; ajuste: number; motivo: string; data?: string }
export interface Niveis {
  ajustes: Record<string, number>; limites: [number, number]; tipos: string[]; eventos: EventoNivel[];
  sessoes: (Avaliacao & { data: string })[];
}
/** Disciplinas (D-104): nome completo e nome curto. */
export const DISCIPLINAS: Record<string, string> = { estrada: 'Estrada', btt_xco: 'BTT XCO', btt_maratona: 'BTT XCM',
  contrarrelogio: 'Contrarrelógio', cronoescalada: 'Cronoescalada', gravel: 'Gravel' };
export const DISC_CURTA: Record<string, string> = { estrada: 'Estrada', btt_xco: 'XCO', btt_maratona: 'XCM',
  contrarrelogio: 'CR', cronoescalada: 'Crono', gravel: 'Gravel' };
export const ROT_TIPO: Record<string, string> = { recuperacao: 'Recuperação', resistencia: 'Resistência', tempo: 'Tempo', sweetspot: 'Sweet spot',
  forca: 'Força', limiar: 'Limiar', vo2max: 'VO2máx', anaerobio: 'Anaeróbio', teste: 'Teste', prova: 'Prova' };
export const ROT_RESULTADO: Record<Avaliacao['resultado'], string> = { facil: 'fácil', bem: 'bem', duro: 'dura', falhou: 'falhada' };
/** Intervalo a intervalo (D-101). */
export interface IntervaloFeito {
  n: number; segundos: number; alvo_w: [number, number]; media_w: number | null; inicio_s: number | null;
  estado: 'no_alvo' | 'abaixo' | 'acima' | 'nao_feito'; quebra_min: number | null;
}
export interface Execucao { treino: string | null; volta_id: number | null; intervalos: IntervaloFeito[] }
export function duracao(min: number): string {
  const h = Math.floor(min / 60), m = min % 60;
  return h ? `${h}h${String(m).padStart(2, '0')}` : `${m} min`;
}
export function resumoFeita(f: Feita): string {
  return [duracao(f.minutos), f.carga != null ? `carga ${f.carga}` : null,
    f.potencia_media != null ? `${f.potencia_media} W médios` : null, f.fc_media != null ? `FC ${f.fc_media}` : null]
    .filter(Boolean).join(' · ');
}
export interface ProvaJ { nome: string; data: string; prioridade: string; duracao_h: number | null; etapas: { data: string; duracao_h: number | null; descricao: string }[]; disciplina?: string | null }
export interface PerfilJ {
  nome: string; peso_kg: number; nivel: string; disciplina: string; ftp: { valor: number; fonte: string } | null;
  fc_limiar: { valor: number } | null; provas: ProvaJ[]; onde_treina: string | null; ciclo: string | null;
  agressividade: number | null; ftp_modo: string; historico_ftp: { data: string; valor: number; fonte: string }[];
  disponibilidade: number[]; dia_longo: number | null; outras_disciplinas?: string[];
  forca_local?: 'casa' | 'ginasio' | null; mobilidade?: boolean;
  objetivo?: { tipo: string; data_prova?: string | null; nome_prova?: string };
  sexo: 'M' | 'F'; data_nascimento: string; fc_max: { valor: number; fonte: string } | null; fc_repouso: { valor: number; fonte: string } | null;
  equipamento: { potenciometro: boolean; rolo_inteligente: boolean; cinta_fc: boolean };
}
export interface AtletaJ { id: number; perfil: PerfilJ; eftp: number | null; ambientes: string[]; intensidade: number; horas_semana?: number | null; peso_intervals_em?: string | null;
  intervals: { atleta_intervals: string; ultima_sincronizacao: string | null; modo: 'atleta' | 'treinador';
    envia_treinos: boolean; ultimo_envio: string | null; erro_envio: string | null } | null }
export interface LinhaPainel {
  wattwise_id: number | null; intervals_id: string | null; nome: string | null;
  estado: Hoje['estado'] | null; explicacao: string | null; condicao: number | null; frescura_pct: number | null;
  treino_hoje: string | null; ultima_volta: string | null; carga_7d: number | null; vfc: 'ok' | 'a_calibrar' | 'sem' | null;
  tem_conta?: boolean; calendario_treinador?: boolean; permissao_intervals?: string | null;
  ultimo_envio?: string | null; erro_envio?: string | null;
  cumprimento_7d?: ResumoDias;
}
export interface Painel { data: string; aviso: string | null; atletas: LinhaPainel[] }

export interface Acesso {
  estado: 'livre' | 'isento' | 'experiencia' | 'ativa' | 'expirada'; obrigatorio: boolean; stripe: boolean;
  fim: string | null; dias_restantes: number | null; renova: boolean | null;
  oferta?: boolean;    // acesso grátis por código do treinador (D-123)
}
export interface Plano$ { plano: 'mensal' | 'anual'; valor: number; moeda: string; intervalo: string }
export interface Eu { email: string; atleta_id: number | null; admin: boolean; intervals_oauth: boolean; acesso: Acesso }

// ------------------------------------------------------------ rotas
export interface CodigoGratis {
  id: number; codigo: string; maximo: number | null; valido_ate: string | null; anulado: boolean; fora_de_prazo: boolean; usos: number;
  pessoas: { conta_id: number; email: string; desde: string; ativa: boolean }[];
}

export const api = {
  inscrever: async (email: string, senha: string, codigo_convite?: string, codigo_gratis?: string) => {
    const r = await pedir<{ token: string }>('/contas', { method: 'POST',
      body: JSON.stringify({ email, senha, codigo_convite: codigo_convite || null, codigo_gratis: codigo_gratis || null }) });
    await guardarSessao(r.token);
  },
  entrar: async (email: string, senha: string) => {
    const r = await pedir<{ token: string }>('/sessoes', { method: 'POST', body: JSON.stringify({ email, senha }) });
    await guardarSessao(r.token);
  },
  sair: async () => { await pedir('/sessoes', { method: 'DELETE' }).catch(() => {}); await guardarSessao(null); },
  eu: () => pedir<Eu>('/eu'),
  usarCodigo: (codigo: string) => pedir<{ ok: boolean; aviso: string | null }>('/eu/codigo', { method: 'POST', body: JSON.stringify({ codigo }) }),
  codigos: () => pedir<CodigoGratis[]>('/admin/codigos'),
  criarCodigo: (codigo: string | null, maximo: number | null, valido_ate: string | null) =>
    pedir<CodigoGratis>('/admin/codigos', { method: 'POST', body: JSON.stringify({ codigo, maximo, valido_ate }) }),
  anularCodigo: (id: number) => pedir<CodigoGratis>(`/admin/codigos/${id}/anular`, { method: 'POST' }),
  retirarIsencao: (contaId: number) => pedir<{ ok: boolean }>(`/admin/isencoes/${contaId}/retirar`, { method: 'POST' }),
  emailTeste: () => pedir<{ ok: boolean; para: string; erro?: string; dica?: string }>('/admin/email/teste', { method: 'POST' }),
  recuperarSenha: (email: string) => pedir<{ mensagem: string }>('/senha/recuperar', { method: 'POST', body: JSON.stringify({ email }) }),
  novaSenha: async (codigo: string, senha: string) => {
    const r = await pedir<{ token: string }>('/senha/nova', { method: 'POST', body: JSON.stringify({ codigo, senha }) });
    await guardarSessao(r.token);
  },
  /** Convite do treinador para um atleta (D-091). */
  convidar: (id: number) => pedir<{ url: string; expira: string }>(`/treinador/atletas/${id}/convite`, { method: 'POST' }),
  calendarioTreinador: (id: number, ativo: boolean) =>
    pedir<{ envia_treinos: boolean; ultimo_envio: string | null; erro_envio: string | null }>(
      `/treinador/atletas/${id}/calendario`, { method: 'PUT', body: JSON.stringify({ ativo }) }),
  souEu: (id: number) => pedir<{ atleta_id: number }>(`/treinador/atletas/${id}/sou_eu`, { method: 'POST' }),
  verConvite: (codigo: string) => pedir<{ nome: string }>(`/convites/${encodeURIComponent(codigo)}`),
  aceitarConvite: async (codigo: string, email: string, senha: string) => {
    const r = await pedir<{ token: string }>(`/convites/${encodeURIComponent(codigo)}/aceitar`,
      { method: 'POST', body: JSON.stringify({ email, senha, consentimento_dados_saude: true }) });
    await guardarSessao(r.token);
  },
  apagarConta: async () => { await pedir('/eu', { method: 'DELETE' }); await guardarSessao(null); },
  atleta: (id: number) => pedir<AtletaJ>(`/atletas/${id}`),
  hoje: (id: number, data?: string) => pedir<Hoje>(`/atletas/${id}/hoje${data ? `?data=${data}` : ''}`),
  plano: (id: number) => pedir<Plano>(`/atletas/${id}/plano`),
  manha: (id: number, corpo: Record<string, unknown>) => pedir(`/atletas/${id}/manha`, { method: 'POST', body: JSON.stringify(corpo) }),
  escolha: (id: number, ambiente: string, data: string) =>
    pedir(`/atletas/${id}/hoje/escolha`, { method: 'POST', body: JSON.stringify({ ambiente, data }) }),
  meusDados: (id: number, corpo: Record<string, unknown>) =>
    pedir(`/atletas/${id}/dados`, { method: 'PUT', body: JSON.stringify(corpo) }),
  preferencias: (id: number, corpo: Record<string, unknown>) =>
    pedir(`/atletas/${id}/preferencias`, { method: 'PUT', body: JSON.stringify(corpo) }),
  ftp: (id: number, valor: number, confirmar = false) =>
    pedir<{ guardado: boolean; avisos: string[] }>(`/atletas/${id}/ftp`, { method: 'PUT', body: JSON.stringify({ valor, confirmar }) }),
  criar: (perfil: Record<string, unknown>, consentimento_dados_saude: boolean) =>
    pedir<{ id: number }>(`/atletas`, { method: 'POST', body: JSON.stringify({ perfil, consentimento_dados_saude }) }),
  painel: () => pedir<Painel>(`/treinador/atletas`),
  adicionarDoIntervals: (iid: string, corpo: Record<string, unknown>) =>
    pedir<{ id: number; sincronizacao: { importadas: number; erro: string | null } }>(
      `/intervals/atletas/${iid}/adicionar`, { method: 'POST', body: JSON.stringify(corpo) }),
  galeria: () => comCache('galeria', () => pedir<TreinoGaleria[]>('/treinos')),
  trocar: (id: number, treino_id: string) => pedir<Hoje>(`/atletas/${id}/hoje/trocar`, { method: 'POST', body: JSON.stringify({ treino_id }) }),
  desfazerTroca: (id: number) => pedir(`/atletas/${id}/hoje/trocar`, { method: 'DELETE' }),
  novaProva: (id: number, prova: Record<string, unknown>) =>
    pedir(`/atletas/${id}/provas`, { method: 'POST', body: JSON.stringify(prova) }),
  apagarProva: (id: number, nome: string, data: string) =>
    pedir(`/atletas/${id}/provas?nome=${encodeURIComponent(nome)}&data=${data}`, { method: 'DELETE' }),
  planos: () => pedir<Plano$[]>('/pagamentos/planos'),
  subscrever: (plano: 'mensal' | 'anual') => pedir<{ url: string }>('/pagamentos/subscrever', { method: 'POST', body: JSON.stringify({ plano }) }),
  gerirSubscricao: () => pedir<{ url: string }>('/pagamentos/gerir', { method: 'POST' }),
  ligarIntervals: () => pedir<{ url: string }>('/intervals/oauth/inicio'),
  desligarIntervals: (id: number) => pedir(`/atletas/${id}/intervals`, { method: 'DELETE' }),
  ligarPerfilAoIntervals: (id: number, atleta_intervals: string) =>
    pedir(`/atletas/${id}/intervals`, { method: 'PUT', body: JSON.stringify({ atleta_intervals }) }),
  sensacao: (id: number, volta: number, rpe: number) => pedir<{ avaliacao: Avaliacao | null; evento: EventoNivel | null }>(
    `/atletas/${id}/atividades/${volta}/sensacao`, { method: 'PUT', body: JSON.stringify({ rpe }) }),
  niveis: (id: number) => pedir<Niveis>(`/atletas/${id}/niveis`),
  execucao: (id: number, data?: string) => pedir<Execucao>(`/atletas/${id}/execucao${data ? `?data=${data}` : ''}`),
  compararIntervals: (id: number) => pedir<Comparacao>(`/atletas/${id}/intervals/comparar`),
  sincronizar: (id: number) => pedir<{ importadas: number; ignoradas: { id: string; motivo: string }[]; erros: { id: string; erro: string }[]; outras_atividades?: number }>(`/atletas/${id}/intervals/sincronizar`, { method: 'POST' }),
  sincronizarTodos: () => pedir<Record<string, { importadas: number; erro: string | null; strava?: number }>>('/intervals/sincronizar', { method: 'POST' }),
  painelComCache: () => comCache('painel', () => api.painel()),
  hojeComCache: (id: number, data?: string) => comCache(`hoje:${id}:${data ?? 'hoje'}`, () => api.hoje(id, data)),
  moverTreino: (id: number, de: string, para: string) =>
    pedir(`/atletas/${id}/plano/mover`, { method: 'POST', body: JSON.stringify({ de, para }) }),
  desfazerMudancas: (id: number) => pedir(`/atletas/${id}/plano/mover`, { method: 'DELETE' }),
  indisponiveis: (id: number, datas: string[]) =>
    pedir<{ datas: string[] }>(`/atletas/${id}/indisponiveis`, { method: 'PUT', body: JSON.stringify({ datas }) }),
  paragem: (id: number, corpo: { inicio: string; fim: string; motivo: string }) =>
    pedir<{ regresso: Regresso | null }>(`/atletas/${id}/paragem`, { method: 'PUT', body: JSON.stringify(corpo) }),
  duracaoProva: (id: number, nome: string, data: string, duracao_h: number) =>
    pedir(`/atletas/${id}/provas/duracao`, { method: 'PUT', body: JSON.stringify({ nome, data, duracao_h }) }),
  balancoProva: (id: number, corpo: { nome: string; data: string; sensacao: number; problemas: string[] }) =>
    pedir<BalancoProva>(`/atletas/${id}/provas/balanco`, { method: 'POST', body: JSON.stringify(corpo) }),
  prefForca: (id: number, local: 'casa' | 'ginasio' | null, mobilidade: boolean) =>
    pedir(`/atletas/${id}/forca`, { method: 'PUT', body: JSON.stringify({ local, mobilidade }) }),
  forcaFeito: (id: number, data: string, tipo: 'forca' | 'mobilidade', feito: boolean) =>
    pedir(`/atletas/${id}/forca/feito`, { method: 'POST', body: JSON.stringify({ data, tipo, feito }) }),
  historicoPlano: (id: number) => pedir<MudancaPlano[]>(`/atletas/${id}/plano/historico`),
  apagarParagem: (id: number) => pedir(`/atletas/${id}/paragem`, { method: 'DELETE' }),
  responderFTP: (id: number, aceitar: boolean) =>
    pedir(`/atletas/${id}/ftp/proposta`, { method: 'POST', body: JSON.stringify({ aceitar }) }),
  notificacoes: (id: number) => pedir<EstadoNotificacoes>(`/atletas/${id}/notificacoes`),
  guardarNotificacoes: (id: number, corpo: { subscricao?: unknown; hora?: string }) =>
    pedir<EstadoNotificacoes>(`/atletas/${id}/notificacoes`, { method: 'PUT', body: JSON.stringify(corpo) }),
  desligarNotificacoes: (id: number, endpoint?: string) =>
    pedir(`/atletas/${id}/notificacoes${endpoint ? `?endpoint=${encodeURIComponent(endpoint)}` : ''}`, { method: 'DELETE' }),
  testarNotificacoes: (id: number) => pedir<{ enviadas: number; falhadas: number }>(`/atletas/${id}/notificacoes/teste`, { method: 'POST' }),
  resumoMensal: (id: number, mes?: string) => pedir<ResumoMensal>(`/atletas/${id}/resumo-mensal${mes ? `?mes=${mes}` : ''}`),
  planoComCache: (id: number) => comCache(`plano:${id}`, () => api.plano(id)),
  atletaComCache: (id: number) => comCache(`atleta:${id}`, () => api.atleta(id)),
  progressoComCache: (id: number) => comCache(`progresso:${id}`, () => pedir<Progresso>(`/atletas/${id}/progresso`)),
  /** Descarrega o treino (com a sessão). Na versão web abre a janela de guardar ficheiro. */
  descarregarTreino: async (id: number, data: string, formato: string, ambiente: string) => {
    const r = await fetch(`${BASE}/atletas/${id}/treinos/${data}/exportar?formato=${formato}&ambiente=${ambiente}`,
      { headers: token ? { Authorization: `Bearer ${token}` } : {} });
    if (!r.ok) throw new ErroApi(r.status, `Erro ${r.status}`);
    const nome = /filename="?([^";]+)/.exec(r.headers.get('content-disposition') ?? '')?.[1] ?? `treino-${data}.${formato}`;
    const texto = await r.text();
    if (typeof document === 'undefined') throw new ErroApi(0, 'Descarregar ainda só funciona na versão web.');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([texto], { type: 'application/octet-stream' }));
    a.download = nome; a.click(); URL.revokeObjectURL(a.href);
  },
  /** Todos os dados do atleta num ficheiro JSON (portabilidade, RGPD art. 20.º). */
  exportarDados: async (id: number) => {
    const dados = await pedir<unknown>(`/atletas/${id}/exportar`);
    if (typeof document === 'undefined') throw new ErroApi(0, 'Exportar ainda só funciona na versão web.');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(dados, null, 2)], { type: 'application/json' }));
    a.download = `wattwise-os-meus-dados-${new Date().toISOString().slice(0, 10)}.json`; a.click(); URL.revokeObjectURL(a.href);
  },
};
