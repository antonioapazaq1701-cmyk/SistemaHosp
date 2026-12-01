"""Instancia local del ensayo de acceso e importación transaccional del padrón."""

import hashlib
import json
import msvcrt
import os
import re
import secrets
import subprocess
import time
import unicodedata
from contextlib import closing, contextmanager
from pathlib import Path

import pymysql


BASE = Path(__file__).resolve().parent
NOMBRE_BD = "sistemahosp_acceso_local"
USUARIO_BD = "sistemahosp_app"
HOST = "127.0.0.1"
PUERTO_BD = 43316
RUTAS_BIN = Path(os.environ.get("SISTEMAHOSP_MYSQL_BIN", "C:/xampp/mysql/bin"))
DIRECTORIO_LOCAL = BASE / ".local"
PATRON_CODIGO = re.compile(r"[0-9]{6}\Z")
PATRON_CORREO = re.compile(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+\Z")


def hash_clave(clave, sal):
    return hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal, 600_000)


def conectar(datos, *, administrador=False, base=NOMBRE_BD):
    usuario = "root" if administrador else USUARIO_BD
    clave = datos["admin"] if administrador else datos["aplicacion"]
    return pymysql.connect(host=HOST, port=PUERTO_BD, user=usuario, password=clave,
                           database=base, charset="utf8mb4", connect_timeout=2,
                           read_timeout=8, write_timeout=8, binary_prefix=True)


