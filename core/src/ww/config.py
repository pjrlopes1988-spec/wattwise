"""Carregamento e validação de config/motor.yaml.

Um ficheiro inválido levanta exceção no arranque: nunca chega aos atletas.
A versão (hash do conteúdo) é registada em cada cálculo/decisão.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

CAMINHO_POR_DEFEITO = Path(__file__).resolve().parents[3] / "config" / "motor.yaml"


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _crescente(v: list[float]) -> list[float]:
    if any(b <= a for a, b in zip(v, v[1:])):
        raise ValueError("os limites das zonas têm de ser estritamente crescentes")
    return v


class Potencia(_Base):
    zonas_coggan_limites_pct: list[float] = Field(min_length=6, max_length=6)
    np_janela_s: int = Field(ge=1)
    curva_duracoes_s: list[int]

    _v = field_validator("zonas_coggan_limites_pct")(_crescente)


class FrequenciaCardiaca(_Base):
    zonas_friel_limites_pct: list[float]
    zonas_friel_nomes: list[str]
    hrss_b_masculino: float = Field(gt=0)
    hrss_b_feminino: float = Field(gt=0)
    desacoplamento_bom_pct: float

    _v = field_validator("zonas_friel_limites_pct")(_crescente)

    def model_post_init(self, __context: object) -> None:
        if len(self.zonas_friel_nomes) != len(self.zonas_friel_limites_pct) + 1:
            raise ValueError("zonas_friel_nomes tem de ter mais um elemento do que os limites")


class FaixasFrescura(_Base):
    transicao_acima: float
    fresco_acima: float
    neutra_acima: float
    otima_acima: float


class CargaForma(_Base):
    constante_condicao_dias: float = Field(gt=0)
    constante_fadiga_dias: float = Field(gt=0)
    outros_tipos_intervals: list[str] = []       # D-119: atividades fora da bicicleta que contam na Fadiga
    outros_contam_na_condicao: bool = False
    fator_media: Literal["linear", "exponencial"]
    condicao_minima_para_pct: float = Field(ge=0)
    rpe_limiar: float = Field(gt=0, le=10)
    rpe_forma: str = "linear"                   # D-121: "quadratica" = (RPE/limiar)² × h × 100, como o TSS
    faixas_frescura_pct: FaixasFrescura


class Populacao(_Base):
    w_linha_j: float = Field(gt=0)
    pmax_w_por_kg: float = Field(gt=0)


class ModeloPotenciaCritica(_Base):
    duracao_minima_esforco_s: int = Field(gt=0)
    duracao_minima_1_esforco_s: int = 720
    duracao_maxima_esforco_s: int = Field(gt=0)
    ftp_fator_cp: float = Field(gt=0.5, le=1.2)
    populacao: Populacao


class Eftp(_Base):
    dias_apos_recusa: int = Field(ge=0, le=180)
    metodo: Literal["morton_1_esforco", "morton_3p", "monod_2p"]
    duracoes_curva_s: list[int]
    janela_perfil_dias: int = Field(gt=0)
    w_linha_plausivel_j: tuple[float, float]
    perfil_minimo_atividades: int = Field(ge=1)
    decaimento_carencia_dias: int = Field(ge=0)
    decaimento_pct_por_semana: float = Field(ge=0, lt=10)
    esforco_recente_pct: float = 97.0
    esforco_recente_min_s: int = 180
    decaimento_so_com_queda_condicao_pct: float = 10.0
    faixa_pct: float = 5.0
    subida_sem_confirmacao_max_pct: float = Field(ge=0)
    alteracao_minima_pct: float = Field(ge=0)
    dias_para_resposta: int = Field(ge=1)
    descida_minimo_dias_dados: int = Field(ge=0)
    descida_max_pct: float = Field(gt=0)
    teste_se_descida_maior_pct: float = 5.0
    dias_pedido_teste: int = 14
    fator_teste_20min: float = Field(gt=0.8, le=1.0)
    ftp_manual_w_kg_min: float = Field(gt=0)
    ftp_manual_w_kg_max: float = Field(gt=0)
    ftp_manual_aviso_diferenca_pct: float = Field(gt=0)


class Recuperacao(_Base):
    vfc_janela_media_dias: int = Field(ge=1)
    vfc_minimo_valores_na_media: int = Field(ge=1)
    vfc_janela_faixa_dias: int = Field(ge=14)
    vfc_largura_faixa_dp: float = Field(gt=0)
    vfc_largura_faixa_larga_dp: float = 1.0
    vfc_dias_calibracao: int = Field(ge=7)
    fcr_largura_faixa_dp: float = Field(gt=0)
    fcr_dias_elevada_alerta: int = Field(ge=1)
    fcr_janela_escolha_dias: int = Field(ge=1, le=365)
    sono_curto_h: float = Field(gt=0)


class Dados(_Base):
    dedup_inicio_tolerancia_s: int = Field(ge=0)
    dedup_duracao_tolerancia_pct: float = Field(ge=0)


class ModeloFCPersonalizado(_Base):
    minimo_atividades: int = Field(ge=5)
    r2_minimo: float = Field(gt=0, le=1)
    janela_dias: int = Field(gt=0)


Nivel = Literal["iniciante", "intermedio", "avancado", "competicao"]
PorNivel = dict[Nivel, float]


def _todos_os_niveis(v: dict) -> dict:
    falta = {"iniciante", "intermedio", "avancado", "competicao"} - set(v)
    if falta:
        raise ValueError(f"faltam níveis: {sorted(falta)}")
    return v


class Perfil(_Base):
    idade_minima: int = Field(ge=10)
    idade_consentimento_proprio: int = Field(ge=13)
    idade_adulto: int = Field(ge=16)
    ftp_w_kg_estimado: PorNivel
    fator_ftp_feminino: float = Field(gt=0.5, le=1.0)
    fc_limiar_fator_fc_max: float = Field(gt=0.7, lt=1.0)
    fc_repouso_estimada: float = Field(gt=30, lt=100)
    idade_ciclo_2_1: int = Field(ge=18)
    fc_max_limites: tuple[int, int]
    fc_repouso_limites: tuple[int, int]
    fc_limiar_limites: tuple[int, int]
    horas_semana_min: float = Field(ge=1)
    horas_semana_max: float = Field(le=84)
    peso_dia_longo: float = Field(gt=0)
    peso_fim_de_semana: float = Field(gt=0)
    peso_dia_util: float = Field(gt=0)

    _v = field_validator("ftp_w_kg_estimado")(_todos_os_niveis)


class TiposEspecifico(_Base):
    estrada: list[str]
    gravel: list[str]
    btt_xco: list[str]
    btt_maratona: list[str]
    contrarrelogio: list[str]
    cronoescalada: list[str]


class TiposPorFase(_Base):
    base: list[str]
    construcao: list[str]
    afinacao: list[str]
    especifico: TiposEspecifico


class SessoesChave(_Base):
    base: PorNivel
    construcao: PorNivel
    especifico: PorNivel
    recuperacao: PorNivel
    afinacao: PorNivel


class Agressividade(_Base):
    rampa_fator: float = Field(gt=0, le=1.0)      # nunca acima do máximo do nível (segurança)
    dificuldade_delta: int = Field(ge=-2, le=2)
    sessoes_chave_delta: int = Field(ge=-2, le=2)
    fator_recuperacao: float = Field(gt=0, lt=1)



class ObjetivoPlano(_Base):
    """O que cada objetivo muda no plano (D-117)."""
    so_base: bool = False                       # todas as semanas em base (volume aeróbio)
    semanas_base: int = 0                       # pelo menos estas semanas de base no início
    semanas_sem_intensidade: int = 0            # primeiras semanas sem sessões de qualidade
    sessoes_chave_max: int | None = None
    rampa_fator: float = Field(default=1.0, gt=0, le=1)
    tipos: dict[str, list[str]] = {}            # tipos de sessão de qualidade por fase (fora do específico)


class Plano(_Base):
    rampa_condicao_semana: PorNivel
    semanas_carga_por_ciclo: int = Field(ge=1, le=3)   # spec 7.3: recuperação pelo menos a cada 4 semanas
    fator_semana_recuperacao: float = Field(gt=0, lt=1)
    fator_afinacao: float = Field(gt=0, lt=1)
    semanas_base_arranque_frio: int = Field(ge=0)
    semanas_especifico: int = Field(ge=0)
    semanas_construcao_max: int = Field(ge=0)
    semanas_afinacao_prova_longe: int = Field(ge=1)
    semanas_prova_longe: int = Field(ge=1)
    horizonte_sem_prova_semanas: int = Field(ge=4)
    carga_prova_estimada: float = Field(gt=0)
    sessoes_chave: SessoesChave
    tipos_por_fase: TiposPorFase
    dificuldade_max: PorNivel
    dias_descanso_min: PorNivel
    max_dias_alta_intensidade_seguidos: int = Field(ge=1)
    tipos_alta_intensidade: list[str]
    alta_intensidade_s_acima_95pct: int = Field(gt=0)
    alta_intensidade_s_acima_120pct: int = Field(gt=0)
    duracao_minima_sessao_chave_min: int = Field(gt=0)
    duracao_minima_treino_min: int = Field(gt=0)
    arredondar_min: int = Field(gt=0)
    fracao_carga_dia_longo: float = Field(gt=0, lt=1)
    duracao_minima_resistencia_min: int = Field(gt=0)
    agressividade: dict[int, Agressividade]
    sessoes_chave_max: int = Field(ge=1, le=4)
    agressividade_max_menores: int = Field(ge=1, le=5)

    @field_validator("agressividade")
    @classmethod
    def _cinco_niveis(cls, v: dict) -> dict:
        if set(v) != {1, 2, 3, 4, 5}:
            raise ValueError("agressividade: é preciso definir os níveis 1 a 5")
        return v

    _v = field_validator("rampa_condicao_semana", "dificuldade_max", "dias_descanso_min")(_todos_os_niveis)
    max_dias_indisponiveis: int = Field(ge=1, le=366)
    objetivos: dict[str, ObjetivoPlano]


class Indoor(_Base):
    duracao_max_min: int = Field(ge=30, le=600)


class Provas(_Base):
    semanas_recuperacao_apos_A: int = Field(ge=0, le=3)
    fator_carga_semana_B: float = Field(gt=0, le=1)
    dias_sem_intensidade_antes: dict[str, int]
    dias_faceis_depois: dict[str, int]
    duracao_max_antes_min: int = Field(ge=30)
    conta_como_sessao_chave: dict[str, bool]
    ativacao_antes: dict[str, bool]
    etapas_max_dias: int = Field(ge=2, le=60)
    prolongar_recuperacao_max_semanas: int = Field(ge=0, le=3)
    duracao_por_defeito_h: float = Field(gt=0)
    intensidade_por_duracao: list[tuple[float, float]]

    @field_validator("dias_sem_intensidade_antes", "dias_faceis_depois", "conta_como_sessao_chave", "ativacao_antes")
    @classmethod
    def _abcd(cls, v: dict) -> dict:
        if set(v) != {"A", "B", "C", "D"}:
            raise ValueError("é preciso um valor para cada prioridade A, B, C e D")
        return v


class Motor(_Base):
    versao: str
    vfc_dias_abaixo_vermelho: int = Field(ge=1)
    frescura_pct_sinal: float
    frescura_pct_vermelho: float
    frescura_condicao_minima_pct: float = Field(ge=0)
    frescura_abs_sinal: float
    frescura_abs_vermelho: float
    questionario_limiar_mau: int = Field(ge=1, le=5)
    humor_limiar_mau: int = Field(ge=1, le=5)
    sinais_para_vermelho: int = Field(ge=1)
    pesos_fontes: dict[str, float] = {"vfc": 1.0, "questionario": 1.0, "frescura": 1.0, "fc_repouso": 0.5, "sono": 0.5}
    pontos_para_vermelho: float = 2.0
    pontos_para_vermelho_com_forte: float = 1.5
    questionario_itens_muito_mau: int = 3
    questionario_pontos_muito_mau: float = 2.0
    amarelo_fator_carga: float = Field(gt=0, lt=1)
    amarelo_fator_resistencia: float = Field(gt=0, lt=1)
    vermelho_recuperacao_min: int = Field(ge=20)
    doenca_febre_descanso: bool
    alarmes: list[str]
    excesso_carga_7d_pct: float = Field(gt=0)
    alta_intensidade_if_feito: float = Field(gt=0.5, lt=1.2)
    sono_qualidade_mau: int = Field(ge=1, le=4)
    intervals_pior_mais_alto: list[int]
    intervals_humor: list[int]


class Qualidade(_Base):
    potencia_maxima_plausivel_w: float = Field(gt=0)
    fc_minima_plausivel: float = Field(gt=0)
    fc_folga_acima_fc_max: float = Field(ge=0)
    fc_salto_maximo_bpm_por_s: float = Field(gt=0)
    cadencia_minima_falha_potencia: float = Field(ge=0)
    pausa_minima_s: float = Field(gt=0)
    indice_minimo_para_modelos: float = Field(ge=0, le=1)
    penalizacao_fc_otica: float = Field(ge=0, le=1)
    velocidade_motorizada_ms: float = Field(gt=0)
    velocidade_motorizada_min_s: int = Field(gt=0)
    eficiencia_desvio_suspeito_pct: float = Field(gt=0)
    curva_salto_suspeito_pct: float = Field(gt=0)


class Intervalos(_Base):
    limiar_pct_ftp: float = Field(gt=0)
    limiar_pct_fc_limiar: float = Field(gt=0)
    saida_pct_ftp: float = Field(gt=0)
    saida_pct_fc_limiar: float = Field(gt=0)
    suavizacao_s: int = Field(ge=1)
    duracao_minima_s: int = Field(ge=1)
    juntar_pausas_ate_s: int = Field(ge=0)
    recuperacao_fc_s: int = Field(ge=1)


class Seiler(_Base):
    potencia_ultima_zona: tuple[int, int]
    fc_ultima_zona: tuple[int, int]


class Pagamentos(_Base):
    dias_experiencia: int = Field(ge=0, le=90)
    estados_com_acesso: list[str]
    experiencia_minima_horas: int = Field(ge=0)
    tolerancia_assinatura_s: int = Field(ge=60)
    codigo_gratis_min_caracteres: int = Field(default=4, ge=4, le=20)
    codigo_gratis_gerado_caracteres: int = Field(default=8, ge=6, le=20)


class Progresso(_Base):
    dias_forma: int = Field(ge=7, le=365)
    semanas: int = Field(ge=2, le=52)
    janela_curva_dias: int = Field(ge=7, le=365)
    duracoes_curva_s: list[int]
    dias_recordes: int = Field(ge=1, le=365)
    dias_zonas: int = Field(ge=1, le=365)
    dias_bem_estar: int = Field(ge=7, le=365)
    semanas_cumprimento: int = Field(ge=1, le=52)


class IntervalsIcu(_Base):
    dias_historico: int = Field(ge=1, le=365)
    intervalo_sincronizacao_min: int = Field(ge=5)
    dias_calendario: int = Field(ge=1, le=28)
    comparar_tolerancia_pct: float = Field(default=5, gt=0)
    comparar_dias: int = Field(default=90, ge=7, le=365)
    comparar_min_minutos: int = Field(default=5, ge=0)


class Cumprimento(_Base):
    """Treino feito vs planeado (D-100)."""
    aquem_abaixo_de: float = Field(gt=0, lt=1)
    acima_de: float = Field(gt=1)
    carga_tolerada_descanso: float = Field(ge=0)


class Execucao(_Base):
    """Intervalo a intervalo: feito vs alvo (D-101)."""
    trabalho_pct_min: float = Field(gt=0)
    duracao_minima_s: int = Field(ge=10)
    tolerancia: float = Field(ge=0, lt=0.5)
    nao_feito_abaixo_de: float = Field(gt=0, lt=1)
    dias_resumo_treinador: int = Field(ge=1, le=28)


class Adaptacao(_Base):
    """A dificuldade ajusta-se ao que o atleta consegue (D-103)."""
    tipos: list[str]
    ajuste_min: int = Field(ge=-4, le=0)
    ajuste_max: int = Field(ge=0, le=4)
    falhas_para_descer: int = Field(ge=1)
    faceis_para_subir: int = Field(ge=1)
    bons_para_subir: int = Field(ge=1)
    no_alvo_bem: float = Field(gt=0, le=1)
    no_alvo_falhou: float = Field(gt=0, le=1)
    rpe_facil_max: int = Field(ge=1, le=10)
    rpe_duro_min: int = Field(ge=1, le=10)
    rpe_falhou_min: int = Field(ge=1, le=10)
    dias_avaliar_apos_sinc: int = Field(ge=0, le=14)


class FaixaRegresso(_Base):
    ate_dias: int = Field(ge=1)
    leves: int = Field(ge=0)
    progressivos: int = Field(ge=0)


class Regresso(_Base):
    """Regresso depois de uma paragem (D-106)."""
    faixas: list[FaixaRegresso]
    fator_doenca: float = Field(ge=1, le=3)
    minutos_max_leves: int = Field(ge=20, le=180)
    reducao_dificuldade: int = Field(ge=0, le=3)
    fator_carga_semana: float = Field(gt=0, le=1)
    max_dias_paragem: int = Field(ge=1, le=366)


class Estagnacao(_Base):
    """Quando o FTP não sobe, muda-se o estímulo (D-108)."""
    semanas_sem_progresso: int = Field(ge=2, le=26)
    min_progresso_pct: float = Field(ge=0, le=10)
    cumprimento_minimo_pct: int = Field(ge=0, le=100)
    semanas_bloco: int = Field(ge=1, le=8)
    semanas_entre_blocos: int = Field(ge=0, le=26)
    fracao_intensos_para_limiar: float = Field(gt=0, le=1)
    intensos: list[str]
    blocos: dict[str, list[str]]
    dias_sem_esforco_max: int = Field(ge=7, le=180)
    min_sessoes_chave: int = Field(ge=0)


class Notificacoes(_Base):
    """Notificação de manhã por Web Push (D-110)."""
    hora_padrao: str = Field(pattern=r"^\d{2}:\d{2}$")
    horas: list[str]
    fuso: str
    janela_envio_min: int = Field(ge=5, le=240)
    intervalo_verificacao_min: int = Field(ge=1, le=60)
    enviar_no_descanso: bool
    validade_horas: int = Field(ge=1, le=24)
    servicos_permitidos: list[str]


class ResumoMensal(_Base):
    """Resumo mensal da evolução (D-111)."""
    meses: int = Field(ge=1, le=24)
    ftp_destaque_w: int = Field(ge=1)
    variacao_destaque_pct: int = Field(ge=1)
    cumprimento_bom_pct: int = Field(ge=0, le=150)
    fracao_sessoes_duras_aviso: float = Field(gt=0, le=1)
    semanas_tendencia: int = Field(ge=2, le=26)
    max_pct_semana: float = Field(gt=0, le=5)
    max_semanas_projecao: int = Field(ge=1, le=52)


class Contas(_Base):
    """Contas de utilizador (D-078)."""
    senha_min_caracteres: int = Field(ge=8)
    sessao_dias: int = Field(ge=1, le=365)
    tentativas_max: int = Field(ge=3)
    bloqueio_min: int = Field(ge=1)
    recuperacao_min: int = Field(ge=5, le=1440)
    convite_atleta_dias: int = Field(ge=1, le=60)


class DiaProva(_Base):
    ftp_pct_por_minutos: list[list[float]]
    faixa_pct: float = Field(gt=0, lt=0.2)
    partida_extra_pct: float = Field(ge=0, lt=0.3)
    subidas_extra_pct: float = Field(ge=0, lt=0.3)
    if_grupo_por_horas: list[list[float]]
    if_grupo_margem: float = Field(ge=0, lt=0.2)
    subidas_grupo_pct_por_horas: list[list[float]]
    conselhos_contra: list[str]
    conselho_cronoescalada: str
    conselho_sem_ftp: str
    conselhos_grupo: dict[str, list[str]]
    aquecimento_longo_ate_min: int
    aquecimento_curta: dict
    aquecimento_longa: dict
    aquecimento_terminar_antes_min: int
    refeicao_antes_g_kg: float
    refeicao_antes_horas: int
    hidratos_g_h_por_minutos: list[list[int]]
    hidratos_treinar_intestino_acima_g_h: int
    conselho_treinar_intestino: str
    comer_a_partir_min: int
    gel_g: int
    liquidos_ml_h: list[int]
    bidao_ml: int
    carga_hidratos_a_partir_min: int
    carga_hidratos_g_kg: list[float]
    conselhos_alimentacao: list[str]
    checklist: list[str]
    dias_antes_mostrar: int
    dias_balanco: int
    pacing_tolerancia: float
    licoes: dict[str, str]
    sensacoes: list[str]
    problemas: dict[str, str]


class BlocoForca(_Base):
    nome: str
    minutos: int
    series: int = Field(ge=1, le=6)
    reps: dict[str, str]
    esforco: str
    descanso_s: int
    exercicios: list[str]


class RotinaMobilidade(_Base):
    minutos: int
    segundos: int
    exercicios: list[str]


class Forca(_Base):
    sessoes_por_fase: dict[str, int]
    semanas_adaptacao: int
    dias_sem_forca_antes_prova: dict[str, int]
    dias_entre_sessoes: int
    bicicleta_max_min_mesmo_dia_intenso: int
    blocos: dict[str, BlocoForca]
    segundos_core: str
    bloco_por_fase: dict[str, str]
    mobilidade_curta: RotinaMobilidade
    mobilidade_longa: RotinaMobilidade
    series_menos_amarelo: int


class HistoricoPlano(_Base):
    janela_dias: int
    tolerancia_min: int
    maximo_registos: int
    mostrar_dias: int
    motivos: dict[str, str]



class Incerteza(_Base):
    """D-121: quão aproximada é a carga de cada volta, e a Condição que dela resulta."""
    ftp_antigo_dias: int = 90                    # FTP definido há mais do que isto → carga aproximada
    potencia_ftp_incerto_pct: float = 10.0       # FTP estimado ou antigo (±5% de FTP ≈ −9/+11% de carga)
    fc_pct: float = 15.0
    rpe_pct: float = 25.0
    mostrar_acima_pct: float = 3.0               # abaixo disto a faixa da Condição não aparece
    diferenca_fc_potencia_pct: float = 25.0      # carga por FC tanto acima da por potência → aviso
    diferenca_minimo_min: int = 30


class Sono(_Base):
    """D-121: o sono comparado com o habitual de cada atleta (Walsh 2021: sem limite universal)."""
    janela_habitual_dias: int = 28
    minimo_noites_habitual: int = 7
    abaixo_habitual_h: float = 1.5               # uma noite tanto abaixo do habitual → sinal
    noites_seguidas: int = 3                     # ou várias noites seguidas um pouco abaixo
    abaixo_habitual_seguidas_h: float = 0.75


class FcObservada(_Base):
    """D-121: FC máx./de repouso estimadas são trocadas pelas observadas."""
    janela_fc_max_dias: int = 365
    fc_max_plausivel: tuple[float, float] = (120, 225)
    janela_fc_repouso_dias: int = 28
    minimo_medicoes: int = 7
    diferenca_minima_bpm: int = 2

class Config(_Base):
    historico_plano: HistoricoPlano
    forca: Forca
    dia_prova: DiaProva
    potencia: Potencia
    frequencia_cardiaca: FrequenciaCardiaca
    carga_forma: CargaForma
    modelo_potencia_critica: ModeloPotenciaCritica
    eftp: Eftp
    recuperacao: Recuperacao
    intervalos: Intervalos
    seiler: Seiler
    dados: Dados
    modelo_fc_personalizado: ModeloFCPersonalizado
    perfil: Perfil
    plano: Plano
    indoor: Indoor
    provas: Provas
    motor: Motor
    qualidade: Qualidade
    intervals: IntervalsIcu
    contas: Contas
    cumprimento: Cumprimento
    execucao: Execucao
    adaptacao: Adaptacao
    regresso: Regresso
    estagnacao: Estagnacao
    notificacoes: Notificacoes
    resumo_mensal: ResumoMensal
    pagamentos: Pagamentos
    progresso: Progresso
    versao: str = ""
    incerteza: Incerteza = Incerteza()
    sono: Sono = Sono()
    fc_observada: FcObservada = FcObservada()


def carregar(caminho: Path | str = CAMINHO_POR_DEFEITO) -> Config:
    texto = Path(caminho).read_bytes()
    dados = yaml.safe_load(texto)
    versao = hashlib.sha256(texto).hexdigest()[:12]
    return Config(**dados, versao=versao)
