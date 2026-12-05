# SistemaHosp · Planificación UNA Puno

Portal de lectura de la propuesta académica de un sistema hospitalario con asistente de IA. Reúne 38 documentos de lectura, 56 diagramas, seis capturas de Figma y un explorador de 65 requisitos en los 12 pasos de la planificación.

**Sitio:** https://antonioapazaq1701-cmyk.github.io/SistemaHosp/

## Qué presenta

- Portada con dos ilustraciones conceptuales originales de salud e IA.
- Fondo animado con pausa y respeto a movimiento reducido.
- Ruta de pasos, explicaciones breves y estados documentado/pendiente.
- Lectura del contenido de los documentos como HTML, con índices y tablas.
- Diagramas SVG con zoom y navegación por vistas.
- Búsqueda, filtros y criterios de aceptación desplegables.
- Diseño adaptable a computadoras y teléfonos.

La planificación reúne el prototipo WPF y los recorridos web y móvil, un modelo de 59 tablas con diez vistas editables y el Documento de Diseño consolidado. El cierre documental del 4 de diciembre habilita la programación de Medicina General. La etapa C1–C13 del Plan general define dependencias, entregables y aceptación. La prueba integrada y la evaluación con participantes pertenecen a C10.

[Consultar el portal académico](https://antonioapazaq1701-cmyk.github.io/SistemaHosp/) · [Guion de aceptación del piloto](Construcci%C3%B3n/Piloto/Verificacion.md)

[Ver P10 y abrir los prototipos de Figma](https://antonioapazaq1701-cmyk.github.io/SistemaHosp/#paso-10)

## Acceso universitario local

La demostración permite iniciar sesión en esta computadora con un código o correo del padrón de cada instalación. Usa una instancia dedicada de MariaDB y funciona en `127.0.0.1`. El repositorio incluye el importador, el esquema y el inicio de sesión de demostración. El padrón, los hashes y la configuración de cada instalación permanecen en sus archivos locales.

[Preparar el acceso local](Construcci%C3%B3n/AccesoLocal/README.md)

## Entorno de desarrollo

La configuración de .NET y MySQL para Windows se documenta en la copia local de desarrollo, en `Construcción/Entorno/README.md`.

## Equipo

- Apaza Quispe, Antonio Vicente.
- Escobedo Arapa, Kenyi Blanca.

Ingeniería de Software I · Universidad Nacional del Altiplano · 2026-II.

## Archivos del portal

`docs/` es la raíz estática publicada por GitHub Pages desde la rama `main`. No necesita compilación, claves, servidor de aplicación ni servicios externos. Los recursos se incluyen localmente.

Para una vista local:

```text
python -m http.server 4173 --directory docs
```

Abrir `http://localhost:4173`. También puede abrirse `docs/index.html` directamente.

`PortalPlanificacion/preparar.py` regenera el contenido desde las fuentes locales, **cuando están disponibles**. Estas fuentes se conservan fuera del repositorio público en la carpeta local `Planificación`. El contenido web usa sus versiones Markdown sincronizadas con Word y las vistas SVG verificadas de Draw.io. El script no modifica las fuentes.

Los archivos originales `.docx`, `.drawio`, `.pdf`, copias, cuestionarios como archivos separados, perfiles de navegador y auxiliares de los pasos **no se publican**. El portal no ofrece descargas; el contenido que se muestra en una web pública sí puede copiarse o guardarse.

## Publicación

En Settings → Pages: **Deploy from a branch → main → /docs**. La publicación se actualiza al subir cambios a `main`; esperar a que termine el despliegue antes de comprobar la URL.

## Créditos

Las dos ilustraciones fueron generadas con IA para este portal y no representan instalaciones reales. El lector utiliza Marked 17.0.5 (licencia MIT incluida en `docs/assets/vendor/LICENSE-marked.md`); se aplica una lista de elementos permitidos y se controlan enlaces e imágenes antes de mostrar el HTML.

Portal académico independiente; no es un sitio oficial de la universidad o del hospital. Sin cuentas de usuarios ni datos clínicos reales.
