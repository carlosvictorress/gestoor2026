# controle_sistema_routes.py
"""
Módulo de Controle Geral do Sistema (Gestor 360)
------------------------------------------------
Gerencia:
- Modo de manutenção global (imediato e agendado, com previsão de retorno)
- Modo somente leitura (congelamento de gravações POST/PUT/PATCH/DELETE)
- Bloqueio granular por módulo, perfil ou secretaria
- Logout global forçado (invalidação de sessões não-admin via versao_sessao)
- Suspensão individual rápida de usuários (User.ativo)
- Central de Alertas Pop-up (ComunicadoSistema + registro de ciência ComunicadoLeitura)
- Banner fixo institucional no topo
- Monitoramento de usuários online (com throttling de 120s para Supabase)

Projetado para Railway (Gunicorn multi-worker, UTC) + Supabase (PostgreSQL).
"""

import json
import time
from datetime import datetime, timedelta
from functools import wraps

import pytz
from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import text

from extensions import db
from models import (
    ComunicadoLeitura,
    ComunicadoSistema,
    ConfiguracaoSistema,
    Log,
    Secretaria,
    User,
)

controle_sistema_bp = Blueprint("controle_sistema", __name__)

TZ_BR = pytz.timezone("America/Sao_Paulo")
CACHE_TTL_SEGUNDOS = 3  # Curto para sincronizar rapidamente entre os 4 workers do Gunicorn no Railway
ONLINE_JANELA_MINUTOS = 10
THROTTLE_LAST_SEEN_SEGUNDOS = 120

_cache_estado_sistema = {
    "data": None,
    "timestamp": 0.0,
}


# ===================================================================
# Catálogo de Módulos e Perfis do Gestor 360
# ===================================================================

MODULOS_SISTEMA = [
    {
        "key": "rh",
        "nome": "RH, Servidores & Ponto",
        "icone": "bi-people-fill",
        "blueprints": ["frequencia"],
        "path_prefixes": ["/servidor", "/servidores", "/requerimento", "/requerimentos", "/ponto", "/frequencia"],
    },
    {
        "key": "combustivel",
        "nome": "Combustível & Frota",
        "icone": "bi-fuel-pump-fill",
        "blueprints": ["motoristas"],
        "path_prefixes": ["/veiculo", "/veiculos", "/abastecimento", "/abastecimentos", "/posto", "/postos", "/ordens", "/motoristas"],
    },
    {
        "key": "merenda",
        "nome": "Merenda Escolar, Gás & PNAE",
        "icone": "bi-cup-hot-fill",
        "blueprints": ["merenda", "gas", "auditoria_pnae"],
        "path_prefixes": ["/merenda", "/gas"],
    },
    {
        "key": "patrimonio",
        "nome": "Patrimônio",
        "icone": "bi-building-check",
        "blueprints": ["patrimonio"],
        "path_prefixes": ["/patrimonio"],
    },
    {
        "key": "almoxarifado",
        "nome": "Almoxarifado",
        "icone": "bi-box-seam-fill",
        "blueprints": ["almoxarifado"],
        "path_prefixes": ["/almoxarifado"],
    },
    {
        "key": "contratos",
        "nome": "Contratos & Fiscalização",
        "icone": "bi-file-earmark-text-fill",
        "blueprints": ["contratos", "fiscal"],
        "path_prefixes": ["/contratos", "/fiscal"],
    },
    {
        "key": "protocolo",
        "nome": "Protocolo",
        "icone": "bi-folder2-open",
        "blueprints": ["protocolo"],
        "path_prefixes": ["/protocolo"],
    },
    {
        "key": "transporte",
        "nome": "Transporte Escolar & Solicitações",
        "icone": "bi-bus-front-fill",
        "blueprints": ["transporte", "solicitacao"],
        "path_prefixes": ["/transporte", "/solicitacao"],
    },
    {
        "key": "academico",
        "nome": "Acadêmico & Escolas",
        "icone": "bi-mortarboard-fill",
        "blueprints": ["academico", "escola"],
        "path_prefixes": ["/academico", "/escolas"],
    },
    {
        "key": "caee",
        "nome": "CAEE",
        "icone": "bi-heart-pulse-fill",
        "blueprints": ["caee"],
        "path_prefixes": ["/caee"],
    },
    {
        "key": "contas",
        "nome": "Contas & Financeiro",
        "icone": "bi-cash-coin",
        "blueprints": ["contas"],
        "path_prefixes": ["/contas"],
    },
    {
        "key": "assinatura",
        "nome": "Assinatura Digital",
        "icone": "bi-pen-fill",
        "blueprints": ["assinatura"],
        "path_prefixes": ["/assinatura"],
    },
    {
        "key": "helpdesk",
        "nome": "Help Desk / TI",
        "icone": "bi-headset",
        "blueprints": ["helpdesk"],
        "path_prefixes": ["/helpdesk", "/chamados"],
    },
    {
        "key": "whatsapp",
        "nome": "Atendimento / WhatsApp",
        "icone": "bi-whatsapp",
        "blueprints": ["whatsapp"],
        "path_prefixes": ["/atendimento"],
    },
]

MODULOS_POR_KEY = {m["key"]: m for m in MODULOS_SISTEMA}

PERFIS_BLOQUEAVEIS = [
    ("RH", "RH"),
    ("Combustivel", "Combustível (Gestor)"),
    ("COMBUSTIVEL - FRENTISTA", "Combustível - Frentista"),
    ("Frentista", "Frentista (Legado)"),
    ("Posto", "Posto (Legado)"),
    ("Merenda Escolar", "Merenda Escolar & Agricultura"),
    ("Patrimonio", "Patrimônio"),
    ("almoxarifado", "Almoxarifado"),
    ("CAEE", "CAEE"),
    ("Fiscal", "Fiscal de Contratos"),
    ("Academico", "Acadêmico"),
    ("operador", "Operador (Básico)"),
]


# ===================================================================
# Helpers de Data/Hora (Brasília), JSON, IP e Auditoria
# ===================================================================