@contextmanager
def instancia(*, inicializar=False):
    """Comparte los datos entre reinicios y mantiene un solo proceso a cargo."""
    servidor = RUTAS_BIN / "mysqld.exe"
    instalador = RUTAS_BIN / "mysql_install_db.exe"
    if not servidor.is_file() or not instalador.is_file():
        raise RuntimeError("Indica la carpeta bin de MariaDB en SISTEMAHOSP_MYSQL_BIN.")
    if not inicializar and not (DIRECTORIO_LOCAL / "conexion.json").is_file():
        raise RuntimeError("Primero importa el padrón con el comando importar.")

    DIRECTORIO_LOCAL.mkdir(exist_ok=True)
    with (DIRECTORIO_LOCAL / "instancia.lock").open("a+b") as bloqueo:
        bloqueo.seek(0)
        try:
            msvcrt.locking(bloqueo.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise RuntimeError("Ya hay un proceso de acceso local en uso.") from error
        yield from _ejecutar_instancia(servidor, instalador, inicializar)


def _ejecutar_instancia(servidor, instalador, inicializar):
    archivo = DIRECTORIO_LOCAL / "conexion.json"
    datos_mysql = DIRECTORIO_LOCAL / "mariadb"
    if archivo.is_file():
        datos = json.loads(archivo.read_text(encoding="utf-8"))
    else:
        if datos_mysql.exists():
            raise RuntimeError("Existe un directorio MariaDB sin su configuración de acceso.")
        datos = {"admin": secrets.token_hex(24), "aplicacion": secrets.token_hex(24)}
        with archivo.open("x", encoding="utf-8") as salida:
            json.dump(datos, salida)

    with (DIRECTORIO_LOCAL / "mariadb.log").open("ab") as log:
        if not (datos_mysql / "mysql").is_dir():
            if not inicializar or (datos_mysql.is_dir() and any(datos_mysql.iterdir())):
                raise RuntimeError("La inicialización de MariaDB está incompleta. Revisa mariadb.log.")
            resultado = subprocess.run(
                [str(instalador), f"--datadir={datos_mysql}", f"--port={PUERTO_BD}",
                 f"--password={datos['admin']}", "--silent"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=60, check=False,
            )
            log.write(resultado.stdout.replace(datos["admin"].encode(), b"[omitida]"))
            log.flush()
            if resultado.returncode:
                raise RuntimeError("MariaDB no pudo inicializarse. Revisa mariadb.log.")

        proceso = subprocess.Popen(
            [str(servidor), "--no-defaults", f"--basedir={RUTAS_BIN.parent}",
             f"--datadir={datos_mysql}", f"--bind-address={HOST}", f"--port={PUERTO_BD}",
             "--skip-log-bin", "--innodb-buffer-pool-size=64M", "--console"],
            stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        try:
            for _ in range(50):
                if proceso.poll() is not None:
                    raise RuntimeError("MariaDB se detuvo. Revisa mariadb.log y el puerto local.")
                try:
                    with conectar(datos, administrador=True, base=None):
                        break
                except pymysql.OperationalError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("MariaDB local no respondió. Revisa mariadb.log.")

            if inicializar:
                preparar_bd(datos)
            yield datos
        finally:
            if proceso.poll() is None:
                try:
                    with conectar(datos, administrador=True, base=None) as conexion:
                        with conexion.cursor() as cursor:
                            cursor.execute("SHUTDOWN")
                    proceso.wait(timeout=10)
                except (OSError, pymysql.MySQLError, subprocess.TimeoutExpired):
                    proceso.terminate()
                    proceso.wait(timeout=10)


def preparar_bd(datos):
    with conectar(datos, administrador=True, base=None) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{NOMBRE_BD}` CHARACTER SET utf8mb4")
            cursor.execute(f"USE `{NOMBRE_BD}`")
            for sentencia in (BASE / "esquema.sql").read_text(encoding="utf-8").split(";"):
                if sentencia.strip():
                    cursor.execute(sentencia)
            cuenta = f"'{USUARIO_BD}'@'{HOST}'"
            cursor.execute(f"CREATE USER IF NOT EXISTS {cuenta} IDENTIFIED BY %s", (datos["aplicacion"],))
            for tabla in ("padron", "cuenta", "correo_acceso", "sesion"):
                permisos = "SELECT, INSERT, DELETE" if tabla == "sesion" else "SELECT"
                cursor.execute(f"GRANT {permisos} ON `{NOMBRE_BD}`.`{tabla}` TO {cuenta}")


def normalizar_encabezado(valor):
    letras = unicodedata.normalize("NFKD", str(valor or "").strip().casefold())
    return "".join(letra for letra in letras if not unicodedata.combining(letra))


def leer_padron(ruta):
    from openpyxl import load_workbook

    requeridos = ("codigo", "nombre completo", "correo", "correo institucional")
    filas = []
    codigos, correos = set(), set()
    with closing(load_workbook(ruta, read_only=True, data_only=True)) as libro:
        tablas = []
        for hoja in libro:
            for numero, fila in enumerate(hoja.iter_rows(max_row=50, values_only=True), 1):
                encabezados = [normalizar_encabezado(celda) for celda in fila]
                if all(encabezados.count(etiqueta) == 1 for etiqueta in requeridos):
                    tablas.append((hoja, numero, [encabezados.index(etiqueta) for etiqueta in requeridos]))
                    break
        if len(tablas) != 1:
            raise ValueError("El libro debe tener una tabla con Código, Nombre Completo, Correo y Correo Institucional.")
        hoja, encabezado, indices = tablas[0]
        for numero, fila in enumerate(hoja.iter_rows(min_row=encabezado + 1, values_only=True), encabezado + 1):
            codigo, nombre, personal, institucional = (fila[indice] for indice in indices)
            if all(valor is None or not str(valor).strip() for valor in (codigo, nombre, personal, institucional)):
                continue
            codigo = str(codigo or "").strip()
            nombre = str(nombre or "").strip()
            aliases = tuple(dict.fromkeys(str(v).strip().casefold() for v in (personal, institucional) if v and str(v).strip()))
            if not PATRON_CODIGO.fullmatch(codigo) or not 0 < len(nombre) <= 255:
                raise ValueError(f"Código o nombre inválido en la fila {numero}.")
            if not aliases or any(len(a) > 254 or not PATRON_CORREO.fullmatch(a) for a in aliases):
                raise ValueError(f"Correo inválido o ausente en la fila {numero}.")
            if codigo in codigos or correos.intersection(aliases):
                raise ValueError(f"Código o correo duplicado en la fila {numero}.")
            codigos.add(codigo)
            correos.update(aliases)
            filas.append((codigo, nombre, aliases))
    if not filas:
        raise ValueError("El padrón está vacío.")
    return filas


def importar_padron(datos, filas, sufijo):
    if not sufijo or len(sufijo) > 80 or any(c.isspace() for c in sufijo):
        raise ValueError("El sufijo debe tener entre 1 y 80 caracteres sin espacios.")
    nuevos = 0
    with conectar(datos, administrador=True) as conexion:
        with conexion.cursor() as cursor:
            for codigo, nombre, _ in filas:
                cursor.execute("INSERT INTO padron (codigo, nombre) VALUES (%s, %s) "
                               "ON DUPLICATE KEY UPDATE nombre = VALUES(nombre)", (codigo, nombre))
                cursor.execute("SELECT 1 FROM cuenta WHERE codigo = %s", (codigo,))
                if cursor.fetchone() is None:
                    sal = secrets.token_bytes(16)
                    cursor.execute("INSERT INTO cuenta (codigo, sal, clave_hash) VALUES (%s, %s, %s)",
                                   (codigo, sal, hash_clave(codigo + sufijo, sal)))
                    nuevos += 1
                cursor.execute("DELETE FROM correo_acceso WHERE codigo = %s", (codigo,))
            cursor.executemany("INSERT INTO correo_acceso (correo, codigo) VALUES (%s, %s)",
                               [(correo, codigo) for codigo, _, correos in filas for correo in correos])
        conexion.commit()
    return nuevos
