CREATE TABLE IF NOT EXISTS padron (
    codigo CHAR(6) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nombre VARCHAR(255) NOT NULL,
    PRIMARY KEY (codigo),
    CONSTRAINT ck_padron_codigo CHECK (codigo REGEXP '^[0-9]{6}$')
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS cuenta (
    codigo CHAR(6) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    sal BINARY(16) NOT NULL,
    clave_hash BINARY(32) NOT NULL,
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    PRIMARY KEY (codigo),
    CONSTRAINT fk_cuenta_padron FOREIGN KEY (codigo) REFERENCES padron (codigo),
    CONSTRAINT ck_cuenta_activa CHECK (activa IN (0, 1))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS correo_acceso (
    correo VARCHAR(254) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    codigo CHAR(6) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    PRIMARY KEY (correo),
    CONSTRAINT fk_correo_cuenta FOREIGN KEY (codigo) REFERENCES cuenta (codigo)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sesion (
    huella BINARY(32) NOT NULL,
    codigo CHAR(6) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    expira_en DATETIME NOT NULL,
    PRIMARY KEY (huella),
    KEY ix_sesion_expira (expira_en),
    CONSTRAINT fk_sesion_cuenta FOREIGN KEY (codigo) REFERENCES cuenta (codigo)
) ENGINE=InnoDB;
