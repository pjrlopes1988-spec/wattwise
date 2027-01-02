"""API da Wattwise (FastAPI). Os cálculos e as decisões são do motor (wattwise-core); aqui só se
guardam dados e se chamam as funções já testadas.

Contas (D-078): cada pessoa inscreve-se (POST /contas), entra (POST /sessoes) e só vê o seu atleta.
A área do treinador e a ligação com a chave do Intervals.icu ficam só para administradores (WATTWISE_ADMINS).
"""


import gc
import re
import asyncio
import logging
import os
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Any, get_args

from fastapi import BackgroundTasks, Depends, FastAPI, File, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.contas import (confirmar_senha, email_valido, enviador_smtp, explicar_falha_email, normalizar_email, novo_token, resumir_senha,
                        resumir_token)
from app.db import (AtividadeDB, AtletaDB, BemEstarDB, ChaveServidorDB, SubscricaoPushDB, ConsentimentoDB, CodigoGratisDB, ContaDB, ConviteDB, DecisaoDB, IsencaoDB, LigacaoIntervalsDB,
                    OutraAtividadeDB, RecuperacaoDB, SessaoAvaliadaDB, SessaoDB, SubscricaoDB, TokenIntervalsDB, TrocaDB, criar_sessoes)
from app.legal import pagina as pagina_legal
from app.pagamentos import ClienteStripe, ErroStripe, verificar_assinatura
from app.intervals import (peso_mais_recente, URL_AUTORIZAR, ClienteIntervals, ErroIntervals, FonteIntervals, descomprimir, e_ciclismo,
                           medicoes_do_dia, perfil_para_wattwise, trocar_codigo)
from app.serial import atleta_de_json, atleta_para_json
from ww.alvos import descrever
from ww.analise import Fisiologia, analisar
from ww.config import Config, carregar as carregar_cfg
from ww.dedup import AtividadeRef, procurar_duplicado
from ww.eftp import EsforcoMax, esforcos_da_atividade, estimar
from ww.estagnacao import Estimulo, avaliar_estagnacao
from ww.ftp_proposta import Proposta, estado_sem_resposta
from ww.ftp_proposta import avaliar as propor_ftp, ha_esforco_recente
from ww.regresso import estado_regresso
from ww.resumo_mensal import limites_mes, nome_mes, projetar_ftp, resumo_mes
from ww.explicacao import explicar
from ww.exportar import nome_ficheiro, para_erg, para_mrc, para_zwo
from ww.fit.reader import ErroFIT, ler_bytes
from ww.metrics.load import faixa_frescura, fator, serie_forma
from ww.motor import EstadoAtleta, Feito, Questionario, SinaisDia, avaliar, decidir, guarda_rampa, reorganizar_semana
from dataclasses import asdict

from ww.dia_prova import balanco, guia_prova
from ww.forca import mobilidade, planear_forca, sessao
from ww.historico_plano import agenda as agenda_plano, registar as registar_historico
from ww.comparar_intervals import comparar_volta, resumir as resumir_comparacao
from ww.incerteza import (aviso_fc_vs_potencia, incerteza_condicao_pct, incerteza_pct, motivo_aproximada,
                          sono_habitual)
from ww.perfil import (TipoObjetivo, calendario_provas, Atleta, aplicar_ftp, Disciplina, FTPInvalido, Nivel, Sexo, PerfilInvalido, Prova, ambientes, agressividade, ciclo_sugerido,
                       completar, definir_ftp_manual, ftp_em_vigor, nivel_regras, onde_treina, tem_potencia, validar)
from ww.plano import MudancaInvalida, Plano, TreinoPlaneado, aplicar_mudancas, escolher, gerar, mover_treino
from ww.adaptacao import ajustes_por_tipo, classificar_sessao
from ww.cumprimento import avaliar_cumprimento, resumir_dias, semanas_cumprimento
from ww.execucao import comparar_intervalos
from ww.horas import HorasInvalidas, repartir_horas
from ww.progresso import Volta, bem_estar as tendencias, curva, recordes, semanas, zonas
from ww.quality.clean import limpar
from ww.recuperacao import MedicaoVFC, fc_repouso, serie_fc_noturna, vfc
from ww.guia_treino import guiar
from ww.treinos import Treino, carregar as carregar_lib, dificuldade_objetiva

VERSAO_CONSENTIMENTO = "1.0"


