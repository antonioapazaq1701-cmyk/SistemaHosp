# Acceso universitario local

Demostración académica de inicio de sesión con el padrón privado de cada instalación. El servicio HTTP y su instancia dedicada de MariaDB escuchan en `127.0.0.1`. Tras iniciar sesión, la persona ve su nombre y puede cerrar la sesión.

## Preparar en Windows

Usa Python 3.11 o posterior y los binarios de MariaDB incluidos con XAMPP. Si MariaDB está en otra ubicación, establece `SISTEMAHOSP_MYSQL_BIN` con la ruta de su carpeta `bin`.

Desde la raíz del repositorio en PowerShell:

```powershell
python -m pip install -r '.\Construcción\AccesoLocal\requisitos.txt'
python '.\Construcción\AccesoLocal\acceso.py' importar 'RUTA_AL_PADRON.xlsx'
python '.\Construcción\AccesoLocal\acceso.py' servir
```

El importador pide el sufijo inicial en una entrada oculta. Cada alta recibe una clave inicial formada por su código seguido de ese sufijo. El libro debe identificar las columnas **Código**, **Nombre Completo**, **Correo** y **Correo Institucional**. Se admite el código y se habilitan ambos correos cuando están presentes. La reimportación actualiza nombres y correos, conserva las credenciales existentes y revierte toda la transacción si hay conflictos.

Abre [SisHosp local](http://127.0.0.1:4188/) y utiliza tu correo o código y tu contraseña. Después de preparar la instalación puedes arrancar el servidor con `iniciar.cmd`. Al reiniciarlo, se usan las cuentas ya importadas. Para detenerlo, pulsa `Ctrl+C`.

La instancia guarda su configuración, datos y salidas en `.local/`. Emplea hashes de contraseña con sal individual y huellas de sesión. El teléfono del padrón no se requiere para el acceso. Las cuentas pertenecen exclusivamente a la demostración universitaria de acceso. El modelo hospitalario completo y la integración de WPF, API y portal siguen la planificación P8–P12. El ensayo SQL de P11 conserva sus datos ficticios en sus propias bases.