def agora_br():
    """Retorna datetime naive no horário oficial de Brasília (America/Sao_Paulo)."""
    return datetime.now(TZ_BR).replace(tzinfo=None)


def parse_datetime_local(valor):
    """Converte string de input datetime-local ('YYYY-MM-DDTHH:MM') em datetime naive BR."""
    if not valor or not str(valor).strip():
        return None
    texto = str(valor).strip()
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(texto, fmt)
        except ValueError:
            continue
    return None


def format_datetime_local(dt):
    if not dt:
        return ""
    return dt.strftime("%Y-%m-%dT%H:%M")


def parse_json_list(raw):
    if not raw:
        return []
    if isinstance(raw, list):
        return raw
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except Exception:
        return []


def obter_ip_cliente():
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()[:45]
    return (request.remote_addr or "")[:45]


def registrar_log_controle(acao):
    try:
        username = session.get("username", "Sistema")
        entry = Log(
            username=username,
            action=acao[:255],
            ip_address=obter_ip_cliente(),
        )
        db.session.add(entry)
        db.session.commit()
    except Exception as exc:
        print(f"[ControleSistema] Aviso ao registrar log: {exc}")
        db.session.rollback()


def _is_ajax_request(req):
    if req.is_json:
        return True
    if req.headers.get("X-Requested-With") == "XMLHttpRequest":
        return True
    accept = (req.headers.get("Accept") or "").lower()
    if "application/json" in accept and "text/html" not in accept:
        return True
    if req.path.startswith("/api/"):
        return True
    return False


# ===================================================================
# Decoradores Seguros (usando session — padrão do Gestor 360)
# ===================================================================

