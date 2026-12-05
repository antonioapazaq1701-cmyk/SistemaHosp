# Verificación del primer recorrido de SistemaHosp

El recorrido usa exclusivamente identidades y datos ficticios. La autoridad sobre cupos, citas y atención reside en la API local. El portal solicita y muestra la resolución. WPF registra la llegada y el cierre mediante la API.

## Agenda en hora de Lima

- La API convierte el reloj y el inicio del cupo a `America/Lima` para calcular la ventana. Acepta inicios estrictamente futuros cuya fecha sea la de hoy o una de las seis siguientes, siempre que cumplan las reglas de agenda y capacidad. Portal y WPF presentan los resultados de la API.
- Con el reloj fijado al **1 de diciembre de 2026 a las 19:40 en Lima** (`2026-12-02T00:40:00Z`), un inicio que coincide con el reloj queda fuera. El **7 de diciembre a las 19:40** (`2026-12-08T00:40:00Z`) queda dentro. El **8 de diciembre a las 06:30** (`2026-12-08T11:30:00Z`) queda fuera aunque han transcurrido menos de 168 horas.
- Comprueba el borde del calendario un instante antes de la medianoche del 7 al 8 de diciembre y a la medianoche exacta, aislando la regla del horario operativo. Mueve luego el reloj a la medianoche del 1 al 2 de diciembre y comprueba que el cupo del día 8 a las 06:30 entra en la ventana. Verifica que la consulta y la confirmación producen el mismo resultado para el mismo reloj y cupo, y que ambos clientes muestran la oferta dada por la API.

## Activación y atención

1. Administración técnica emite una activación temporal para una cuenta ficticia. El paciente la canjea una vez y puede iniciar sesión. Verifica que un segundo canje y un intento después del vencimiento son rechazados.
2. El paciente solicita un cupo de Medicina General en el portal. La API local confirma y el portal refleja la cita confirmada.
3. Recepción, con su propia sesión en WPF, registra la llegada. El profesional asignado abre el episodio y cierra la atención simulada. Comprueba que queda una sola cita asociada a una atención cerrada y que los cambios conservan su autor.

## Último cupo y pérdida de respuesta

1. Prepara otro día con un solo cupo libre y sin opciones de reemplazo. Dos pacientes elegibles envían solicitudes distintas para ese cupo desde sesiones separadas.
2. Haz que las solicitudes compitan en el servidor local. Cuando la resolución de la solicitud que pierde el cupo ya esté persistida, interrumpe el enlace antes de que esa respuesta llegue al portal.
3. Restablece el enlace y reenvía desde el portal la solicitud pendiente con el mismo identificador y contenido. El servidor debe devolver la resolución de conflicto previamente persistida.
4. Comprueba en el portal y en MySQL que existe una sola cita confirmada para el cupo, una sola ocupación y que la solicitud reintentada no creó cita ni ocupación.

Conserva como evidencia los resultados automatizados, los estados visibles de portal y WPF y el conteo persistido en MySQL. Estas pruebas están previstas para la implementación del piloto.

## Matriz de aceptación de la primera entrega

Estado inicial de todas las filas: **no ejecutada**. Al ejecutar, registrar versión de la aplicación, motor MySQL, semilla 20261204, reloj de Lima, rol, identificadores ficticios, resultado observado y evidencia. Las capturas se acompañan de consultas de contraste. El reinicio utiliza únicamente las bases de ensayo del núcleo y del portal.