def criar_app(url_bd: str = "sqlite:///:memory:", cfg: Config | None = None,
              origens: tuple[str, ...] = ("http://localhost:8081", "http://127.0.0.1:8081"),
              intervals: FonteIntervals | None = None, sinc_auto: bool | None = None,
              relogio: Any = None, admins: tuple[str, ...] | None = None,
              codigo_convite: str | None = None, inscricao_aberta: bool | None = None,
              enviar_email: Any = None, trocar_codigo_oauth: Any = None, fabrica_intervals: Any = None,
              intervals_oauth_cliente: str | None = None, chave_cifra: str | None = None,
              url_site: str | None = None, stripe: Any = None, stripe_segredo_webhook: str | None = None,
              precos_stripe: dict[str, str] | None = None, pagamentos_obrigatorios: bool | None = None,
              isentos: tuple[str, ...] | None = None, pagamentos_desde: datetime | None = None,
              enviar_push: Any = None, agora_utc: Any = None) -> FastAPI:
    from fastapi.middleware.cors import CORSMiddleware

    cfg = cfg or carregar_cfg()
    lib = carregar_lib()
    Sessao = criar_sessoes(url_bd)
    env = os.environ.get
    if sinc_auto is None:
        sinc_auto = os.environ.get("WATTWISE_SINC_AUTO") == "1"

    @asynccontextmanager
    async def ciclo_de_vida(app_: FastAPI):  # type: ignore[no-untyped-def]
        """Com sinc_auto, procura voltas novas no Intervals.icu de X em X minutos (config: intervals)."""
        tarefa = None
        if sinc_auto:
            async def ciclo() -> None:
                while True:
                    await asyncio.sleep(cfg.intervals.intervalo_sincronizacao_min * 60)
                    try:
                        await asyncio.to_thread(app_.state.sincronizar_agora)
                    except Exception:   # nunca deixar o ciclo morrer por uma falha
                        logging.getLogger("wattwise").exception("sincronização com o Intervals.icu falhou")
            tarefa = asyncio.create_task(ciclo())
        tarefa_n = None
        if sinc_auto:
            async def ciclo_notificacoes() -> None:
                while True:
                    await asyncio.sleep(cfg.notificacoes.intervalo_verificacao_min * 60)
                    try:
                        await asyncio.to_thread(app_.state.enviar_notificacoes)
                    except Exception:
                        logging.getLogger("wattwise").exception("notificações de manhã falharam")
            tarefa_n = asyncio.create_task(ciclo_notificacoes())
        yield
        for t in (tarefa, tarefa_n):
            if t:
                t.cancel()

    app = FastAPI(title="Wattwise API", version="0.1.0", lifespan=ciclo_de_vida)
    app.state.sessoes = Sessao
    fonte_intervals: list[FonteIntervals | None] = [intervals]   # criado só quando for preciso

    def cliente_intervals() -> FonteIntervals:
        if fonte_intervals[0] is None:
            fonte_intervals[0] = ClienteIntervals()
        return fonte_intervals[0]
    # só para a versão web da app em desenvolvimento; a app nativa não precisa de CORS
    app.add_middleware(CORSMiddleware, allow_origins=list(origens), allow_methods=["*"], allow_headers=["*"])

    def bd():  # type: ignore[no-untyped-def]
        with Sessao() as s:
            yield s

    def obter(s: Session, aid: int) -> AtletaDB:
        r = s.get(AtletaDB, aid)
        if r is None:
            raise HTTPException(404, "atleta não encontrado")
        return r

    def hoje_utc() -> date:
        return relogio() if relogio else datetime.now(timezone.utc).date()

    # ---------- contas e sessões (D-078) ----------
    if admins is None:
        admins = tuple(e for e in os.environ.get("WATTWISE_ADMINS", "").split(",") if e.strip())
    administradores = {normalizar_email(e) for e in admins}
    convite = os.environ.get("WATTWISE_CODIGO_CONVITE") if codigo_convite is None else codigo_convite
    # fechada por defeito: só abre a todos com WATTWISE_INSCRICAO_ABERTA=1 (depois da revisão jurídica)
    aberta = os.environ.get("WATTWISE_INSCRICAO_ABERTA") == "1" if inscricao_aberta is None else inscricao_aberta

    def utc(d: datetime) -> datetime:
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)   # o SQLite devolve datas sem fuso

    def conta_atual(authorization: str | None = Header(None), s: Session = Depends(bd)) -> ContaDB:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(401, "sessão em falta: entra na tua conta")
        sessao = s.get(SessaoDB, resumir_token(authorization[7:].strip()))
        if sessao is None or utc(sessao.expira) < datetime.now(timezone.utc):
            raise HTTPException(401, "a sessão terminou: entra outra vez")
        conta = s.get(ContaDB, sessao.conta_id)
        if conta is None:
            raise HTTPException(401, "conta não encontrada")
        return conta

    def e_admin(conta: ContaDB) -> bool:
        return conta.email in administradores

    def dono(aid: int, conta: ContaDB = Depends(conta_atual)) -> ContaDB:
        """Só a própria pessoa (ou um administrador) chega aos dados deste atleta."""
        if conta.atleta_id != aid and not e_admin(conta):
            raise HTTPException(403, "sem acesso a este atleta")
        return conta

    # ---------- subscrição (D-085) ----------
    chave_stripe = env("WATTWISE_STRIPE_CHAVE", "")
    stripe_cli = stripe if stripe is not None else (ClienteStripe(chave_stripe) if chave_stripe else None)
    segredo_webhook = stripe_segredo_webhook if stripe_segredo_webhook is not None else env("WATTWISE_STRIPE_WEBHOOK_SEGREDO", "")
    precos = precos_stripe if precos_stripe is not None else {
        k: v for k, v in (("mensal", env("WATTWISE_STRIPE_PRECO_MENSAL", "")), ("anual", env("WATTWISE_STRIPE_PRECO_ANUAL", ""))) if v}
    obrigatorio = (pagamentos_obrigatorios if pagamentos_obrigatorios is not None
                   else env("WATTWISE_PAGAMENTOS") == "1") and stripe_cli is not None
    lista_isentos = set(isentos if isentos is not None else
                        (normalizar_email(e) for e in env("WATTWISE_ISENTOS", "").split(",") if e.strip()))
    desde = pagamentos_desde
    if desde is None and env("WATTWISE_PAGAMENTOS_DESDE"):
        desde = datetime.fromisoformat(env("WATTWISE_PAGAMENTOS_DESDE", "")).replace(tzinfo=timezone.utc)
    pg = cfg.pagamentos

    def acesso(s: Session, conta: ContaDB) -> dict[str, Any]:
        base = {"obrigatorio": obrigatorio, "stripe": stripe_cli is not None, "fim": None, "dias_restantes": None, "renova": None}
        if stripe_cli is None:
            return {**base, "estado": "livre"}
        if e_admin(conta) or conta.email in lista_isentos:
            return {**base, "estado": "isento"}
        isencao = s.get(IsencaoDB, conta.id)
        if isencao is not None and isencao.retirada is None:
            paga = s.get(SubscricaoDB, conta.id)
            ainda_paga = bool(paga and paga.estado in pg.estados_com_acesso and paga.renova)
            return {**base, "estado": "isento", "oferta": True, "renova": ainda_paga}
        sub = s.get(SubscricaoDB, conta.id)
        if sub is not None and sub.estado in pg.estados_com_acesso:
            return {**base, "estado": "ativa", "fim": sub.fim_periodo.isoformat() if sub.fim_periodo else None, "renova": sub.renova}
        fim = fim_experiencia(conta)
        agora_ = datetime.now(timezone.utc)
        if agora_ < fim:
            return {**base, "estado": "experiencia", "fim": fim.isoformat(),
                    "dias_restantes": max(1, -(-int((fim - agora_).total_seconds()) // 86400))}
        return {**base, "estado": "expirada"}

    def fim_experiencia(conta: ContaDB) -> datetime:
        from sqlalchemy.orm import object_session
        inicio = utc(conta.criada)
        if desde is not None and desde > inicio:
            inicio = desde
        sessao_ = object_session(conta)
        isencao = sessao_.get(IsencaoDB, conta.id) if sessao_ is not None else None
        if isencao is not None and isencao.retirada is not None and utc(isencao.retirada) > inicio:
            inicio = utc(isencao.retirada)        # isenção retirada: os dias grátis contam a partir daí (D-123)
        return inicio + timedelta(days=pg.dias_experiencia)

    def tem_acesso(s: Session, conta: ContaDB) -> bool:
        return not obrigatorio or acesso(s, conta)["estado"] != "expirada"

    def pago(aid: int, conta: ContaDB = Depends(dono), s: Session = Depends(bd)) -> ContaDB:
        """O treino (hoje, plano, galeria, exportar) precisa de subscrição ou dos dias grátis; os dados do atleta não."""
        if not tem_acesso(s, conta):
            raise HTTPException(402, "subscricao")
        return conta

    def conta_paga(conta: ContaDB = Depends(conta_atual), s: Session = Depends(bd)) -> ContaDB:
        if not tem_acesso(s, conta):
            raise HTTPException(402, "subscricao")
        return conta

    def so_admin(conta: ContaDB = Depends(conta_atual)) -> ContaDB:
        if not e_admin(conta):
            raise HTTPException(403, "reservado a administradores")
        return conta

    def abrir_sessao(s: Session, conta: ContaDB) -> dict[str, str]:
        token, resumo = novo_token()
        s.add(SessaoDB(token_hash=resumo, conta_id=conta.id,
                       expira=datetime.now(timezone.utc) + timedelta(days=cfg.contas.sessao_dias)))
        return {"token": token}

    class NovaConta(BaseModel):
        email: str = Field(max_length=254)
        senha: str = Field(max_length=200)
        codigo_convite: str | None = None
        codigo_gratis: str | None = Field(default=None, max_length=60)

    # ---------- códigos de acesso grátis (D-123) ----------
    falhas_codigo: dict[str, list[datetime]] = {}   # quem tenta códigos (IP ou conta) → tentativas erradas recentes

    def normalizar_codigo(texto: str) -> str:
        return "".join(ch for ch in texto.upper() if ch.isalnum())

    def verificar_tentativas(chave_: str) -> list[datetime]:
        agora_ = datetime.now(timezone.utc)
        recentes = [x for x in falhas_codigo.get(chave_, []) if agora_ - x < timedelta(minutes=cfg.contas.bloqueio_min)]
        if len(recentes) >= cfg.contas.tentativas_max:
            raise HTTPException(429, f"demasiados códigos errados: espera {cfg.contas.bloqueio_min} minutos e tenta outra vez")
        return recentes

    def codigo_valido(s: Session, texto: str, chave_: str) -> CodigoGratisDB:
        """Devolve o código se puder ser usado; senão 422 com o motivo. Só os códigos inexistentes contam como tentativa."""
        recentes = verificar_tentativas(chave_)
        cod = s.scalar(select(CodigoGratisDB).where(CodigoGratisDB.codigo_hash == resumir_token(normalizar_codigo(texto))))
        if cod is None:
            falhas_codigo[chave_] = recentes + [datetime.now(timezone.utc)]
            raise HTTPException(422, "este código não existe: confirma-o com o teu treinador")
        if cod.anulado:
            raise HTTPException(422, "este código foi anulado pelo treinador")
        if cod.valido_ate is not None and cod.valido_ate < datetime.now(timezone.utc).date():
            raise HTTPException(422, "este código já passou do prazo")
        usos = s.scalar(select(func.count()).select_from(IsencaoDB).where(IsencaoDB.codigo_id == cod.id)) or 0
        if cod.maximo is not None and usos >= cod.maximo:
            raise HTTPException(422, "este código já está esgotado")
        return cod

    def quem_pede(pedido: Request) -> str:
        reenviado = pedido.headers.get("x-forwarded-for", "")
        return "ip:" + (reenviado.split(",")[0].strip() or (pedido.client.host if pedido.client else "?"))

    class Entrada(BaseModel):
        email: str = Field(max_length=254)
        senha: str = Field(max_length=200)

    @app.post("/contas", status_code=201)
    def inscrever(body: NovaConta, pedido: Request, s: Session = Depends(bd)) -> dict[str, str]:
        import secrets as _sec
        cod = codigo_valido(s, body.codigo_gratis, quem_pede(pedido)) if (body.codigo_gratis or "").strip() else None
        if cod is not None:
            pass                                   # um código grátis válido também serve de convite (D-123)
        elif convite:
            if not _sec.compare_digest((body.codigo_convite or "").encode(), convite.encode()):
                raise HTTPException(403, "a inscrição ainda é só por convite: falta o código certo")
        elif not aberta:
            raise HTTPException(403, "as inscrições ainda não estão abertas")
        email = normalizar_email(body.email)
        if not email_valido(email):
            raise HTTPException(422, "email inválido")
        if len(body.senha) < cfg.contas.senha_min_caracteres:
            raise HTTPException(422, f"a palavra-passe precisa de pelo menos {cfg.contas.senha_min_caracteres} caracteres")
        if s.scalar(select(ContaDB).where(ContaDB.email == email)) is not None:
            raise HTTPException(409, "já existe uma conta com este email: entra com ela")
        conta = ContaDB(email=email, senha_hash=resumir_senha(body.senha))
        s.add(conta)
        s.flush()
        if cod is not None:
            s.add(IsencaoDB(conta_id=conta.id, codigo_id=cod.id))
        r = abrir_sessao(s, conta)
        s.commit()
        return r

    falhas: dict[str, list[datetime]] = {}   # email → tentativas erradas recentes (em memória; basta um servidor)

    @app.post("/sessoes")
    def entrar(body: Entrada, s: Session = Depends(bd)) -> dict[str, str]:
        email = normalizar_email(body.email)
        agora_ = datetime.now(timezone.utc)
        janela = timedelta(minutes=cfg.contas.bloqueio_min)
        recentes = [t for t in falhas.get(email, []) if agora_ - t < janela]
        if len(recentes) >= cfg.contas.tentativas_max:
            raise HTTPException(429, f"demasiadas tentativas: espera {cfg.contas.bloqueio_min} minutos e tenta outra vez")
        conta = s.scalar(select(ContaDB).where(ContaDB.email == email))
        if conta is None or not confirmar_senha(body.senha, conta.senha_hash):
            falhas[email] = recentes + [agora_]
            raise HTTPException(401, "email ou palavra-passe errados")
        falhas.pop(email, None)
        r = abrir_sessao(s, conta)
        s.commit()
        return r

    @app.delete("/sessoes", status_code=204)
    def sair(authorization: str | None = Header(None), conta: ContaDB = Depends(conta_atual),
             s: Session = Depends(bd)) -> None:
        s.execute(delete(SessaoDB).where(SessaoDB.token_hash == resumir_token((authorization or "")[7:].strip())))
        s.commit()

    enviar = enviar_email if enviar_email is not None else enviador_smtp()
    url_site = (url_site if url_site is not None else env("WATTWISE_URL_SITE", "")).rstrip("/")

    class PedidoRecuperacao(BaseModel):
        email: str = Field(max_length=254)

    class NovaSenha(BaseModel):
        codigo: str = Field(max_length=100)
        senha: str = Field(max_length=200)

    @app.post("/senha/recuperar", status_code=202)
    def recuperar_senha(body: PedidoRecuperacao, s: Session = Depends(bd)) -> dict[str, str]:
        """Envia uma ligação para escolher nova palavra-passe. A resposta é sempre igual: não revela se o email existe."""
        if enviar is None:
            raise HTTPException(503, "a recuperação por email ainda não está ativa: contacta o suporte")
        resposta = {"mensagem": "se houver uma conta com este email, enviámos uma ligação para escolheres nova palavra-passe"}
        conta = s.scalar(select(ContaDB).where(ContaDB.email == normalizar_email(body.email)))
        if conta is None:
            return resposta
        codigo, resumo = novo_token()
        s.add(RecuperacaoDB(codigo_hash=resumo, conta_id=conta.id,
                            expira=datetime.now(timezone.utc) + timedelta(minutes=cfg.contas.recuperacao_min)))
        s.commit()
        try:
            enviar(conta.email, "Wattwise: nova palavra-passe",
                   f"Olá,\n\nPediste para mudar a palavra-passe da Wattwise. Abre esta ligação para escolheres uma nova "
                   f"(vale {cfg.contas.recuperacao_min} minutos e só pode ser usada uma vez):\n\n"
                   f"{url_site}/?recuperar={codigo}\n\nSe não foste tu, ignora este email: a tua palavra-passe não muda.\n")
        except Exception:
            logging.getLogger("wattwise").exception("falha a enviar o email de recuperação")
        return resposta

    class NovoCodigo(BaseModel):
        codigo: str | None = Field(default=None, max_length=60)
        maximo: int | None = Field(default=None, ge=1, le=10000)
        valido_ate: date | None = None

    class UsarCodigo(BaseModel):
        codigo: str = Field(max_length=60)

    def codigo_json(s: Session, cod: CodigoGratisDB) -> dict[str, Any]:
        pessoas = []
        for isencao, email in s.execute(select(IsencaoDB, ContaDB.email).join(ContaDB, ContaDB.id == IsencaoDB.conta_id)
                                        .where(IsencaoDB.codigo_id == cod.id).order_by(IsencaoDB.desde)):
            pessoas.append({"conta_id": isencao.conta_id, "email": email, "desde": utc(isencao.desde).date().isoformat(),
                            "ativa": isencao.retirada is None})
        hoje_ = datetime.now(timezone.utc).date()
        return {"id": cod.id, "codigo": cifra().decrypt(cod.codigo_cifrado.encode()).decode(), "maximo": cod.maximo,
                "valido_ate": cod.valido_ate.isoformat() if cod.valido_ate else None, "anulado": cod.anulado,
                "fora_de_prazo": bool(cod.valido_ate and cod.valido_ate < hoje_), "usos": len(pessoas), "pessoas": pessoas}

    @app.post("/admin/codigos", status_code=201)
    def criar_codigo(body: NovoCodigo, s: Session = Depends(bd), _c: ContaDB = Depends(so_admin)) -> dict[str, Any]:
        import secrets as _sec
        if body.codigo and body.codigo.strip():
            texto = normalizar_codigo(body.codigo)
            if len(texto) < pg.codigo_gratis_min_caracteres:
                raise HTTPException(422, f"o código precisa de pelo menos {pg.codigo_gratis_min_caracteres} letras ou algarismos")
        else:
            letras = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"          # sem 0/O nem 1/I
            texto = "".join(_sec.choice(letras) for _ in range(pg.codigo_gratis_gerado_caracteres))
        resumo = resumir_token(texto)
        if s.scalar(select(CodigoGratisDB).where(CodigoGratisDB.codigo_hash == resumo)) is not None:
            raise HTTPException(409, "já existe um código igual: escolhe outro")
        cod = CodigoGratisDB(codigo_hash=resumo, codigo_cifrado=cifra().encrypt(texto.encode()).decode(),
                             maximo=body.maximo, valido_ate=body.valido_ate)
        s.add(cod)
        s.commit()
        return codigo_json(s, cod)

    @app.get("/admin/codigos")
    def listar_codigos(s: Session = Depends(bd), _c: ContaDB = Depends(so_admin)) -> list[dict[str, Any]]:
        return [codigo_json(s, c) for c in s.scalars(select(CodigoGratisDB).order_by(CodigoGratisDB.criado, CodigoGratisDB.id))]

    @app.post("/admin/codigos/{cid}/anular")
    def anular_codigo(cid: int, s: Session = Depends(bd), _c: ContaDB = Depends(so_admin)) -> dict[str, Any]:
        cod = s.get(CodigoGratisDB, cid)
        if cod is None:
            raise HTTPException(404, "código não encontrado")
        cod.anulado = True
        s.commit()
        return codigo_json(s, cod)

    @app.post("/admin/isencoes/{conta_id}/retirar")
    def retirar_isencao(conta_id: int, s: Session = Depends(bd), _c: ContaDB = Depends(so_admin)) -> dict[str, bool]:
        isencao = s.get(IsencaoDB, conta_id)
        if isencao is None:
            raise HTTPException(404, "esta conta não tem acesso grátis")
        if isencao.retirada is None:
            isencao.retirada = datetime.now(timezone.utc)
        s.commit()
        return {"ok": True}

    @app.post("/eu/codigo")
    def usar_codigo(body: UsarCodigo, conta: ContaDB = Depends(conta_atual), s: Session = Depends(bd)) -> dict[str, Any]:
        isencao = s.get(IsencaoDB, conta.id)
        if isencao is not None and isencao.retirada is None:
            return {"ok": True, "aviso": None}                  # já tem acesso grátis: não conta como novo uso
        cod = codigo_valido(s, body.codigo, f"conta:{conta.id}")
        if isencao is None:
            s.add(IsencaoDB(conta_id=conta.id, codigo_id=cod.id))
        else:
            isencao.codigo_id, isencao.desde, isencao.retirada = cod.id, datetime.now(timezone.utc), None
        sub = s.get(SubscricaoDB, conta.id)
        s.commit()
        aviso = None
        if sub is not None and sub.estado in pg.estados_com_acesso and sub.renova:
            aviso = ("Tens uma subscrição ativa: cancela-a em \"Gerir subscrição\" para não voltares a ser cobrado. "
                     "O acesso grátis já está ativo.")
        return {"ok": True, "aviso": aviso}

    @app.post("/admin/email/teste")
    def email_teste(conta: ContaDB = Depends(so_admin)) -> dict[str, Any]:
        """Envia um email de teste ao próprio administrador e devolve o resultado (o envio normal só regista falhas)."""
        if enviar is None:
            raise HTTPException(503, "o envio de email não está configurado: faltam WATTWISE_SMTP_HOST e WATTWISE_EMAIL_DE no Render")
        try:
            enviar(conta.email, "Wattwise: email de teste",
                   "Olá,\n\nEste é um email de teste da Wattwise. Se o recebeste, a recuperação da palavra-passe "
                   "por email está a funcionar.\n")
        except Exception as erro:  # noqa: BLE001 - mostra-se ao administrador para corrigir a configuração
            logging.getLogger("wattwise").exception("falha no email de teste")
            return {"ok": False, "para": conta.email, "erro": f"{type(erro).__name__}: {str(erro)[:300]}",
                    "dica": explicar_falha_email(erro)}
        return {"ok": True, "para": conta.email}

    @app.post("/senha/nova")
    def nova_senha(body: NovaSenha, s: Session = Depends(bd)) -> dict[str, str]:
        rec = s.get(RecuperacaoDB, resumir_token(body.codigo.strip()))
        if rec is None or utc(rec.expira) < datetime.now(timezone.utc):
            raise HTTPException(400, "esta ligação já não é válida: pede outra")
        if len(body.senha) < cfg.contas.senha_min_caracteres:
            raise HTTPException(422, f"a palavra-passe precisa de pelo menos {cfg.contas.senha_min_caracteres} caracteres")
        conta = s.get(ContaDB, rec.conta_id)
        assert conta is not None
        conta.senha_hash = resumir_senha(body.senha)
        s.execute(delete(RecuperacaoDB).where(RecuperacaoDB.conta_id == conta.id))
        s.execute(delete(SessaoDB).where(SessaoDB.conta_id == conta.id))    # termina as sessões abertas noutros sítios
        falhas.pop(conta.email, None)
        r = abrir_sessao(s, conta)
        s.commit()
        return r

    @app.get("/eu")
    def eu(conta: ContaDB = Depends(conta_atual), s: Session = Depends(bd)) -> dict[str, Any]:
        return {"email": conta.email, "atleta_id": conta.atleta_id, "admin": e_admin(conta), "intervals_oauth": bool(oauth_id),
                "acesso": acesso(s, conta)}

    # ------------------------------------------------------------ cargas, forma e eFTP a partir das atividades

    def atividades(s: Session, aid: int) -> list[AtividadeDB]:
        return list(s.scalars(select(AtividadeDB).where(AtividadeDB.atleta_id == aid, AtividadeDB.principal)
                              .order_by(AtividadeDB.inicio)))

    def fc_maxima_de(fc: Any) -> float | None:
        import numpy as np
        v = fc[np.isfinite(fc)]
        return float(v.max()) if v.size else None

    def ftp_idade(atleta: Atleta | None, d: date) -> int | None:
        """Há quantos dias estava definido o FTP usado nesse dia (None se não se sabe)."""
        if atleta is None:
            return None
        regs = [x for x in atleta.historico_ftp if x.data <= d and x.data.year > 1900]
        return (d - max(regs, key=lambda x: x.data).data).days if regs else None

    def motivo_carga(a: AtividadeDB, atleta: Atleta | None) -> str | None:
        r = a.resumo
        return motivo_aproximada(r.get("fonte_carga"), bool(r.get("carga_estimada")), ftp_idade(atleta, a.data), cfg)

    def feita_json(a: AtividadeDB, atleta: Atleta | None = None) -> dict[str, Any]:
        """Uma volta feita, para o atleta a ver no dia (Hoje e Calendário), seja ou não o treino planeado (D-099)."""
        r = a.resumo
        num = lambda k: round(r[k]) if r.get(k) is not None else None  # noqa: E731
        return {"id": a.id, "inicio": a.inicio.isoformat(), "minutos": round(a.duracao_s / 60),
                "carga": round(a.carga) if a.carga is not None else None, "intensidade": r.get("intensidade"),
                "potencia_media": num("potencia_media"), "potencia_ponderada": num("potencia_ponderada"),
                "fc_media": num("fc_media"), "origem": a.origem, "rpe": r.get("rpe"),
                # D-121: de onde vem a incerteza da carga e se a FC pediu bem mais do que a potência explica
                "carga_aproximada": motivo_carga(a, atleta), "carga_fc": num("carga_fc"),
                "aviso_fc": aviso_fc_vs_potencia(a.carga, r.get("carga_fc"), a.duracao_s / 60, cfg)}

    def carga_proposta(s: Session, aid: int, d: date, tp: TreinoPlaneado | None) -> float:
        """Carga do treino que a app propôs nesse dia: a decisão guardada (com a troca do atleta), senão o plano."""
        r = s.scalars(select(DecisaoDB).where(DecisaoDB.atleta_id == aid, DecisaoDB.data == d)
                      .order_by(DecisaoDB.quando.desc())).first()
        if r is None:
            return next(iter(tp.opcoes().values())).carga if tp is not None else 0.0
        troca = r.registo.get("troca_atleta")
        if troca and lib.get(troca["treino_id"]) is not None:
            return lib.get(troca["treino_id"]).carga
        opcoes = (r.registo.get("treino_final") or {}).get("opcoes") or {}
        if not opcoes:
            return 0.0
        return float((opcoes.get(r.escolha) or next(iter(opcoes.values())))["carga"])

    def treino_proposto(s: Session, aid: int, d: date, tp: TreinoPlaneado | None) -> Treino | None:
        """O treino que a app propôs nesse dia (decisão guardada, com a troca e a versão escolhida), senão o do plano."""
        r = s.scalars(select(DecisaoDB).where(DecisaoDB.atleta_id == aid, DecisaoDB.data == d)
                      .order_by(DecisaoDB.quando.desc())).first()
        if r is None:
            return next(iter(tp.opcoes().values())) if tp is not None else None
        troca = r.registo.get("troca_atleta")
        if troca and lib.get(troca["treino_id"]) is not None:
            return lib.get(troca["treino_id"])
        opcoes = (r.registo.get("treino_final") or {}).get("opcoes") or {}
        if not opcoes:
            return None
        o = opcoes.get(r.escolha) or next(iter(opcoes.values()))
        t = lib.get(o["id"])
        if t is not None and t.escalavel and abs(t.minutos - o["minutos"]) > 1:
            t = t.com_duracao(int(o["minutos"]))
        return t

    execucoes: dict[tuple[int, str, int], dict[str, Any]] = {}      # (volta, treino, ftp) → resultado (o FIT lê-se uma vez)

    @app.get("/atletas/{aid}/execucao", dependencies=[Depends(pago)])
    def execucao(aid: int, data: date | None = Query(None), s: Session = Depends(bd)) -> dict[str, Any]:
        """Intervalo a intervalo: cada intervalo de trabalho do treino proposto comparado com a volta do dia (D-101)."""
        d = data or hoje_utc()
        r = execucao_dia(s, aid, d)
        avaliar_dia(s, aid, d, r)
        s.commit()
        return r

    def execucao_dia(s: Session, aid: int, d: date) -> dict[str, Any]:
        reg = obter(s, aid)
        t = treino_proposto(s, aid, d, {x.data: x for x in plano_de(reg, s).treinos()}.get(d))
        voltas = [a for a in atividades(s, aid) if a.data == d and a.resumo.get("tem_potencia")]
        vazio = {"treino": t.nome if t else None, "tipo": t.tipo if t else None, "volta_id": None, "intervalos": []}
        if t is None or not voltas:
            return vazio
        v = max(voltas, key=lambda a: a.carga or 0.0)
        atleta = completar(atleta_de_json(reg.perfil), d, cfg)
        ftp = ftp_em_vigor(atleta, d)
        chave = (v.id, t.id, round(ftp or 0))
        if chave not in execucoes:
            try:
                serie = ler_bytes(v.ficheiro, cfg.qualidade.pausa_minima_s) if v.ficheiro else None
            except ErroFIT:
                serie = None
            s.expire(v, ["ficheiro"])
            if serie is None or not ftp:
                return vazio
            execucoes[chave] = {"treino": t.nome, "tipo": t.tipo, "volta_id": v.id, "intervalos": [
                {"n": x.n, "segundos": x.segundos, "alvo_w": list(x.alvo_w), "media_w": x.media_w, "inicio_s": x.inicio_s,
                 "estado": x.estado, "quebra_min": x.quebra_min} for x in comparar_intervalos(t.passos, serie.potencia, ftp, cfg)]}
            del serie
            if len(execucoes) > 500:
                execucoes.pop(next(iter(execucoes)))
        return execucoes[chave]

    def dias_avaliaveis(s: Session, aid: int, reg: AtletaDB, desde: date, ate: date) -> dict[date, tuple[float, float]]:
        """(carga feita, carga proposta) de cada dia em que se sabe o que foi proposto: há decisão guardada ou o dia
        está no plano atual. Hoje só entra se já houver volta (o dia ainda não acabou)."""
        p = plano_de(reg, s)
        agenda = {x.data: x for x in p.treinos()}
        decididos = set(s.scalars(select(DecisaoDB.data).where(DecisaoDB.atleta_id == aid, DecisaoDB.data >= desde,
                                                               DecisaoDB.data <= ate)))
        feitas: dict[date, float] = {}
        for a in atividades(s, aid):
            if desde <= a.data <= ate:
                feitas[a.data] = feitas.get(a.data, 0.0) + (a.carga or 0.0)
        out = {}
        x = desde
        while x <= ate:
            conhecido = x in decididos or p.inicio <= x <= p.fim
            if conhecido and not (x == hoje_utc() and x not in feitas):
                out[x] = (feitas.get(x, 0.0), carga_proposta(s, aid, x, agenda.get(x)))
            x += timedelta(days=1)
        return out

    def avaliar_dia(s: Session, aid: int, d: date, ex: dict[str, Any] | None = None) -> dict[str, Any] | None:
        """Classifica a sessão de qualidade do dia (intervalos + "como correu?") e guarda-a (D-103)."""
        ex = ex if ex is not None else execucao_dia(s, aid, d)
        s.execute(delete(SessaoAvaliadaDB).where(SessaoAvaliadaDB.atleta_id == aid, SessaoAvaliadaDB.data == d))
        voltas = [a for a in atividades(s, aid) if a.data == d]
        if ex.get("tipo") not in cfg.adaptacao.tipos or not voltas:
            return None
        v = next((a for a in voltas if a.id == ex.get("volta_id")), max(voltas, key=lambda a: a.carga or 0.0))
        rpe = v.resumo.get("rpe")
        iv = ex["intervalos"]
        res = classificar_sessao(sum(x["estado"] == "no_alvo" for x in iv), len(iv),
                                 sum(x["estado"] == "nao_feito" for x in iv), rpe, cfg)
        if res is None:
            return None
        s.add(SessaoAvaliadaDB(atleta_id=aid, data=d, tipo=ex["tipo"], resultado=res,
                               no_alvo=sum(x["estado"] == "no_alvo" for x in iv), intervalos=len(iv), rpe=rpe))
        s.flush()
        pendentes.add(aid)                  # pode mudar os treinos dos próximos dias: o calendário acompanha
        return {"tipo": ex["tipo"], "resultado": res}

    def evento_do_dia(s: Session, aid: int, d: date) -> dict[str, Any] | None:
        _, ev = ajustes_por_tipo(historico_sessoes(s, aid, d + timedelta(days=1)), cfg)
        e = next((x for x in reversed(ev) if x.data == d), None)
        return None if e is None else {"tipo": e.tipo, "delta": e.delta, "ajuste": e.ajuste, "motivo": e.motivo}

    def avaliacao_json(s: Session, aid: int, d: date) -> dict[str, Any] | None:
        x = s.scalars(select(SessaoAvaliadaDB).where(SessaoAvaliadaDB.atleta_id == aid, SessaoAvaliadaDB.data == d)).first()
        return None if x is None else {"tipo": x.tipo, "resultado": x.resultado, "no_alvo": x.no_alvo,
                                       "intervalos": x.intervalos, "rpe": x.rpe}

    class Sensacao(BaseModel):
        rpe: int = Field(ge=1, le=10)

    @app.put("/atletas/{aid}/atividades/{vid}/sensacao", dependencies=[Depends(dono)])
    def sensacao(aid: int, vid: int, body: Sensacao, s: Session = Depends(bd)) -> dict[str, Any]:
        """"Como correu?" de 1 (muito fácil) a 10 (no limite), depois da volta (D-103)."""
        a = s.get(AtividadeDB, vid)
        if a is None or a.atleta_id != aid:
            raise HTTPException(404, "volta não encontrada")
        a.resumo = {**a.resumo, "rpe": body.rpe}
        s.flush()
        avaliar_dia(s, aid, a.data)
        registar_mudancas(s, s.get(AtletaDB, aid), "avaliacao")
        s.commit()
        return {"avaliacao": avaliacao_json(s, aid, a.data), "evento": evento_do_dia(s, aid, a.data)}

    @app.get("/atletas/{aid}/niveis", dependencies=[Depends(pago)])
    def niveis(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        """O ajuste de cada tipo de treino e o que o mudou (D-103)."""
        obter(s, aid)
        aj, ev = ajustes_por_tipo(historico_sessoes(s, aid), cfg)
        sess = s.scalars(select(SessaoAvaliadaDB).where(SessaoAvaliadaDB.atleta_id == aid)
                         .order_by(SessaoAvaliadaDB.data.desc()).limit(20))
        return {"ajustes": aj, "limites": [cfg.adaptacao.ajuste_min, cfg.adaptacao.ajuste_max], "tipos": cfg.adaptacao.tipos,
                "eventos": [{"data": e.data.isoformat(), "tipo": e.tipo, "delta": e.delta, "ajuste": e.ajuste, "motivo": e.motivo}
                            for e in ev[-10:]],
                "sessoes": [{"data": x.data.isoformat(), "tipo": x.tipo, "resultado": x.resultado, "no_alvo": x.no_alvo,
                             "intervalos": x.intervalos, "rpe": x.rpe} for x in sess]}

    def resumo_dias_json(s: Session, aid: int, reg: AtletaDB, d: date) -> dict[str, Any]:
        """Últimos dias para o painel do treinador: hoje só conta se já houver volta (o dia ainda não acabou)."""
        carga_dia: dict[date, list[AtividadeDB]] = {}
        for a in atividades(s, aid):
            carga_dia.setdefault(a.data, []).append(a)
        n = cfg.execucao.dias_resumo_treinador
        dias = dias_avaliaveis(s, aid, reg, d - timedelta(days=n - 1), d)
        r = resumir_dias(list(dias.values()), cfg)
        hoje_c = cumprimento_json(carga_dia.get(d, []), dias[d][1]) if d in dias else None
        ontem = d - timedelta(days=1)
        ontem_c = None
        if ontem in dias:
            o_plan = dias[ontem][1]
            ontem_c = cumprimento_json(carga_dia.get(ontem, []), o_plan) or (
                {"codigo": "falhado", "carga_feita": 0, "carga_planeada": round(o_plan), "pct": 0} if o_plan > 0 else None)
        return {"dias": n, "pct": r.pct, "cumpridos": r.cumpridos, "aquem": r.aquem, "acima": r.acima,
                "falhados": r.falhados, "no_descanso": r.no_descanso, "hoje": hoje_c, "ontem": ontem_c}

    def cumprimento_json(feitas: list[AtividadeDB], planeada: float) -> dict[str, Any] | None:
        c = avaliar_cumprimento(sum(a.carga or 0.0 for a in feitas), planeada, cfg)
        return None if c is None else {"codigo": c.codigo, "carga_feita": c.carga_feita,
                                        "carga_planeada": c.carga_planeada, "pct": c.pct}

    def forma_ate(s: Session, aid: int, ate: date) -> tuple[float, float, dict[date, float]]:
        """Condição e Fadiga no fim do dia anterior a `ate`, com a carga real; e a Condição dia a dia."""
        c = cfg.carga_forma
        f_c, f_a = fator(c.constante_condicao_dias, c.fator_media), fator(c.constante_fadiga_dias, c.fator_media)
        cargas: dict[date, float] = {}
        for a in atividades(s, aid):
            cargas[a.data] = cargas.get(a.data, 0.0) + (a.carga or 0.0)
        outras: dict[date, float] = {}     # D-119: corrida e ginásio do Intervals, só na Fadiga (por omissão)
        for o in s.scalars(select(OutraAtividadeDB).where(OutraAtividadeDB.atleta_id == aid)):
            outras[o.data] = outras.get(o.data, 0.0) + o.carga
        lig = s.get(LigacaoIntervalsDB, aid)
        todos = set(cargas) | set(outras)
        partida = lig and lig.forma_dia and lig.forma_dia < ate and (not todos or lig.forma_dia < min(todos))
        if not todos and not partida:
            return 0.0, 0.0, {}
        ctl = atl = 0.0
        por_dia: dict[date, float] = {}
        d = min(todos) if todos else ate
        if partida:   # D-075: começa na forma do Intervals da véspera do 1.º dia importado
            ctl, atl = lig.forma_condicao or 0.0, lig.forma_fadiga or 0.0
            por_dia[lig.forma_dia] = ctl
            d = lig.forma_dia + timedelta(days=1)
        while d < ate:
            x, y = cargas.get(d, 0.0), outras.get(d, 0.0)
            ctl += (x + (y if c.outros_contam_na_condicao else 0.0) - ctl) * f_c
            atl += (x + y - atl) * f_a
            por_dia[d] = ctl
            d += timedelta(days=1)
        return ctl, atl, por_dia

    def estimar_ate(s: Session, aid: int, atleta: Atleta, ate: date) -> Any:
        """eFTP só com as voltas até `ate` (para comparar com o passado, D-108)."""
        esf = [EsforcoMax(str(a.id), a.data, int(d), float(p), bool(a.resumo.get("qualidade_ok")))
               for a in atividades(s, aid) if a.data <= ate for d, p in a.resumo.get("esforcos", [])]
        # D-121: esforços antigos só perdem valor se o treino caiu (Condição ≥ X% abaixo do máximo das 6 semanas)
        _, _, cond = forma_ate(s, aid, ate + timedelta(days=1))
        janela = [v for k, v in cond.items() if k > ate - timedelta(days=42)]
        decair = bool(janela) and janela[-1] < max(janela) * (1 - cfg.eftp.decaimento_so_com_queda_condicao_pct / 100)
        return estimar(esf, hoje=ate, inicio_epoca=date(ate.year, 1, 1), peso_kg=atleta.peso_kg, cfg=cfg, decair=decair)

    def eftp(s: Session, aid: int, atleta: Atleta, ate: date) -> float | None:
        r = estimar_ate(s, aid, atleta, ate)
        return round(r.historico.ftp) if r.historico else None

    # ---------- FTP automático (D-107) ----------
    def _proposta_de_json(j: dict[str, Any]) -> Proposta:
        return Proposta(date.fromisoformat(j["criada_em"]), j["ftp_atual"], j["ftp_proposto"], j["estimativa"],
                        j["tipo"], j["motivo"], tuple(j["atividades"]))

    def _proposta_json(p: Proposta) -> dict[str, Any]:
        return {"criada_em": p.criada_em.isoformat(), "ftp_atual": p.ftp_atual, "ftp_proposto": round(p.ftp_proposto, 1),
                "estimativa": round(p.estimativa, 1), "tipo": p.tipo, "motivo": p.motivo, "atividades": list(p.atividades)}

    def avaliar_ftp(s: Session, reg: AtletaDB) -> None:
        """Depois de entrarem voltas: propõe subir/descer o FTP; descidas sem resposta aplicam-se, subidas expiram."""
        atleta = atleta_de_json(reg.perfil)
        h = hoje_utc()
        perfil = dict(reg.perfil)
        if atleta.ftp is None or atleta.ftp_modo == "manual" or not atleta.equipamento.potenciometro:
            perfil.pop("_proposta_ftp", None)
            reg.perfil = perfil
            return
        pend = perfil.get("_proposta_ftp")
        if pend:
            estado = estado_sem_resposta(_proposta_de_json(pend), h, cfg)
            if estado == "aplicada_automaticamente":
                novo = aplicar_ftp(atleta, pend["ftp_proposto"], h, "eftp")
                perfil = {**atleta_para_json(novo), **{k: v for k, v in perfil.items() if k.startswith("_") or k == "horas_semana"}}
                perfil.pop("_proposta_ftp", None)
                perfil["_aviso_ftp"] = {"em": h.isoformat(), "de": pend["ftp_atual"], "para": novo.ftp.valor}
                reg.perfil = perfil
                return
            if estado == "expirada":
                perfil.pop("_proposta_ftp", None)
                perfil["_ftp_recusado_em"] = h.isoformat()
                reg.perfil = perfil
                return
        recusa = perfil.get("_ftp_recusado_em")
        if recusa and (h - date.fromisoformat(recusa)).days < cfg.eftp.dias_apos_recusa:
            return
        todas = atividades(s, reg.id)
        com_pot = [a.data for a in todas if a.resumo.get("esforcos")]
        r = estimar_ate(s, reg.id, atleta, h)
        limiar_ok = s.scalar(select(func.count()).select_from(SessaoAvaliadaDB).where(
            SessaoAvaliadaDB.atleta_id == reg.id, SessaoAvaliadaDB.data >= h - timedelta(days=28),
            SessaoAvaliadaDB.tipo.in_(["limiar", "sweetspot"]), SessaoAvaliadaDB.resultado.in_(["bem", "facil"]))) or 0
        prop = propor_ftp(atleta.ftp.valor, r.historico, por_atividade=r.por_atividade,
                       confirmado_por_treinos_limiar=limiar_ok >= 2, hoje=h, cfg=cfg,
                       dias_com_dados_potencia=(h - min(com_pot)).days if com_pot else 0, modo=atleta.ftp_modo,
                       esforco_recente=ha_esforco_recente(
                           [(a.data, int(dur), float(p)) for a in todas if a.resumo.get("qualidade_ok", True)
                            for dur, p in a.resumo.get("esforcos", [])], h, cfg))
        if prop is None:
            perfil.pop("_proposta_ftp", None)
        else:
            j = _proposta_json(prop)
            if pend and pend["tipo"] == j["tipo"]:
                j["criada_em"] = pend["criada_em"]          # o prazo de resposta não recomeça
            perfil["_proposta_ftp"] = j
        reg.perfil = perfil

    # ---------- FC observada substitui a estimada (D-121) ----------
    def atualizar_fc_observada(s: Session, reg: AtletaDB) -> None:
        """FC máx. estimada (Tanaka, erro ~10 bpm) → a mais alta vista nas voltas, se for maior; FC de repouso estimada
        → a mediana medida nas últimas semanas. Nunca mexe num valor escrito pelo atleta ou de um teste."""
        atleta = atleta_de_json(reg.perfil)
        h = hoje_utc()
        est = completar(atleta, h, cfg)
        perfil = dict(reg.perfil)
        mudancas = []
        if atleta.fc_max is None or atleta.fc_max.fonte in ("estimado", "dispositivo"):
            vistos = [float(a.resumo["fc_maxima"]) for a in atividades(s, reg.id)
                      if a.data > h - timedelta(days=cfg.fc_observada.janela_fc_max_dias) and a.resumo.get("fc_maxima")
                      and a.resumo.get("qualidade_ok") and cfg.fc_observada.fc_max_plausivel[0] <= a.resumo["fc_maxima"]
                      <= cfg.fc_observada.fc_max_plausivel[1]]
            atual = est.fc_max.valor if est.fc_max else None
            if vistos and (atual is None or max(vistos) > atual):
                perfil["fc_max"] = {"valor": float(round(max(vistos))), "fonte": "dispositivo"}
                mudancas.append({"campo": "fc_max", "de": atual, "para": round(max(vistos))})
        if atleta.fc_repouso is None or atleta.fc_repouso.fonte in ("estimado", "dispositivo"):
            vals = sorted(float(b.dados["fc_repouso"]) for b in s.scalars(select(BemEstarDB).where(
                BemEstarDB.atleta_id == reg.id, BemEstarDB.data > h - timedelta(days=cfg.fc_observada.janela_fc_repouso_dias)))
                if b.dados.get("fc_repouso"))
            if len(vals) >= cfg.fc_observada.minimo_medicoes:
                med = round(vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2)
                atual = est.fc_repouso.valor if est.fc_repouso else None
                if atual is None or abs(med - atual) >= cfg.fc_observada.diferenca_minima_bpm:
                    perfil["fc_repouso"] = {"valor": float(med), "fonte": "dispositivo"}
                    mudancas.append({"campo": "fc_repouso", "de": atual, "para": med})
        if mudancas:
            try:
                validar(atleta_de_json(perfil), h, cfg, anterior=atleta)
            except PerfilInvalido:
                return                      # valores incoerentes (ex.: FC de repouso ≥ FC limiar): não se muda nada
            perfil["_aviso_fc"] = {"em": h.isoformat(), "mudancas": mudancas}
            reg.perfil = perfil
            pendentes.add(reg.id)

    def aviso_fc_json(reg: AtletaDB) -> dict[str, Any] | None:
        a = reg.perfil.get("_aviso_fc")
        return a if a and (hoje_utc() - date.fromisoformat(a["em"])).days <= 7 else None

    class RespostaFTP(BaseModel):
        aceitar: bool

    @app.post("/atletas/{aid}/ftp/proposta", dependencies=[Depends(dono)])
    def responder_ftp(aid: int, body: RespostaFTP, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        pend = reg.perfil.get("_proposta_ftp")
        if not pend:
            raise HTTPException(404, "não há proposta de FTP")
        h = hoje_utc()
        perfil = {k: v for k, v in reg.perfil.items() if k != "_proposta_ftp"}
        if body.aceitar and pend["tipo"] == "teste":
            # D-120: o teste entra na próxima semana; o FTP só muda com o resultado do teste
            perfil["_teste_em"] = (h + timedelta(days=7 - h.weekday())).isoformat()
            reg.perfil = perfil
            replanear(reg, s, "teste_ftp")
            s.commit()
            return {"ftp": reg.perfil["ftp"], "teste_em": perfil["_teste_em"]}
        if body.aceitar:
            novo = aplicar_ftp(atleta_de_json(reg.perfil), pend["ftp_proposto"], h, "eftp")
            perfil = {**atleta_para_json(novo), **{k: v for k, v in perfil.items() if k.startswith("_") or k == "horas_semana"}}
            pendentes.add(aid)             # alvos em watts dos treinos enviados mudam
        else:
            perfil["_ftp_recusado_em"] = h.isoformat()
        reg.perfil = perfil
        s.commit()
        return {"ftp": reg.perfil["ftp"]}

    def proposta_ftp_json(reg: AtletaDB) -> dict[str, Any] | None:
        p = reg.perfil.get("_proposta_ftp")
        if not p:
            return None
        dias = cfg.eftp.dias_pedido_teste if p["tipo"] == "teste" else cfg.eftp.dias_para_resposta
        return {**p, "responder_ate": (date.fromisoformat(p["criada_em"]) + timedelta(days=dias)).isoformat()}

    def aviso_ftp_json(reg: AtletaDB) -> dict[str, Any] | None:
        a = reg.perfil.get("_aviso_ftp")
        return a if a and (hoje_utc() - date.fromisoformat(a["em"])).days <= 7 else None

    # ---------- estagnação (D-108) ----------
    def estimulo_de(reg: AtletaDB) -> Estimulo | None:
        j = reg.perfil.get("_estimulo")
        if not j:
            return None
        return Estimulo(date.fromisoformat(j["inicio"]), date.fromisoformat(j["fim"]), tuple(j["tipos"]), j["enfase"],
                        bool(j["teste"]), date.fromisoformat(j["criado_em"]))

    def avaliar_estimulo(s: Session, reg: AtletaDB) -> None:
        atleta = atleta_de_json(reg.perfil)
        if not atleta.equipamento.potenciometro:
            return
        h = hoje_utc()
        e = cfg.estagnacao
        antes_d = h - timedelta(weeks=e.semanas_sem_progresso)
        antes, agora = estimar_ate(s, reg.id, atleta, antes_d).historico, estimar_ate(s, reg.id, atleta, h).historico
        if antes is None or agora is None:
            return
        cumpr = resumir_dias(list(dias_avaliaveis(s, reg.id, reg, antes_d, h - timedelta(days=1)).values()), cfg).pct
        tipos: dict[str, int] = {}
        for x in s.scalars(select(SessaoAvaliadaDB).where(SessaoAvaliadaDB.atleta_id == reg.id,
                                                          SessaoAvaliadaDB.data >= antes_d)):
            tipos[x.tipo] = tipos.get(x.tipo, 0) + 1
        ultimo = max((x.data for x in agora.esforcos), default=None)
        novo = avaliar_estagnacao(antes.ftp, agora.ftp, cumpr, tipos, h, estimulo_de(reg), ultimo, cfg)
        if novo is not None:
            reg.perfil = {**reg.perfil, "_estimulo": {
                "inicio": novo.inicio.isoformat(), "fim": novo.fim.isoformat(), "tipos": list(novo.tipos),
                "enfase": novo.enfase, "teste": novo.teste, "criado_em": novo.criado_em.isoformat(),
                "eftp_antes": round(antes.ftp), "eftp_agora": round(agora.ftp), "semanas": e.semanas_sem_progresso}}
            replanear(reg, s, "estimulo")

    def estimulo_json(reg: AtletaDB) -> dict[str, Any] | None:
        j = reg.perfil.get("_estimulo")
        return j if j and hoje_utc() <= date.fromisoformat(j["fim"]) else None

    def depois_de_importar(s: Session, reg: AtletaDB) -> None:
        """FTP automático e estagnação: correm sempre que entram voltas novas (D-107, D-108)."""
        for f in (avaliar_ftp, avaliar_estimulo, atualizar_fc_observada):
            try:
                f(s, reg)
            except Exception:
                logging.getLogger("wattwise").exception("%s falhou (atleta %s)", f.__name__, reg.id)
        registar_mudancas(s, reg, "voltas")

    def plano_de(reg: AtletaDB, s: Session) -> Plano:
        atleta = completar(atleta_de_json(reg.perfil), hoje_utc(), cfg)
        meta = reg.perfil.get("_plano", {})
        inicio = date.fromisoformat(meta["inicio"]) if meta else hoje_utc()
        p = gerar(atleta, lib, cfg, inicio=inicio, condicao_inicial=meta.get("ctl", 0.0), fadiga_inicial=meta.get("atl", 0.0),
                  ajustes=ajustes_do_atleta(s, reg.id)[0], estimulo=estimulo_de(reg),
                  teste_em=date.fromisoformat(reg.perfil["_teste_em"]) if reg.perfil.get("_teste_em") else None)
        mud = [(date.fromisoformat(a), date.fromisoformat(b)) for a, b in reg.perfil.get("_mudancas", [])]
        return aplicar_mudancas(p, mud, cfg, frozenset(atleta.dias_indisponiveis))[0] if mud else p

    # ------------------------------------------------------------ força e mobilidade (D-114)
    def dias_forca(reg: AtletaDB, p: Plano) -> dict[date, str]:
        atleta = atleta_de_json(reg.perfil)
        return planear_forca(p, atleta, cfg, frozenset(atleta.dias_indisponiveis))

    def forca_do_dia(reg: AtletaDB, p: Plano, d: date, estado: str, tem_bicicleta: bool) -> dict[str, Any]:
        atleta = atleta_de_json(reg.perfil)
        feitos = reg.perfil.get("_forca_feito", {}).get(d.isoformat(), [])
        bloco = dias_forca(reg, p).get(d)
        forca, adiada = None, None
        if bloco is not None and atleta.forca_local:
            if estado in ("vermelho", "bloqueado"):
                adiada = "Hoje o corpo precisa de recuperar: a força fica para a próxima sessão. Faz só a mobilidade."
            else:
                menos = cfg.forca.series_menos_amarelo if estado == "amarelo" else 0
                forca = {**sessao(bloco, atleta.forca_local, cfg, series_menos=menos), "feito": "forca" in feitos,
                         "reduzida": bool(menos)}
        mob = None
        if atleta.mobilidade:
            mob = {**mobilidade(tem_bicicleta, cfg), "feito": "mobilidade" in feitos}
        return {"forca": forca, "forca_adiada": adiada, "mobilidade": mob}

    class PrefForca(BaseModel):
        local: str | None = None
        mobilidade: bool = True

    @app.put("/atletas/{aid}/forca", dependencies=[Depends(dono)])
    def pref_forca(aid: int, body: PrefForca, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        if body.local not in (None, "casa", "ginasio"):
            raise HTTPException(422, "escolhe casa ou ginásio")
        novo = {**reg.perfil, "forca_local": body.local, "mobilidade": body.mobilidade}
        if body.local and not reg.perfil.get("forca_local"):
            novo["forca_desde"] = hoje_utc().isoformat()      # recomeçar: semanas de adaptação
        reg.perfil = novo
        s.commit()
        return {"forca_local": body.local, "mobilidade": body.mobilidade}

    class FeitoForca(BaseModel):
        data: date
        tipo: str
        feito: bool = True

    @app.post("/atletas/{aid}/forca/feito", dependencies=[Depends(dono)])
    def forca_feito(aid: int, body: FeitoForca, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        if body.tipo not in ("forca", "mobilidade"):
            raise HTTPException(422, "tipo inválido")
        todos = {k: list(v) for k, v in reg.perfil.get("_forca_feito", {}).items()
                 if date.fromisoformat(k) >= hoje_utc() - timedelta(days=400)}
        dia = set(todos.get(body.data.isoformat(), []))
        (dia.add if body.feito else dia.discard)(body.tipo)
        todos[body.data.isoformat()] = sorted(dia)
        reg.perfil = {**reg.perfil, "_forca_feito": todos}
        s.commit()
        return {"data": body.data.isoformat(), "feitos": sorted(dia)}

    def historico_sessoes(s: Session, aid: int, ate: date | None = None) -> list[tuple[date, str, Any]]:
        q = select(SessaoAvaliadaDB).where(SessaoAvaliadaDB.atleta_id == aid)
        if ate is not None:
            q = q.where(SessaoAvaliadaDB.data < ate)
        return [(x.data, x.tipo, x.resultado) for x in s.scalars(q)]

    def ajustes_do_atleta(s: Session, aid: int) -> tuple[dict[str, int], list[Any]]:
        """O que o atleta tem conseguido até ontem: a sessão de hoje só muda o plano a partir de amanhã (D-103)."""
        return ajustes_por_tipo(historico_sessoes(s, aid, hoje_utc()), cfg)

    def replanear(reg: AtletaDB, s: Session, motivo: str = "automatico") -> None:
        pendentes.add(reg.id)
        _replanear(reg, s)
        registar_mudancas(s, reg, motivo)

    def ultima_mudanca(reg: AtletaDB) -> dict[str, Any] | None:
        hist = reg.perfil.get("_historico_plano", [])
        if not hist or (hoje_utc() - date.fromisoformat(hist[-1]["em"])).days > cfg.historico_plano.mostrar_dias:
            return None
        return {**hist[-1], "total": len(hist)}

    def registar_mudancas(s: Session, reg: AtletaDB, motivo: str) -> None:
        """Compara o plano dos próximos dias com a última fotografia e regista o que mudou e porquê (D-115)."""
        c = cfg.historico_plano
        h = hoje_utc()
        try:
            nova = agenda_plano(plano_de(reg, s), h, c.janela_dias)
        except Exception:
            logging.getLogger("wattwise").exception("fotografia do plano falhou (atleta %s)", reg.id)
            return
        antes = reg.perfil.get("_agenda")
        hist = registar_historico(list(reg.perfil.get("_historico_plano", [])), antes, nova, h, motivo,
                                  c.motivos.get(motivo, c.motivos["automatico"]), c.janela_dias, c.tolerancia_min,
                                  c.maximo_registos)
        if antes != nova or hist != reg.perfil.get("_historico_plano", []):
            reg.perfil = {**reg.perfil, "_agenda": nova, "_historico_plano": hist}

    def _replanear(reg: AtletaDB, s: Session) -> None:
        h = hoje_utc()
        ctl, atl, _ = forma_ate(s, reg.id, h)
        reg.perfil = {**reg.perfil, "_plano": {"inicio": h.isoformat(), "ctl": ctl, "atl": atl}}

    # ------------------------------------------------------------ representação dos treinos para a app

    def treino_json(t: Treino, atleta: Atleta) -> dict[str, Any]:
        ftp = atleta.ftp.valor if atleta.ftp else None
        fcl = atleta.fc_limiar.valor if atleta.fc_limiar else None
        pot = tem_potencia(atleta, t.ambiente)  # type: ignore[arg-type]
        return {
            "id": t.id, "nome": t.nome, "subtitulo": t.subtitulo, "titulo": t.titulo, "tipo": t.tipo,
            "ambiente": t.ambiente, "minutos": round(t.minutos), "carga": round(t.carga, 1), "descricao": t.descricao,
            "passos": [{"segundos": p.segundos, "pct_min": p.pct_min, "pct_max": p.pct_max, "rampa": p.rampa,
                        "cadencia": p.cadencia, "alvo": descrever(p, ftp=ftp, fc_limiar=fcl, potencia=pot, cfg=cfg)}
                       for p in t.passos],
            "guia": guiar(t, ftp=ftp, fc_limiar=fcl, potencia=pot, cfg=cfg),
        }

    def tp_json(tp: TreinoPlaneado | None, atleta: Atleta) -> dict[str, Any] | None:
        if tp is None:
            return None
        return {"data": tp.data.isoformat(), "papel": tp.papel, "alta_intensidade": tp.alta_intensidade,
                "prioridade": tp.prioridade, "escolhido": tp.escolhido,
                "opcoes": [treino_json(t, atleta) for t in tp.opcoes().values()]}

    # ------------------------------------------------------------ atletas

    class NovoAtleta(BaseModel):
        perfil: dict[str, Any]
        consentimento_dados_saude: bool = Field(description="Consentimento explícito e separado (RGPD, spec 9)")

    @app.post("/atletas", status_code=201)
    def criar(body: NovoAtleta, conta: ContaDB = Depends(conta_atual), s: Session = Depends(bd)) -> dict[str, Any]:
        if conta.atleta_id is not None and not e_admin(conta):
            raise HTTPException(409, "esta conta já tem um perfil de atleta")
        if not body.consentimento_dados_saude:
            raise HTTPException(400, "é preciso o consentimento explícito para tratar dados de saúde")
        try:
            atleta = atleta_de_json(body.perfil)
            validar(atleta, hoje_utc(), cfg)
        except (PerfilInvalido, KeyError, ValueError, TypeError) as e:
            raise HTTPException(422, str(e))
        reg = AtletaDB(perfil=atleta_para_json(atleta))
        s.add(reg)
        s.flush()
        s.add(ConsentimentoDB(atleta_id=reg.id, tipo="dados_saude", versao_texto=VERSAO_CONSENTIMENTO))
        if conta.atleta_id is None:      # um administrador pode criar mais atletas (área do treinador)
            conta.atleta_id = reg.id
        replanear(reg, s)
        s.commit()
        return {"id": reg.id, "sugestoes": {"onde_treina": onde_treina(atleta),
                                            "ciclo": ciclo_sugerido(atleta, hoje_utc(), cfg), "intensidade": 3}}

    @app.get("/atletas/{aid}", dependencies=[Depends(dono)])
    def ver(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        atleta = completar(atleta_de_json(reg.perfil), hoje_utc(), cfg)
        return {"id": aid, "perfil": atleta_para_json(atleta), "eftp": eftp(s, aid, atleta, hoje_utc()),
                "nivel_regras": nivel_regras(atleta, hoje_utc(), cfg), "ambientes": list(ambientes(atleta)),
                "intensidade": agressividade(atleta, hoje_utc(), cfg), "intervals": ligacao_json(s.get(LigacaoIntervalsDB, aid), s),
                "horas_semana": reg.perfil.get("horas_semana"), "peso_intervals_em": reg.perfil.get("_peso_intervals_em"),
                "mudancas": [m for m in reg.perfil.get("_mudancas", []) if max(m) >= hoje_utc().isoformat()]}

    class Preferencias(BaseModel):
        onde_treina: str | None = None
        ciclo: str | None = None
        agressividade: int | None = None
        ftp_modo: str | None = None
        disponibilidade: list[int] | None = None
        dia_longo: int | None = None
        horas_semana: float | None = None       # D-092: com `dias`, o motor reparte as horas pelos dias
        dias: list[int] | None = None
        objetivo: str | None = None             # D-117

    @app.put("/atletas/{aid}/preferencias", dependencies=[Depends(dono)])
    def preferencias(aid: int, body: Preferencias, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        campos = {k: v for k, v in body.model_dump().items()
                  if v is not None and k not in ("horas_semana", "dias", "objetivo")}
        novo = {**reg.perfil, **campos}
        if body.objetivo is not None:
            if body.objetivo not in get_args(TipoObjetivo):
                raise HTTPException(422, "objetivo desconhecido")
            if body.objetivo == "prova" and not reg.perfil.get("provas"):
                raise HTTPException(422, "para preparar uma prova, junta primeiro a prova (data e prioridade)")
            novo["objetivo"] = {**(reg.perfil.get("objetivo") or {}), "tipo": body.objetivo}
        if body.horas_semana is not None:
            dias = body.dias if body.dias is not None else [i for i, m in enumerate(novo["disponibilidade"]) if m > 0]
            longo = novo.get("dia_longo")
            if body.dia_longo is None and longo not in dias:
                longo = 6 if 6 in dias else 5 if 5 in dias else (dias[-1] if dias else None)
            try:
                novo["disponibilidade"] = list(repartir_horas(body.horas_semana, dias, longo, cfg))
            except HorasInvalidas as e:
                raise HTTPException(422, str(e))
            novo["dia_longo"], novo["horas_semana"] = longo, body.horas_semana
        elif body.disponibilidade is not None:
            novo.pop("horas_semana", None)       # minutos dia a dia: deixa de haver total semanal escolhido
        try:
            validar(atleta_de_json(novo), hoje_utc(), cfg, anterior=atleta_de_json(reg.perfil))
        except PerfilInvalido as e:
            raise HTTPException(422, str(e))
        if body.ftp_modo is not None and body.ftp_modo not in ("automatico", "manual"):
            raise HTTPException(422, "ftp_modo: automatico ou manual")
        mudou_obj = body.objetivo is not None and body.objetivo != (reg.perfil.get("objetivo") or {}).get("tipo")
        reg.perfil = novo
        replanear(reg, s, "objetivo" if mudou_obj else "preferencias")
        s.commit()
        return {"ok": True}

    class MeusDados(BaseModel):
        """Dados do atleta editáveis no Perfil (D-096). Só muda o que vem no pedido."""
        peso_kg: float | None = None
        fc_max: int | None = None
        fc_repouso: int | None = None
        fc_limiar: int | None = None
        nivel: str | None = None
        disciplina: str | None = None
        outras_disciplinas: list[str] | None = None
        sexo: str | None = None
        data_nascimento: date | None = None
        equipamento: dict[str, bool] | None = None

    @app.put("/atletas/{aid}/dados", dependencies=[Depends(dono)])
    def meus_dados(aid: int, body: MeusDados, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        novo = dict(reg.perfil)
        lim = cfg.perfil
        for campo, (lo, hi) in (("fc_max", lim.fc_max_limites), ("fc_repouso", lim.fc_repouso_limites),
                                ("fc_limiar", lim.fc_limiar_limites)):
            v = getattr(body, campo)
            if v is not None:
                if not lo <= v <= hi:
                    raise HTTPException(422, f"{campo.replace('_', ' ')}: entre {lo} e {hi} bpm")
                novo[campo] = {"valor": float(v), "fonte": "atleta"}
        fcs = {k: (novo.get(k) or {}).get("valor") for k in ("fc_repouso", "fc_limiar", "fc_max")}
        if fcs["fc_limiar"] and fcs["fc_max"] and fcs["fc_limiar"] >= fcs["fc_max"]:
            raise HTTPException(422, "a FC de limiar tem de ser mais baixa do que a FC máxima")
        if fcs["fc_repouso"] and fcs["fc_limiar"] and fcs["fc_repouso"] >= fcs["fc_limiar"]:
            raise HTTPException(422, "a FC de repouso tem de ser mais baixa do que a FC de limiar")
        if body.nivel is not None and body.nivel not in get_args(Nivel):
            raise HTTPException(422, "nível inválido")
        if body.disciplina is not None and body.disciplina not in get_args(Disciplina):
            raise HTTPException(422, "disciplina inválida")
        if body.sexo is not None and body.sexo not in get_args(Sexo):
            raise HTTPException(422, "sexo inválido")
        if body.outras_disciplinas is not None:
            if any(x not in get_args(Disciplina) for x in body.outras_disciplinas):
                raise HTTPException(422, "disciplina inválida")
            principal = body.disciplina or novo.get("disciplina")
            novo["outras_disciplinas"] = list(dict.fromkeys(x for x in body.outras_disciplinas if x != principal))
        for campo in ("nivel", "disciplina", "sexo"):
            if getattr(body, campo) is not None:
                novo[campo] = getattr(body, campo)
        if body.data_nascimento is not None:
            novo["data_nascimento"] = body.data_nascimento.isoformat()
        if body.equipamento is not None:
            novo["equipamento"] = {**(novo.get("equipamento") or {}),
                                   **{k: v for k, v in body.equipamento.items() if k in ("potenciometro", "rolo_inteligente", "cinta_fc")}}
        if body.peso_kg is not None:
            novo["peso_kg"] = round(body.peso_kg, 1)
            novo["_peso_manual_em"] = hoje_utc().isoformat()
        try:
            validar(atleta_de_json(novo), hoje_utc(), cfg, anterior=atleta_de_json(reg.perfil))
        except PerfilInvalido as e:
            raise HTTPException(422, str(e))
        reg.perfil = novo
        replanear(reg, s, "dados")
        s.commit()
        return {"ok": True}

    # ---------- paragem: doença, lesão, pausa (D-106) ----------
    class NovaParagem(BaseModel):
        inicio: date
        fim: date
        motivo: str

    @app.put("/atletas/{aid}/paragem", dependencies=[Depends(dono)])
    def paragem(aid: int, body: NovaParagem, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        h, r = hoje_utc(), cfg.regresso
        if body.motivo not in ("doenca", "lesao", "pausa"):
            raise HTTPException(422, "motivo: doença, lesão ou pausa")
        if body.fim < body.inicio:
            raise HTTPException(422, "o último dia parado não pode ser antes do primeiro")
        if (body.fim - body.inicio).days + 1 > r.max_dias_paragem or body.inicio < h - timedelta(days=r.max_dias_paragem):
            raise HTTPException(422, f"no máximo {r.max_dias_paragem} dias")
        if body.fim > h + timedelta(days=30):
            raise HTTPException(422, "marca no máximo até 30 dias à frente; depois atualizas")
        reg.perfil = {**reg.perfil, "paragem": {"inicio": body.inicio.isoformat(), "fim": body.fim.isoformat(),
                                                "motivo": body.motivo}}
        s.execute(delete(DecisaoDB).where(DecisaoDB.atleta_id == aid, DecisaoDB.data >= h))
        replanear(reg, s, "paragem")
        s.commit()
        return {"regresso": estado_regresso(atleta_de_json(reg.perfil).paragem, h, cfg)}

    @app.delete("/atletas/{aid}/paragem", dependencies=[Depends(dono)])
    def apagar_paragem(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        reg.perfil = {**reg.perfil, "paragem": None}
        s.execute(delete(DecisaoDB).where(DecisaoDB.atleta_id == aid, DecisaoDB.data >= hoje_utc()))
        replanear(reg, s, "paragem_apagada")
        s.commit()
        return {"ok": True}

    # ---------- o atleta mexe no próprio plano (D-105) ----------
    class Mover(BaseModel):
        de: date
        para: date

    @app.post("/atletas/{aid}/plano/mover", dependencies=[Depends(dono)])
    def mover(aid: int, body: Mover, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        h = hoje_utc()
        if body.de < h or body.para < h:
            raise HTTPException(422, "só dá para mudar treinos de hoje em diante")
        atleta = atleta_de_json(reg.perfil)
        try:
            mover_treino(plano_de(reg, s), body.de, body.para, cfg, frozenset(atleta.dias_indisponiveis))
        except MudancaInvalida as e:
            raise HTTPException(422, str(e))
        antigas = [m for m in reg.perfil.get("_mudancas", []) if date.fromisoformat(max(m)) >= h]
        reg.perfil = {**reg.perfil, "_mudancas": antigas + [[body.de.isoformat(), body.para.isoformat()]]}
        s.execute(delete(DecisaoDB).where(DecisaoDB.atleta_id == aid, DecisaoDB.data.in_([body.de, body.para])))
        pendentes.add(aid)
        registar_mudancas(s, reg, "mover")
        s.commit()
        return {"ok": True, "mudancas": reg.perfil["_mudancas"]}

    @app.delete("/atletas/{aid}/plano/mover", dependencies=[Depends(dono)])
    def desfazer_mudancas(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        """Volta ao plano como o motor o fez (desfaz as mudanças de dia ainda por vir)."""
        reg = obter(s, aid)
        h = hoje_utc()
        reg.perfil = {**reg.perfil, "_mudancas": [m for m in reg.perfil.get("_mudancas", []) if date.fromisoformat(max(m)) < h]}
        pendentes.add(aid)
        registar_mudancas(s, reg, "mover")
        s.commit()
        return {"ok": True}

    class Indisponiveis(BaseModel):
        datas: list[date]

    @app.put("/atletas/{aid}/indisponiveis", dependencies=[Depends(dono)])
    def indisponiveis(aid: int, body: Indisponiveis, s: Session = Depends(bd)) -> dict[str, Any]:
        """Dias em que o atleta não pode treinar (férias, trabalho…): o motor reorganiza a semana (D-105)."""
        reg = obter(s, aid)
        h = hoje_utc()
        datas = sorted({d for d in body.datas if d >= h})
        if len(datas) > cfg.plano.max_dias_indisponiveis:
            raise HTTPException(422, f"no máximo {cfg.plano.max_dias_indisponiveis} dias marcados")
        reg.perfil = {**reg.perfil, "dias_indisponiveis": [d.isoformat() for d in datas]}
        s.execute(delete(DecisaoDB).where(DecisaoDB.atleta_id == aid, DecisaoDB.data >= h))
        pendentes.add(aid)
        registar_mudancas(s, reg, "indisponivel")
        s.commit()
        return {"datas": reg.perfil["dias_indisponiveis"]}

    @app.get("/atletas/{aid}/plano/historico", dependencies=[Depends(pago)])
    def historico_plano(aid: int, s: Session = Depends(bd)) -> list[dict[str, Any]]:
        """Porque é que o plano mudou? Os registos, do mais recente para o mais antigo (D-115)."""
        return list(reversed(obter(s, aid).perfil.get("_historico_plano", [])))

    class NovaProva(BaseModel):
        nome: str
        prioridade: str
        data: date | None = None
        duracao_h: float | None = None
        etapas: list[dict[str, Any]] = []
        disciplina: str | None = None          # tipo de prova (D-104)

    @app.post("/atletas/{aid}/provas", status_code=201, dependencies=[Depends(dono)])
    def nova_prova(aid: int, body: NovaProva, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        if body.disciplina is not None and body.disciplina not in get_args(Disciplina):
            raise HTTPException(422, "tipo de prova inválido")
        p = body.model_dump(mode="json")
        if p["etapas"]:
            p["etapas"] = sorted(p["etapas"], key=lambda e: e["data"])
            p["data"] = p["etapas"][0]["data"]
        if not p.get("data"):
            raise HTTPException(422, "a prova precisa de data (ou de etapas)")
        novo = {**reg.perfil, "provas": reg.perfil.get("provas", []) + [p]}
        try:
            validar(atleta_de_json(novo), hoje_utc(), cfg, anterior=atleta_de_json(reg.perfil))
        except PerfilInvalido as e:
            raise HTTPException(422, str(e))
        reg.perfil = novo
        replanear(reg, s, "prova_nova")
        s.commit()
        return {"provas": novo["provas"]}

    @app.delete("/atletas/{aid}/provas", dependencies=[Depends(dono)])
    def apagar_prova(aid: int, nome: str, data: date, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        provas = reg.perfil.get("provas", [])
        ficam = [p for p in provas if not (p["nome"] == nome and p["data"] == data.isoformat())]
        if len(ficam) == len(provas):
            raise HTTPException(404, "prova não encontrada")
        reg.perfil = {**reg.perfil, "provas": ficam}
        replanear(reg, s, "prova_apagada")
        s.commit()
        return {"provas": ficam}

    # ------------------------------------------------------------ dia de prova (D-113)
    def dias_de_prova(atleta: Atleta) -> list[tuple[Any, Any, int, int]]:
        """(prova, etapa, n, total) para cada dia de prova do atleta, por data."""
        out = []
        for p in calendario_provas(atleta):
            ds = p.dias()
            out += [(p, e, i + 1, len(ds)) for i, e in enumerate(ds)]
        return sorted(out, key=lambda x: x[1].data)

    def disciplina_do_dia(atleta: Atleta, p: Any, e: Any) -> str:
        desc = (e.descricao or "").lower()
        if "crono" in desc or "escalada" in desc:
            return "cronoescalada"
        if "cr " in f"{desc} " or "contra" in desc:
            return "contrarrelogio"
        return p.disciplina or atleta.disciplina

    def ftp_para_prova(atleta: Atleta, d: date) -> float | None:
        return ftp_em_vigor(atleta, d) if atleta.equipamento.potenciometro else None

    def guia_json(atleta: Atleta, p: Any, e: Any, d: date) -> dict[str, Any]:
        horas = e.duracao_h or p.duracao_h or cfg.provas.duracao_por_defeito_h
        g = guia_prova(disciplina_do_dia(atleta, p, e), horas, ftp=ftp_para_prova(atleta, d), peso_kg=atleta.peso_kg, cfg=cfg)
        return asdict(g)

    def prova_json(reg: AtletaDB, d: date) -> dict[str, Any] | None:
        atleta = completar(atleta_de_json(reg.perfil), d, cfg)
        seg = next(((p, e, n, t) for p, e, n, t in dias_de_prova(atleta)
                    if 0 <= (e.data - d).days <= cfg.dia_prova.dias_antes_mostrar), None)
        if seg is None:
            return None
        p, e, n, t = seg
        licao = next((b["licao"] for b in reversed(reg.perfil.get("_balancos", [])) if b.get("licao")), None)
        return {"nome": p.nome, "prioridade": p.prioridade, "data": e.data.isoformat(), "dias": (e.data - d).days,
                "etapa": n, "etapas": t, "descricao": e.descricao, "disciplina": disciplina_do_dia(atleta, p, e),
                "duracao_estimada": (e.duracao_h or p.duracao_h) is None, "guia": guia_json(atleta, p, e, e.data),
                "licao_anterior": licao}

    def volta_da_prova(s: Session, aid: int, d: date) -> dict[str, Any] | None:
        """A volta mais longa desse dia, com a potência média de cada metade (para o ritmo)."""
        vs = [a for a in atividades(s, aid) if a.data == d]
        if not vs:
            return None
        a = max(vs, key=lambda x: x.duracao_s)
        r = a.resumo
        m1 = m2 = None
        if r.get("tem_potencia") and a.ficheiro:
            try:
                import numpy as np
                pot = np.nan_to_num(ler_bytes(a.ficheiro, cfg.qualidade.pausa_minima_s).potencia, nan=0.0)
                meio = len(pot) // 2
                if meio:
                    m1, m2 = float(pot[:meio].mean()), float(pot[meio:].mean())
            except ErroFIT:
                pass
        return {"minutos": round(a.duracao_s / 60), "potencia_media": r.get("potencia_media"),
                "np": r.get("potencia_ponderada"), "metade1": m1, "metade2": m2}

    def balanco_pendente(s: Session, reg: AtletaDB, d: date) -> dict[str, Any] | None:
        atleta = completar(atleta_de_json(reg.perfil), d, cfg)
        feitos = {(b["nome"], b["data"]) for b in reg.perfil.get("_balancos", [])}
        for p, e, n, t in reversed(dias_de_prova(atleta)):
            if 0 <= (d - e.data).days <= cfg.dia_prova.dias_balanco and (p.nome, e.data.isoformat()) not in feitos:
                v = volta_da_prova(s, reg.id, e.data)
                if e.data == d and v is None:
                    return None          # hoje ainda não há volta: pergunta-se depois
                return {"nome": p.nome, "data": e.data.isoformat(), "etapa": n, "etapas": t, "volta": v,
                        "problemas": cfg.dia_prova.problemas}
        return None

    class DuracaoProva(BaseModel):
        nome: str
        data: date
        duracao_h: float = Field(gt=0, le=24)

    @app.put("/atletas/{aid}/provas/duracao", dependencies=[Depends(dono)])
    def duracao_prova(aid: int, body: DuracaoProva, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        provas = [dict(p) for p in reg.perfil.get("provas", [])]
        alvo = next((p for p in provas if p["nome"] == body.nome and p["data"] == body.data.isoformat()), None)
        if alvo is None:
            raise HTTPException(404, "prova não encontrada")
        alvo["duracao_h"] = body.duracao_h
        reg.perfil = {**reg.perfil, "provas": provas}
        replanear(reg, s, "prova_duracao")
        s.commit()
        return {"ok": True}

    class BalancoProva(BaseModel):
        nome: str
        data: date
        sensacao: int = Field(ge=1, le=5)
        problemas: list[str] = []

    @app.post("/atletas/{aid}/provas/balanco", dependencies=[Depends(dono)])
    def balanco_prova(aid: int, body: BalancoProva, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        atleta = completar(atleta_de_json(reg.perfil), body.data, cfg)
        dia = next(((p, e) for p, e, _, _ in dias_de_prova(atleta) if p.nome == body.nome and e.data == body.data), None)
        if dia is None:
            raise HTTPException(404, "prova não encontrada")
        if set(body.problemas) - set(cfg.dia_prova.problemas):
            raise HTTPException(422, "problema desconhecido")
        p, e = dia
        disc = disciplina_do_dia(atleta, p, e)
        g = guia_json(atleta, p, e, e.data)
        v = volta_da_prova(s, aid, e.data) or {}
        b = balanco(disciplina=disc, alvo=g["ritmo"]["alvo"], potencia_media=v.get("potencia_media"), np=v.get("np"),
                    metade1=v.get("metade1"), metade2=v.get("metade2"), sensacao=body.sensacao, problemas=body.problemas,
                    cfg=cfg)
        reg_b = {"nome": body.nome, "data": body.data.isoformat(), "disciplina": disc, "sensacao": body.sensacao,
                 "problemas": body.problemas, "pacing": b.pacing, "frases": list(b.frases), "licao": b.licao}
        outros = [x for x in reg.perfil.get("_balancos", []) if (x["nome"], x["data"]) != (body.nome, body.data.isoformat())]
        reg.perfil = {**reg.perfil, "_balancos": (outros + [reg_b])[-cfg.dia_prova.dias_antes_mostrar * 10:]}
        s.commit()
        return reg_b

    class NovoFTP(BaseModel):
        valor: float
        data: date | None = None
        confirmar: bool = False      # a app pede confirmação quando está longe do eFTP

    @app.put("/atletas/{aid}/ftp", dependencies=[Depends(dono)])
    def ftp_manual(aid: int, body: NovoFTP, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        atleta = atleta_de_json(reg.perfil)
        d = body.data or hoje_utc()
        try:
            novo, avisos = definir_ftp_manual(atleta, body.valor, d, cfg, eftp=eftp(s, aid, atleta, d))
        except FTPInvalido as e:
            raise HTTPException(422, str(e))
        if avisos and not body.confirmar:
            return {"guardado": False, "avisos": list(avisos)}
        reg.perfil = {**atleta_para_json(novo),
                      **{k: v for k, v in reg.perfil.items() if k.startswith("_") or k == "horas_semana"}}
        s.commit()
        return {"guardado": True, "avisos": list(avisos), "ftp": body.valor, "desde": d.isoformat()}

    # ------------------------------------------------------------ progresso (D-089)

    @app.get("/atletas/{aid}/progresso", dependencies=[Depends(pago)])
    def progresso(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        """O que o atleta fez: forma real, semanas, curva de potência, recordes, zonas e bem-estar (só agregação)."""
        reg = obter(s, aid)
        atleta = completar(atleta_de_json(reg.perfil), hoje_utc(), cfg)
        h, pr = hoje_utc(), cfg.progresso
        lista = atividades(s, aid)
        voltas = [Volta(a.data, a.duracao_s, a.carga, tuple((int(d), float(p)) for d, p in a.resumo.get("esforcos", [])),
                        a.resumo.get("tempo_zonas_potencia")) for a in lista]
        # forma real, com o mesmo ponto de partida do Intervals que o motor usa (D-075)
        cargas: dict[date, float] = {}
        for a in lista:
            cargas[a.data] = cargas.get(a.data, 0.0) + (a.carga or 0.0)
        outras: dict[date, float] = {}       # corrida e ginásio: só na Fadiga, como no motor (D-119)
        for o in s.scalars(select(OutraAtividadeDB).where(OutraAtividadeDB.atleta_id == aid)):
            outras[o.data] = outras.get(o.data, 0.0) + o.carga
        todos = set(cargas) | set(outras)
        lig = s.get(LigacaoIntervalsDB, aid)
        dias: list[Any] = []
        if lig and lig.forma_dia and lig.forma_dia < h and (not todos or lig.forma_dia < min(todos)):
            dias = serie_forma(cargas, cfg.carga_forma, inicio=lig.forma_dia + timedelta(days=1), fim=h,
                               condicao_inicial=lig.forma_condicao or 0.0, fadiga_inicial=lig.forma_fadiga or 0.0,
                               cargas_so_fadiga=outras)
        elif todos and min(todos) <= h:
            dias = serie_forma(cargas, cfg.carga_forma, inicio=min(todos), fim=h, cargas_so_fadiga=outras)
        # D-121: incerteza da Condição, herdada das cargas aproximadas (FTP estimado/antigo, FC, sensação)
        inc = incerteza_condicao_pct([(a.data, a.carga or 0.0, incerteza_pct(motivo_carga(a, atleta), cfg))
                                      for a in lista if a.data > h - timedelta(days=120)], h, cfg)
        dias = [x for x in dias if x.data > h - timedelta(days=pr.dias_forma)]

        def dia_json(x: Any) -> dict[str, Any]:
            # os três valores no mesmo momento (fim do dia, com as voltas já feitas), para baterem certo no ecrã
            fr = round(x.condicao, 1) - round(x.fadiga, 1)     # dos valores arredondados: a conta bate certo à vista
            pct = fr / x.condicao * 100 if x.condicao >= cfg.carga_forma.condicao_minima_para_pct else None
            return {"data": x.data.isoformat(), "carga": round(x.carga, 1), "condicao": round(x.condicao, 1),
                    "fadiga": round(x.fadiga, 1), "frescura": round(fr, 1),
                    "frescura_pct": None if pct is None else round(pct, 1), "faixa": faixa_frescura(pct, cfg.carga_forma)}
        bem = {b.data: b.dados for b in s.scalars(select(BemEstarDB).where(
            BemEstarDB.atleta_id == aid, BemEstarDB.data > h - timedelta(days=pr.dias_bem_estar)))}
        z = zonas(voltas, h, pr.dias_zonas, cfg.seiler.potencia_ultima_zona)
        seg = h - timedelta(days=h.weekday())
        sem_c = semanas_cumprimento(dias_avaliaveis(s, aid, reg, seg - timedelta(days=7 * (pr.semanas_cumprimento - 1)), h),
                                    h, pr.semanas_cumprimento, cfg)
        return {
            "hoje": h.isoformat(), "peso_kg": atleta.peso_kg,
            "ftp": atleta.ftp.valor if atleta.ftp else None, "eftp": (e_ := eftp(s, aid, atleta, h)),
            "eftp_faixa": [round(e_ * (1 - cfg.eftp.faixa_pct / 100)), round(e_ * (1 + cfg.eftp.faixa_pct / 100))] if e_ else None,
            "incerteza_condicao_pct": inc if inc >= cfg.incerteza.mostrar_acima_pct else None,
            "forma": {"agora": dia_json(dias[-1]) if dias else None, "dias": [dia_json(x) for x in dias]},
            "semanas": [{"inicio": x.inicio.isoformat(), "horas": x.horas, "carga": x.carga, "voltas": x.voltas}
                        for x in semanas(voltas, h, pr.semanas)],
            "curva": [{"duracao_s": c.duracao_s, "atual": c.atual, "anterior": c.anterior}
                      for c in curva(voltas, h, pr.janela_curva_dias, pr.duracoes_curva_s)],
            "janela_curva_dias": pr.janela_curva_dias,
            "limites_cumprimento": [round(cfg.cumprimento.aquem_abaixo_de * 100), round(cfg.cumprimento.acima_de * 100)],
            "cumprimento_semanas": [{"inicio": x.inicio.isoformat(), "feita": x.feita, "planeada": x.planeada,
                                     "pct": x.resumo.pct, "cumpridos": x.resumo.cumpridos, "aquem": x.resumo.aquem,
                                     "acima": x.resumo.acima, "falhados": x.resumo.falhados,
                                     "no_descanso": x.resumo.no_descanso} for x in sem_c],
            "recordes": [{"duracao_s": r.duracao_s, "potencia": r.potencia, "anterior": r.anterior, "data": r.data.isoformat()}
                         for r in recordes(voltas, h, pr.dias_recordes, pr.duracoes_curva_s)],
            "dias_recordes": pr.dias_recordes,
            "zonas": {"segundos": list(z.segundos), "baixa_s": z.baixa_s, "limiar_s": z.limiar_s, "alta_s": z.alta_s,
                      "voltas": z.voltas, "dias": pr.dias_zonas},
            "bem_estar": {k: {"media_7d": t.media_7d, "media_28d": t.media_28d,
                              "serie": [[d.isoformat(), x] for d, x in t.serie]} for k, t in tendencias(bem, h, pr.dias_bem_estar).items()},
        }

    # ------------------------------------------------------------ resumo mensal (D-111)
    def meses_disponiveis(h: date) -> list[str]:
        out, d = [], h.replace(day=1)
        for _ in range(cfg.resumo_mensal.meses):
            out.append(d.strftime("%Y-%m"))
            d = (d - timedelta(days=1)).replace(day=1)
        return out

    @app.get("/atletas/{aid}/resumo-mensal", dependencies=[Depends(pago)])
    def resumo_mensal(aid: int, mes: str | None = Query(None, pattern=r"^\d{4}-\d{2}$"),
                      s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        h = hoje_utc()
        meses = meses_disponiveis(h)
        mes = mes or meses[1]
        if mes not in meses:
            raise HTTPException(422, f"só os últimos {cfg.resumo_mensal.meses} meses")
        ini, fim = limites_mes(mes)
        ate = min(fim, h)
        atleta = completar(atleta_de_json(reg.perfil), h, cfg)
        lista = atividades(s, aid)
        voltas = [Volta(a.data, a.duracao_s, a.carga, tuple((int(d), float(p)) for d, p in a.resumo.get("esforcos", [])),
                        a.resumo.get("tempo_zonas_potencia")) for a in lista]
        e0 = estimar_ate(s, aid, atleta, ini - timedelta(days=1)).historico
        e1 = estimar_ate(s, aid, atleta, ate).historico
        dias = dias_avaliaveis(s, aid, reg, ini, ate if ate < h else h - timedelta(days=1)) if ate >= ini else {}
        cump = resumir_dias(list(dias.values()), cfg) if dias else None
        sessoes: dict[str, int] = {}
        for x in s.scalars(select(SessaoAvaliadaDB).where(SessaoAvaliadaDB.atleta_id == aid, SessaoAvaliadaDB.data >= ini,
                                                          SessaoAvaliadaDB.data <= ate)):
            sessoes[x.resultado] = sessoes.get(x.resultado, 0) + 1
        r = resumo_mes(voltas, mes, hoje=h, eftp_inicio=round(e0.ftp) if e0 else None,
                       eftp_fim=round(e1.ftp) if e1 else None, cumprimento=cump, sessoes=sessoes, cfg=cfg)
        projecao = None
        prox = min((p for p in atleta.provas if p.data > h), key=lambda p: (p.prioridade != "A", p.data), default=None)
        if prox is not None and atleta.equipamento.potenciometro and mes in meses[:2]:
            antes = estimar_ate(s, aid, atleta, h - timedelta(weeks=cfg.resumo_mensal.semanas_tendencia)).historico
            agora = estimar_ate(s, aid, atleta, h).historico
            v = projetar_ftp(antes.ftp if antes else None, agora.ftp if agora else None, h, prox.data, cfg)
            if v is not None:
                projecao = {"prova": prox.nome, "data": prox.data.isoformat(), "ftp": v, "ftp_agora": round(agora.ftp)}
        return {"mes": mes, "nome": nome_mes(mes), "em_curso": r.em_curso, "meses": meses,
                "voltas": r.voltas, "horas": r.horas, "carga": round(r.carga), "dias_treino": r.dias_treino,
                "anterior": {"voltas": r.anterior_voltas, "horas": r.anterior_horas, "carga": round(r.anterior_carga)},
                "recordes": [{"duracao_s": x.duracao_s, "potencia": round(x.potencia), "anterior": round(x.anterior),
                              "data": x.data.isoformat()} for x in r.recordes],
                "eftp_inicio": r.eftp_inicio, "eftp_fim": r.eftp_fim,
                "cumprimento": None if cump is None else {"pct": cump.pct, "cumpridos": cump.cumpridos, "aquem": cump.aquem,
                                                          "acima": cump.acima, "falhados": cump.falhados},
                "sessoes": r.sessoes, "destaques": list(r.destaques), "projecao": projecao}

    # ------------------------------------------------------------ plano e semana

    ROT_TIPO_PT = {"tempo": "tempo", "sweetspot": "sweet spot", "limiar": "limiar", "vo2max": "VO2máx",
                   "anaerobio": "anaeróbio", "forca": "força", "resistencia": "resistência"}

    def notas_para_atleta(notas: Any) -> list[str]:
        """As notas do motor são técnicas (para o treinador e os testes); o atleta lê-as em frases simples."""
        out: list[str] = []
        for n in notas:
            if m := re.match(r"só (\d+) de (\d+) sessões-chave", n):
                txt = (f"Esta semana só cabe {m[1]} dos {m[2]} treinos de qualidade, pelos dias que tens livres." if m[1] == "1"
                       else f"Esta semana só cabem {m[1]} dos {m[2]} treinos de qualidade, pelos dias que tens livres.")
            elif n.startswith("carga limitada pela disponibilidade"):
                txt = "Com o tempo que tens, a carga fica um pouco abaixo do ideal. Mais horas no Perfil dão mais margem."
            elif n == "mini-afinação para prova B":
                txt = "Semana um pouco mais leve, para chegares fresco à prova B."
            elif n.startswith("regresso depois da paragem"):
                txt = "Regresso depois da paragem: semana mais leve."
            elif n.startswith("bloco de estímulo: "):
                txt = f"Bloco de novo estímulo: mais {ROT_TIPO_PT.get(n.split(': ', 1)[1], n.split(': ', 1)[1])}."
            elif m := re.match(r"(\d+) dia\(s\) de descanso mínimo", n):
                txt = f"Pelo menos {m[1]} {'dia' if m[1] == '1' else 'dias'} de descanso nesta semana."
            elif n == "sem dias disponíveis":
                txt = "Não tens dias livres nesta semana."
            elif "nenhum treino" in n and "cabe em" in n:
                txt = "Num dos dias o treino de qualidade não cabe no tempo que tens; fica um treino de resistência."
            elif n.startswith("rampa acima do limite por causa da prova "):
                txt = f"A carga sobe um pouco mais do que o costume por causa da prova {n.rsplit('prova ', 1)[1]}."
            elif n.startswith("ATENÇÃO: rampa"):
                txt = "A carga sobe mais depressa do que o ideal nesta semana."
            elif n == "rampa: sessão-chave aliviada":
                txt = "Um treino de qualidade ficou mais leve, para a carga não subir depressa demais."
            elif n == "rampa: resistência encurtada":
                txt = "Um treino de resistência ficou mais curto, para a carga não subir depressa demais."
            elif n.startswith("verificar prontidão"):
                txt = "Depois da prova A, a carga só volta a subir quando estiveres recuperado."
            else:
                continue                      # nota só para o treinador
            if txt not in out:
                out.append(txt)
        return out

    @app.get("/atletas/{aid}/plano", dependencies=[Depends(pago)])
    def plano(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        registar_mudancas(s, reg, "automatico")      # apanha mudanças que não passaram por nenhum dos outros sítios
        s.commit()
        p = plano_de(reg, s)
        atleta = completar(atleta_de_json(reg.perfil), hoje_utc(), cfg)
        por_dia: dict[date, list[AtividadeDB]] = {}
        for a in atividades(s, aid):
            if a.data >= p.inicio - timedelta(days=p.inicio.weekday()):
                por_dia.setdefault(a.data, []).append(a)
        agenda = {t.data: t for t in p.treinos()}
        feitas = {d.isoformat(): [feita_json(a, atleta_de_json(reg.perfil)) for a in xs] for d, xs in por_dia.items()}
        # antes do plano existir não havia nada proposto: sem "era dia de descanso" nesses dias
        decididos = set(s.scalars(select(DecisaoDB.data).where(DecisaoDB.atleta_id == aid, DecisaoDB.data < p.inicio)))
        cumprimento = {d.isoformat(): cumprimento_json(xs, carga_proposta(s, aid, d, agenda.get(d)))
                       for d, xs in por_dia.items() if d >= p.inicio or d in decididos}
        return {"inicio": p.inicio.isoformat(), "fim": p.fim.isoformat(), "nivel_regras": p.nivel_regras,
                "registo": list(p.registo),
                "semanas": [{"numero": x.numero, "inicio": x.inicio.isoformat(), "fase": x.fase,
                             "carga_alvo": round(x.carga_alvo), "carga_planeada": round(x.carga_planeada),
                             "condicao_fim": round(x.condicao_fim, 1), "notas": list(x.notas),
                             "notas_atleta": notas_para_atleta(x.notas),
                             "verificar_prontidao": x.verificar_prontidao,
                             "treinos": [tp_json(t, atleta) for t in x.treinos]} for x in p.semanas],
                "feitas": feitas, "cumprimento": cumprimento,
                "indisponiveis": [d for d in reg.perfil.get("dias_indisponiveis", []) if d >= hoje_utc().isoformat()],
                "mudou": ultima_mudanca(reg),
                "forca": {d.isoformat(): {"bloco": b, "nome": cfg.forca.blocos[b].nome, "minutos": cfg.forca.blocos[b].minutos}
                          for d, b in dias_forca(reg, p).items()},
                "mudancas": [m for m in reg.perfil.get("_mudancas", []) if max(m) >= hoje_utc().isoformat()]}

    # ------------------------------------------------------------ manhã (bem-estar) e hoje (decisão)

    class Manha(BaseModel):
        data: date | None = None
        sono_h: float | None = None
        rmssd: float | None = None
        fonte_vfc: str = "manual"
        fc_repouso: float | None = None
        cansaco: int | None = Field(None, ge=1, le=5)
        dores: int | None = Field(None, ge=1, le=5)
        stress: int | None = Field(None, ge=1, le=5)
        humor: int | None = Field(None, ge=1, le=5)
        doenca: bool = False
        febre: bool = False
        melhorou: bool = False
        alarmes: list[str] = []

    @app.post("/atletas/{aid}/manha", status_code=201, dependencies=[Depends(dono)])
    def manha(aid: int, body: Manha, s: Session = Depends(bd)) -> dict[str, Any]:
        pendentes.add(aid)       # o questionário pode mudar o treino de hoje
        obter(s, aid)
        d = body.data or hoje_utc()
        reg_b = s.scalars(select(BemEstarDB).where(BemEstarDB.atleta_id == aid, BemEstarDB.data == d)).first()
        dados = dict(reg_b.dados) if reg_b else {}
        origem = dict(dados.get("origem", {}))
        novo = body.model_dump(mode="json", exclude={"data"})
        for k in ("sono_h", "rmssd", "fc_repouso"):       # medições: o que o atleta escreve prevalece (D-076)
            v = novo.pop(k)
            if v is not None:
                dados[k] = v
                origem.pop(k, None)
        fonte = novo.pop("fonte_vfc")
        if body.rmssd is not None:
            dados["fonte_vfc"] = fonte
        dados.update(novo)                                  # questionário
        for k in ("cansaco", "dores", "stress", "humor"):   # respondido na Wattwise: a sincronização já não lhe mexe
            if novo.get(k) is not None:
                origem.pop(k, None)
        if origem:
            dados["origem"] = origem
        else:
            dados.pop("origem", None)
        if reg_b:
            reg_b.dados = dados
        else:
            s.add(BemEstarDB(atleta_id=aid, data=d, dados=dados))
        if body.fc_repouso is not None:
            s.flush()
            atualizar_fc_observada(s, obter(s, aid))   # a FC de repouso estimada dá lugar à medida logo (D-121)
        s.commit()
        return {"ok": True, "alarme": bool(set(body.alarmes) & set(cfg.motor.alarmes))}

    finais: dict[tuple[int, date], TreinoPlaneado | None] = {}   # último treino decidido pelo motor, por atleta e dia

    def decidir_dia(s: Session, aid: int, d: date) -> dict[str, Any]:
        reg = obter(s, aid)
        atleta = completar(atleta_de_json(reg.perfil), d, cfg)
        p = plano_de(reg, s)
        agenda = {t.data: t for t in p.treinos()}
        seg = d - timedelta(days=d.weekday())
        feitos = {a.data: Feito(a.data, a.carga or 0.0, a.resumo.get("intensidade"))
                  for a in atividades(s, aid) if seg <= a.data < d}
        semana = [t for t in agenda.values() if seg <= t.data < seg + timedelta(days=7)]
        reorg = reorganizar_semana(semana, feitos, d, lib, cfg)
        tp = {t.data: t for t in reorg.treinos}.get(d)

        bem = {b.data: b.dados for b in s.scalars(select(BemEstarDB).where(BemEstarDB.atleta_id == aid,
                                                                           BemEstarDB.data <= d))}
        meds = [MedicaoVFC(x, v.get("fonte_vfc", "manual"), "rmssd", v["rmssd"]) for x, v in bem.items() if v.get("rmssd")]
        lb_vfc = vfc(meds, d, d, cfg.recuperacao)[0] if meds else None
        fcr, _ = serie_fc_noturna(bem, d, cfg.recuperacao.fcr_janela_escolha_dias)   # FC do sono só substitui (D-090)
        est_fcr = fc_repouso(fcr, d, d, cfg.recuperacao)[0] if fcr else None
        v = bem.get(d)
        q = None
        if v is not None:
            q = Questionario(v.get("cansaco"), v.get("dores"), v.get("stress"), v.get("humor"), v.get("doenca", False),
                             v.get("febre", False), v.get("melhorou", False), frozenset(v.get("alarmes", [])))
        # doença ativa: o último dia com "doença" sem "melhorou" depois
        doente_desde = None
        for x in sorted(bem):
            if bem[x].get("doenca"):
                doente_desde = doente_desde or x
            elif bem[x].get("melhorou"):
                doente_desde = None
        ctl, atl, cond_dia = forma_ate(s, aid, d)
        pct = ((ctl - atl) / ctl * 100) if ctl >= cfg.carga_forma.condicao_minima_para_pct else None
        noites = {x: float(b["sono_h"]) for x, b in bem.items() if b.get("sono_h")}
        habitual = sono_habitual(noites, d, cfg)
        seguidas = 0
        if habitual is not None:        # D-121: noites seguidas (com hoje) um pouco abaixo do habitual
            x = d
            while x in noites and noites[x] <= habitual - cfg.sono.abaixo_habitual_seguidas_h:
                seguidas += 1
                x -= timedelta(days=1)
        sinais = SinaisDia(d, lb_vfc, est_fcr, v.get("sono_h") if v else None, q, pct, frescura=ctl - atl, condicao=ctl,
                           sono_qualidade=v.get("sono_qualidade") if v else None,
                           sono_habitual_h=habitual, noites_abaixo_seguidas=seguidas)
        orig = (v or {}).get("origem", {})
        sens = {k: v.get(k) for k in ("cansaco", "dores", "stress", "humor")} if v else {}
        prontidao = {
            "sono": {"horas": v.get("sono_h") if v else None, "qualidade": v.get("sono_qualidade") if v else None,
                     "fonte": "intervals" if orig.get("sono_h") == "intervals" else ("atleta" if v and v.get("sono_h") else None)},
            "vfc": None if lb_vfc is None else {"ms": round(lb_vfc.em_ms(lb_vfc.media7) or 0, 1) if lb_vfc.media7 is not None else None,
                                                 "estado": lb_vfc.estado,
                                                 "fonte": "intervals" if orig.get("rmssd") == "intervals" else "atleta"},
            "fc_repouso": None if est_fcr is None else {"bpm": round(est_fcr.linha_base.media7, 1)
                                                        if est_fcr.linha_base.media7 is not None else None,
                                                        "estado": est_fcr.linha_base.estado,
                                                        "fonte": "intervals" if orig.get("fc_repouso") == "intervals" else "atleta"},
            "sensacoes": None if not any(x is not None for x in sens.values()) else {
                **sens, "fonte": "intervals" if all(orig.get(k) == "intervals" for k, x in sens.items() if x is not None)
                else "atleta"},
        }
        pront, _ = avaliar(sinais, EstadoAtleta(doente_desde if d != doente_desde else None), cfg)
        semana_verif = {sx.inicio + timedelta(days=k) for sx in p.semanas if sx.verificar_prontidao for k in range(7)}
        dec = decidir(tp, pront, lib, cfg, verificar_prontidao=d in semana_verif)
        rampa = cfg.plano.rampa_condicao_semana[nivel_regras(atleta, d, cfg)]
        dec = guarda_rampa(dec, ctl, cond_dia.get(d - timedelta(days=7), 0.0), rampa, lib, cfg)
        registo = dec.registo()
        finais[(aid, d)] = dec.treino_final
        proposto = tp_json(dec.treino_final, atleta)
        treino, trocado, aviso_troca = proposto, False, None
        troca = s.scalars(select(TrocaDB).where(TrocaDB.atleta_id == aid, TrocaDB.data == d)).first()
        if troca is not None:
            escolhido = lib.get(troca.treino_id)
            motivo = troca_proibida(dec.estado, escolhido) if escolhido else "treino já não existe"
            if motivo:
                aviso_troca = f"A tua troca para hoje foi anulada: {motivo}"
            else:
                treino, trocado = escolha_json(escolhido, d, atleta), True
                registo = {**registo, "troca_atleta": {"treino_id": escolhido.id, "tipo": escolhido.tipo,
                                                       "minutos": round(escolhido.minutos)}}
        s.execute(delete(DecisaoDB).where(DecisaoDB.atleta_id == aid, DecisaoDB.data == d))
        s.add(DecisaoDB(atleta_id=aid, data=d, registo=registo))
        s.commit()
        do_dia = [a for a in atividades(s, aid) if a.data == d]
        return {"data": d.isoformat(), "estado": dec.estado, "explicacao": explicar(dec.registo()),
                "procurar_medico": dec.procurar_medico, "sinais": registo["sinais"],
                "dados_em_falta": registo["dados_em_falta"], "regras": registo["regras"],
                "treino_original": tp_json(dec.treino_original, atleta), "treino": treino,
                "treino_proposto": proposto, "trocado": trocado, "aviso_troca": aviso_troca,
                "frescura_pct": round(pct, 1) if pct is not None else None, "condicao": round(ctl, 1),
                "frescura": round(ctl - atl, 1),
                "feitas": [feita_json(a, atleta) for a in do_dia],
                "cumprimento": cumprimento_json(do_dia, carga_proposta(s, aid, d, None)),
                "avaliacao": avaliacao_json(s, aid, d), "evento": evento_do_dia(s, aid, d),
                "prontidao": prontidao,
                "regresso": estado_regresso(atleta.paragem, d, cfg), "proposta_ftp": proposta_ftp_json(reg),
                "aviso_ftp": aviso_ftp_json(reg), "aviso_fc": aviso_fc_json(reg), "estimulo": estimulo_json(reg),
                "prova": prova_json(reg, d), "balanco_prova": balanco_pendente(s, reg, d),
                **forca_do_dia(reg, p, d, dec.estado, treino is not None and (treino.get("papel") not in ("descanso", None)))}

    # ---------- galeria e troca do treino do dia (D-081) ----------
    LEVES = ("recuperacao", "resistencia")

    def troca_proibida(estado: str, t: Treino) -> str | None:
        """O motor manda: em dia de não treinar não há troca; em dia de recuperar, só treinos leves."""
        if estado == "bloqueado":
            return "hoje a indicação é não treinar"
        if estado == "vermelho" and t.tipo not in LEVES:
            return "hoje é dia de recuperar: escolhe um treino de recuperação ou de resistência"
        return None

    def escolha_json(t: Treino, d: date, atleta: Atleta) -> dict[str, Any]:
        return {"data": d.isoformat(), "papel": "escolha_atleta", "alta_intensidade": t.tipo not in LEVES + ("tempo",),
                "prioridade": None, "escolhido": True, "opcoes": [treino_json(t, atleta)]}

    dificuldades = {k: dificuldade_objetiva(t.passos, t.tipo) for k, t in lib.items()}
    guias = {k: guiar(t, ftp=None, fc_limiar=None, potencia=True, cfg=cfg) for k, t in lib.items()}   # galeria: em % do FTP

    @app.get("/treinos")
    def galeria(tipo: str | None = None, ambiente: str | None = Query(None, pattern="^(indoor|outdoor)$"),
                minutos_max: int | None = Query(None, ge=10), conta: ContaDB = Depends(conta_paga)) -> list[dict[str, Any]]:
        """Toda a biblioteca, sem alvos em watts (dependem do atleta: ver /atletas/{id}/treinos/{tid})."""
        out = []
        for t in sorted(lib.values(), key=lambda x: (x.tipo, x.minutos, x.nome)):
            if (tipo and t.tipo != tipo) or (ambiente and t.ambiente != ambiente) or (minutos_max and t.minutos > minutos_max):
                continue
            out.append({"id": t.id, "nome": t.nome, "subtitulo": t.subtitulo, "tipo": t.tipo, "ambiente": t.ambiente,
                        "minutos": round(t.minutos), "carga": round(t.carga), "dificuldade": dificuldades[t.id],
                        "descricao": t.descricao, "guia": guias[t.id], "disciplinas": list(t.disciplinas),
                        "passos": [{"segundos": p.segundos, "pct_min": p.pct_min, "pct_max": p.pct_max} for p in t.passos]})
        return out

    @app.get("/atletas/{aid}/treinos/{tid}", dependencies=[Depends(pago)])
    def treino_do_atleta(aid: int, tid: str, s: Session = Depends(bd)) -> dict[str, Any]:
        t = lib.get(tid)
        if t is None:
            raise HTTPException(404, "treino não encontrado")
        atleta = completar(atleta_de_json(obter(s, aid).perfil), hoje_utc(), cfg)
        return {**treino_json(t, atleta), "dificuldade": dificuldades[tid]}

    class Troca(BaseModel):
        treino_id: str
        data: date | None = None

    @app.post("/atletas/{aid}/hoje/trocar", dependencies=[Depends(pago)])
    def trocar_treino(aid: int, body: Troca, s: Session = Depends(bd)) -> dict[str, Any]:
        d = body.data or hoje_utc()
        if d < hoje_utc():
            raise HTTPException(422, "só se pode trocar o treino de hoje ou de dias seguintes")
        t = lib.get(body.treino_id)
        if t is None:
            raise HTTPException(404, "treino não encontrado")
        estado = decidir_dia(s, aid, d)["estado"]
        motivo = troca_proibida(estado, t)
        if motivo:
            raise HTTPException(409, motivo)
        s.execute(delete(TrocaDB).where(TrocaDB.atleta_id == aid, TrocaDB.data == d))
        s.add(TrocaDB(atleta_id=aid, data=d, treino_id=t.id))
        s.commit()
        pendentes.add(aid)
        return decidir_dia(s, aid, d)

    @app.delete("/atletas/{aid}/hoje/trocar", status_code=204, dependencies=[Depends(dono)])
    def desfazer_troca(aid: int, data: date | None = Query(None), s: Session = Depends(bd)) -> None:
        s.execute(delete(TrocaDB).where(TrocaDB.atleta_id == aid, TrocaDB.data == (data or hoje_utc())))
        s.commit()
        pendentes.add(aid)

    @app.get("/atletas/{aid}/hoje", dependencies=[Depends(pago)])
    def hoje(aid: int, data: date | None = Query(None), s: Session = Depends(bd)) -> dict[str, Any]:
        return decidir_dia(s, aid, data or hoje_utc())

    class Escolha(BaseModel):
        ambiente: str
        data: date | None = None

    @app.post("/atletas/{aid}/hoje/escolha", dependencies=[Depends(pago)])
    def escolha(aid: int, body: Escolha, s: Session = Depends(bd)) -> dict[str, Any]:
        d = body.data or hoje_utc()
        r = s.scalars(select(DecisaoDB).where(DecisaoDB.atleta_id == aid, DecisaoDB.data == d)).first()
        if r is None:
            raise HTTPException(409, "ainda não há decisão para este dia (pede /hoje primeiro)")
        opcoes = (r.registo.get("treino_final") or {}).get("opcoes", {})
        if body.ambiente not in opcoes:
            raise HTTPException(422, f"não há versão {body.ambiente} hoje")
        r.escolha = body.ambiente
        s.commit()
        return {"escolhido": body.ambiente, "treino": opcoes[body.ambiente]}

    # ------------------------------------------------------------ atividades (FIT)

    def importar_fit(s: Session, reg: AtletaDB, dados: bytes, origem: str, id_externo: str | None = None,
                     rpe: float | None = None) -> tuple[AtividadeDB, Any, dict[str, Any]]:
        """Analisa um FIT e guarda-o (com deduplicação). Usado pelo envio manual e pelo Intervals.icu."""
        aid = reg.id
        serie = ler_bytes(dados, cfg.qualidade.pausa_minima_s)
        atleta = completar(atleta_de_json(reg.perfil), serie.inicio.date(), cfg)
        d = serie.inicio.date()
        fis = Fisiologia(atleta.sexo, ftp=ftp_em_vigor(atleta, d),
                         fc_limiar=atleta.fc_limiar.valor if atleta.fc_limiar else None,
                         fc_max=atleta.fc_max.valor if atleta.fc_max else None,
                         fc_repouso=atleta.fc_repouso.valor if atleta.fc_repouso else None,
                         estimados=frozenset(k for k in ("ftp", "fc_limiar", "fc_max", "fc_repouso")
                                             if getattr(atleta, k) is not None and getattr(atleta, k).estimado))
        r = analisar(serie, fis, cfg, rpe=rpe)
        limpa, rel = limpar(serie, cfg.qualidade, None if "fc_max" in fis.estimados else fis.fc_max)
        ok = rel.serve_para_modelos(cfg.qualidade)
        esf = esforcos_da_atividade(limpa.potencia, "x", d, ok, cfg) if limpa.tem_potencia else []
        nova = AtividadeRef("novo", serie.inicio, r.duracao_s, "dispositivo", limpa.tem_potencia, limpa.tem_fc,
                            rel.indice, datetime.now(timezone.utc))
        existentes = [AtividadeRef(str(a.id), a.inicio if a.inicio.tzinfo else a.inicio.replace(tzinfo=timezone.utc),
                                   a.duracao_s, a.origem, bool(a.resumo.get("tem_potencia")), bool(a.resumo.get("tem_fc")),
                                   float(a.resumo.get("qualidade", 0)), a.inicio)
                      for a in atividades(s, aid)]
        dup = procurar_duplicado(nova, existentes, cfg.dados)
        resumo = {"duracao_s": r.duracao_s, "tempo_movimento_s": r.tempo_movimento_s, "potencia_media": r.potencia_media,
                  "potencia_ponderada": r.potencia_ponderada, "intensidade": r.intensidade, "fc_media": r.fc_media,
                  "fonte_carga": r.fonte_carga, "carga_estimada": r.carga_estimada, "qualidade": rel.indice,
                  "qualidade_ok": ok, "motivos_qualidade": list(rel.motivos), "tempo_zonas_potencia": r.tempo_zonas_potencia,
                  "tempo_zonas_fc": r.tempo_zonas_fc, "esforcos": [[e.duracao_s, e.potencia] for e in esf],
                  "tem_potencia": limpa.tem_potencia, "tem_fc": limpa.tem_fc, "avisos": list(r.avisos),
                  "ftp_usado": fis.ftp, "versao_config": r.versao_config,
                  "carga_fc": r.carga_fc, "fc_maxima": fc_maxima_de(limpa.fc) if limpa.tem_fc else None}
        reg_a = AtividadeDB(atleta_id=aid, inicio=serie.inicio, data=d, duracao_s=r.duracao_s, origem=origem,
                            carga=r.carga, resumo=resumo, ficheiro=dados, principal=dup is None, id_externo=id_externo)
        s.add(reg_a)
        s.flush()
        return reg_a, dup, resumo

    @app.post("/atletas/{aid}/atividades", status_code=201, dependencies=[Depends(dono)])
    async def upload(aid: int, ficheiro: UploadFile = File(...), rpe: float | None = Query(None),
                     s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        dados = await ficheiro.read()
        try:
            reg_a, dup, resumo = importar_fit(s, reg, dados, "ficheiro", rpe=rpe)
        except ErroFIT as e:
            raise HTTPException(422, str(e))
        s.flush()
        if dup is None:
            depois_de_importar(s, reg)
        s.commit()
        return {"id": reg_a.id, "duplicado_de": int(dup.id) if dup else None, "carga": reg_a.carga, **resumo}

    # ------------------------------------------------------------ Intervals.icu (D-074)

    def ligacao_json(lig: LigacaoIntervalsDB | None, s: Session | None = None) -> dict[str, Any] | None:
        if lig is None:
            return None
        tok = s.get(TokenIntervalsDB, lig.atleta_id) if s is not None else None
        modo = "atleta" if tok else "treinador"
        envio = envios.get(lig.atleta_id)
        me = modo_envio(s, lig.atleta_id) if s is not None else None
        return {"atleta_intervals": lig.atleta_intervals, "ligado_em": lig.ligado_em.isoformat(), "modo": modo,
                "envia_treinos": me is not None, "modo_envio": me,
                "ultimo_envio": envio[1].isoformat() if envio and envio[1] else None, "erro_envio": envio[2] if envio else None,
                "ultima_sincronizacao": lig.ultima_sincronizacao.isoformat() if lig.ultima_sincronizacao else None}

    # ---------- "Ligar com Intervals": OAuth de cada atleta (D-080) ----------
    oauth_id = intervals_oauth_cliente if intervals_oauth_cliente is not None else env("WATTWISE_INTERVALS_CLIENT_ID", "")
    oauth_segredo = env("WATTWISE_INTERVALS_CLIENT_SECRET", "")
    chave = chave_cifra if chave_cifra is not None else env("WATTWISE_CHAVE_CIFRA", "")
    trocar = trocar_codigo_oauth or (lambda codigo, verificador, redirect:
                                     trocar_codigo(oauth_id, oauth_segredo, codigo, verificador, redirect))
    fabrica = fabrica_intervals or (lambda token: ClienteIntervals(token=token))
    AMBITOS = "ACTIVITY:READ,WELLNESS:READ,CALENDAR:WRITE"
    pedidos_oauth: dict[str, tuple[int, str, datetime]] = {}   # estado → (atleta, verificador PKCE, validade)

    def cifra():  # type: ignore[no-untyped-def]
        """Fernet com chave derivada (SHA-256) do segredo do servidor: aceita qualquer texto, como o gerado pelo Render."""
        import base64
        import hashlib

        from cryptography.fernet import Fernet
        if not chave:
            raise HTTPException(503, "falta a chave de cifra no servidor (WATTWISE_CHAVE_CIFRA)")
        return Fernet(base64.urlsafe_b64encode(hashlib.sha256(chave.encode()).digest()))

    def token_de(s: Session, aid: int) -> str | None:
        t = s.get(TokenIntervalsDB, aid)
        return cifra().decrypt(t.token_cifrado.encode()).decode() if t else None

    def fonte_de(s: Session, aid: int, lig: LigacaoIntervalsDB) -> tuple[FonteIntervals, str]:
        """Com token do atleta: cliente dele e atleta "0". Sem token: chave do treinador e o id do atleta."""
        token = token_de(s, aid)
        return (fabrica(token), "0") if token else (cliente_intervals(), lig.atleta_intervals)

    def revogar(s: Session, aid: int) -> None:
        try:
            token = token_de(s, aid)
            if token:
                cli = fabrica(token)
                tok = s.get(TokenIntervalsDB, aid)
                if tok is not None and "CALENDAR:WRITE" in tok.ambitos:
                    h = hoje_utc()
                    cli.apagar_eventos([id_evento(h + timedelta(days=k)) for k in range(cfg.intervals.dias_calendario + 1)])
                envios.pop(aid, None)
                cli.desligar_app()
        except Exception:   # revogar é cortesia: desligar na Wattwise acontece sempre
            logging.getLogger("wattwise").warning("não foi possível revogar o token do Intervals (atleta %s)", aid)
        s.execute(delete(TokenIntervalsDB).where(TokenIntervalsDB.atleta_id == aid))

    # ---------- a app põe os treinos no calendário do Intervals de cada atleta (D-083) ----------
    envios: dict[int, tuple[str, datetime | None, str | None]] = {}   # atleta → (resumo do último envio, quando, erro)
    pendentes: set[int] = set()        # atletas cujo plano mudou neste pedido: envia-se no fim (EnviarDepois)

    def id_evento(d: date) -> str:
        return f"wattwise-{d.isoformat()}"

    def texto_guia(g: dict[str, Any]) -> str:
        partes = [g["objetivo"], "NO QUE TE VAI AJUDAR\n" + "\n".join(f"- {x}" for x in g["ajuda"]),
                  "COMO SE FAZ\n" + "\n".join(f"{i + 1}. {x}" for i, x in enumerate(g["como"])),
                  "COMO TE DEVES SENTIR\n" + g["sensacao"]]
        if g["dicas"]:
            partes.append("DICAS\n" + "\n".join(f"- {x}" for x in g["dicas"]))
        return "\n\n".join(partes) + "\n\nPlaneado pela Wattwise."

    def eventos_calendario(s: Session, aid: int) -> tuple[list[dict[str, Any]], list[str]]:
        """Treinos de hoje e dos dias seguintes: hoje já adaptado (ou a troca do atleta); os outros como no plano."""
        reg = obter(s, aid)
        atleta = completar(atleta_de_json(reg.perfil), hoje_utc(), cfg)
        agenda = {t.data: t for t in plano_de(reg, s).treinos()}
        h = hoje_utc()
        eventos, apagar = [], []
        for k in range(cfg.intervals.dias_calendario):
            d = h + timedelta(days=k)
            t: Treino | None = None
            tp = agenda.get(d)
            if k == 0:
                r = decidir_dia(s, aid, d)
                tp = finais.get((aid, d))
                if r["estado"] == "bloqueado":
                    tp = None
                elif r["trocado"]:
                    t = lib[r["treino"]["opcoes"][0]["id"]]
            if t is None and tp is not None and tp.papel == "prova":
                eventos.append({"category": f"RACE_{tp.prioridade if tp.prioridade in ('A', 'B') else 'C'}",
                                "start_date_local": f"{d.isoformat()}T00:00:00", "type": "Ride",
                                "name": tp.treino.nome, "external_id": id_evento(d),
                                "description": f"Prova {tp.prioridade or ''} planeada na Wattwise."})
                continue
            if t is None and tp is not None:
                t = tp.treino
            if t is None:
                apagar.append(id_evento(d))
                continue
            pot = tem_potencia(atleta, t.ambiente)  # type: ignore[arg-type]
            g = guiar(t, ftp=atleta.ftp.valor if atleta.ftp else None,
                      fc_limiar=atleta.fc_limiar.valor if atleta.fc_limiar else None, potencia=pot, cfg=cfg)
            eventos.append({"category": "WORKOUT", "start_date_local": f"{d.isoformat()}T00:00:00",
                            "type": "VirtualRide" if t.ambiente == "indoor" else "Ride",
                            "name": f"{t.nome} · {t.subtitulo}" if t.subtitulo else t.nome, "external_id": id_evento(d),
                            "moving_time": int(t.segundos), "filename": nome_ficheiro(t, "zwo"),
                            "file_contents": para_zwo(t, descricao=texto_guia(g))})
        return eventos, apagar

    def modo_envio(s: Session, aid: int) -> str | None:
        """Quem põe os treinos no calendário: "atleta" (token OAuth com CALENDAR:WRITE), "treinador" (a chave do
        treinador, só se ativado para este atleta, D-091, temporário até haver OAuth) ou ninguém."""
        reg = s.get(AtletaDB, aid)
        if reg is None:
            return None
        tok = s.get(TokenIntervalsDB, aid)
        if tok is not None and "CALENDAR:WRITE" in tok.ambitos:
            return "atleta"
        if reg.perfil.get("_calendario_treinador") and s.get(LigacaoIntervalsDB, aid) is not None:
            return "treinador"
        return None

    MARCAS_WATTWISE = ("Planeado pela Wattwise", "planeada na Wattwise")

    def da_wattwise(e: dict[str, Any]) -> bool:
        return str(e.get("external_id") or "").startswith("wattwise-") or any(m in (e.get("description") or "") for m in MARCAS_WATTWISE)

    def retirar_da_wattwise(iid: str) -> None:
        """Com a chave do treinador: apaga só os eventos criados pela Wattwise de hoje em diante; os outros ficam."""
        cli: Any = cliente_intervals()
        h = hoje_utc()
        existentes = cli.listar_eventos(iid, h, h + timedelta(days=cfg.intervals.dias_calendario - 1))
        cli.apagar_eventos_por_id(iid, [e["id"] for e in existentes if da_wattwise(e) and e.get("id") is not None])

    def enviar_calendario(aid: int, forcar: bool = False) -> None:
        """Nunca falha para fora: um erro fica registado e aparece no Perfil; tenta-se de novo na próxima vez."""
        import hashlib
        import json as _json
        with Sessao() as s:
            modo = modo_envio(s, aid)
            if modo is None:
                return
            dona = s.scalars(select(ContaDB).where(ContaDB.atleta_id == aid)).first()
            if dona is not None and not tem_acesso(s, dona):
                return                      # sem subscrição: o calendário do Intervals deixa de receber treinos novos
            try:
                eventos, apagar = eventos_calendario(s, aid)
                resumo = hashlib.sha256(_json.dumps([eventos, apagar], sort_keys=True).encode()).hexdigest()
                if not forcar and aid in envios and envios[aid][0] == resumo and envios[aid][2] is None:
                    return
                if modo == "atleta":
                    cli = fabrica(token_de(s, aid) or "")
                    if eventos:
                        cli.enviar_eventos(eventos)
                    cli.apagar_eventos(apagar)
                else:   # chave do treinador (D-091): apaga os eventos da Wattwise pelo número e cria os novos
                    lig = s.get(LigacaoIntervalsDB, aid)
                    assert lig is not None
                    retirar_da_wattwise(lig.atleta_intervals)
                    cliente_intervals().criar_eventos(lig.atleta_intervals, eventos)  # type: ignore[attr-defined]
                envios[aid] = (resumo, datetime.now(timezone.utc), None)
            except Exception as e:
                logging.getLogger("wattwise").warning("envio do calendário falhou (atleta %s): %s", aid, e)
                antes = envios.get(aid)
                envios[aid] = ("", antes[1] if antes else None, "não foi possível atualizar o calendário do Intervals.icu")

    def redirecionar(estado: str) -> RedirectResponse:
        return RedirectResponse(f"{url_site}/?intervals={estado}", status_code=303)

    # ---------- pagamentos com o Stripe (D-085) ----------
    planos_cache: list[dict[str, Any]] = []

    def stripe_ou_503() -> Any:
        if stripe_cli is None:
            raise HTTPException(503, "os pagamentos ainda não estão ativos")
        return stripe_cli

    @app.get("/pagamentos/planos")
    def planos(conta: ContaDB = Depends(conta_atual)) -> list[dict[str, Any]]:
        cli = stripe_ou_503()
        if not planos_cache:
            try:
                for nome, pid in precos.items():
                    p = cli.preco(pid)
                    planos_cache.append({"plano": nome, "valor": round(p["unit_amount"] / 100, 2), "moeda": p["currency"],
                                         "intervalo": (p.get("recurring") or {}).get("interval")})
            except ErroStripe as e:
                planos_cache.clear()
                raise HTTPException(502, str(e))
        return planos_cache

    class Subscrever(BaseModel):
        plano: str = Field(pattern="^(mensal|anual)$")

    @app.post("/pagamentos/subscrever")
    def subscrever(body: Subscrever, conta: ContaDB = Depends(conta_atual), s: Session = Depends(bd)) -> dict[str, str]:
        cli = stripe_ou_503()
        if body.plano not in precos:
            raise HTTPException(503, f"o plano {body.plano} ainda não está configurado")
        fim = fim_experiencia(conta)
        restam_h = (fim - datetime.now(timezone.utc)).total_seconds() / 3600
        try:
            r = cli.criar_checkout(preco=precos[body.plano], conta_id=conta.id, email=conta.email,
                                   sucesso=f"{url_site}/?pagamento=sucesso", cancelado=f"{url_site}/?pagamento=cancelado",
                                   fim_experiencia=int(fim.timestamp()) if restam_h >= pg.experiencia_minima_horas else None)
        except ErroStripe as e:
            raise HTTPException(502, str(e))
        return {"url": r["url"]}

    @app.post("/pagamentos/gerir")
    def gerir_subscricao(conta: ContaDB = Depends(conta_atual), s: Session = Depends(bd)) -> dict[str, str]:
        cli = stripe_ou_503()
        sub = s.get(SubscricaoDB, conta.id)
        if sub is None:
            raise HTTPException(409, "ainda não tens subscrição")
        try:
            return {"url": cli.criar_portal(sub.cliente, f"{url_site}/")["url"]}
        except ErroStripe as e:
            raise HTTPException(502, str(e))

    @app.post("/pagamentos/stripe/webhook", include_in_schema=False)
    async def webhook_stripe(pedido: Request) -> dict[str, bool]:
        corpo = await pedido.body()
        try:
            verificar_assinatura(corpo, pedido.headers.get("stripe-signature"), segredo_webhook, pg.tolerancia_assinatura_s)
        except ErroStripe as e:
            raise HTTPException(400, str(e))
        import json as _json
        ev = _json.loads(corpo)
        obj = (ev.get("data") or {}).get("object") or {}
        tipo = ev.get("type", "")
        with Sessao() as s:
            if tipo == "checkout.session.completed" and obj.get("client_reference_id") and obj.get("customer"):
                cid = int(obj["client_reference_id"])
                if s.get(ContaDB, cid) is not None and s.get(SubscricaoDB, cid) is None:
                    s.add(SubscricaoDB(conta_id=cid, cliente=str(obj["customer"]), subscricao=obj.get("subscription"),
                                       estado="incomplete"))
            elif tipo.startswith("customer.subscription.") and (obj.get("metadata") or {}).get("conta_id"):
                cid = int(obj["metadata"]["conta_id"])
                if s.get(ContaDB, cid) is not None:
                    itens = (obj.get("items") or {}).get("data") or [{}]
                    fim = itens[0].get("current_period_end")
                    sub = s.get(SubscricaoDB, cid) or SubscricaoDB(conta_id=cid, cliente=str(obj.get("customer")), estado="")
                    sub.cliente, sub.subscricao = str(obj.get("customer") or sub.cliente), obj.get("id")
                    sub.estado = "canceled" if tipo == "customer.subscription.deleted" else str(obj.get("status"))
                    sub.fim_periodo = datetime.fromtimestamp(fim, timezone.utc) if fim else None
                    sub.renova = not obj.get("cancel_at_period_end", False)
                    sub.atualizada = datetime.now(timezone.utc)
                    s.merge(sub)
            s.commit()
        return {"recebido": True}

    # ---------- páginas públicas: política de privacidade e termos (D-084) ----------
    @app.get("/privacidade", response_class=HTMLResponse, include_in_schema=False)
    def privacidade() -> HTMLResponse:
        return HTMLResponse(pagina_legal("privacidade", dict(os.environ)))

    @app.get("/termos", response_class=HTMLResponse, include_in_schema=False)
    def termos() -> HTMLResponse:
        return HTMLResponse(pagina_legal("termos", dict(os.environ)))

    @app.get("/intervals/oauth/inicio")
    def oauth_inicio(conta: ContaDB = Depends(conta_atual)) -> dict[str, str]:
        import base64
        import hashlib
        import secrets as _sec
        from urllib.parse import urlencode
        if not oauth_id:
            raise HTTPException(503, "a ligação ao Intervals.icu ainda não está ativa")
        if conta.atleta_id is None:
            raise HTTPException(409, "cria primeiro o teu perfil")
        agora_ = datetime.now(timezone.utc)
        for e in [e for e, (_, _, v) in pedidos_oauth.items() if v < agora_]:
            pedidos_oauth.pop(e, None)
        estado, verificador = _sec.token_urlsafe(32), _sec.token_urlsafe(64)
        desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()
        pedidos_oauth[estado] = (conta.atleta_id, verificador, agora_ + timedelta(minutes=10))
        q = {"client_id": oauth_id, "redirect_uri": f"{url_site}/intervals/oauth/retorno", "scope": AMBITOS,
             "state": estado, "code_challenge": desafio, "code_challenge_method": "S256"}
        return {"url": f"{URL_AUTORIZAR}?{urlencode(q)}"}

    def sincronizar_em_fundo(aid: int) -> None:
        with Sessao() as s:
            try:
                sincronizar(s, obter(s, aid), None)
            except Exception:
                logging.getLogger("wattwise").exception("primeira sincronização do atleta %s falhou", aid)

    @app.get("/intervals/oauth/retorno")
    def oauth_retorno(tarefas: BackgroundTasks, state: str = "", code: str | None = None, error: str | None = None,
                      s: Session = Depends(bd)) -> RedirectResponse:
        """O Intervals.icu devolve aqui o atleta (navegador, sem sessão da app): o estado diz quem é."""
        pedido = pedidos_oauth.pop(state, None)
        if pedido is None or pedido[2] < datetime.now(timezone.utc):
            return redirecionar("erro")
        aid, verificador, _ = pedido
        if error or not code:
            return redirecionar("recusado")
        try:
            r = trocar(code, verificador, f"{url_site}/intervals/oauth/retorno")
            token, iid = str(r["access_token"]), str(r["athlete"]["id"])
        except Exception:
            logging.getLogger("wattwise").warning("troca do código OAuth do Intervals falhou (atleta %s)", aid)
            return redirecionar("erro")
        outra = s.scalars(select(LigacaoIntervalsDB).where(LigacaoIntervalsDB.atleta_intervals == iid,
                                                           LigacaoIntervalsDB.atleta_id != aid)).first()
        if outra is not None or s.get(AtletaDB, aid) is None:
            return redirecionar("ja_ligado")
        lig_antiga = s.get(LigacaoIntervalsDB, aid)
        reg_a = s.get(AtletaDB, aid)
        if reg_a is not None and reg_a.perfil.get("_calendario_treinador") and lig_antiga is not None:
            # passa da chave do treinador (D-091) para a ligação do próprio atleta: os treinos postos pela chave
            # não são da app OAuth, por isso saem agora; os novos vão pela ligação do atleta (sem repetidos)
            try:
                retirar_da_wattwise(lig_antiga.atleta_intervals)
            except ErroIntervals:
                logging.getLogger("wattwise").warning("não deu para retirar os treinos da chave do treinador (atleta %s)", aid)
            reg_a.perfil = {**reg_a.perfil, "_calendario_treinador": False}
        s.execute(delete(TokenIntervalsDB).where(TokenIntervalsDB.atleta_id == aid))
        s.add(TokenIntervalsDB(atleta_id=aid, token_cifrado=cifra().encrypt(token.encode()).decode(),
                               ambitos=str(r.get("scope", ""))[:200]))
        lig = s.get(LigacaoIntervalsDB, aid)
        if lig is None:
            s.add(LigacaoIntervalsDB(atleta_id=aid, atleta_intervals=iid, ligado_em=datetime.now(timezone.utc)))
        else:
            lig.atleta_intervals = iid
        s.commit()
        tarefas.add_task(sincronizar_em_fundo, aid)      # 90 dias de voltas demoram: o atleta volta logo à app
        return redirecionar("ligado")

    @app.get("/intervals/atletas", dependencies=[Depends(so_admin)])
    def intervals_atletas() -> list[dict[str, Any]]:
        """Atletas que autorizaram o treinador no Intervals.icu, para os ligar aos atletas da Wattwise."""
        try:
            return [{"id": a.get("id"), "nome": a.get("name")} for a in cliente_intervals().atletas()]
        except ErroIntervals as e:
            raise HTTPException(502, str(e))

    class LigarIntervals(BaseModel):
        atleta_intervals: str = Field(pattern=r"^i\d+$")

    @app.put("/atletas/{aid}/intervals", dependencies=[Depends(so_admin)])
    def ligar_intervals(aid: int, body: LigarIntervals, s: Session = Depends(bd)) -> dict[str, Any]:
        obter(s, aid)
        outro = s.scalars(select(LigacaoIntervalsDB).where(LigacaoIntervalsDB.atleta_intervals == body.atleta_intervals,
                                                           LigacaoIntervalsDB.atleta_id != aid)).first()
        if outro is not None:
            raise HTTPException(409, "este atleta do Intervals já está ligado a outro perfil da Wattwise")
        lig = s.get(LigacaoIntervalsDB, aid)
        if lig is None:
            lig = LigacaoIntervalsDB(atleta_id=aid, atleta_intervals=body.atleta_intervals, ligado_em=datetime.now(timezone.utc))
            s.add(lig)
        elif lig.atleta_intervals != body.atleta_intervals:
            lig.atleta_intervals, lig.ultima_sincronizacao = body.atleta_intervals, None
        s.commit()
        return ligacao_json(lig) or {}

    @app.delete("/atletas/{aid}/intervals", status_code=204, dependencies=[Depends(dono)])
    def desligar_intervals(aid: int, s: Session = Depends(bd)) -> None:
        """Desliga; as voltas já importadas ficam (são dados do atleta na Wattwise, apagáveis pelo RGPD)."""
        obter(s, aid)
        revogar(s, aid)
        s.execute(delete(LigacaoIntervalsDB).where(LigacaoIntervalsDB.atleta_id == aid))
        s.commit()

    def importar_bem_estar(s: Session, aid: int, lista: list[dict[str, Any]]) -> int:
        """VFC, FC de repouso e sono do Intervals. Não sobrepõe o que o atleta escreveu (D-076)."""
        n = 0
        for w in lista:
            med = medicoes_do_dia(w, (cfg.motor.intervals_pior_mais_alto, cfg.motor.intervals_humor))
            if not med or not w.get("id"):
                continue
            d = date.fromisoformat(str(w["id"])[:10])
            reg_b = s.scalars(select(BemEstarDB).where(BemEstarDB.atleta_id == aid, BemEstarDB.data == d)).first()
            dados = dict(reg_b.dados) if reg_b else {}
            origem = dict(dados.get("origem", {}))
            mudou = False
            for k, v in med.items():
                if k in dados and origem.get(k) != "intervals":
                    continue                     # escrito pelo atleta: fica
                if dados.get(k) != v:
                    dados[k], mudou = v, True
                origem[k] = "intervals"
            if "rmssd" in med and origem.get("rmssd") == "intervals":
                dados["fonte_vfc"] = "intervals"
            dados["origem"] = origem
            if reg_b is None:
                s.add(BemEstarDB(atleta_id=aid, data=d, dados=dados))
                n += 1
            elif mudou or reg_b.dados != dados:
                reg_b.dados = dados
                n += 1
        return n

    def sincronizar(s: Session, reg: AtletaDB, dias: int | None) -> dict[str, Any]:
        lig = s.get(LigacaoIntervalsDB, reg.id)
        if lig is None:
            raise HTTPException(409, "atleta sem ligação ao Intervals.icu")
        fonte, iid_api = fonte_de(s, reg.id, lig)
        h = hoje_utc()
        if dias is None:   # primeira vez: histórico para a Condição começar certa; depois, uma margem de 3 dias
            dias = cfg.intervals.dias_historico if lig.ultima_sincronizacao is None else \
                max(3, (h - lig.ultima_sincronizacao.date()).days + 3)
        if not reg.perfil.get("_outras_desde"):       # D-119: ligações antigas vão buscar a corrida/ginásio do histórico
            if lig.ultima_sincronizacao is not None:
                dias = max(dias, cfg.intervals.dias_historico)
            reg.perfil = {**reg.perfil, "_outras_desde": h.isoformat()}
        inicio = h - timedelta(days=dias)
        if lig.ultima_sincronizacao is None and lig.forma_dia is None:
            try:
                w = fonte.forma(iid_api, inicio - timedelta(days=1))
                if w.get("ctl") is not None:
                    lig.forma_dia = inicio - timedelta(days=1)
                    lig.forma_condicao, lig.forma_fadiga = float(w["ctl"]), float(w.get("atl") or 0.0)
            except ErroIntervals:
                pass      # sem forma de partida: começa em zero, como antes
        lista = fonte.atividades(iid_api, inicio, h)
        ja = set(s.scalars(select(AtividadeDB.id_externo).where(AtividadeDB.atleta_id == reg.id,
                                                                 AtividadeDB.id_externo.is_not(None))))
        importadas, ignoradas, erros = [], [], []
        outras = 0
        ja_outras = {o.id_externo: o for o in s.scalars(select(OutraAtividadeDB).where(OutraAtividadeDB.atleta_id == reg.id))}
        for a in sorted(lista, key=lambda x: x.get("start_date_local") or ""):
            iid = str(a.get("id"))
            if iid in ja:
                continue
            if not e_ciclismo(a.get("type")):
                carga_iv = a.get("icu_training_load")
                if a.get("type") in cfg.carga_forma.outros_tipos_intervals and carga_iv and a.get("start_date_local"):
                    o = ja_outras.get(iid) or OutraAtividadeDB(atleta_id=reg.id, id_externo=iid)
                    o.data = date.fromisoformat(a["start_date_local"][:10])
                    o.tipo, o.duracao_s, o.carga = str(a["type"]), int(a.get("moving_time") or 0), float(carga_iv)
                    if iid not in ja_outras:
                        s.add(o)
                        outras += 1
                else:
                    ignoradas.append({"id": iid, "motivo": "nao_ciclismo"})
            elif a.get("source") == "STRAVA":
                ignoradas.append({"id": iid, "motivo": "strava"})     # o Strava não deixa partilhar o ficheiro
            elif not a.get("file_type"):
                ignoradas.append({"id": iid, "motivo": "sem_ficheiro"})
            else:
                try:
                    reg_a, dup, _ = importar_fit(s, reg, descomprimir(fonte.ficheiro(iid)), "intervals", id_externo=iid)
                    importadas.append({"id": iid, "atividade": reg_a.id, "carga": reg_a.carga,
                                       "duplicado_de": int(dup.id) if dup else None})
                    # grava volta a volta e larga o FIT da memória (D-094): 90 dias de voltas numa só
                    # transação chegavam a esgotar os 512 MB do servidor
                    s.commit()
                    s.expire(reg_a, ["ficheiro"])
                    gc.collect()
                except ErroFIT as e:
                    erros.append({"id": iid, "erro": str(e)})
        dias_be, aviso_be = 0, None
        try:
            lista_be = fonte.bem_estar(iid_api, inicio, h)
            dias_be = importar_bem_estar(s, reg.id, lista_be)
            if dias_be:
                atualizar_fc_observada(s, reg)
            pesagem = peso_mais_recente(lista_be)
            manual = reg.perfil.get("_peso_manual_em")
            # o peso do Intervals entra se for mais recente do que o que o atleta escreveu à mão (D-096)
            if pesagem and (manual is None or pesagem[0] > date.fromisoformat(manual)) \
                    and 30 <= pesagem[1] <= 200 and pesagem[1] != reg.perfil.get("peso_kg"):
                reg.perfil = {**reg.perfil, "peso_kg": round(pesagem[1], 1), "_peso_intervals_em": pesagem[0].isoformat()}
        except ErroIntervals as e:
            aviso_be = str(e)                 # as voltas entram na mesma
        lig.ultima_sincronizacao = datetime.now(timezone.utc)
        pendentes.add(reg.id)             # novo dia ou voltas novas: o calendário acompanha
        if importadas:
            for dia_a in sorted({a.data for a in atividades(s, reg.id)
                                 if a.data >= h - timedelta(days=cfg.adaptacao.dias_avaliar_apos_sinc)}):
                try:
                    avaliar_dia(s, reg.id, dia_a)
                except Exception:
                    logging.getLogger("wattwise").exception("avaliação da sessão falhou (atleta %s, %s)", reg.id, dia_a)
            depois_de_importar(s, reg)
            replanear(reg, s, "voltas")
        elif outras:
            replanear(reg, s, "voltas")       # a Fadiga mudou com a corrida/ginásio
        s.commit()
        return {"importadas": len(importadas), "atividades": importadas, "ignoradas": ignoradas, "erros": erros,
                "outras_atividades": outras,
                "dias_bem_estar": dias_be, "aviso_bem_estar": aviso_be}

    @app.get("/atletas/{aid}/intervals/comparar", dependencies=[Depends(dono)])
    def comparar_com_intervals(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        """Os números da Wattwise lado a lado com os do Intervals, volta a volta (D-118). Só lê; não muda nada."""
        reg = obter(s, aid)
        lig = s.get(LigacaoIntervalsDB, aid)
        if lig is None:
            raise HTTPException(409, "atleta sem ligação ao Intervals.icu")
        fonte, iid_api = fonte_de(s, aid, lig)
        h = hoje_utc()
        try:
            lista = {str(a.get("id")): a for a in fonte.atividades(iid_api, h - timedelta(days=cfg.intervals.comparar_dias), h)}
        except ErroIntervals as e:
            raise HTTPException(502, str(e))
        tol = cfg.intervals.comparar_tolerancia_pct
        linhas, ultima = [], None
        for a in atividades(s, aid):
            iv = lista.get(a.id_externo or "")
            if iv is None or iv.get("icu_training_load") is None or a.duracao_s < cfg.intervals.comparar_min_minutos * 60:
                continue
            r = a.resumo
            intens = iv.get("icu_intensity")
            if intens is not None and intens > 3:          # o Intervals dá a intensidade em %
                intens = intens / 100
            ww = {"carga": a.carga, "np": r.get("potencia_ponderada"), "if_": r.get("intensidade"),
                  "ftp": r.get("ftp_usado"), "fonte": r.get("fonte_carga"),
                  "tempo_min": (r.get("tempo_movimento_s") or 0) / 60 or None}
            ivd = {"tempo_min": (iv.get("moving_time") or 0) / 60 or None,
                   "carga": iv.get("icu_training_load"), "np": iv.get("icu_weighted_avg_watts"), "if_": intens,
                   "ftp": iv.get("icu_ftp"), "power_load": iv.get("power_load"), "hr_load": iv.get("hr_load")}
            linhas.append(comparar_volta(a.data.isoformat(), round(a.duracao_s / 60), ww, ivd, tol))
            if iv.get("icu_ctl") is not None and (ultima is None or a.data >= ultima[0]):
                ultima = (a.data, iv)
        forma = None
        if ultima is not None:
            ctl, atl, _ = forma_ate(s, aid, ultima[0] + timedelta(days=1))
            ci, ai = float(ultima[1]["icu_ctl"]), float(ultima[1].get("icu_atl") or 0)
            forma = {"data": ultima[0].isoformat(), "condicao_wattwise": round(ctl, 1), "condicao_intervals": round(ci, 1),
                     "fadiga_wattwise": round(atl, 1), "fadiga_intervals": round(ai, 1),
                     "dif_condicao": round((ctl - ci) / ci * 100, 1) if ci else None,
                     "dif_fadiga": round((atl - ai) / ai * 100, 1) if ai else None}
            BICI = ("Ride", "VirtualRide", "GravelRide", "MountainBikeRide", "EBikeRide", "EMountainBikeRide")
            # carga dia a dia nos últimos 14 dias, nas duas apps: mostra onde nasce a diferença de Fadiga
            por_dia_ww: dict[str, float] = {}
            for a in atividades(s, aid):
                por_dia_ww[a.data.isoformat()] = por_dia_ww.get(a.data.isoformat(), 0.0) + (a.carga or 0.0)
            for o in s.scalars(select(OutraAtividadeDB).where(OutraAtividadeDB.atleta_id == aid)):
                por_dia_ww[o.data.isoformat()] = por_dia_ww.get(o.data.isoformat(), 0.0) + o.carga
            por_dia_iv: dict[str, float] = {}
            for v in lista.values():
                dv = (v.get("start_date_local") or "")[:10]
                if dv and v.get("icu_training_load"):
                    por_dia_iv[dv] = por_dia_iv.get(dv, 0.0) + float(v["icu_training_load"])
            dias_dif = []
            for k in range(13, -1, -1):
                dk = (ultima[0] - timedelta(days=k)).isoformat()
                w_, i_ = por_dia_ww.get(dk, 0.0), por_dia_iv.get(dk, 0.0)
                if abs(w_ - i_) > max(5.0, tol / 100 * max(w_, i_)):
                    dias_dif.append({"data": dk, "wattwise": round(w_, 1), "intervals": round(i_, 1)})
            forma["dias_diferentes"] = dias_dif
            for chave, dias_j in (("outros_7d", 7), ("outros_42d", 42)):
                ini = (ultima[0] - timedelta(days=dias_j - 1)).isoformat()
                outros = [v for v in lista.values() if v.get("type") not in BICI and v.get("icu_training_load")
                          and v.get("type") not in cfg.carga_forma.outros_tipos_intervals
                          and ini <= (v.get("start_date_local") or "")[:10] <= ultima[0].isoformat()]
                forma[chave] = {"n": len(outros), "carga": float(sum(v["icu_training_load"] for v in outros)),
                                "tipos": sorted({str(v.get("type")) for v in outros})}
        so_iv = sum(1 for k, v in lista.items() if v.get("type") in ("Ride", "VirtualRide", "GravelRide", "MountainBikeRide")
                    and k not in {a.id_externo for a in atividades(s, aid)})
        res = resumir_comparacao(linhas, forma, tol)
        out = asdict(res)
        out["so_no_intervals"] = so_iv
        return out

    @app.post("/atletas/{aid}/intervals/sincronizar", dependencies=[Depends(dono)])
    def sincronizar_atleta(aid: int, dias: int | None = Query(None, ge=1, le=365), s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        try:
            return sincronizar(s, reg, dias)
        except ErroIntervals as e:
            s.rollback()
            raise HTTPException(502, str(e))

    @app.post("/intervals/sincronizar", dependencies=[Depends(so_admin)])
    def sincronizar_todos(s: Session = Depends(bd)) -> dict[str, Any]:
        """Todos os atletas ligados (chamado de X em X minutos pelo agendador)."""
        out: dict[str, Any] = {}
        for lig in list(s.scalars(select(LigacaoIntervalsDB))):
            try:
                r = sincronizar(s, obter(s, lig.atleta_id), None)
                out[str(lig.atleta_id)] = {"importadas": r["importadas"], "erro": None,
                                           "strava": sum(1 for x in r["ignoradas"] if x["motivo"] == "strava")}
            except ErroIntervals as e:
                s.rollback()
                out[str(lig.atleta_id)] = {"importadas": 0, "erro": str(e)}
        return out

    # ------------------------------------------------------------ área do treinador

    class AdicionarDoIntervals(BaseModel):
        consentimento_confirmado: bool = Field(description="O treinador confirma que o atleta deu o consentimento (RGPD)")
        nivel: str
        disciplina: str
        disponibilidade: list[int] = [60, 90, 0, 90, 60, 180, 240]
        dia_longo: int = 6
        equipamento: dict[str, bool] = {"potenciometro": True, "rolo_inteligente": False, "cinta_fc": True}
        objetivo: dict[str, Any] = {"tipo": "ftp"}
        data_nascimento: date | None = None
        sexo: str | None = None
        peso_kg: float | None = None

    @app.post("/intervals/atletas/{iid}/adicionar", status_code=201, dependencies=[Depends(so_admin)])
    def adicionar_do_intervals(iid: str, body: AdicionarDoIntervals, s: Session = Depends(bd)) -> dict[str, Any]:
        """Cria o atleta na Wattwise com o perfil do Intervals.icu, liga-o e importa o histórico."""
        if not body.consentimento_confirmado:
            raise HTTPException(400, "é preciso confirmar o consentimento do atleta para tratar dados de saúde")
        if s.scalars(select(LigacaoIntervalsDB).where(LigacaoIntervalsDB.atleta_intervals == iid)).first():
            raise HTTPException(409, "este atleta do Intervals já está na Wattwise")
        try:
            base = perfil_para_wattwise(cliente_intervals().perfil(iid))
        except ErroIntervals as e:
            raise HTTPException(502, str(e))
        extra = {k: v for k, v in {"data_nascimento": body.data_nascimento and body.data_nascimento.isoformat(),
                                   "sexo": body.sexo, "peso_kg": body.peso_kg}.items() if v is not None}
        perfil = {**base, **extra, "nivel": body.nivel, "disciplina": body.disciplina,
                  "disponibilidade": body.disponibilidade, "dia_longo": body.dia_longo,
                  "equipamento": body.equipamento, "objetivo": body.objetivo}
        perfil.setdefault("nome", iid)
        faltam = [k for k in ("data_nascimento", "sexo", "peso_kg") if not perfil.get(k)]
        if faltam:
            raise HTTPException(422, {"mensagem": "faltam dados que o Intervals não tem", "faltam": faltam})
        try:
            atleta = atleta_de_json(perfil)
            validar(atleta, hoje_utc(), cfg)
        except (PerfilInvalido, KeyError, ValueError, TypeError) as e:
            raise HTTPException(422, str(e))
        reg = AtletaDB(perfil=atleta_para_json(atleta))
        s.add(reg)
        s.flush()
        s.add(ConsentimentoDB(atleta_id=reg.id, tipo="dados_saude_confirmado_pelo_treinador", versao_texto=VERSAO_CONSENTIMENTO))
        s.add(LigacaoIntervalsDB(atleta_id=reg.id, atleta_intervals=iid, ligado_em=datetime.now(timezone.utc)))
        replanear(reg, s)
        s.commit()
        try:
            sinc: dict[str, Any] = sincronizar(s, reg, None)
        except ErroIntervals as e:
            s.rollback()
            sinc = {"importadas": 0, "erro": str(e)}
        return {"id": reg.id, "sincronizacao": {"importadas": sinc["importadas"], "erro": sinc.get("erro")}}

    @app.get("/treinador/atletas", dependencies=[Depends(so_admin)])
    def painel_treinador(data: date | None = Query(None), s: Session = Depends(bd)) -> dict[str, Any]:
        """Todos os atletas: os da Wattwise (com o estado do dia) e os do Intervals ainda por adicionar."""
        d = data or hoje_utc()
        aviso = None
        try:
            lista_i = cliente_intervals().atletas()
            do_intervals = {str(a.get("id")): a.get("name") for a in lista_i}
            permissoes = {str(a.get("id")): a.get("icu_permission") for a in lista_i}
        except ErroIntervals as e:
            do_intervals, permissoes, aviso = {}, {}, f"Intervals.icu indisponível: {e}"
        ligacoes = {lig.atleta_id: lig.atleta_intervals for lig in s.scalars(select(LigacaoIntervalsDB))}
        linhas = []
        for reg in s.scalars(select(AtletaDB).order_by(AtletaDB.id)):
            dia = decidir_dia(s, reg.id, d)
            atvs = [a for a in atividades(s, reg.id) if a.data <= d]
            semana = [a for a in atvs if a.data > d - timedelta(days=7)]
            treino = (dia.get("treino") or {}).get("opcoes") or []
            linhas.append({"wattwise_id": reg.id, "intervals_id": ligacoes.get(reg.id), "nome": reg.perfil.get("nome"),
                           "estado": dia["estado"], "explicacao": dia["explicacao"], "condicao": dia["condicao"],
                           "frescura_pct": dia["frescura_pct"], "treino_hoje": treino[0]["nome"] if treino else None,
                           "vfc": "a_calibrar" if "vfc_a_calibrar" in dia["dados_em_falta"]
                           else "sem" if "vfc" in dia["dados_em_falta"] else "ok",
                           "ultima_volta": atvs[-1].data.isoformat() if atvs else None,
                           "carga_7d": round(sum(a.carga or 0 for a in semana), 1),
                           "cumprimento_7d": resumo_dias_json(s, reg.id, reg, d),
                           "tem_conta": s.scalars(select(ContaDB).where(ContaDB.atleta_id == reg.id)).first() is not None,
                           "calendario_treinador": bool(reg.perfil.get("_calendario_treinador")),
                           "permissao_intervals": permissoes.get(ligacoes.get(reg.id) or ""),
                           "ultimo_envio": envios[reg.id][1].isoformat() if reg.id in envios and envios[reg.id][1] else None,
                           "erro_envio": envios[reg.id][2] if reg.id in envios else None})
        ja = set(ligacoes.values())
        for iid, nome in do_intervals.items():
            if iid not in ja:
                linhas.append({"wattwise_id": None, "intervals_id": iid, "nome": nome, "estado": None, "explicacao": None, "vfc": None,
                               "condicao": None, "frescura_pct": None, "treino_hoje": None, "ultima_volta": None, "carga_7d": None})
        return {"data": d.isoformat(), "aviso": aviso, "atletas": linhas}

    # ---------- convite do treinador para o atleta e calendário pela chave do treinador (D-091) ----------
    @app.post("/treinador/atletas/{aid}/convite", status_code=201, dependencies=[Depends(so_admin)])
    def convidar(aid: int, s: Session = Depends(bd)) -> dict[str, str]:
        obter(s, aid)
        if s.scalars(select(ContaDB).where(ContaDB.atleta_id == aid)).first() is not None:
            raise HTTPException(409, "este atleta já tem conta")
        s.execute(delete(ConviteDB).where(ConviteDB.atleta_id == aid))      # um convite novo anula o anterior
        codigo, resumo = novo_token()
        expira = hoje_utc() + timedelta(days=cfg.contas.convite_atleta_dias)
        s.add(ConviteDB(codigo_hash=resumo, atleta_id=aid, expira=expira))
        s.commit()
        return {"url": f"{url_site}/?convite={codigo}", "expira": expira.isoformat()}

    @app.post("/treinador/atletas/{aid}/sou_eu")
    def sou_eu(aid: int, conta: ContaDB = Depends(so_admin), s: Session = Depends(bd)) -> dict[str, Any]:
        """O treinador também treina: liga a própria conta a um perfil de atleta que ainda não tem conta."""
        obter(s, aid)
        outra = s.scalars(select(ContaDB).where(ContaDB.atleta_id == aid)).first()
        if outra is not None and outra.id != conta.id:
            raise HTTPException(409, "este perfil já tem a conta de outra pessoa")
        conta.atleta_id = aid
        s.execute(delete(ConviteDB).where(ConviteDB.atleta_id == aid))
        s.commit()
        return {"atleta_id": aid}

    def convite_de(s: Session, codigo: str) -> ConviteDB:
        c = s.get(ConviteDB, resumir_token(codigo.strip()))
        if c is None or c.expira < hoje_utc():
            raise HTTPException(404, "este convite já não é válido: pede outro ao teu treinador")
        return c

    @app.get("/convites/{codigo}")
    def ver_convite(codigo: str, s: Session = Depends(bd)) -> dict[str, str]:
        c = convite_de(s, codigo)
        nome = str(obter(s, c.atleta_id).perfil.get("nome") or "").split()
        return {"nome": nome[0] if nome else ""}          # só o primeiro nome: a ligação pode ir parar a outras mãos

    class AceitarConvite(BaseModel):
        email: str = Field(max_length=254)
        senha: str = Field(max_length=200)
        consentimento_dados_saude: bool = False

    @app.post("/convites/{codigo}/aceitar", status_code=201)
    def aceitar_convite(codigo: str, body: AceitarConvite, s: Session = Depends(bd)) -> dict[str, str]:
        c = convite_de(s, codigo)
        if not body.consentimento_dados_saude:
            raise HTTPException(400, "é preciso o consentimento explícito para tratar dados de saúde")
        email = normalizar_email(body.email)
        if not email_valido(email):
            raise HTTPException(422, "email inválido")
        if len(body.senha) < cfg.contas.senha_min_caracteres:
            raise HTTPException(422, f"a palavra-passe precisa de pelo menos {cfg.contas.senha_min_caracteres} caracteres")
        if s.scalar(select(ContaDB).where(ContaDB.email == email)) is not None:
            raise HTTPException(409, "já existe uma conta com este email: usa outro ou pede ajuda ao teu treinador")
        if s.scalars(select(ContaDB).where(ContaDB.atleta_id == c.atleta_id)).first() is not None:
            raise HTTPException(409, "este perfil já tem conta")
        conta = ContaDB(email=email, senha_hash=resumir_senha(body.senha), atleta_id=c.atleta_id)
        s.add(conta)
        s.add(ConsentimentoDB(atleta_id=c.atleta_id, tipo="dados_saude", versao_texto=VERSAO_CONSENTIMENTO))
        s.delete(c)                                         # uso único
        s.flush()
        r = abrir_sessao(s, conta)
        s.commit()
        return r

    class CalendarioTreinador(BaseModel):
        ativo: bool

    @app.put("/treinador/atletas/{aid}/calendario", dependencies=[Depends(so_admin)])
    def calendario_treinador(aid: int, body: CalendarioTreinador, s: Session = Depends(bd)) -> dict[str, Any]:
        """Liga ou desliga, para um atleta, o envio dos treinos pela chave do treinador (temporário até haver OAuth)."""
        reg = obter(s, aid)
        lig = s.get(LigacaoIntervalsDB, aid)
        if lig is None:
            raise HTTPException(409, "este atleta não está ligado ao Intervals.icu")
        reg.perfil = {**reg.perfil, "_calendario_treinador": body.ativo}
        s.commit()
        if body.ativo:
            enviar_calendario(aid, forcar=True)
        else:
            try:
                retirar_da_wattwise(lig.atleta_intervals)
                envios.pop(aid, None)
            except ErroIntervals as e:
                envios[aid] = ("", None, f"não foi possível retirar os treinos do calendário: {e}")
        s.expire_all()
        return ligacao_json(s.get(LigacaoIntervalsDB, aid), s) or {}

    def sincronizar_agora() -> dict[str, Any]:
        with Sessao() as s:
            r = sincronizar_todos(s)
        enviar_pendentes()
        return r

    def enviar_pendentes() -> None:
        while pendentes:
            enviar_calendario(pendentes.pop())

    class EnviarDepois:
        """Depois de cada pedido (e das tarefas em fundo dele), atualiza o calendário de quem mudou."""

        def __init__(self, app_: Any) -> None:
            self.app = app_

        async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
            await self.app(scope, receive, send)
            if scope["type"] == "http" and pendentes:
                await asyncio.to_thread(enviar_pendentes)

    app.add_middleware(EnviarDepois)

    app.state.sincronizar_agora = sincronizar_agora

    # ------------------------------------------------------------ notificação de manhã (D-110)
    import base64 as _b64
    import json as _json
    from urllib.parse import urlparse
    from zoneinfo import ZoneInfo

    from ww.notificacao import hora_de_enviar, mensagem_manha, motivo_curto

    relogio_utc = agora_utc or (lambda: datetime.now(timezone.utc))
    chaves_vapid: dict[str, str] = {}

    def vapid() -> tuple[str, str]:
        """(privada DER base64url, pública base64url). Gerada uma vez e guardada cifrada na base de dados."""
        if not chaves_vapid:
            with Sessao() as s:
                reg = s.get(ChaveServidorDB, "vapid")
                if reg is None:
                    from cryptography.hazmat.primitives import serialization
                    from cryptography.hazmat.primitives.asymmetric import ec
                    k = ec.generate_private_key(ec.SECP256R1())
                    der = k.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption())
                    priv = _b64.urlsafe_b64encode(der).rstrip(b"=").decode()
                    reg = ChaveServidorDB(nome="vapid", valor_cifrado=cifra().encrypt(priv.encode()).decode())
                    s.add(reg)
                    s.commit()
                priv = cifra().decrypt(reg.valor_cifrado.encode()).decode()
            from cryptography.hazmat.primitives import serialization
            chave = serialization.load_der_private_key(_b64.urlsafe_b64decode(priv + "=" * (-len(priv) % 4)), None)
            pub = chave.public_key().public_bytes(serialization.Encoding.X962,  # type: ignore[union-attr]
                                                  serialization.PublicFormat.UncompressedPoint)
            chaves_vapid.update(privada=priv, publica=_b64.urlsafe_b64encode(pub).rstrip(b"=").decode())
        return chaves_vapid["privada"], chaves_vapid["publica"]

    def _enviar_push_real(sub: dict[str, Any], dados: str) -> int:
        from pywebpush import WebPushException, webpush
        try:
            r = webpush(sub, dados, vapid_private_key=vapid()[0],
                        vapid_claims={"sub": url_site or "https://wattwisecycling.app"},
                        ttl=cfg.notificacoes.validade_horas * 3600, timeout=10)
            return int(getattr(r, "status_code", 201))
        except WebPushException as e:
            return int(e.response.status_code) if e.response is not None else 0

    push = enviar_push or _enviar_push_real

    def enviar_a(s: Session, aid: int, titulo: str, corpo: str) -> tuple[int, int]:
        """Envia a todos os dispositivos do atleta; os que o serviço diz já não existirem (404/410) são apagados."""
        dados = _json.dumps({"titulo": titulo, "corpo": corpo, "url": "/"}, ensure_ascii=False)
        ok = falhou = 0
        for sub in s.scalars(select(SubscricaoPushDB).where(SubscricaoPushDB.atleta_id == aid)).all():
            estado = push({"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}}, dados)
            if 200 <= estado < 300:
                ok += 1
            else:
                falhou += 1
                if estado in (404, 410):
                    s.delete(sub)
        s.commit()
        return ok, falhou

    def falta_como_correu(s: Session, reg: AtletaDB, ontem: date) -> bool:
        voltas = [a for a in atividades(s, reg.id) if a.data == ontem]
        if not voltas or any(a.resumo.get("rpe") for a in voltas):
            return False
        tp = next((t for t in plano_de(reg, s).treinos() if t.data == ontem), None)
        return tp is not None and tp.papel in ("sessao_chave", "teste")

    def mensagem_do_dia(s: Session, reg: AtletaDB, d: date) -> Any:
        atleta = atleta_de_json(reg.perfil)
        ajuste = None
        try:     # decide o dia já com o sono/VFC/sensações que chegaram do relógio (D-112)
            r = decidir_dia(s, reg.id, d)
            if r["estado"] in ("amarelo", "vermelho"):
                ajuste = motivo_curto([x["codigo"] for x in r["sinais"]])
        except Exception:
            logging.getLogger("wattwise").exception("decisão do dia falhou antes da notificação (atleta %s)", reg.id)
        tp = next((t for t in plano_de(reg, s).treinos() if t.data == d), None)
        t = treino_proposto(s, reg.id, d, tp) if tp is not None else None
        mes_ant = nome_mes((d - timedelta(days=1)).strftime("%Y-%m")) if d.day == 1 else None
        if mes_ant and not any(a.data.month == (d - timedelta(days=1)).month and a.data.year == (d - timedelta(days=1)).year
                               for a in atividades(s, reg.id)):
            mes_ant = None                  # mês sem voltas: não há resumo para ver
        return mensagem_manha(t, papel=tp.papel if tp else None, regresso=estado_regresso(atleta.paragem, d, cfg),
                              falta_como_correu=falta_como_correu(s, reg, d - timedelta(days=1)), cfg=cfg,
                              resumo_mes=mes_ant, ajuste=ajuste)

    def enviar_notificacoes() -> int:
        """Corre de 5 em 5 min: a quem chegou a hora escolhida (hora de Portugal) e ainda não recebeu hoje."""
        n = cfg.notificacoes
        local = relogio_utc().astimezone(ZoneInfo(n.fuso))
        dia, minuto = local.date(), local.hour * 60 + local.minute
        total = 0
        with Sessao() as s:
            for aid in sorted(set(s.scalars(select(SubscricaoPushDB.atleta_id)))):
                reg = s.get(AtletaDB, aid)
                if reg is None:
                    continue
                cfg_n = reg.perfil.get("_notificacoes") or {}
                ultimo = cfg_n.get("enviada_em")
                if not hora_de_enviar(cfg_n.get("hora", n.hora_padrao), minuto, dia,
                                      date.fromisoformat(ultimo) if ultimo else None, cfg):
                    continue
                reg.perfil = {**reg.perfil, "_notificacoes": {**cfg_n, "enviada_em": dia.isoformat()}}
                s.commit()                       # marca antes de enviar: nunca duas vezes no mesmo dia
                try:
                    m = mensagem_do_dia(s, reg, dia)
                    if m is not None:
                        total += enviar_a(s, aid, m.titulo, m.corpo)[0]
                except Exception:
                    logging.getLogger("wattwise").exception("notificação de manhã falhou (atleta %s)", aid)
        return total

    app.state.enviar_notificacoes = enviar_notificacoes

    class Subscricao(BaseModel):
        endpoint: str = Field(max_length=2048)
        keys: dict[str, str]

    class Notificacoes(BaseModel):
        subscricao: Subscricao | None = None
        hora: str | None = None

    @app.get("/atletas/{aid}/notificacoes", dependencies=[Depends(dono)])
    def ver_notificacoes(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        n = s.scalar(select(func.count()).select_from(SubscricaoPushDB).where(SubscricaoPushDB.atleta_id == aid)) or 0
        return {"ativa": n > 0, "dispositivos": n, "hora": (reg.perfil.get("_notificacoes") or {}).get("hora", cfg.notificacoes.hora_padrao),
                "horas": cfg.notificacoes.horas, "chave_publica": vapid()[1]}

    @app.put("/atletas/{aid}/notificacoes", dependencies=[Depends(dono)])
    def ativar_notificacoes(aid: int, body: Notificacoes, s: Session = Depends(bd)) -> dict[str, Any]:
        reg = obter(s, aid)
        if body.hora is not None:
            if body.hora not in cfg.notificacoes.horas:
                raise HTTPException(422, "hora inválida")
            reg.perfil = {**reg.perfil, "_notificacoes": {**(reg.perfil.get("_notificacoes") or {}), "hora": body.hora}}
        if body.subscricao is not None:
            u = urlparse(body.subscricao.endpoint)
            host = (u.hostname or "").lower()
            # só serviços de notificações conhecidos: o servidor nunca faz pedidos para endereços escolhidos por terceiros
            if u.scheme != "https" or not any(host == d or host.endswith("." + d) for d in cfg.notificacoes.servicos_permitidos):
                raise HTTPException(422, "serviço de notificações desconhecido")
            k = body.subscricao.keys
            if not k.get("p256dh") or not k.get("auth") or len(k["p256dh"]) > 200 or len(k["auth"]) > 100:
                raise HTTPException(422, "subscrição inválida")
            sub = s.scalars(select(SubscricaoPushDB).where(SubscricaoPushDB.endpoint == body.subscricao.endpoint)).first()
            if sub is None:
                s.add(SubscricaoPushDB(atleta_id=aid, endpoint=body.subscricao.endpoint, p256dh=k["p256dh"], auth=k["auth"]))
            else:
                sub.atleta_id, sub.p256dh, sub.auth = aid, k["p256dh"], k["auth"]
        s.commit()
        return ver_notificacoes(aid, s)

    @app.delete("/atletas/{aid}/notificacoes", dependencies=[Depends(dono)])
    def desligar_notificacoes(aid: int, endpoint: str | None = Query(None), s: Session = Depends(bd)) -> dict[str, Any]:
        q = delete(SubscricaoPushDB).where(SubscricaoPushDB.atleta_id == aid)
        if endpoint:
            q = q.where(SubscricaoPushDB.endpoint == endpoint)
        s.execute(q)
        s.commit()
        return {"ok": True}

    @app.post("/atletas/{aid}/notificacoes/teste", dependencies=[Depends(dono)])
    def testar_notificacoes(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        obter(s, aid)
        ok, falhou = enviar_a(s, aid, "Wattwise", "As notificações estão ligadas. Até amanhã de manhã!")
        return {"enviadas": ok, "falhadas": falhou}

    # ------------------------------------------------------------ exportação de treinos e RGPD

    @app.get("/atletas/{aid}/treinos/{dia}/exportar", response_class=PlainTextResponse, dependencies=[Depends(pago)])
    def exportar_treino(aid: int, dia: date, formato: str = Query("zwo", pattern="^(zwo|erg|mrc)$"),
                        ambiente: str = Query("indoor"), s: Session = Depends(bd)) -> PlainTextResponse:
        reg = obter(s, aid)
        # o mesmo treino que o ecrã Hoje mostra: a troca do atleta ou o que o motor decidiu (já adaptado)
        r = decidir_dia(s, aid, dia)
        if r["trocado"]:
            t = lib[r["treino"]["opcoes"][0]["id"]]
        else:
            tp = finais.get((aid, dia))
            if tp is None or tp.papel == "prova":
                raise HTTPException(404, "não há treino para exportar neste dia")
            t = tp.opcoes().get(ambiente) or tp.treino
        atleta = atleta_de_json(reg.perfil)
        if formato == "erg":
            ftp = ftp_em_vigor(atleta, dia)
            if not ftp:
                raise HTTPException(422, "o ERG precisa do FTP")
            texto = para_erg(t, ftp)
        else:
            texto = para_zwo(t) if formato == "zwo" else para_mrc(t)
        return PlainTextResponse(texto, headers={"Content-Disposition": f'attachment; filename="{nome_ficheiro(t, formato)}"'})

    @app.get("/atletas/{aid}/exportar", dependencies=[Depends(dono)])
    def exportar_dados(aid: int, s: Session = Depends(bd)) -> dict[str, Any]:
        """Todos os dados do atleta (RGPD, spec 9)."""
        reg = obter(s, aid)
        return {
            "perfil": reg.perfil, "criado": reg.criado.isoformat(),
            "consentimentos": [{"tipo": c.tipo, "versao": c.versao_texto, "quando": c.quando.isoformat()}
                               for c in s.scalars(select(ConsentimentoDB).where(ConsentimentoDB.atleta_id == aid))],
            "atividades": [{"id": a.id, "inicio": a.inicio.isoformat(), "carga": a.carga, "resumo": a.resumo}
                           for a in s.scalars(select(AtividadeDB).where(AtividadeDB.atleta_id == aid))],
            "bem_estar": [{"data": b.data.isoformat(), **b.dados}
                          for b in s.scalars(select(BemEstarDB).where(BemEstarDB.atleta_id == aid))],
            "outras_atividades": [{"data": o.data.isoformat(), "tipo": o.tipo, "duracao_s": o.duracao_s, "carga": o.carga}
                                  for o in s.scalars(select(OutraAtividadeDB).where(OutraAtividadeDB.atleta_id == aid))],
            "decisoes": [{"data": x.data.isoformat(), "registo": x.registo, "escolha": x.escolha}
                         for x in s.scalars(select(DecisaoDB).where(DecisaoDB.atleta_id == aid))],
        }

    @app.delete("/atletas/{aid}", status_code=204, dependencies=[Depends(dono)])
    def apagar(aid: int, s: Session = Depends(bd)) -> None:
        """Apaga TODOS os dados do atleta, incluindo ficheiros FIT e auditoria (RGPD; D-018)."""
        obter(s, aid)
        apagar_atleta(s, aid)
        s.commit()

    def apagar_atleta(s: Session, aid: int) -> None:
        revogar(s, aid)
        s.execute(update(ContaDB).where(ContaDB.atleta_id == aid).values(atleta_id=None))
        for m in (DecisaoDB, TrocaDB, ConviteDB, BemEstarDB, AtividadeDB, OutraAtividadeDB, LigacaoIntervalsDB, TokenIntervalsDB, ConsentimentoDB):
            s.execute(delete(m).where(m.atleta_id == aid))
        s.execute(delete(AtletaDB).where(AtletaDB.id == aid))

    @app.delete("/eu", status_code=204)
    def apagar_conta(conta: ContaDB = Depends(conta_atual), s: Session = Depends(bd)) -> None:
        """Apaga a conta e todos os dados de treino e saúde dela (RGPD)."""
        if conta.atleta_id is not None:
            apagar_atleta(s, conta.atleta_id)
        s.execute(delete(SessaoDB).where(SessaoDB.conta_id == conta.id))
        s.execute(delete(RecuperacaoDB).where(RecuperacaoDB.conta_id == conta.id))
        sub = s.get(SubscricaoDB, conta.id)
        if sub is not None and sub.subscricao and sub.estado not in ("canceled", "incomplete_expired") and stripe_cli is not None:
            try:
                stripe_cli.cancelar(sub.subscricao)       # apagar a conta não pode deixar uma cobrança ativa
            except ErroStripe:
                logging.getLogger("wattwise").error("não foi possível cancelar a subscrição %s no Stripe", sub.subscricao)
        s.execute(delete(SubscricaoDB).where(SubscricaoDB.conta_id == conta.id))
        s.execute(delete(IsencaoDB).where(IsencaoDB.conta_id == conta.id))
        s.execute(delete(ContaDB).where(ContaDB.id == conta.id))
        s.commit()

    @app.get("/saude")
    def saude() -> dict[str, str]:
        return {"estado": "ok", "versao_config": cfg.versao, "versao_motor": cfg.motor.versao}

    return app


app = criar_app(__import__("os").environ.get("WATTWISE_BD", "sqlite:///./wattwise_dev.db"))