def admin_only_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Por favor, faça login para acessar esta página.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            flash("Você não tem permissão para acessar o Controle do Sistema.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)

    return decorated


# ===================================================================
# Migração Segura Automática (Railway 4 Workers + Supabase PostgreSQL + SQLite)
# ===================================================================

def garantir_schema_controle_sistema(app_instance):
    """
    Garante tabelas e colunas do Controle do Sistema no startup.
    - Em PostgreSQL/Supabase: usa pg_try_advisory_lock para evitar corrida entre os 4 workers do Gunicorn,
      além de CREATE TABLE IF NOT EXISTS e ALTER TABLE ... ADD COLUMN IF NOT EXISTS (com aspas em "user").
    - Em SQLite: verifica PRAGMA table_info e adiciona apenas colunas faltantes.
    """
    with app_instance.app_context():
        dialect = db.engine.dialect.name
        lock_acquired = False

        try:
            if dialect == "postgresql":
                with db.engine.begin() as conn:
                    lock_acquired = bool(conn.execute(text("SELECT pg_try_advisory_lock(3609001)")).scalar())
                if not lock_acquired:
                    # Outro worker do Gunicorn já está aplicando a verificação de schema
                    return

            # 1. Garante que novas tabelas (comunicado_sistema, comunicado_leitura, configuracao_sistema) existam
            db.create_all()

            # 2. Novas colunas em configuracao_sistema
            colunas_config = [
                ("manutencao_titulo", "VARCHAR(160)"),
                ("manutencao_mensagem", "TEXT"),
                ("manutencao_previsao_retorno", "TIMESTAMP"),
                ("manutencao_inicio_agendado", "TIMESTAMP"),
                ("manutencao_fim_agendado", "TIMESTAMP"),
                ("bloquear_portal_setor", "BOOLEAN DEFAULT TRUE"),
                ("modo_somente_leitura", "BOOLEAN DEFAULT FALSE"),
                ("somente_leitura_mensagem", "TEXT"),
                ("modulos_bloqueados", "TEXT"),
                ("perfis_bloqueados", "TEXT"),
                ("secretarias_bloqueadas", "TEXT"),
                ("banner_ativo", "BOOLEAN DEFAULT FALSE"),
                ("banner_tipo", "VARCHAR(20) DEFAULT 'warning'"),
                ("banner_mensagem", "TEXT"),
                ("versao_sessao", "INTEGER DEFAULT 1"),
                ("atualizado_por", "VARCHAR(80)"),
                ("atualizado_em", "TIMESTAMP"),
            ]

            colunas_user = [
                ("ativo", "BOOLEAN DEFAULT TRUE"),
                ("ultimo_acesso", "TIMESTAMP"),
                ("ultima_rota", "VARCHAR(150)"),
            ]

            if dialect == "postgresql":
                with db.engine.begin() as conn:
                    for col_nome, col_tipo in colunas_config:
                        conn.execute(
                            text(f'ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "{col_nome}" {col_tipo};')
                        )
                    for col_nome, col_tipo in colunas_user:
                        conn.execute(
                            text(f'ALTER TABLE "user" ADD COLUMN IF NOT EXISTS "{col_nome}" {col_tipo};')
                        )
                    conn.execute(text('UPDATE "user" SET ativo = TRUE WHERE ativo IS NULL;'))
                    conn.execute(text('UPDATE configuracao_sistema SET versao_sessao = 1 WHERE versao_sessao IS NULL;'))
            else:
                # SQLite local
                with db.engine.begin() as conn:
                    existentes_cfg = {
                        row[1] for row in conn.execute(text("PRAGMA table_info(configuracao_sistema)")).fetchall()
                    }
                    for col_nome, col_tipo in colunas_config:
                        if col_nome not in existentes_cfg:
                            conn.execute(text(f'ALTER TABLE configuracao_sistema ADD COLUMN "{col_nome}" {col_tipo};'))

                    existentes_usr = {
                        row[1] for row in conn.execute(text('PRAGMA table_info("user")')).fetchall()
                    }
                    for col_nome, col_tipo in colunas_user:
                        if col_nome not in existentes_usr:
                            conn.execute(text(f'ALTER TABLE "user" ADD COLUMN "{col_nome}" {col_tipo};'))

                    conn.execute(text('UPDATE "user" SET ativo = 1 WHERE ativo IS NULL;'))
                    conn.execute(text('UPDATE configuracao_sistema SET versao_sessao = 1 WHERE versao_sessao IS NULL;'))

            # 3. Garante registro GLOBAL em configuracao_sistema
            cfg = ConfiguracaoSistema.query.filter_by(chave_unica="GLOBAL").first()
            if not cfg:
                cfg = ConfiguracaoSistema(
                    chave_unica="GLOBAL",
                    manutencao_ativa=False,
                    manutencao_titulo="Sistema em Manutenção Programada",
                    manutencao_mensagem=(
                        "O Gestor 360 está passando por atualizações técnicas para melhorar "
                        "o desempenho e a segurança. Voltaremos a operar normalmente em breve."
                    ),
                    bloquear_portal_setor=True,
                    modo_somente_leitura=False,
                    somente_leitura_mensagem=(
                        "O sistema está temporariamente em Modo Somente Leitura para fechamento/auditoria. "
                        "Consultas e relatórios continuam disponíveis, mas cadastros e alterações estão pausados."
                    ),
                    banner_ativo=False,
                    banner_tipo="warning",
                    versao_sessao=1,
                    exibir_alerta=False,
                    mensagem_alerta="",
                )
                db.session.add(cfg)
                db.session.commit()

            # 4. Migração amigável: se havia alerta legado ativo e nenhum comunicado cadastrado, cria 1 comunicado equivalente
            if cfg.exibir_alerta and (cfg.mensagem_alerta or "").strip():
                if ComunicadoSistema.query.count() == 0:
                    com = ComunicadoSistema(
                        titulo="Comunicado do Sistema",
                        mensagem=cfg.mensagem_alerta.strip(),
                        tipo="info",
                        frequencia="diario",
                        exigir_ciencia=False,
                        ativo=True,
                        criado_por="Migração Automática",
                        criado_em=agora_br(),
                    )
                    db.session.add(com)
                    db.session.commit()

        except Exception as exc:
            print(f"[ControleSistema] Aviso ao garantir schema: {exc}")
            db.session.rollback()
        finally:
            if dialect == "postgresql" and lock_acquired:
                try:
                    with db.engine.begin() as conn:
                        conn.execute(text("SELECT pg_advisory_unlock(3609001)"))
                except Exception:
                    pass


# ===================================================================
# Cache Curto Multi-Worker (Railway + Supabase)
# ===================================================================

def invalidar_cache_estado_sistema():
    _cache_estado_sistema["data"] = None
    _cache_estado_sistema["timestamp"] = 0.0


def obter_ou_criar_config_global():
    cfg = ConfiguracaoSistema.query.filter_by(chave_unica="GLOBAL").first()
    if not cfg:
        cfg = ConfiguracaoSistema(
            chave_unica="GLOBAL",
            manutencao_ativa=False,
            versao_sessao=1,
            bloquear_portal_setor=True,
        )
        db.session.add(cfg)
        db.session.commit()
    return cfg


def obter_estado_sistema_cached(forcar_banco=False):
    agora_ts = time.time()
    if (
        not forcar_banco
        and _cache_estado_sistema["data"] is not None
        and (agora_ts - _cache_estado_sistema["timestamp"]) < CACHE_TTL_SEGUNDOS
    ):
        return _cache_estado_sistema["data"]

    try:
        cfg = ConfiguracaoSistema.query.filter_by(chave_unica="GLOBAL").first()
        if not cfg:
            return None

        agora = agora_br()

        # Verifica se manutenção está ativa manualmente OU dentro da janela agendada
        agendada_ativa = False
        if cfg.manutencao_inicio_agendado and cfg.manutencao_fim_agendado:
            agendada_ativa = cfg.manutencao_inicio_agendado <= agora <= cfg.manutencao_fim_agendado
        elif cfg.manutencao_inicio_agendado and not cfg.manutencao_fim_agendado:
            agendada_ativa = agora >= cfg.manutencao_inicio_agendado

        manutencao_efetiva = bool(cfg.manutencao_ativa) or agendada_ativa

        # Previsão de retorno efetiva (usa previsão explícita ou o fim agendado)
        previsao_retorno = cfg.manutencao_previsao_retorno or (cfg.manutencao_fim_agendado if agendada_ativa else None)

        # Comunicados ativos (armazenados no cache curto para economizar queries no Supabase)
        comunicados_ativos = []
        for com in (
            ComunicadoSistema.query.filter_by(ativo=True)
            .order_by(ComunicadoSistema.id.desc())
            .all()
        ):
            if com.inicio_em and agora < com.inicio_em:
                continue
            if com.fim_em and agora > com.fim_em:
                continue
            comunicados_ativos.append(
                {
                    "id": com.id,
                    "titulo": com.titulo,
                    "mensagem": com.mensagem,
                    "tipo": com.tipo or "info",
                    "frequencia": com.frequencia or "uma_vez",
                    "exigir_ciencia": bool(com.exigir_ciencia) or com.frequencia == "ciencia_obrigatoria",
                    "publico_roles": parse_json_list(com.publico_roles),
                    "publico_secretarias": [int(x) for x in parse_json_list(com.publico_secretarias) if str(x).isdigit()],
                    "link_texto": com.link_texto or "",
                    "link_url": com.link_url or "",
                }
            )

        # Usuários suspensos (IDs) — permite bloqueio instantâneo sem query extra por requisição
        suspensos_rows = db.session.query(User.id).filter(User.ativo == False).all()  # noqa: E712
        usuarios_suspensos_ids = {r[0] for r in suspensos_rows}

        dados = {
            "manutencao_ativa": bool(cfg.manutencao_ativa),
            "manutencao_agendada_ativa": agendada_ativa,
            "manutencao_efetiva": manutencao_efetiva,
            "manutencao_titulo": cfg.manutencao_titulo or "Estamos em Manutenção",
            "manutencao_mensagem": cfg.manutencao_mensagem
            or "O sistema está passando por atualizações importantes para melhorar sua experiência. Voltaremos a operar normalmente em breve.",
            "manutencao_previsao_retorno": previsao_retorno,
            "manutencao_previsao_iso": previsao_retorno.strftime("%Y-%m-%dT%H:%M:%S") if previsao_retorno else "",
            "manutencao_previsao_br": previsao_retorno.strftime("%d/%m/%Y às %H:%M") if previsao_retorno else "",
            "bloquear_portal_setor": True if cfg.bloquear_portal_setor is None else bool(cfg.bloquear_portal_setor),
            "modo_somente_leitura": bool(cfg.modo_somente_leitura),
            "somente_leitura_mensagem": cfg.somente_leitura_mensagem
            or "O sistema está em Modo Somente Leitura. Alterações e cadastros estão temporariamente pausados.",
            "modulos_bloqueados": parse_json_list(cfg.modulos_bloqueados),
            "perfis_bloqueados": parse_json_list(cfg.perfis_bloqueados),
            "secretarias_bloqueadas": [int(x) for x in parse_json_list(cfg.secretarias_bloqueadas) if str(x).isdigit()],
            "banner_ativo": bool(cfg.banner_ativo) and bool((cfg.banner_mensagem or "").strip()),
            "banner_tipo": cfg.banner_tipo or "warning",
            "banner_mensagem": (cfg.banner_mensagem or "").strip(),
            "versao_sessao": cfg.versao_sessao or 1,
            "comunicados_ativos": comunicados_ativos,
            "usuarios_suspensos_ids": usuarios_suspensos_ids,
        }

        _cache_estado_sistema["data"] = dados
        _cache_estado_sistema["timestamp"] = agora_ts
        return dados
    except Exception as exc:
        print(f"[ControleSistema] Erro ao ler estado do sistema: {exc}")
        db.session.rollback()
        return None


# ===================================================================
# Identificação de Módulo por Endpoint / Path
# ===================================================================

def identificar_modulo_requisicao(endpoint, path):
    ep = endpoint or ""
    p = (path or "").lower()
    bp_name = ep.split(".", 1)[0] if "." in ep else ""

    for mod in MODULOS_SISTEMA:
        if bp_name and bp_name in mod["blueprints"]:
            return mod
        for prefix in mod["path_prefixes"]:
            if p == prefix or p.startswith(prefix + "/"):
                return mod
    return None


# ===================================================================
# Middleware Global (chamado via @app.before_request em app.py)
# ===================================================================

def _resposta_manutencao(
    titulo,
    mensagem,
    previsao_br="",
    previsao_iso="",
    tipo_bloqueio="manutencao",
    permitir_voltar_painel=False,
):
    if _is_ajax_request(request):
        return (
            jsonify(
                {
                    "error": mensagem,
                    "titulo": titulo,
                    "tipo_bloqueio": tipo_bloqueio,
                    "previsao_retorno": previsao_br,
                }
            ),
            503,
        )
    return (
        render_template(
            "manutencao.html",
            titulo=titulo,
            mensagem=mensagem,
            previsao_br=previsao_br,
            previsao_iso=previsao_iso,
            tipo_bloqueio=tipo_bloqueio,
            permitir_voltar_painel=permitir_voltar_painel,
        ),
        503,
    )


def _atualizar_presenca_online_throttled():
    """Atualiza ultimo_acesso no banco no máximo a cada 120s por usuário (economia de conexões no Supabase)."""
    user_id = session.get("user_id")
    if not user_id:
        return
    agora_ts = time.time()
    ultimo_ts = session.get("_last_seen_ts", 0)
    if (agora_ts - ultimo_ts) < THROTTLE_LAST_SEEN_SEGUNDOS:
        return
    try:
        rota = (request.path or "/")[:150]
        db.session.execute(
            text('UPDATE "user" SET ultimo_acesso = :dt, ultima_rota = :rota WHERE id = :uid'),
            {"dt": agora_br(), "rota": rota, "uid": int(user_id)},
        )
        db.session.commit()
        session["_last_seen_ts"] = agora_ts
    except Exception:
        db.session.rollback()


def verificar_status_sistema_middleware():
    endpoint = request.endpoint or ""
    path = request.path or ""

    # 1. Ignora arquivos estáticos e rotas essenciais sem fazer query no banco
    if (
        endpoint in ("static", "uploaded_file", "logout", "reset_request", "reset_token", "renovar_licenca")
        or path.startswith("/static/")
        or path.startswith("/uploads/")
        or endpoint == "controle_sistema.marcar_comunicado_lido"
    ):
        return None

    estado = obter_estado_sistema_cached()
    if not estado:
        return None

    # 2. Portal secundário de Solicitação de Veículos por Setor (/solicitacao/login, etc.)
    if (
        estado["manutencao_efetiva"]
        and estado["bloquear_portal_setor"]
        and endpoint.startswith("solicitacao.")
        and not (session.get("logged_in") and session.get("role") == "admin")
    ):
        return _resposta_manutencao(
            titulo=estado["manutencao_titulo"],
            mensagem=estado["manutencao_mensagem"],
            previsao_br=estado["manutencao_previsao_br"],
            previsao_iso=estado["manutencao_previsao_iso"],
            tipo_bloqueio="manutencao",
        )

    # 3. Rota de login permanece acessível (GET mostra aviso; POST trata bloqueio de não-admin no app.py)
    if endpoint == "login":
        return None

    # 4. Se o usuário não está logado, deixa o fluxo normal de @login_required agir
    if not session.get("logged_in"):
        return None

    user_role = session.get("role")
    user_id = session.get("user_id")
    secretaria_id = session.get("secretaria_id")

    # 5. Atualiza presença online com throttling (inclui admin para aparecer no painel)
    _atualizar_presenca_online_throttled()

    # 6. Administradores nunca são bloqueados pelo Controle do Sistema
    if user_role == "admin":
        return None

    # 7. Usuário suspenso individualmente?
    if user_id and int(user_id) in estado["usuarios_suspensos_ids"]:
        session.clear()
        if _is_ajax_request(request):
            return jsonify({"error": "Seu acesso foi temporariamente suspenso pela administração."}), 403
        flash("Seu acesso foi temporariamente suspenso pela administração. Contate o suporte.", "danger")
        return redirect(url_for("login"))

    # 8. Logout Global Forçado (versao_sessao)?
    sessao_v = session.get("versao_sessao")
    if sessao_v is None:
        # Sessões antigas emitidas antes da atualização recebem a versão atual somente se versao == 1;
        # se admin já disparou logout global (versao > 1), derruba também.
        if estado["versao_sessao"] > 1:
            session.clear()
            if _is_ajax_request(request):
                return jsonify({"error": "Sessão encerrada pelo administrador."}), 401
            flash("Sua sessão foi encerrada pelo administrador. Faça login novamente.", "warning")
            return redirect(url_for("login"))
        session["versao_sessao"] = estado["versao_sessao"]
    elif int(sessao_v) < int(estado["versao_sessao"]):
        session.clear()
        if _is_ajax_request(request):
            return jsonify({"error": "Sessão encerrada pelo administrador."}), 401
        flash("Sua sessão foi encerrada pelo administrador. Faça login novamente.", "warning")
        return redirect(url_for("login"))

    # 9. Modo de Manutenção Global (manual ou agendado)
    if estado["manutencao_efetiva"]:
        return _resposta_manutencao(
            titulo=estado["manutencao_titulo"],
            mensagem=estado["manutencao_mensagem"],
            previsao_br=estado["manutencao_previsao_br"],
            previsao_iso=estado["manutencao_previsao_iso"],
            tipo_bloqueio="manutencao",
        )

    # 10. Bloqueio por Perfil de Acesso
    if user_role and user_role in estado["perfis_bloqueados"]:
        return _resposta_manutencao(
            titulo="Acesso Temporariamente Restrito",
            mensagem=(
                f"O acesso para o perfil '{user_role}' está temporariamente bloqueado pela administração. "
                "Tente novamente mais tarde."
            ),
            previsao_br=estado["manutencao_previsao_br"],
            previsao_iso=estado["manutencao_previsao_iso"],
            tipo_bloqueio="perfil",
        )

    # 11. Bloqueio por Secretaria
    if secretaria_id and int(secretaria_id) in estado["secretarias_bloqueadas"]:
        return _resposta_manutencao(
            titulo="Acesso da Secretaria Pausado",
            mensagem=(
                "O acesso ao sistema para a sua secretaria está temporariamente bloqueado pela administração. "
                "Tente novamente em breve."
            ),
            previsao_br=estado["manutencao_previsao_br"],
            previsao_iso=estado["manutencao_previsao_iso"],
            tipo_bloqueio="secretaria",
        )

    # 12. Bloqueio Granular por Módulo
    if estado["modulos_bloqueados"]:
        modulo = identificar_modulo_requisicao(endpoint, path)
        if modulo and modulo["key"] in estado["modulos_bloqueados"]:
            return _resposta_manutencao(
                titulo=f"Módulo em Manutenção: {modulo['nome']}",
                mensagem=(
                    f"O módulo {modulo['nome']} está temporariamente indisponível para manutenção. "
                    "Os demais módulos do Gestor 360 continuam funcionando normalmente."
                ),
                previsao_br=estado["manutencao_previsao_br"],
                previsao_iso=estado["manutencao_previsao_iso"],
                tipo_bloqueio="modulo",
                permitir_voltar_painel=True,
            )

    # 13. Modo Somente Leitura (bloqueia gravações POST/PUT/PATCH/DELETE)
    if estado["modo_somente_leitura"] and request.method in ("POST", "PUT", "PATCH", "DELETE"):
        msg_ro = estado["somente_leitura_mensagem"]
        if _is_ajax_request(request):
            return jsonify({"error": msg_ro, "readonly": True}), 423
        flash(msg_ro, "warning")
        destino = request.referrer or url_for("dashboard")
        return redirect(destino)

    return None


# ===================================================================
# Context Processor Global (injeta Banner, Aviso Admin e Pop-ups)
# ===================================================================

def obter_comunicados_pendentes_para_sessao(estado):
    if not estado or not session.get("logged_in"):
        return []

    comunicados_ativos = estado.get("comunicados_ativos") or []
    if not comunicados_ativos:
        return []

    user_id = session.get("user_id")
    user_role = session.get("role")
    secretaria_id = session.get("secretaria_id")

    # Filtra comunicados aplicáveis ao público do usuário
    aplicaveis = []
    for com in comunicados_ativos:
        roles = com["publico_roles"]
        secs = com["publico_secretarias"]
        if roles and user_role not in roles:
            continue
        if secs and (not secretaria_id or int(secretaria_id) not in secs):
            continue
        aplicaveis.append(com)

    if not aplicaveis or not user_id:
        return []

    vistos_sessao = set(session.get("comunicados_vistos_sessao", []))
    ids_checar_db = [c["id"] for c in aplicaveis if c["frequencia"] != "cada_login"]

    leituras_por_com = {}
    if ids_checar_db:
        try:
            leituras = (
                ComunicadoLeitura.query.filter(
                    ComunicadoLeitura.user_id == int(user_id),
                    ComunicadoLeitura.comunicado_id.in_(ids_checar_db),
                )
                .order_by(ComunicadoLeitura.lido_em.desc())
                .all()
            )
            for l in leituras:
                if l.comunicado_id not in leituras_por_com:
                    leituras_por_com[l.comunicado_id] = l
        except Exception as exc:
            print(f"[ControleSistema] Aviso ao buscar leituras: {exc}")
            db.session.rollback()
            return []

    hoje_br = agora_br().date()
    pendentes = []

    for com in aplicaveis:
        cid = com["id"]
        freq = com["frequencia"]
        leitura = leituras_por_com.get(cid)

        if freq == "cada_login":
            if cid not in vistos_sessao:
                pendentes.append(com)
        elif freq == "diario":
            if not leitura or (leitura.lido_em and leitura.lido_em.date() < hoje_br):
                pendentes.append(com)
        elif freq == "ciencia_obrigatoria":
            if not leitura or not leitura.confirmado_ciencia:
                pendentes.append(com)
        else:  # 'uma_vez'
            if not leitura:
                pendentes.append(com)

    return pendentes


def injetar_contexto_sistema():
    endpoint = request.endpoint or ""
    if endpoint == "static":
        return {}

    estado = obter_estado_sistema_cached()
    if not estado:
        return {
            "sistema_estado": None,
            "comunicados_pendentes": [],
        }

    # Evita exibir pop-up na própria tela de manutenção ou de login
    pendentes = []
    if session.get("logged_in") and endpoint not in ("login", "logout"):
        pendentes = obter_comunicados_pendentes_para_sessao(estado)

    return {
        "sistema_estado": estado,
        "comunicados_pendentes": pendentes,
    }


# ===================================================================
# Rotas do Painel Administrativo (/admin/controle-sistema)
# ===================================================================

@controle_sistema_bp.route("/admin/controle-sistema", methods=["GET", "POST"])
@controle_sistema_bp.route("/admin/controle_sistema", methods=["GET", "POST"])
@admin_only_required
def painel_controle_sistema():
    config = obter_ou_criar_config_global()

    if request.method == "POST":
        secao = request.form.get("secao", "geral")

        if secao == "manutencao":
            config.manutencao_ativa = "manutencao_ativa" in request.form
            config.manutencao_titulo = (request.form.get("manutencao_titulo") or "").strip() or "Estamos em Manutenção"
            config.manutencao_mensagem = (request.form.get("manutencao_mensagem") or "").strip()
            config.manutencao_previsao_retorno = parse_datetime_local(request.form.get("manutencao_previsao_retorno"))
            config.manutencao_inicio_agendado = parse_datetime_local(request.form.get("manutencao_inicio_agendado"))
            config.manutencao_fim_agendado = parse_datetime_local(request.form.get("manutencao_fim_agendado"))
            config.bloquear_portal_setor = "bloquear_portal_setor" in request.form
            config.modo_somente_leitura = "modo_somente_leitura" in request.form
            config.somente_leitura_mensagem = (request.form.get("somente_leitura_mensagem") or "").strip()
            config.atualizado_por = session.get("username")
            config.atualizado_em = agora_br()

            db.session.commit()
            invalidar_cache_estado_sistema()

            status_m = "ATIVADA" if config.manutencao_ativa else "DESATIVADA"
            status_ro = "ATIVO" if config.modo_somente_leitura else "INATIVO"
            registrar_log_controle(
                f"Atualizou Controle do Sistema: Manutenção={status_m}, Somente Leitura={status_ro}."
            )
            flash("Configurações de manutenção e operação salvas com sucesso!", "success")
            return redirect(url_for("controle_sistema.painel_controle_sistema", tab="manutencao"))

        elif secao == "bloqueios":
            modulos_sel = [m for m in request.form.getlist("modulos_bloqueados") if m in MODULOS_POR_KEY]
            perfis_sel = [p for p in request.form.getlist("perfis_bloqueados") if p and p != "admin"]
            secs_sel = [int(s) for s in request.form.getlist("secretarias_bloqueadas") if str(s).isdigit()]

            config.modulos_bloqueados = json.dumps(modulos_sel)
            config.perfis_bloqueados = json.dumps(perfis_sel)
            config.secretarias_bloqueadas = json.dumps(secs_sel)
            config.atualizado_por = session.get("username")
            config.atualizado_em = agora_br()

            db.session.commit()
            invalidar_cache_estado_sistema()

            registrar_log_controle(
                f"Atualizou bloqueios granulares: {len(modulos_sel)} módulo(s), {len(perfis_sel)} perfil(is), {len(secs_sel)} secretaria(s)."
            )
            flash("Regras de bloqueio granular atualizadas com sucesso!", "success")
            return redirect(url_for("controle_sistema.painel_controle_sistema", tab="bloqueios"))

        elif secao == "banner":
            config.banner_ativo = "banner_ativo" in request.form
            tipo_b = request.form.get("banner_tipo", "warning")
            config.banner_tipo = tipo_b if tipo_b in ("info", "warning", "danger", "success") else "warning"
            config.banner_mensagem = (request.form.get("banner_mensagem") or "").strip()
            config.atualizado_por = session.get("username")
            config.atualizado_em = agora_br()

            db.session.commit()
            invalidar_cache_estado_sistema()

            registrar_log_controle(
                f"Atualizou Banner Fixo do Sistema: {'ATIVO' if config.banner_ativo else 'INATIVO'}."
            )
            flash("Configuração do banner fixo atualizada com sucesso!", "success")
            return redirect(url_for("controle_sistema.painel_controle_sistema", tab="alertas"))

    # GET: carrega dados diretamente do banco (sem cache) para o admin ver o estado real instantaneamente
    estado_atual = obter_estado_sistema_cached(forcar_banco=True)
    secretarias = Secretaria.query.order_by(Secretaria.nome).all()
    comunicados = ComunicadoSistema.query.order_by(ComunicadoSistema.id.desc()).all()

    # Contagem de leituras por comunicado
    leituras_counts = {}
    if comunicados:
        rows = (
            db.session.query(
                ComunicadoLeitura.comunicado_id,
                db.func.count(db.func.distinct(ComunicadoLeitura.user_id)),
            )
            .group_by(ComunicadoLeitura.comunicado_id)
            .all()
        )
        leituras_counts = {cid: total for cid, total in rows}

    # Usuários e status online (últimos 10 minutos)
    limite_online = agora_br() - timedelta(minutes=ONLINE_JANELA_MINUTOS)
    usuarios = User.query.order_by(User.ultimo_acesso.desc().nullslast(), User.username.asc()).all()
    usuarios_online = [u for u in usuarios if u.ultimo_acesso and u.ultimo_acesso >= limite_online]
    usuarios_suspensos = [u for u in usuarios if u.ativo is False]

    # Logs recentes relacionados ao controle do sistema
    logs_controle = (
        Log.query.filter(
            db.or_(
                Log.action.ilike("%Controle do Sistema%"),
                Log.action.ilike("%manutenção%"),
                Log.action.ilike("%comunicado%"),
                Log.action.ilike("%bloqueio%"),
                Log.action.ilike("%Logout Global%"),
                Log.action.ilike("%Banner Fixo%"),
                Log.action.ilike("%suspenso%"),
                Log.action.ilike("%reativado%"),
            )
        )
        .order_by(Log.timestamp.desc())
        .limit(20)
        .all()
    )

    aba_ativa = request.args.get("tab", "manutencao")

    return render_template(
        "admin_controle.html",
        config=config,
        estado=estado_atual,
        modulos_sistema=MODULOS_SISTEMA,
        perfis_bloqueaveis=PERFIS_BLOQUEAVEIS,
        secretarias=secretarias,
        comunicados=comunicados,
        leituras_counts=leituras_counts,
        usuarios=usuarios,
        usuarios_online=usuarios_online,
        usuarios_suspensos=usuarios_suspensos,
        limite_online=limite_online,
        logs_controle=logs_controle,
        aba_ativa=aba_ativa,
        format_datetime_local=format_datetime_local,
        parse_json_list=parse_json_list,
    )


@controle_sistema_bp.route("/admin/controle-sistema/toggle-manutencao-rapido", methods=["POST"])
@admin_only_required
def toggle_manutencao_rapido():
    config = obter_ou_criar_config_global()
    novo_estado = request.form.get("ativar") == "1"
    config.manutencao_ativa = novo_estado
    if not novo_estado:
        # Ao desativar pelo atalho rápido, limpa também agendamento que esteja prendendo o sistema agora
        agora = agora_br()
        if config.manutencao_inicio_agendado and (
            not config.manutencao_fim_agendado or config.manutencao_inicio_agendado <= agora <= config.manutencao_fim_agendado
        ):
            config.manutencao_inicio_agendado = None
            config.manutencao_fim_agendado = None
    config.atualizado_por = session.get("username")
    config.atualizado_em = agora_br()
    db.session.commit()
    invalidar_cache_estado_sistema()

    registrar_log_controle(
        f"Alterou rapidamente o Modo de Manutenção para: {'ATIVADO' if novo_estado else 'DESATIVADO'}."
    )
    flash(
        "Modo de manutenção ATIVADO!" if novo_estado else "Modo de manutenção DESATIVADO! Sistema liberado.",
        "warning" if novo_estado else "success",
    )
    return redirect(request.referrer or url_for("controle_sistema.painel_controle_sistema"))


@controle_sistema_bp.route("/admin/controle-sistema/forcar-logout", methods=["POST"])
@admin_only_required
def forcar_logout_global():
    config = obter_ou_criar_config_global()
    config.versao_sessao = (config.versao_sessao or 1) + 1
    config.atualizado_por = session.get("username")
    config.atualizado_em = agora_br()
    db.session.commit()
    invalidar_cache_estado_sistema()

    registrar_log_controle(
        f"Executou Logout Global Forçado (nova versão de sessão: v{config.versao_sessao})."
    )
    flash(
        f"Logout Global disparado (sessão v{config.versao_sessao})! Todos os usuários não-administradores serão desconectados na próxima ação.",
        "warning",
    )
    return redirect(url_for("controle_sistema.painel_controle_sistema", tab="manutencao"))


@controle_sistema_bp.route("/admin/controle-sistema/comunicados/salvar", methods=["POST"])
@admin_only_required
def salvar_comunicado():
    comunicado_id = request.form.get("comunicado_id", type=int)
    titulo = (request.form.get("titulo") or "").strip()
    mensagem = (request.form.get("mensagem") or "").strip()

    if not titulo or not mensagem:
        flash("Informe o título e a mensagem do comunicado pop-up.", "danger")
        return redirect(url_for("controle_sistema.painel_controle_sistema", tab="alertas"))

    tipo = request.form.get("tipo", "info")
    if tipo not in ("info", "warning", "danger", "success"):
        tipo = "info"

    frequencia = request.form.get("frequencia", "uma_vez")
    if frequencia not in ("uma_vez", "diario", "cada_login", "ciencia_obrigatoria"):
        frequencia = "uma_vez"

    exigir_ciencia = ("exigir_ciencia" in request.form) or (frequencia == "ciencia_obrigatoria")
    publico_roles = [r for r in request.form.getlist("publico_roles") if r]
    publico_secretarias = [int(s) for s in request.form.getlist("publico_secretarias") if str(s).isdigit()]
    link_texto = (request.form.get("link_texto") or "").strip() or None
    link_url = (request.form.get("link_url") or "").strip() or None
    inicio_em = parse_datetime_local(request.form.get("inicio_em"))
    fim_em = parse_datetime_local(request.form.get("fim_em"))
    ativo = "ativo" in request.form
    resetar_leituras = "resetar_leituras" in request.form

    if comunicado_id:
        com = ComunicadoSistema.query.get_or_404(comunicado_id)
        com.titulo = titulo
        com.mensagem = mensagem
        com.tipo = tipo
        com.frequencia = frequencia
        com.exigir_ciencia = exigir_ciencia
        com.publico_roles = json.dumps(publico_roles)
        com.publico_secretarias = json.dumps(publico_secretarias)
        com.link_texto = link_texto
        com.link_url = link_url
        com.inicio_em = inicio_em
        com.fim_em = fim_em
        com.ativo = ativo
        if resetar_leituras:
            ComunicadoLeitura.query.filter_by(comunicado_id=com.id).delete()
        acao = f'Atualizou comunicado pop-up #{com.id}: "{titulo}".'
        msg_ok = "Comunicado pop-up atualizado com sucesso!"
    else:
        com = ComunicadoSistema(
            titulo=titulo,
            mensagem=mensagem,
            tipo=tipo,
            frequencia=frequencia,
            exigir_ciencia=exigir_ciencia,
            publico_roles=json.dumps(publico_roles),
            publico_secretarias=json.dumps(publico_secretarias),
            link_texto=link_texto,
            link_url=link_url,
            inicio_em=inicio_em,
            fim_em=fim_em,
            ativo=ativo,
            criado_por=session.get("username"),
            criado_em=agora_br(),
        )
        db.session.add(com)
        acao = f'Criou novo comunicado pop-up: "{titulo}".'
        msg_ok = "Novo comunicado pop-up criado com sucesso!"

    db.session.commit()
    invalidar_cache_estado_sistema()
    registrar_log_controle(acao)
    flash(msg_ok, "success")
    return redirect(url_for("controle_sistema.painel_controle_sistema", tab="alertas"))


@controle_sistema_bp.route("/admin/controle-sistema/comunicados/<int:comunicado_id>/toggle", methods=["POST"])
@admin_only_required
def toggle_comunicado(comunicado_id):
    com = ComunicadoSistema.query.get_or_404(comunicado_id)
    com.ativo = not bool(com.ativo)
    db.session.commit()
    invalidar_cache_estado_sistema()

    registrar_log_controle(
        f'{"Ativou" if com.ativo else "Desativou"} comunicado pop-up #{com.id}: "{com.titulo}".'
    )
    flash(
        f'Comunicado "{com.titulo}" {"ativado" if com.ativo else "pausado"}.',
        "success" if com.ativo else "info",
    )
    return redirect(url_for("controle_sistema.painel_controle_sistema", tab="alertas"))


@controle_sistema_bp.route("/admin/controle-sistema/comunicados/<int:comunicado_id>/excluir", methods=["POST"])
@admin_only_required
def excluir_comunicado(comunicado_id):
    com = ComunicadoSistema.query.get_or_404(comunicado_id)
    titulo = com.titulo
    db.session.delete(com)
    db.session.commit()
    invalidar_cache_estado_sistema()

    registrar_log_controle(f'Excluiu comunicado pop-up #{comunicado_id}: "{titulo}".')
    flash(f'Comunicado "{titulo}" excluído.', "success")
    return redirect(url_for("controle_sistema.painel_controle_sistema", tab="alertas"))


@controle_sistema_bp.route("/admin/controle-sistema/comunicados/<int:comunicado_id>/leituras", methods=["GET"])
@admin_only_required
def listar_leituras_comunicado(comunicado_id):
    com = ComunicadoSistema.query.get_or_404(comunicado_id)
    leituras = (
        ComunicadoLeitura.query.filter_by(comunicado_id=com.id)
        .order_by(ComunicadoLeitura.lido_em.desc())
        .all()
    )
    itens = []
    for l in leituras:
        usr = l.usuario
        itens.append(
            {
                "username": usr.username if usr else f"ID #{l.user_id}",
                "role": usr.role if usr else "-",
                "secretaria": usr.secretaria.nome if (usr and usr.secretaria) else "-",
                "lido_em": l.lido_em.strftime("%d/%m/%Y %H:%M") if l.lido_em else "-",
                "confirmado_ciencia": bool(l.confirmado_ciencia),
                "ip_address": l.ip_address or "-",
            }
        )
    return jsonify({"titulo": com.titulo, "total": len(itens), "leituras": itens})


@controle_sistema_bp.route("/admin/controle-sistema/usuarios/<int:user_id>/toggle-bloqueio", methods=["POST"])
@admin_only_required
def toggle_bloqueio_usuario(user_id):
    usuario = User.query.get_or_404(user_id)
    if usuario.role == "admin" or usuario.id == session.get("user_id"):
        flash("Não é permitido suspender um usuário administrador.", "danger")
        return redirect(url_for("controle_sistema.painel_controle_sistema", tab="usuarios"))

    novo_ativo = False if (usuario.ativo is None or usuario.ativo is True) else True
    usuario.ativo = novo_ativo
    db.session.commit()
    invalidar_cache_estado_sistema()

    if novo_ativo:
        registrar_log_controle(f'Reativou acesso do usuário "{usuario.username}".')
        flash(f'Acesso do usuário "{usuario.username}" reativado!', "success")
    else:
        registrar_log_controle(f'Usuário "{usuario.username}" suspenso temporariamente.')
        flash(f'Usuário "{usuario.username}" suspenso temporariamente! Ele será desconectado imediatamente.', "warning")

    return redirect(url_for("controle_sistema.painel_controle_sistema", tab="usuarios"))


# ===================================================================
# API para o Usuário Logado Confirmar Leitura / Ciência do Pop-up
# ===================================================================

@controle_sistema_bp.route("/api/sistema/comunicados/<int:comunicado_id>/marcar-lido", methods=["POST"])
def marcar_comunicado_lido(comunicado_id):
    if not session.get("logged_in") or not session.get("user_id"):
        return jsonify({"ok": False, "error": "Não autenticado"}), 401

    com = ComunicadoSistema.query.get(comunicado_id)
    if not com:
        return jsonify({"ok": True})

    payload = request.get_json(silent=True) or {}
    confirmado_ciencia = bool(payload.get("ciencia", False)) or bool(com.exigir_ciencia)

    # Marca na sessão atual (importante para frequência 'cada_login')
    vistos = list(session.get("comunicados_vistos_sessao", []))
    if comunicado_id not in vistos:
        vistos.append(comunicado_id)
        session["comunicados_vistos_sessao"] = vistos

    # Registra no banco para auditoria e controle de frequência ('uma_vez', 'diario', 'ciencia_obrigatoria')
    try:
        leitura = ComunicadoLeitura(
            comunicado_id=comunicado_id,
            user_id=int(session["user_id"]),
            lido_em=agora_br(),
            confirmado_ciencia=confirmado_ciencia,
            ip_address=obter_ip_cliente(),
        )
        db.session.add(leitura)
        db.session.commit()
    except Exception as exc:
        print(f"[ControleSistema] Erro ao registrar leitura de comunicado: {exc}")
        db.session.rollback()
        return jsonify({"ok": False, "error": "Erro ao registrar confirmação"}), 500

    return jsonify({"ok": True})
