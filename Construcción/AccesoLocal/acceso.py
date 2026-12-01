"""Acceso universitario de demostración para esta computadora."""

import argparse
import getpass
import hashlib
import hmac
import os
import re
import secrets
import sys
from html import escape
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

import pymysql

from almacen import BASE, HOST, PATRON_CODIGO, PATRON_CORREO, conectar, hash_clave, importar_padron, instancia, leer_padron


PUERTO_WEB = 4188
COOKIE = "sistemahosp_sesion"
PATRON_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}\Z")


def autenticar(datos, identificador, clave):
    consulta = None
    if PATRON_CODIGO.fullmatch(identificador):
        consulta = "SELECT codigo, sal, clave_hash FROM cuenta WHERE codigo=%s AND activa=1"
    elif PATRON_CORREO.fullmatch(identificador):
        consulta = ("SELECT c.codigo, c.sal, c.clave_hash FROM cuenta c "
                    "JOIN correo_acceso a ON a.codigo=c.codigo WHERE a.correo=%s AND c.activa=1")
    fila = None
    if consulta:
        with conectar(datos) as conexion, conexion.cursor() as cursor:
            cursor.execute(consulta, (identificador,))
            fila = cursor.fetchone()

    codigo, sal, esperado = fila or (None, bytes(16), bytes(32))
    coincide = hmac.compare_digest(hash_clave(clave, sal), esperado)
    return codigo if coincide else None


def huella(token):
    return hashlib.sha256(token.encode("ascii")).digest()


def crear_sesion(datos, codigo, token_anterior):
    token = secrets.token_urlsafe(32)
    with conectar(datos) as conexion, conexion.cursor() as cursor:
        if token_anterior:
            cursor.execute("DELETE FROM sesion WHERE huella=%s", (huella(token_anterior),))
        cursor.execute("INSERT INTO sesion VALUES (%s, %s, UTC_TIMESTAMP() + INTERVAL 8 HOUR)", (huella(token), codigo))
        conexion.commit()
    return token


def pagina(contenido):
    return f"""<!doctype html>
<html lang="es">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Acceso local | SisHosp</title>
<link rel="stylesheet" href="/inicio.css">
<main><header><span class="marca" aria-hidden="true">+</span><div><strong>SisHosp</strong><p>Salud universitaria</p></div></header>
{contenido}
</main>
</html>"""