| Caso | Referencia | Preparación y acción | Resultado que permite aprobar |
| --- | --- | --- | --- |
| MG-01 · Identidad | C4, CU-001, Q29–Q34 | Emitir activación, canjear, repetir y probar otro código al cumplirse 15 minutos desde su emisión. Desactivar después el vínculo y entregar una versión antigua de la proyección. | El primer canje vigente permite el acceso. Código usado o vencido se rechaza. La versión antigua no reactiva al titular. La API deniega la siguiente confirmación. |
| MG-02 · Calendario | C5–C6, CU-007, CU-033 | Ejecutar los límites de Lima descritos arriba y probar apertura a las 06:30, relevo a las 13:00, fin a las 20:00, intervalo que excede las 12:00 del domingo y turno sin consultorio. | Oferta y confirmación usan la misma regla. Solo entran intervalos futuros completos de 20 minutos con cobertura. |
| MG-03 · Recorrido | C6–C7, CU-008, CU-012, CU-015 | Solicitar desde MVC. Conservar referencias de solicitud, cita y episodio al cambiar a Recepción y al profesional en WPF. Repetir la apertura y el cierre. | Portal muestra la resolución local, Recepción registra llegada y el profesional cierra. La base contiene una cita atendida y un solo episodio cerrado con autoría. |
| MG-04 · Último cupo | C6, PV-P11-01, 05 y 06 | Ejecutar el corte posterior a la persistencia indicado arriba. Usar sesiones A y B, dos comandos distintos y ningún cupo alternativo admisible. Tras el corte, reiniciar el trabajador, reconectar y reenviar el comando perdedor. | Gana la menor secuencia web admisible. Consultar solicitud, ocupación y cita en MySQL antes de registrar llegada. El perdedor conserva motivo y versión. Hay una cita confirmada, una ocupación y cero citas del perdedor. Reutilizar su clave con contenido distinto produce conflicto sin mutación. |
| MG-05 · Alternativa | C6, Q35–Q36, PV-P11-07 | En otro escenario, ocupar un horario futuro y habilitar un reemplazo cuyo inicio sea posterior a su expiración. Intentar usarlo desde otro titular, reiniciar y probar justo antes y exactamente al vencer, en ejecuciones separadas. | Solo el titular acepta. Antes del vencimiento puede confirmar tras revalidación. Al vencer se libera la ocupación temporal y no se confirma. El reinicio conserva el vencimiento. Un horario originario ya vencido recibe motivo y permite una nueva solicitud. |
| MG-06 · Corte y reprogramación | C6, CU-009, CU-010, Q36–Q39 | Cortar el enlace con una sesión vigente. Probar retiro antes y después de la confirmación. Intentar cambiar una confirmada. Verificar último latido útil a 1:59:59 y 2:00:00, inicio sin latido y reconexión. Probar en línea el cambio exactamente dos horas antes y un destino ocupado. | El retiro tardío conserva la cita. Los cambios a confirmadas esperan reconexión. Antes de dos horas solo se admite lo permitido con oferta vigente. Al umbral o sin primer latido, una solicitud nueva devuelve 503 sin escritura. El estado propio indica su fecha. Al reconectar se respeta la secuencia. Un cambio fallido conserva el origen. |
| MG-07 · Llegada y permisos | C7, RF-017, RF-020, RNF-001 | Registrar llegada exactamente diez minutos tarde y superar ese límite en otro escenario. Intentar cerrar como Recepción y como profesional sin asignación. Rectificar como profesional autorizado. | Dentro de tolerancia se registra llegada. Fuera de tolerancia el servicio decide y Recepción registra el desenlace. Solo una relación asistencial autorizada permite cierre o rectificación. La versión original se conserva. |
| MG-08 · Repetibilidad y uso | C9–C10, Q06, Q50–Q52 | Restablecer dos veces las bases de prueba. Repetir MG-03/MG-04. Ensayar cinco sesiones y observar solicitud, llegada y cierre cuando haya participantes. | Las relaciones y recuentos iniciales coinciden y no quedan comandos del ensayo anterior. Registrar tiempos, incidencias y resultado por tarea. La revisión del equipo y la observación con participantes se identifican por separado. |

**Aceptación del piloto.** Para declarar el recorrido funcional deben existir resultados reproducibles de identidad, calendario, último cupo, cambios, llegada, permisos y cierre. La evaluación con participantes se informa por separado según la evidencia disponible. La competencia por el cupo se mide antes de la llegada. Después puede seguirse la cita ganadora hasta el estado Atendida. Los módulos de especialidades, Enfermería, Laboratorio, Farmacia, reportes y Lawrie conservan su lugar en las ampliaciones del Plan general.
