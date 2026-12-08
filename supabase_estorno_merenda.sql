-- ============================================================================
-- Script SQL Opcional para Supabase (PostgreSQL) — Estorno da Merenda Escolar
-- Nota: O Gestor 360 já aplica estas alterações automaticamente no deploy do
-- Railway com trava segura (pg_try_advisory_lock). Você pode rodar este SQL
-- manualmente no SQL Editor do Supabase caso prefira pré-aplicar antes do push.
-- 100% idempotente e retrocompatível (zero-downtime).
-- ============================================================================

-- 1. Garantir tamanho seguro da coluna tipo
ALTER TABLE estoque_movimento ALTER COLUMN tipo TYPE VARCHAR(50);

-- 2. Novas colunas opcionais para rastreabilidade do Estorno de Escola
ALTER TABLE estoque_movimento ADD COLUMN IF NOT EXISTS "movimento_origem_id" INTEGER REFERENCES estoque_movimento(id) ON DELETE SET NULL;
ALTER TABLE estoque_movimento ADD COLUMN IF NOT EXISTS "motivo_estorno" VARCHAR(150);
ALTER TABLE estoque_movimento ADD COLUMN IF NOT EXISTS "responsavel_escola" VARCHAR(150);

-- 3. Índices de performance para o Extrato Auditável e consulta de saldo enviado
CREATE INDEX IF NOT EXISTS idx_estoque_movimento_origem
    ON estoque_movimento (movimento_origem_id);

CREATE INDEX IF NOT EXISTS idx_estoque_movimento_escola_tipo
    ON estoque_movimento (escola_id, tipo);