class AccesoLocal(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    @property
    def datos(self):
        return self.server.datos

    def local(self):
        return self.headers.get("Host") in (f"{HOST}:{PUERTO_WEB}", f"localhost:{PUERTO_WEB}")

    def responder(self, estado, cuerpo="", *, tipo="text/html; charset=utf-8", destino=None, cookie=None):
        if isinstance(cuerpo, str):
            cuerpo = cuerpo.encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; frame-ancestors 'none'; form-action 'self'")
        if destino:
            self.send_header("Location", destino)
        if cookie is not None:
            expira = "; Max-Age=0" if not cookie else ""
            self.send_header("Set-Cookie", f"{COOKIE}={cookie}; Path=/; HttpOnly; SameSite=Strict{expira}")
        self.end_headers()
        self.wfile.write(cuerpo)

    def token(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", "")).get(COOKIE)
        except CookieError:
            return None
        if cookie and PATRON_TOKEN.fullmatch(cookie.value):
            return cookie.value
        return None

    def formulario(self, error=False):
        aviso = '<p class="error" role="alert">El correo o código y la contraseña no coinciden.</p>' if error else ""
        contenido = f"""<h1>Acceso universitario</h1>
<p>Ingresa con tu cuenta del padrón local.</p>
{aviso}
<form action="/ingresar" method="post">
<label for="identificador">Correo o código</label>
<input id="identificador" name="identificador" type="text" autocomplete="username" autocapitalize="none" spellcheck="false" maxlength="254" required>
<label for="clave">Contraseña</label>
<input id="clave" name="clave" type="password" autocomplete="current-password" maxlength="128" required>
<button type="submit">Ingresar</button>
</form>"""
        self.responder(HTTPStatus.UNAUTHORIZED if error else HTTPStatus.OK, pagina(contenido))

    def do_GET(self):
        if not self.local():
            self.responder(HTTPStatus.FORBIDDEN)
            return
        if self.path == "/inicio.css":
            self.responder(HTTPStatus.OK, (BASE / "inicio.css").read_bytes(), tipo="text/css; charset=utf-8")
            return
        if self.path != "/":
            self.responder(HTTPStatus.NOT_FOUND)
            return
        token = self.token()
        if not token:
            self.formulario()
            return
        try:
            with conectar(self.datos) as conexion, conexion.cursor() as cursor:
                cursor.execute("SELECT p.nombre FROM sesion s JOIN cuenta c ON s.codigo=c.codigo "
                               "JOIN padron p ON p.codigo=c.codigo WHERE s.huella=%s AND c.activa=1 "
                               "AND s.expira_en > UTC_TIMESTAMP()", (huella(token),))
                fila = cursor.fetchone()
        except pymysql.MySQLError:
            self.no_disponible()
            return
        if not fila:
            self.formulario()
            return
        self.responder(HTTPStatus.OK, pagina(f"""<h1>Sesión iniciada</h1>
<p class="usuario">{escape(fila[0])}</p>
<p>Tu sesión está activa en SisHosp local.</p>
<form action="/salir" method="post"><button type="submit">Cerrar sesión</button></form>"""))

    def do_POST(self):
        if not self.local() or self.headers.get("Origin") != f"http://{self.headers.get('Host')}":
            self.responder(HTTPStatus.FORBIDDEN)
            return
        try:
            if self.path == "/salir":
                token = self.token()
                if token:
                    with conectar(self.datos) as conexion, conexion.cursor() as cursor:
                        cursor.execute("DELETE FROM sesion WHERE huella=%s", (huella(token),))
                        conexion.commit()
                self.responder(HTTPStatus.SEE_OTHER, destino="/", cookie="")
            elif self.path == "/ingresar":
                self.ingresar()
            else:
                self.responder(HTTPStatus.NOT_FOUND)
        except pymysql.MySQLError:
            self.no_disponible()

    def ingresar(self):
        try:
            if self.headers.get_content_type() != "application/x-www-form-urlencoded":
                raise ValueError
            largo = int(self.headers.get("Content-Length", "0"))
            if not 0 < largo <= 4096:
                raise ValueError
            campos = parse_qs(self.rfile.read(largo).decode("ascii"), strict_parsing=True,
                              errors="strict", max_num_fields=2)
            identificador, = campos["identificador"]
            clave, = campos["clave"]
        except (KeyError, ValueError):
            self.responder(HTTPStatus.BAD_REQUEST, pagina("<h1>Revisa los datos de acceso</h1><p><a href=\"/\">Volver</a></p>"))
            return
        identificador = identificador.strip().casefold()
        if not 0 < len(identificador) <= 254 or not 0 < len(clave) <= 128:
            self.formulario(error=True)
            return
        codigo = autenticar(self.datos, identificador, clave)
        if codigo is None:
            self.formulario(error=True)
            return
        token = crear_sesion(self.datos, codigo, self.token())
        self.responder(HTTPStatus.SEE_OTHER, destino="/", cookie=token)

    def no_disponible(self):
        self.responder(HTTPStatus.SERVICE_UNAVAILABLE, pagina("<h1>El acceso local no está disponible</h1><p>Reinicia el servidor e inténtalo nuevamente.</p>"))


def main():
    analizador = argparse.ArgumentParser(description="Acceso universitario local de SisHosp")
    comandos = analizador.add_subparsers(dest="comando", required=True)
    importar = comandos.add_parser("importar", help="Agregar o actualizar cuentas desde el padrón Excel")
    importar.add_argument("padron", type=Path)
    comandos.add_parser("servir", help="Iniciar el acceso en esta computadora")
    opciones = analizador.parse_args()

    if opciones.comando == "importar":
        filas = leer_padron(opciones.padron)
        sufijo = os.environ.get("SISTEMAHOSP_SUFIJO_INICIAL") or getpass.getpass("Sufijo inicial de contraseña: ")
        with instancia(inicializar=True) as datos:
            nuevos = importar_padron(datos, filas, sufijo)
        print(f"{len(filas)} cuentas del padrón procesadas. Nuevas: {nuevos}. Correos de acceso: {sum(len(f[2]) for f in filas)}.")
    else:
        with instancia() as datos:
            with conectar(datos) as conexion, conexion.cursor() as cursor:
                cursor.execute("DELETE FROM sesion WHERE expira_en <= UTC_TIMESTAMP()")
                conexion.commit()
            with ThreadingHTTPServer((HOST, PUERTO_WEB), AccesoLocal) as servidor:
                servidor.datos = datos
                print(f"SisHosp local disponible en http://{HOST}:{PUERTO_WEB}/", flush=True)
                servidor.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Acceso local detenido.")
    except pymysql.MySQLError as error:
        print(f"Error de MariaDB ({error.args[0]}).", file=sys.stderr)
        sys.exit(1)
    except (OSError, RuntimeError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
