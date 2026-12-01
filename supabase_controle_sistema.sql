-- ============================================================================
-- Script SQL Opcional para Supabase (PostgreSQL) — Controle Geral do Sistema
-- Nota: O Gestor 360 já aplica estas alterações automaticamente no deploy do
-- Railway com trava segura (pg_try_advisory_lock). Você pode rodar este SQL
-- manualmente no SQL Editor do Supabase caso prefira pré-aplicar antes do push.
-- ============================================================================

-- 1. Ampliação da tabela configuracao_sistema
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "manutencao_titulo" VARCHAR(160);
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "manutencao_mensagem" TEXT;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "manutencao_previsao_retorno" TIMESTAMP;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "manutencao_inicio_agendado" TIMESTAMP;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "manutencao_fim_agendado" TIMESTAMP;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "bloquear_portal_setor" BOOLEAN DEFAULT TRUE;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "modo_somente_leitura" BOOLEAN DEFAULT FALSE;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "somente_leitura_mensagem" TEXT;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "modulos_bloqueados" TEXT;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "perfis_bloqueados" TEXT;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "secretarias_bloqueadas" TEXT;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "banner_ativo" BOOLEAN DEFAULT FALSE;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "banner_tipo" VARCHAR(20) DEFAULT 'warning';
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "banner_mensagem" TEXT;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "versao_sessao" INTEGER DEFAULT 1;
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "atualizado_por" VARCHAR(80);
ALTER TABLE configuracao_sistema ADD COLUMN IF NOT EXISTS "atualizado_em" TIMESTAMP;

UPDATE configuracao_sistema SET versao_sessao = 1 WHERE versao_sessao IS NULL;

-- 2. Campos auxiliares na tabela "user" (aspas obrigatórias no PostgreSQL)
ALTER TABLE "user" ADD COLUMN IF NOT EXISTS "ativo" BOOLEAN DEFAULT TRUE;
ALTER TABLE "user" ADD COLUMN IF NOT EXISTS "ultimo_acesso" TIMESTAMP;
ALTER TABLE "user" ADD COLUMN IF NOT EXISTS "ultima_rota" VARCHAR(150);

UPDATE "user" SET ativo = TRUE WHERE ativo IS NULL;

-- 3. Tabela de Comunicados Pop-up
CREATE TABLE IF NOT EXISTS comunicado_sistema (
    id SERIAL PRIMARY KEY,
    titulo VARCHAR(180) NOT NULL,
    mensagem TEXT NOT NULL,
    tipo VARCHAR(20) NOT NULL DEFAULT 'info',
    frequencia VARCHAR(30) NOT NULL DEFAULT 'uma_vez',
    exigir_ciencia BOOLEAN DEFAULT FALSE,
    publico_roles TEXT,
    publico_secretarias TEXT,
    link_texto VARCHAR(120),
    link_url VARCHAR(500),
    inicio_em TIMESTAMP,
    fim_em TIMESTAMP,
    ativo BOOLEAN DEFAULT TRUE,
    criado_por VARCHAR(80),
    criado_em TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 4. Tabela de Registro de Leituras / Ciência dos Comunicados
CREATE TABLE IF NOT EXISTS comunicado_leitura (
    id SERIAL PRIMARY KEY,
    comunicado_id INTEGER NOT NULL REFERENCES comunicado_sistema(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
    lido_em TIMESTAMP NOT NULL DEFAULT NOW(),
    confirmado_ciencia BOOLEAN DEFAULT FALSE,
    ip_address VARCHAR(45)
);

CREATE INDEX IF NOT EXISTS idx_comunicado_leitura_user_com
    ON comunicado_leitura (user_id, comunicado_id);
