-- Copias de seguridad (C0, N20): dónde se guardan y cuántos días.
-- La lista de copias no va en la base: la verdad es la carpeta (una copia no se contiene a sí misma, y al
-- restaurar una base antigua su lista estaría desfasada).
CREATE TABLE copia_config (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    carpeta TEXT,                                   -- NULL: carpeta junto a la base («centro-copias»)
    dias INTEGER NOT NULL DEFAULT 30 CHECK (dias BETWEEN 7 AND 365),
    hora TEXT NOT NULL DEFAULT '21:00' CHECK (hora GLOB '[0-2][0-9]:[0-5][0-9]')
);
INSERT INTO copia_config (id) VALUES (1);
