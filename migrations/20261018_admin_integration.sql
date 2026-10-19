-- Integração segura entre o painel Administração Studio LR e o site público.
-- Migração aditiva: preserva clientes, serviços e agendamentos existentes.

BEGIN;

CREATE TABLE IF NOT EXISTS appointment_services (
    appointment_id INTEGER NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
    service_id INTEGER NOT NULL REFERENCES services(id),
    position INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (appointment_id, service_id)
);

INSERT INTO appointment_services (appointment_id, service_id, position)
SELECT id, service_id, 0 FROM appointments
ON CONFLICT (appointment_id, service_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS integration_keys (
    idempotency_key TEXT PRIMARY KEY,
    operation TEXT NOT NULL,
    appointment_id INTEGER REFERENCES appointments(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- As tabelas auxiliares não são públicas; somente os backends com conexão
-- PostgreSQL direta podem utilizá-las.
ALTER TABLE appointment_services ENABLE ROW LEVEL SECURITY;
ALTER TABLE integration_keys ENABLE ROW LEVEL SECURITY;

-- A restrição original também considera registros cancelados. O índice parcial
-- mantém o histórico e libera o mesmo horário para uma nova reserva.
ALTER TABLE appointments
    DROP CONSTRAINT IF EXISTS appointments_appointment_date_appointment_time_key;

CREATE UNIQUE INDEX IF NOT EXISTS idx_appointments_active_start
    ON appointments (appointment_date, appointment_time)
    WHERE status <> 'Cancelado';

CREATE INDEX IF NOT EXISTS idx_appointments_date_status
    ON appointments (appointment_date, status);

CREATE INDEX IF NOT EXISTS idx_appointments_updated_at
    ON appointments (updated_at);

COMMIT;
