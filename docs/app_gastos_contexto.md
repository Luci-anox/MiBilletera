# 📘 Mi Billetera — App Web Local de Gestión de Gastos — Documento Maestro

| | |
|---|---|
| **Versión** | **2.3** |
| **Última actualización** | 31 de diciembre de 2026 |
| **Fase actual** | **Bloque 4 (Extras) completado y probado** → siguiente: Pruebas y puesta en marcha (sin fecha límite) |
| **Inicio de uso real** | **Sin fecha límite:** cuando todo lo del alcance funcione (criterios en la sección 15) |
| **Idioma de trabajo** | Español |

> Este documento es la **fuente única de verdad** del proyecto. Está escrito para que cualquier persona, chat o modelo de IA entienda qué es la app, cómo la quiere su dueño y qué está decidido, **sin explicaciones adicionales**.

---

## 0. Instrucciones para cualquier IA que lea este documento

1. **Lee el documento completo antes de proponer o escribir algo.**
2. **El dueño aprueba todo.** No agregues funciones, cambies decisiones ni reabras temas cerrados sin consultarle. Si ves un problema o una mejora, **proponla y espera su aprobación**.
3. Lo marcado ✅ está **decidido**. Lo marcado ⏳ está **pendiente** (hay una recomendación por defecto). Lo marcado ❌ está **descartado**.
4. **Responde en español**, de forma clara y directa. El dueño sabe programar (ver sección 1.3), así que no hace falta explicar lo básico.
5. Prioriza que **lo básico funcione bien** antes que funciones avanzadas.
6. **No uses recursos externos en la app** (CDN, servicios en la nube, APIs): todo debe funcionar local y sin internet.
7. Si una decisión del dueño choca con otra (dependencias), **avísalo** antes de seguir.
8. Al terminar tu trabajo, **indica qué cambia en este documento** (estado, decisiones, bitácora) para que el dueño lo actualice. Ver sección 16.

---

## Índice

1. [Qué es la app y para quién](#1-qué-es-la-app-y-para-quién)
2. [Origen del proyecto y referentes](#2-origen-del-proyecto-y-referentes)
3. [Análisis del Excel actual (2026)](#3-análisis-del-excel-actual-2026)
4. [Decisiones finales](#4-decisiones-finales)
5. [Glosario](#5-glosario)
6. [Alcance: funciones aprobadas](#6-alcance-funciones-aprobadas)
7. [Especificación detallada de funciones](#7-especificación-detallada-de-funciones)
8. [Reglas de negocio y cálculos](#8-reglas-de-negocio-y-cálculos)
9. [Modelo de datos](#9-modelo-de-datos)
10. [Pantallas, flujos y bocetos](#10-pantallas-flujos-y-bocetos)
11. [Diseño visual y convenciones](#11-diseño-visual-y-convenciones)
12. [Arquitectura técnica](#12-arquitectura-técnica)
13. [Respaldos](#13-respaldos)
14. [Pendientes y funciones descartadas](#14-pendientes-y-funciones-descartadas)
15. [Plan de trabajo y pruebas](#15-plan-de-trabajo-y-pruebas)
16. [Cómo trabajar este proyecto en varios chats](#16-cómo-trabajar-este-proyecto-en-varios-chats)
17. [Estado actual y bitácora](#17-estado-actual-y-bitácora)

---

## 1. Qué es la app y para quién

### 1.1 En una frase

Una **aplicación web de uso personal que corre localmente en el PC de su dueño** (no se publica en internet) para **registrar y analizar sus ingresos, gastos y ahorro**, reemplazando un Excel que se volvió limitado y tedioso.

### 1.2 Objetivos

| # | Objetivo |
|---|---|
| O1 | Registrar el día completo (varios movimientos) en menos de 1 minuto |
| O2 | Saber siempre **cuánto dinero tengo disponible** y **cuánto puedo gastar por día** |
| O3 | Ver **en qué gasto** (categorías claras, sin un "todo lo demás" gigante) |
| O4 | Ver **cómo evoluciona mi dinero** en el tiempo |
| O5 | Planificar: pagos fijos, suscripciones, metas de ahorro |
| O6 | Mantener mis datos **100 % locales y respaldados** |

### 1.3 Perfil del dueño y del uso

| Aspecto | Detalle |
|---|---|
| Usuarios | **Uno solo** (el dueño). Sin cuentas, sin login |
| Dispositivo | **Solo su PC**; sin acceso desde celular ni red |
| Moneda | **Peso chileno (CLP), sin decimales** |
| Ingresos | **Fijos y variables** (beneficios y becas regulares, trabajos ocasionales, aportes de familia) |
| Cómo registra | **Al final del día**, o retroactivamente cuando se acuerda |
| Tarjetas de crédito | Hoy no usa; la app debe quedar **preparada** por si las usa, pero **solo como registro** (sin cuotas ni intereses) |
| Rol de la app | **Solo llevar un registro** y analizarlo; no es banco, no conecta con bancos ni mueve dinero real |
| Habilidades técnicas | Python, HTML, CSS, JavaScript, Java, SQL y Django |
| Preferencia de CSS | **Bootstrap** |
| Inicio de uso real | **Cuando todo funcione** (sin fecha límite), con base de datos limpia |

### 1.4 Dentro y fuera del alcance

| Dentro | Fuera |
|---|---|
| Un usuario, un PC | Multiusuario, cuentas compartidas |
| Registro manual | Conexión con bancos, importación de extractos |
| Informes y gráficos propios | Asesoría de inversión, inversiones/cripto |
| Respaldos locales | Nube, sincronización, app móvil |
| Solo CLP | Multi-moneda |

### 1.5 Principios de diseño

1. **Rápida de usar:** lo más frecuente (registrar) debe ser lo más fácil.
2. **Local y privada:** nada sale del PC.
3. **Visual y completa**, estilo Wallet, pero sin recargar.
4. **Datos confiables:** el saldo se calcula desde los movimientos, nunca se escribe a mano.
5. **Escalable:** pensada para crecer (nuevos informes, funciones) sin rehacerla.

---

## 2. Origen del proyecto y referentes

El dueño compartió cuatro apps como inspiración. De cada una se toma lo útil para un uso **local y personal**:

| App | Qué se toma | Qué NO se toma |
|---|---|---|
| **Wallet (BudgetBakers)** | Enfoque completo con informes visuales, pagos planificados, cash flow, patrimonio | Sincronización bancaria, grupos/familia, planes de pago |
| **Spendee** | La cifra "cuánto puedo gastar hoy", etiquetas, carteras (cuentas), regla 50/30/20 | Bancos, carteras compartidas, escaneo de recibos |
| **Money Manager (Realbyte)** | Vista de calendario, totales semanales/mensuales, filtros, gráficos de activos | Doble entrada completa, fotos de recibos |
| **Monefy** | Registro ultrarrápido, privacidad local, recurrentes | Bloqueo con PIN, multi-moneda |

**Estilo elegido:** el más **completo y analítico de Wallet**, con visuales claros.

---

## 3. Análisis del Excel actual (2026)

El archivo `Gastos_2026.xlsm` fue analizado. **No se migrará** a la app (la app arranca en blanco), pero sus defectos explican varias decisiones de diseño.

### 3.1 Cómo es

- Hoja **Gastos:** una fila por **día del año** con `Fecha | Mes | Detalle | Categoría | Ingresos | Gastos`.
- Resumen anual (ingresos, gastos, total) y resumen mensual con `SUM` sobre rangos fijos.
- Hoja **Tablas:** 17 categorías para el desplegable.
- Datos reales hasta el 23-nov-2026 (182 días con movimientos).
- Totales 2026: ingresos **$1.641.480**, gastos **$1.514.173**, saldo **$127.307**.

### 3.2 Hallazgos y consecuencias de diseño

| # | Hallazgo | Consecuencia |
|---|---|---|
| H1 | Una fila = un día y **una sola categoría**; varias compras del día se mezclan | La app permite **varios movimientos por día**, cada uno con su categoría |
| H2 | La categoría "Weas" concentra 109 de 182 registros y **≈45 % del gasto** ($686.094) | Categorías claras y editables; la categoría es obligatoria |
| H3 | 22 filas con monto pero sin categoría | La categoría es **obligatoria** al guardar |
| H4 | 28 días tienen ingreso y gasto en la misma fila | Cada cosa es un movimiento separado |
| H5 | El "ingreso" de enero ($440.000) era en realidad el **dinero que ya tenía** | Existe el **saldo inicial** por cuenta, que no es ingreso |
| H6 | El "Ahorro" se anotaba como gasto | Es una **transferencia** entre cuentas |
| H7 | Hay ingresos regulares (beneficios, becas) y ocasionales (trabajos, regalos) | Distinción **fijo/variable** y movimientos **recurrentes** |
| H8 | Notas largas y a veces "nada" / "no gasté nada" | Campo de **nota libre** y botón **"Día sin gastos"** |
| H9 | A veces registra días después | **Fecha editable** y **aviso de días sin registrar** |
| H10 | Julio sin datos, diciembre vacío | Los meses vacíos se muestran en cero, sin errores |
| H11 | Totales con rangos fijos | Los cálculos se hacen solos por fecha |

### 3.3 Dinero acumulado 2026 (ingresos − gastos acumulados)

| Mes | Ingresos | Gastos | Acumulado |
|---|---:|---:|---:|
| Enero | 440.000 | 0 | 440.000 |
| Febrero | 127.130 | 157.049 | 410.081 |
| Marzo | 168.350 | 272.909 | 305.522 |
| Abril | 263.000 | 344.690 | 223.832 |
| Mayo | 125.000 | 193.940 | 154.892 |
| Junio | 128.000 | 113.755 | 169.137 |
| Julio | 0 | 0 | 169.137 |
| Agosto | 67.000 | 155.550 | 80.587 |
| Septiembre | 50.000 | 40.000 | 90.587 |
| Octubre | 173.000 | 172.920 | 90.667 |
| Noviembre (al 23) | 100.000 | 63.360 | 127.307 |

**Categorías antiguas:** Mercadería · Almuerzo · Varios · Mensualidad · Salida · Viaje · Ahorro · Aseo Personal · Aseo · Junaeb · Beca Arriendo · Arriendo · Corte de pelo · Weas · Ropa · trabajo · Pasajes.

---

## 4. Decisiones finales

| Tema | Decisión | Estado |
|---|---|---|
| Moneda | CLP, sin decimales; montos enteros | ✅ |
| Cuentas | Efectivo, débito, ahorro; tipo crédito disponible (solo registro) | ✅ |
| Mes financiero | Día 1 al último día del mes calendario | ✅ |
| Migración de datos 2026 | No se migra | ✅ |
| Importar / exportar | Descartado | ✅ |
| **Dinero disponible** | **Efectivo + débito.** El ahorro no entra al "disponible" pero sí al total | ✅ |
| Estilo | Visual, completo, tipo Wallet; tema claro; solo español; sin atajos | ✅ |
| Seguridad | Solo local, sin PIN | ✅ |
| Acceso | Solo desde este PC | ✅ |
| Backend | Python + Django + SQLite | ✅ |
| Interfaz | Bootstrap 5 + Chart.js, ambos como archivos locales | ✅ |
| Prototipo | HTML + Bootstrap estático con datos de ejemplo | ✅ |
| **Nombre de la app** | **Mi Billetera** | ✅ |
| **Identidad visual** | Verde esmeralda y verde petróleo, tema claro; paleta oficial en variables CSS (ver 11.1) | ✅ |
| **Logo** | Billetera minimalista con moneda y barras ascendentes; solo el símbolo (32 × 32 px) en el navbar. Archivo: `static/img/logo.png` | ✅ |
| **Navbar** | **Siempre una sola fila**; bajo 1200 px se colapsa en menú hamburguesa (pensado también para pantalla dividida) | ✅ |
| Respaldos | Carpeta del PC (fuera del proyecto); el dueño los copia a un disco externo si quiere. Sin nube | ✅ |
| Metas | Por **aportes individuales** (una cuenta de ahorro puede financiar varias metas) | ✅ |
| Categorías | Versión completa con edición; la lista inicial (8.5) sirve para el prototipo y puede reorganizarse después | ✅ |
| Libre por día (F-12) | = disponible real ÷ días restantes del mes | ✅ |
| Plazo | **Sin fecha límite.** El proyecto termina cuando todo el alcance funciona; se prefiere calidad antes que rapidez | ✅ |
| Funciones dejadas para después | No cuentan como avance ni como requisito para terminar: pasan a **funciones futuras** (14.3) | ✅ |
| Mientras la app no esté lista | Seguir con el Excel o notas | ✅ |
| Cargar en la app los días anteriores al inicio real | Recomendación por defecto: no; partir con los saldos del día de inicio | ⏳ |
| Funciones pospuestas (F-09, R-13, R-14) | Funciones futuras, ver 14.3 | ✅ |

---

## 5. Glosario

| Término | Significado |
|---|---|
| **Cuenta** | Lugar donde está el dinero: efectivo, débito, ahorro, crédito |
| **Movimiento** | Un registro: ingreso, gasto, transferencia o ajuste |
| **Saldo inicial** | Dinero que una cuenta tenía el día de inicio de uso real. No es ingreso |
| **Dinero disponible** | Suma de efectivo + débito (cuentas marcadas "disponibles") |
| **Total / patrimonio** | Suma de **todas** las cuentas, incluido ahorro y crédito (negativo) |
| **Pago planificado** | Movimiento recurrente aún no confirmado |
| **Disponible real** | Disponible − gastos planificados pendientes del mes |
| **Libre por día** | Disponible real ÷ días restantes del mes |
| **Naturaleza** | Si un movimiento es **fijo** (se repite, previsible) o **variable** |
| **Transferencia** | Mover dinero entre cuentas; no es ingreso ni gasto |
| **Ajuste** | Corrección del saldo de una cuenta cuando no coincide con el real |
| **Aporte (a meta)** | Transferencia hacia ahorro asociada a una meta |
| **Día sin gastos** | Marca de que el día se revisó y no hubo gastos |
| **Archivar** | Ocultar algo con historial sin borrarlo |

---

## 6. Alcance: funciones aprobadas

> **Bloque** = orden de construcción (sección 15). No hay fechas límite por bloque.

### 6.1 Núcleo

| ID | Función | Bloque |
|---|---|:---:|
| F-01 | Cuentas múltiples (efectivo, débito, ahorro, crédito) | 1 |
| F-02 | Saldo total y dinero disponible | 1 |
| F-03 | Registro de ingresos y gastos (fecha editable, nota, varios por día) | 1 |
| F-04 | Transferencias entre cuentas | 1 |
| F-05 | Editar y borrar con confirmación (**sin papelera ni deshacer**) | 1 |
| F-06 | Categorías personalizables (crear, editar, ordenar, color, archivar) | 1 |
| F-08 | Notas de texto (**sin fotos ni archivos**) | 1 |
| R-01 | Ajuste de saldo / conciliación | 1 |
| N-01 | Registro del día en lote | 1 |
| F-32 | Respaldo manual con un clic | 1 |

### 6.2 Reportes y análisis

| ID | Función | Bloque |
|---|---|:---:|
| F-10 | Dashboard mensual | 2 |
| F-11 | Resumen anual | 2 |
| F-15 | Gráficos (dona, barras, línea) | 2 |
| F-17 | Filtros y búsqueda | 3 |
| F-16 | Vista de calendario | 3 |
| F-18 | Totales semanales | 3 |
| F-21 | Evolución del patrimonio (total y por cuenta) | 3 |

### 6.3 Planificación y control

| ID | Función | Bloque |
|---|---|:---:|
| F-07 | Etiquetas | 3 |
| F-13 | Movimientos recurrentes / pagos planificados | 3 |
| R-08 | Fijo vs. variable (ingresos y gastos) | 3 |
| R-10 | Disponible real | 3 |
| F-12 | Libre por día | 3 |
| R-05 | Metas de ahorro (aportes individuales) | 4 |
| N-02 | Día sin gastos | 4 |
| N-03 | Aviso de días sin registrar | 4 |
| R-09 | Panel de suscripciones | 4 |
| F-14 | Regla 50/30/20 | 4 |
| F-20 | Proyección de fin de mes | 4 |

---

## 7. Especificación detallada de funciones

**F-01 · Cuentas.** Campos: nombre, tipo, saldo inicial, fecha del saldo inicial, "es disponible", archivada. Valores por defecto de "disponible": efectivo ✔, débito ✔, ahorro ✘, crédito ✘. Se puede crear, renombrar y archivar. Cambiar el saldo inicial avisa que altera todos los saldos.

**F-02 · Saldos.** Se muestran siempre: *Disponible* (cuentas disponibles), *Total* (todas) y el saldo de cada cuenta.

**F-03 / N-01 · Registro del día.** Se elige la fecha (por defecto hoy, **no puede ser futura**) y se agregan líneas: tipo (ingreso/gasto), monto, categoría, cuenta, nota (opcional), naturaleza (fijo/variable, por defecto variable) y etiquetas (opcional). Se pueden agregar varias líneas antes de guardar. Una línea = un movimiento. Montos enteros mayores a 0. La categoría es obligatoria.

**F-04 · Transferencia.** Origen, destino (distintos), monto, fecha. No cuenta como ingreso ni gasto. Si el destino es una cuenta de ahorro, se puede asociar a una **meta**.

**F-05 · Editar y borrar.** Desde la lista o el calendario. Borrar pide confirmación y es **definitivo** (no hay papelera ni deshacer).

**F-06 · Categorías.** Campos: nombre, tipo (ingreso/gasto), color, orden, clasificación 50/30/20, archivada. Se pueden crear, renombrar, reordenar, cambiar color y archivar. Una categoría con movimientos **no se borra**, se archiva, y no puede cambiar de tipo.

**F-07 · Etiquetas.** Marcas transversales (ej. "cumpleaños"). Se crean al vuelo en el formulario; varias por movimiento; se pueden filtrar y archivar.

**F-08 · Notas.** Un campo de texto libre por movimiento. Sin adjuntos.

**F-10 · Dashboard mensual.** Selector de mes. Muestra: disponible, total, libre por día, ingresos, gastos y balance del mes; dona de gastos por categoría; últimos movimientos; próximos pagos; días sin registrar.

**F-11 · Resumen anual.** Tabla de los 12 meses (ingresos, gastos, balance, acumulado) con totales y promedio mensual, más gráficos. Reemplaza el "Resumen Anual" y el "Resumen mensual" del Excel.

**F-12 · Libre por día.** `Disponible real ÷ días restantes del mes (incluido hoy)`, redondeado hacia abajo. Si el resultado es ≤ 0 se muestra $0 y en alerta visual.

**F-13 · Recurrentes.** Regla: nombre, tipo, monto, cuenta, categoría, frecuencia (semanal, quincenal, mensual, anual), próximo vencimiento, naturaleza (por defecto fijo), "es suscripción", activo. **No se crean movimientos automáticamente:** al llegar el vencimiento aparece como *pendiente de confirmar*; con un clic se convierte en movimiento (monto y fecha editables) o se omite. Si el día no existe en el mes (ej. 31), se usa el último día del mes.

**F-14 · Regla 50/30/20.** Muestra qué % de los **ingresos del mes** fue a *necesidades*, *gustos* y *ahorro* (transferencias netas hacia cuentas de ahorro), comparado con 50/30/20. Si no hay ingresos, muestra un aviso.

**F-15 · Gráficos.** Dona por categoría, barras por mes, línea de tendencia/evolución.

**F-16 · Calendario.** Calendario mensual con ingresos y gastos por día. Al hacer clic se ve el detalle y se puede agregar un movimiento en esa fecha.

**F-17 · Filtros y búsqueda.** Por rango de fechas, tipo, categoría, cuenta, etiqueta, naturaleza, rango de monto y texto en la nota.

**F-18 · Totales semanales.** Semanas de lunes a domingo, cortadas en los límites del mes, con ingresos y gastos.

**F-20 · Proyección de fin de mes.**
`Saldo proyectado = Disponible hoy + ingresos planificados pendientes − gastos planificados pendientes − (promedio diario de gasto variable del mes × días restantes)`.

**F-21 · Evolución del patrimonio.** Línea del dinero total en el tiempo (mensual para el año, diaria para un mes), con selector *Total / por cuenta*. Se reconstruye desde saldos iniciales y movimientos. Responde "¿cómo ha cambiado lo que tengo?", a diferencia de F-02 (hoy) y F-11 (flujo mensual).

**F-32 · Respaldo.** Ver sección 13.

**R-01 · Ajuste de saldo.** El usuario ingresa el saldo real de una cuenta; la app calcula la diferencia y la guarda como movimiento de tipo *ajuste*. Los ajustes **no** cuentan como ingresos ni gastos; se muestran aparte.

**R-05 · Metas.** Campos: nombre, monto objetivo, fecha objetivo (opcional), activa. El avance es la **suma de las transferencias asociadas** a la meta; las que salen de ahorro hacia fuera, asociadas a la meta, restan. Muestra % de avance y lista de aportes.

**R-08 · Fijo vs. variable.** Cada movimiento tiene *naturaleza*. Los informes pueden separar fijo y variable.

**R-09 · Suscripciones.** Panel con los recurrentes marcados como suscripción: costo mensual y total anual.

**R-10 · Disponible real.** `Disponible − gastos planificados pendientes del resto del mes`.

**N-02 · Día sin gastos.** Botón que marca una fecha como revisada, sin movimientos. No es un movimiento.

**N-03 · Aviso de días sin registrar.** En el inicio, lista los días de los últimos **14** (hasta ayer) sin movimientos ni marca de "sin gastos", con acceso directo a completarlos. Hoy aparece como pendiente, sin alarma.

---

## 8. Reglas de negocio y cálculos

### 8.1 Reglas

| ID | Regla |
|---|---|
| RN-01 | Saldo de cuenta = saldo inicial + ingresos − gastos ± transferencias ± ajustes. Siempre se calcula |
| RN-02 | Disponible = efectivo + débito (cuentas con "disponible") |
| RN-03 | Una transferencia no es ingreso ni gasto |
| RN-04 | Montos enteros en CLP |
| RN-05 | Mes = día 1 al último día del mes calendario |
| RN-06 | La fecha de un movimiento real no puede ser futura |
| RN-07 | Los planificados no afectan el saldo hasta confirmarse; sí el disponible real |
| RN-08 | Categorías, cuentas y etiquetas con historial se archivan, no se borran |
| RN-09 | Cuenta de crédito: saldo negativo = lo usado; sin cuotas, cortes ni intereses; no entra al disponible |
| RN-10 | El saldo inicial no es ingreso |
| RN-11 | El ajuste de saldo es un movimiento aparte, fuera de ingresos y gastos |
| RN-12 | "Día sin gastos" es una marca, no un movimiento |
| RN-13 | La categoría es obligatoria (salvo en transferencias y ajustes) |
| RN-14 | Una meta no tiene saldo propio: suma sus aportes |
| RN-15 | Una transferencia necesita origen y destino distintos y activos |

### 8.2 Ejemplos numéricos

**A. Disponible, total y libre por día.** Efectivo $20.000, débito $150.000, ahorro $80.000. Gastos planificados pendientes del mes: $30.000. Hoy es día 15 (mes de 31 días → 17 días restantes).
- Disponible = 20.000 + 150.000 = **$170.000**
- Total = 170.000 + 80.000 = **$250.000**
- Disponible real = 170.000 − 30.000 = **$140.000**
- Libre por día = 140.000 ÷ 17 = 8.235,29 → **$8.235**

**B. Transferencia.** Pasar $10.000 de débito a ahorro: el disponible baja $10.000, el total no cambia y los ingresos/gastos del mes no cambian.

**C. Ajuste.** La app dice que el débito tiene $150.000 pero el banco dice $147.500: se crea un ajuste de **−$2.500**; no aparece como gasto.

### 8.3 Categorías iniciales (modificables)

| Gastos | Clasificación 50/30/20 inicial |
|---|---|
| Almuerzo | Necesidad |
| Mercadería | Necesidad |
| Transporte | Necesidad |
| Aseo del hogar | Necesidad |
| Aseo personal | Necesidad |
| Arriendo | Necesidad |
| Trabajo | Necesidad |
| Mensualidades y suscripciones | Gusto |
| Antojos y snacks | Gusto |
| Salidas | Gusto |
| Ropa | Gusto |
| Viajes | Gusto |
| Varios | Gusto |

**Ingresos:** Junaeb · Beca arriendo · Trabajo · Familia y regalos · Otros ingresos.

> "Ahorro" no es categoría: son transferencias a la cuenta de ahorro. Esta lista es la del prototipo y el dueño puede reorganizarla más adelante.

---

## 9. Modelo de datos

```
CUENTA
  nombre, tipo (efectivo | débito | ahorro | crédito),
  saldo_inicial (entero), fecha_saldo_inicial, es_disponible, archivada

CATEGORÍA
  nombre, tipo (ingreso | gasto), color, orden,
  clasificación (necesidad | gusto | ahorro), archivada

MOVIMIENTO
  fecha, monto (entero > 0),
  tipo (ingreso | gasto | transferencia | ajuste),
  cuenta, cuenta_destino (solo transferencias),
  categoría (obligatoria salvo transferencia y ajuste),
  nota, naturaleza (fijo | variable),
  resta (booleano, solo ajustes negativos; monto siempre > 0),
  etiquetas (muchas), recurrente (opcional), meta (opcional)

ETIQUETA
  nombre, archivada

RECURRENTE
  nombre, tipo, monto, cuenta, categoría, frecuencia
  (semanal | quincenal | mensual | anual),
  próximo_vencimiento, naturaleza, es_suscripción, activo

META
  nombre, monto_objetivo, fecha_objetivo (opcional), activa

DÍA_SIN_GASTOS
  fecha (única)

RESPALDO
  fecha, archivo

CONFIGURACIÓN
  ruta_respaldos, fecha_inicio_uso
```

**Relaciones:** cuenta 1—N movimientos · categoría 1—N movimientos · movimiento N—N etiquetas · meta 1—N movimientos (aportes) · recurrente 1—N movimientos.

**Reglas de integridad:** monto > 0 · fecha ≤ hoy · origen ≠ destino · categoría del tipo correcto (ingreso/gasto) · no borrar con historial (archivar).

---

## 10. Pantallas, flujos y bocetos

### 10.1 Mapa de pantallas

| # | Pantalla | Contenido |
|---|---|---|
| 1 | **Inicio** | Disponible, total, libre por día, ingresos/gastos del mes, dona, próximos pagos, días sin registrar, últimos movimientos |
| 2 | **Registro del día** | Fecha + líneas múltiples + botón "Día sin gastos" |
| 3 | **Movimientos** | Lista del mes, filtros, buscar, editar/borrar |
| 4 | **Calendario** | Totales por día y semanas |
| 5 | **Cuentas** | Saldos, transferencia, ajuste |
| 6 | **Resumen anual** | Tabla de 12 meses, gráficos, evolución |
| 7 | **Planificado** | Recurrentes, pendientes por confirmar, suscripciones |
| 8 | **Metas** | Progreso y aportes |
| 9 | **50/30/20 y proyección** | Reparto del mes y saldo proyectado |
| 10 | **Categorías y etiquetas** | Gestión |
| 11 | **Respaldos** | Crear, listar, ubicación |

### 10.2 Flujos clave

1. **Cierre del día:** Inicio → "Registrar día" → agregar líneas → Guardar (o "Día sin gastos").
2. **Completar un día olvidado:** Inicio → aviso de días sin registrar → clic en el día → Registro del día con esa fecha.
3. **Confirmar un pago planificado:** Inicio o Planificado → "Pendiente de confirmar" → Confirmar u Omitir.
4. **Ahorrar:** Cuentas → Transferir → origen/destino/monto (opcional: meta).
5. **Corregir un saldo:** Cuentas → Ajustar saldo → ingresar saldo real.

### 10.3 Boceto: Inicio

```
┌──────────────────────────────────────────────────────────────────┐
│ Inicio · Registrar · Movimientos · Calendario · Cuentas · …      │
├──────────────────────────────────────────────────────────────────┤
│ Enero 2027                  ◀ ▶                [ + Registrar día ]│
│                                                                  │
│ ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐      │
│ │ DISPONIBLE │ │ LIBRE/DÍA  │ │ INGRESOS   │ │ GASTOS     │      │
│ │  $ xxx.xxx │ │  $ x.xxx   │ │  $ xxx.xxx │ │  $ xxx.xxx │      │
│ └────────────┘ └────────────┘ └────────────┘ └────────────┘      │
│                                                                  │
│ ┌ Gastos por categoría ┐ ┌ Próximos pagos ┐ ┌ Sin registrar ┐     │
│ │      (dona)          │ │ Spotify  día 10│ │ Mar 12 · Mié 13│    │
│ │                      │ │ Arriendo día 5 │ │ [Completar]    │    │
│ └──────────────────────┘ └────────────────┘ └────────────────┘    │
│ ┌ Últimos movimientos ───────────────────────────────────────┐    │
│ │ Almuerzo      Gasto       −$2.350                          │    │
│ │ Junaeb        Ingreso     +$48.000                         │    │
│ └────────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────┘
```

### 10.4 Boceto: Registro del día

```
┌─────────────────────────────────────────────────────┐
│ Registrar día: [ 12/01/2027 ]      [ Día sin gastos ] │
├─────────────────────────────────────────────────────┤
│ Tipo     Monto   Categoría    Cuenta     Nota  Fijo? │
│ [Gasto▾] [2350 ] [Almuerzo▾]  [Débito▾]  [...]  [ ]  │
│ [Gasto▾] [4200 ] [Antojos▾]   [Efectivo▾][...]  [ ]  │
│ [Ingr.▾] [20000] [Familia▾]   [Efectivo▾][...]  [ ]  │
│                          [+ Agregar línea]           │
│                                  [Guardar todo]      │
└─────────────────────────────────────────────────────┘
```

---

## 11. Diseño visual y convenciones

| Aspecto | Convención |
|---|---|
| Estilo | Visual y completo, tipo Wallet: tarjetas, gráficos, colores claros |
| Tema | Solo claro |
| Idioma | Solo español |
| Framework CSS | Bootstrap 5 (archivos locales) |
| Gráficos | Chart.js (archivo local) |
| Nombre | **Mi Billetera** (navbar, título de pestaña y futuras pantallas) |
| Formato de montos | `$1.234.567` (punto como separador de miles, sin decimales) |
| Formato de fechas | `dd/mm/aaaa` |
| Colores de tipo | Ingreso: verde `--color-income` · Gasto: rojo `--color-expense` · Transferencia: azul `--color-transfer` · Ajuste: gris `--color-adjustment` (iguales en tarjetas, movimientos, etiquetas y gráficos) |
| Signos | Gastos con `−`, ingresos con `+` |
| Navegación | Barra superior de **una sola fila** con las 11 pantallas; menú hamburguesa bajo 1200 px |
| Atajos de teclado | No |
| Responsivo | Pensado para pantalla de PC; no es prioridad el celular |

### 11.1 Identidad visual y paleta oficial ✅

Estética moderna, limpia y profesional (inspirada en Wallet). Fondo claro, tarjetas blancas con bordes visibles y radio moderado (12 px), sin gradientes y con una sombra suave para diferenciarlas del fondo. **Todos los colores se definen una sola vez como variables CSS globales** (`static/css/app.css`); los componentes usan variables, nunca HEX sueltos. Se sobrescribe Bootstrap puenteando sus variables `--bs-*`. Sin tema oscuro, sin CDN.

```css
:root {
  --color-primary:#16A36A; --color-primary-hover:#128457; --color-primary-active:#0F704A;
  --color-primary-dark:#123F38; --color-primary-light:#DDF4E8;
  --color-background:#EEF2EF; --color-surface:#FFFFFF; --color-surface-secondary:#EDF3EF;
  --color-text-primary:#1F2D2A; --color-text-secondary:#71817B; --color-text-muted:#94A39B;
  --color-border:#E3EBE7; --color-card-border:#D8E1DB;
  --color-income:#16A36A;     --color-income-bg:#E5F5EC;
  --color-expense:#D95D5D;    --color-expense-bg:#FCECEC;
  --color-transfer:#4F83C5;   --color-transfer-bg:#EAF1FA;
  --color-adjustment:#8A9299; --color-adjustment-bg:#F0F1F2;
  --color-success:#16A36A; --color-warning:#D99A35; --color-danger:#D95D5D; --color-info:#4F83C5;
  --radius:12px; --shadow-card:0 3px 10px rgba(31, 45, 42, 0.08);
  /* v1.6 (ver 11.3) */
  --color-panel-header:#EAF5EF;
  --color-icon-bg:var(--color-primary-light); --color-icon-bg-expense:var(--color-expense-bg);
  --color-accent-available:#86EFAC; --color-accent-daily:#72C7A0;
}
```

**Uso:** fondo `--color-background`; tarjetas `--color-surface` con borde `--color-card-border` y sombra `--shadow-card` (se conserva `--color-border` para divisores internos, formularios, chips, celdas del calendario, navbar y rejillas de gráficos); botón principal verde (hover/active más oscuros); botón secundario blanco con borde; títulos `--color-text-primary`, información secundaria `--color-text-secondary`; la tarjeta "Disponible" usa `--color-primary-dark` como único bloque oscuro. Los elementos interactivos tienen estados hover, active, focus y disabled.
**Gráficos (Chart.js):** mismos colores por tipo; texto y bordes tomados de las variables con `cssVar()` (`app.js`). Los colores de las categorías son **datos** (se eligen por categoría, F-06), no parte de la paleta.

### 11.2 Navbar y logo ✅

Fondo blanco, texto oscuro, ítem activo en verde (fondo `--color-primary-light`). Marca = símbolo del logo (32 × 32 px, proporciones originales, alineado con el nombre) + "Mi Billetera" en semibold. Una sola fila a partir de 1200 px; por debajo, botón hamburguesa que despliega el menú. El logo se recortó del original solo para quitar el margen transparente.

### 11.3 Detalles visuales de las tarjetas y paneles (v1.6) ✅

Mejoras sobre la identidad ya aprobada; no cambian la distribución, el navbar, el logo, las tipografías ni la paleta financiera.

| Elemento | Criterio |
|---|---|
| Franja lateral | Las tarjetas de resumen **blancas** llevan un borde izquierdo de 5 px que sigue el radio de 12 px: Libre por día `--color-accent-daily`, Ingresos `--color-income`, Gastos `--color-expense`. **La tarjeta verde oscura (Disponible) no lleva franja.** `--color-accent-available` queda definida pero sin uso por ahora. Clases: `.kpi.acc` + `.acc-daily` / `.acc-income` / `.acc-expense` |
| Encabezado de panel | Franja `--color-panel-header` a todo el ancho del panel, con título semibold, separador inferior (`--color-border`) y esquinas superiores redondeadas; el cuerpo sigue blanco. Clases `.panel-head` + `.panel-title`. Solo en paneles que ya tenían título; **no** en formularios, listas sin título ni en Metas |
| Iconos circulares | 42 px en tarjetas de resumen (`.ico.lg`) y 36 px en encabezados (`.ico`); fondo `--color-icon-bg`, icono `--color-primary-dark`. Gastos: `.ico.expense` (`--color-icon-bg-expense` y `--color-expense`) |
| Origen de los iconos | SVG inline locales definidos en `app.js` (`ICONOS`) y pintados desde `data-ico="nombre"`. Sin librerías ni CDN |
| Iconos asignados | Disponible: billetera · Libre por día: calendario · Ingresos: flecha ascendente · Gastos: flecha descendente · Gastos por categoría: gráfico circular · Próximos pagos: tarjeta · Días sin registrar: calendario · Últimos movimientos: reloj. En otras pantallas se reutiliza el mismo criterio (p. ej. transferencias, recurrentes, etiquetas, respaldos) |
| Sombra | Todas las tarjetas usan `--shadow-card` (`0 3px 10px rgba(31, 45, 42, 0.08)`); sin sombras oscuras |
| Pantallas | Se aplica donde hay componentes equivalentes: Inicio, Cuentas (tarjetas de resumen y paneles), Calendario, Resumen anual, Planificado, 50/30/20, Categorías y Respaldos |

---

## 12. Arquitectura técnica

### 12.1 Stack

| Capa | Elección |
|---|---|
| Backend | Python + **Django** |
| Base de datos | **SQLite** (`db.sqlite3`); dinero en enteros |
| Interfaz | Plantillas Django + **Bootstrap 5** (prototipo con 5.3.9) |
| Gráficos | **Chart.js** (prototipo con 4.6.3) |
| Servidor | Solo en `127.0.0.1` (únicamente este PC) |
| Arranque | Script `iniciar_app.sh` (Linux, usando `.venv`, `migrate`, `cargar_inicial`, `runserver 127.0.0.1:8000` y `xdg-open`) |

**Por qué Django:** el dueño ya lo domina; incluye ORM y migraciones (se puede cambiar el modelo sin perder datos), plantillas, formularios con validación y un panel de administración que sirve de respaldo para corregir datos. Para un solo usuario local no se usa login.

### 12.2 Estructura propuesta

```
gastos/
├── manage.py
├── iniciar_app.sh
├── config/                  # settings, urls
├── cuentas/                 # Cuenta, transferencias, ajustes
├── movimientos/             # Movimiento, Categoría, Etiqueta, DíaSinGastos
├── planificacion/           # Recurrente, Meta
├── reportes/                # dashboard, anual, calendario, evolución, 50/30/20, proyección
├── respaldos/               # lógica de respaldo
├── templates/
├── static/
│   ├── bootstrap/
│   ├── chartjs/
│   ├── css/
│   ├── img/                 # logo.png
│   └── js/
└── db.sqlite3
```

### 12.3 Convenciones de desarrollo

- Idioma de la interfaz: español (`es-cl`), zona horaria de Chile.
- Dinero como `IntegerField`/`BigIntegerField`, nunca como decimal ni flotante.
- Los saldos y reportes se **calculan con consultas**; no se guardan saldos.
- Sin dependencias externas en tiempo de ejecución (nada de CDN).
- `ALLOWED_HOSTS` restringido a `127.0.0.1` y `localhost`.
- Nombres de apps y modelos en español, coherentes con este documento.
- Las pruebas usan una **base de datos separada**.

### 12.4 Del prototipo a la app

1. **Prototipo:** HTML + Bootstrap con datos de ejemplo, todas las pantallas navegables, sin base de datos.
2. **App:** los mismos HTML pasan a plantillas Django y los datos de ejemplo se reemplazan por consultas a la base.

---

## 13. Respaldos

| Aspecto | Decisión |
|---|---|
| Destino | Carpeta del PC **fuera** de la carpeta del proyecto (ej. `Documentos\GastosRespaldos`) |
| Formato | Copia del archivo de base de datos con fecha en el nombre, ej. `respaldo_2027-01-15.sqlite3` |
| Manual (F-32) | Botón "Crear respaldo" |
| Automático simple (R-17, ver sección 14) | Al iniciar, si el último respaldo tiene más de 7 días, se crea uno nuevo |
| Disco externo | Lo copia el dueño manualmente |
| Restaurar | Instrucción visible: reemplazar el archivo de base de datos por el respaldo elegido |
| Nube / carpeta sincronizada | **No se usa.** Nunca poner la base "en vivo" en una carpeta sincronizada (riesgo de corrupción) |

> Como no hay papelera ni deshacer (decisión del dueño), los respaldos son la única red de seguridad ante un borrado.

---

### 13.1 Implementación (Bloque 1)

- **App Django:** `respaldos`, con los modelos `Respaldo` y `Configuracion` y la pantalla `/respaldos/`.
- **Carpeta:** `GastosRespaldos` dentro de Documentos (`xdg-user-dir DOCUMENTS`, o `~/Documentos`).
- **Copia:** con la API de respaldo de SQLite.
- **Automático:** `iniciar_app.sh` ejecuta `manage.py respaldar --auto`.
- **Nombre repetido el mismo día:** se agrega la hora para no sobrescribir (✅ aprobado el 25-dic).

---

## 14. Pendientes y funciones descartadas

### 14.1 Antiguos pendientes (resueltos el 31-dic)

| ID | Función | Recomendación por defecto | Motivo |
|---|---|---|---|
| F-09 | Presupuesto por categoría | Función futura (14.3) | F-12 funciona sin ella |
| R-11 | Alertas internas | ✅ En alcance: versión simple (tarjeta "Próximos pagos") | Sale de F-13 y R-10 |
| R-13 | Cierre de mes | Función futura (14.3) | No es necesaria para empezar |
| R-14 | Atajos de teclado | Función futura (14.3) | El dueño no los quiere por ahora |
| R-17 | Respaldo automático | ✅ En alcance: versión simple | Compensa que no hay papelera ni deshacer |

### 14.2 Descartadas (no proponer de nuevo salvo que el dueño lo pida)

| Grupo | Funciones |
|---|---|
| Importar / exportar | F-30, F-31 |
| Análisis | F-19 Comparativas entre períodos |
| Experiencia | F-33 Tema oscuro, F-34 PIN |
| Futuro lejano | F-35 Multi-moneda, F-36 Escaneo de recibos, F-37 Inversiones/cripto |
| Seguridad de datos | R-02 Papelera/deshacer, R-03 Anti-duplicados |
| Finanzas | R-04 Plantillas de gastos frecuentes, R-06 Fondo de emergencia, R-07 Deudas/tarjetas, R-12 Ingresos variables (promedios) |
| Control | R-15 Auditoría de cambios, R-16 Auto-categorización |

> Consecuencias: con F-31 descartada, la única forma de sacar los datos es el respaldo. Con R-02 descartada, un borrado confirmado no se recupera salvo desde un respaldo.

---

### 14.3 Funciones futuras

No forman parte del proyecto actual: **no cuentan como avance ni como requisito para darlo por terminado**.

- F-09 · Presupuesto por categoría.
- R-13 · Cierre de mes.
- R-14 · Atajos de teclado.
- Editar y borrar desde el calendario (desde Movimientos ya se puede).
- Panel de administración de Django.

---

## 15. Plan de trabajo y pruebas

> Sin fecha límite (desde el 31-dic-2026). Las fechas de los bloques 0 a 4 son el plan original y quedan como historial.

| Fechas | Bloque | Qué se hace | Resultado |
|---|---|---|---|
| 10–12 dic | **0. Prototipo** | HTML + Bootstrap con datos de ejemplo (pantallas 1–6 primero) | Diseño aprobado |
| 13–19 dic | **1. Núcleo** | Proyecto Django, modelos, cuentas, categorías, registro del día, transferencias, ajuste, respaldo | Se pueden registrar datos reales |
| 20–23 dic | **2. Reportes base** | Inicio, resumen anual, gráficos | Reemplaza al Excel |
| 24–27 dic | **3. Análisis y planificación** | Filtros, calendario, semanas, etiquetas, recurrentes, fijo/variable, disponible real, libre por día, evolución | Funciones de comodidad |
| 28–29 dic | **4. Extras** | Metas, día sin gastos y avisos, suscripciones, 50/30/20, proyección | Todo el alcance |
| Sin fecha | **Pruebas** | Datos ficticios en una base separada; correcciones | Cálculos verificados |
| Cuando pasen los criterios | **Puesta en marcha** | Base limpia, saldos iniciales, primer respaldo, acceso directo | App lista |

**Sin recortes por plazo:** todo lo aprobado en la sección 6 debe funcionar.

**Pendiente del dueño antes de la puesta en marcha:** saldo de cada cuenta (efectivo, débito, ahorro) del día de inicio.

### Casos de prueba mínimos

1. **Mes normal:** varios gastos e ingresos; verificar disponible, ingresos, gastos y gráfico.
2. **Gasto grande:** un gasto que deja el disponible real en cero; libre por día = $0 con alerta.
3. **Ingreso extra + transferencia a ahorro:** el ingreso suma, la transferencia no cuenta como gasto y el total no cambia.
4. **Ajuste:** diferencia de saldo registrada sin alterar ingresos/gastos.
5. **Recurrente:** confirmar y omitir un pago planificado; verificar que avanza el próximo vencimiento.
6. **Respaldo:** crear y restaurar; los datos coinciden.

### Criterios de "proyecto terminado"

- [ ] Registro un día completo (varios movimientos) en menos de 1 minuto
- [ ] Los saldos de efectivo, débito y ahorro coinciden con la realidad
- [ ] El dashboard muestra disponible, ingresos, gastos y gráfico
- [ ] El resumen anual reemplaza al Excel
- [ ] Transferir a ahorro no cuenta como gasto
- [ ] El ajuste de saldo funciona
- [ ] Puedo crear y archivar categorías
- [ ] El respaldo manual funciona y sé restaurarlo
- [ ] Abre con el acceso directo y funciona sin internet
- [ ] Recurrentes, calendario, filtros y metas funcionan
- [ ] Todas las funciones aprobadas de la sección 6 funcionan y las probé yo

---

## 16. Cómo trabajar este proyecto en varios chats

**Recomendación:** un chat por bloque de trabajo, dentro del mismo proyecto, con **este documento como contexto compartido**. No conviene un solo chat gigante (se llena de contexto innecesario y se degrada la calidad) ni demasiados chats pequeños.

| Chat | Contenido |
|---|---|
| Definición *(chat actual)* | Decisiones y este documento |
| Prototipo | Bloque 0 |
| Núcleo | Bloque 1 |
| Reportes base | Bloque 2 |
| Análisis y planificación | Bloque 3 |
| Extras | Bloque 4 |
| Pruebas y puesta en marcha | Pruebas + puesta en marcha |

### Al empezar un chat nuevo

1. Tener este documento cargado en el contexto del proyecto (o adjuntarlo).
2. Adjuntar el **código actual** (zip o archivos relevantes) si el bloque continúa trabajo previo: un chat nuevo no ve el código de otros chats.
3. Pegar un prompt de inicio como este:

```
Lee el documento maestro adjunto. Vamos a trabajar el BLOQUE [N: nombre].
Ya está decidido todo lo marcado ✅; no lo reabras.
Si propones algo nuevo, pide mi aprobación antes de hacerlo.
Empieza resumiéndome en 5 líneas qué vas a construir y en qué orden.
```

### Al terminar un chat

1. Pedir: *"Actualiza el documento maestro con el estado y las decisiones de este chat."*
2. **Reemplazar** el archivo en el contexto del proyecto por la versión nueva (mismo nombre, versión distinta en la cabecera).
3. Guardar el código actualizado.

---

## 17. Estado actual y bitácora

### 17.1 Estado por bloque

| Bloque | Estado |
|---|---|
| Definición | ✅ Cerrada (salvo pendientes de la sección 14.1) |
| 0. Prototipo | 🟡 Las 11 pantallas construidas; falta la revisión y aprobación del dueño |
| 1. Núcleo | ✅ Completado y probado (pasos 1 a 6: entorno, registro, cuentas, categorías, movimientos, respaldos y tests) |
| 2. Reportes base | ✅ Completado y probado (F-10 Inicio, F-11 Resumen anual, F-15 gráficos y tests) |
| 3. Análisis y planificación | ✅ Completado y probado (F-07, F-17, F-16, F-18, F-13, F-21 diaria, R-08 filtro solo ing./gasto, R-10/F-12 con recurrentes, R-11 simple, correcciones del 28-dic y tests) |
| 4. Extras | ✅ Completado y probado (R-05 Metas, N-02 Día sin gastos, N-03 Días sin registrar, R-09 Suscripciones, F-14 50/30/20, F-20 Proyección y tests) |
| Pruebas y puesta en marcha | ⬜ Pendiente |

### 17.2 Bitácora de versiones

| Versión | Fecha | Cambios |
|---|---|---|
| 0.1 | 10-dic-2026 | Primera propuesta con referentes y catálogo de funciones |
| 0.2 | 10-dic-2026 | Decisiones del dueño, análisis del Excel y conflictos detectados |
| 1.0 | 10-dic-2026 | Definición cerrada, plan hasta el 1-ene y respaldos |
| 1.1 | 10-dic-2026 | Documento maestro autosuficiente: instrucciones para IA, glosario, especificación por función, ejemplos de cálculo, convenciones, flujos de trabajo en varios chats |
| 1.2 | 14-dic-2026 | Chat del Bloque 0: nombre "Mi Billetera", identidad visual y paleta (11.1), logo y navbar de una fila con hamburguesa (11.2), versiones de librerías, estado del prototipo |
| 1.3 | 21-dic-2026 | Pantallas 3–6 del prototipo (Movimientos, Calendario, Cuentas, Resumen anual); aviso de calendario; supuestos de prototipo (17.5) |
| 1.4 | 21-dic-2026 | Pantallas 7–11 del prototipo (Planificado, Metas, 50/30/20 y proyección, Categorías y etiquetas, Respaldos); supuestos del Resumen anual aprobados |
| 1.5 | 21-dic-2026 | Ajuste visual del prototipo: fondo `#EEF2EF`, borde `--color-card-border` (`#D8E1DB`) y sombra sutil `--shadow-card` en tarjetas mediante variables CSS (11.1) |
| 1.6 | 21-dic-2026 | Mejoras visuales (11.3): franja lateral de color en tarjetas de resumen blancas (no en la verde oscura), encabezados verde menta en paneles, iconos circulares SVG locales y sombra `--shadow-card` más visible; variables nuevas en 11.1 |
| 1.7 | 25-dic-2026 | Bloque 1 completado: respaldos (F-32 y R-17 simple) en la app `respaldos`; notas de implementación (13.1 y 17.8) |
| 1.8 | 26-dic-2026 | Paso 6 del Bloque 1: tests automáticos en verde y arreglo de edición de transferencias con cuentas archivadas (17.9) |
| 1.9 | 27-dic-2026 | Bloque 2 completado y probado: app `reportes`, Inicio (`/` y `/inicio/`), Resumen anual (`/anual/`), gráficos Chart.js locales y tests (17.10) |
| 2.0 | 27-dic-2026 | Bloque 3 completado y probado: etiquetas (F-07), filtros (F-17/R-08), calendario y semanas (F-16/F-18), app `planificacion` (F-13), evolución diaria en `/anual/` (F-21), Libre por día (F-12) y Próximos pagos en Inicio (17.11) |
| 2.1 | 28-dic-2026 | Correcciones de revisión del Bloque 3: R-10/F-12 descontando recurrentes activos (incluidos atrasados y repeticiones semanales/quincenales), rechazo de archivados al confirmar, `fQ` sin sobrescritura con foco, filtro naturaleza solo ingresos/gastos, edición de cuenta destino en transferencias, verificación offline y 42 tests OK (17.12) |
| 2.2 | 28-dic-2026 | Bloque 4 completado y probado: Metas (R-05/RN-14), Día sin gastos (N-02/RN-12), Días sin registrar (N-03), Suscripciones (R-09), 50/30/20 (F-14) y Proyección de fin de mes (F-20); las 11 pantallas activas y 49 tests OK (17.13) |
| 2.3 | 31-dic-2026 | Se elimina la fecha límite; el proyecto termina cuando todo el alcance funcione; nueva sección 14.3 de funciones futuras |

### 17.3 Registro de decisiones

| Fecha | Decisión |
|---|---|
| 10-dic-2026 | Alcance completo de la sección 6, listo para el 1-ene-2027 |
| 10-dic-2026 | Django + SQLite + Bootstrap 5 + Chart.js locales |
| 10-dic-2026 | F-06, F-21, N-01, N-02, N-03 aprobadas |
| 10-dic-2026 | Disponible = efectivo + débito |
| 10-dic-2026 | Respaldos en carpeta del PC, sin nube |
| 10-dic-2026 | Metas por aportes individuales |
| 10-dic-2026 | F-12 = disponible real ÷ días restantes |
| 10-dic-2026 | No migrar datos de 2026 |
| 10-dic-2026 | Plan de contingencia: Excel o notas |
| 14-dic-2026 | Nombre de la app: **Mi Billetera** |
| 14-dic-2026 | Identidad visual: verde esmeralda/petróleo, paleta en variables CSS globales (11.1) |
| 14-dic-2026 | Navbar de una sola fila; hamburguesa bajo 1200 px, también útil en pantalla dividida |
| 14-dic-2026 | Logo: solo el símbolo, 32 × 32 px, en `static/img/logo.png` |
| 14-dic-2026 | Bootstrap y Chart.js se entregan como archivos locales (5.3.9 y 4.6.3) |
| 21-dic-2026 | Resumen anual: "Acumulado" = suma de balances mensuales sin saldos iniciales; "Promedio mensual" = sobre los meses con movimientos |
| 21-dic-2026 | Diferenciación visual fondo/tarjetas: fondo `#EEF2EF`, tarjetas blancas con borde `1px solid #D8E1DB` y sombra `0 2px 8px rgba(31, 45, 42, 0.06)` (variables `--color-card-border` y `--shadow-card`) |
| 21-dic-2026 | Franja lateral de 5 px de color en las tarjetas de resumen blancas (Libre por día, Ingresos, Gastos). **La tarjeta verde oscura (Disponible) no lleva franja** |
| 21-dic-2026 | Encabezado verde menta (`--color-panel-header`) en los paneles con título |
| 21-dic-2026 | Iconos circulares con SVG inline local (sin librería externa) |
| 21-dic-2026 | La sombra de tarjetas sube a `--shadow-card: 0 3px 10px rgba(31, 45, 42, 0.08)` (reemplaza el valor de la fila anterior; fondo y borde de tarjetas no cambian) |
| 22-dic-2026 | Se aprueba el campo booleano `Movimiento.resta` para ajustes negativos (manteniendo `monto > 0`) |
| 26-dic-2026 | Las transferencias antiguas con cuentas archivadas se pueden editar; no se pueden crear transferencias nuevas con cuentas archivadas |
| 27-dic-2026 | Calendario (F-16): en la primera versión solo muestra detalle del día y botón para agregar movimiento; editar/borrar queda para versiones futuras |
| 27-dic-2026 | Evolución diaria del patrimonio (F-21): se ubica en `/anual/` con selector Año (mensual) / Mes (diaria) |
| 27-dic-2026 | Fijo vs. variable (R-08): por ahora solo como filtro en `/movimientos/` |
| 27-dic-2026 | Frecuencia quincenal de recurrentes: `+15 días` fijos |
| 27-dic-2026 | ~~R-10: todavía no se descuentan recurrentes en el cálculo de disponible real (`Libre por día = Disponible ÷ días restantes`)~~ *(reemplazada el 28-dic-2026)* |
| 27-dic-2026 | Panel de suscripciones (R-09): queda para el Bloque 4 (en Bloque 3 solo se guarda el campo y se muestra el badge) |
| 28-dic-2026 | R-10/F-12 (reemplaza la del 27-dic): sí se descuentan los gastos recurrentes activos hasta fin del mes actual (incluidos atrasados y todas las repeticiones semanales/quincenales). Solo aplica al mes actual |
| 28-dic-2026 | Al filtrar por naturaleza (R-08) solo se incluyen ingresos y gastos; al editar una transferencia se permite cambiar la cuenta destino (distinta del origen y sin mover a cuentas archivadas) |
| 28-dic-2026 | Aprobados: bloquear movimientos anteriores a `fecha_saldo_inicial` (incluida cuenta destino) y confirmar/omitir pagos planificados desde Inicio (flujo 10.2). Admin de Django pospuesto para después del 1-ene |
| 31-dic-2026 | **Sin fecha límite** (reemplaza el plazo del 1-ene-2027 y el orden de recorte). Lo que se deja para después es función futura y no cuenta para terminar el proyecto |

### 17.8 Notas del cierre del Bloque 1 (25-dic)

- **En la app real funcionan:** Registrar día, Movimientos, Cuentas, Categorías y Respaldos. Las demás pantallas aparecen desactivadas en el navbar (`HECHAS` en `static/js/app.js`) y `/` redirige a `/registro/`.
- **Entorno:** `.venv` está un nivel **sobre** `app/`; `iniciar_app.sh` usa `$DIR/../.venv/bin/python`.
- **Problemas resueltos:** los comandos propios van en `management/commands/` (en plural); si el puerto 8000 está ocupado, `fuser -k 8000/tcp`.
- **Antes del uso real:** empezar con una base limpia y borrar los respaldos de prueba de `GastosRespaldos`.
- ✅ **Verificado:** crear y restaurar un respaldo funciona (caso de prueba 6).
- **Aviso de calendario (no es decisión):** según el plan, los bloques 2 y 3 debían avanzar entre el 20 y el 27-dic. Quedan 7 días hasta el 1-ene; el orden de recorte de la sección 15 sigue vigente.

### 17.9 Notas del Paso 6 del Bloque 1 (26-dic)

- **Tests:** `cuentas/tests.py` y `respaldos/tests.py`. Cubren los ejemplos A (solo disponible y total), B y C, los casos 3, 4 y 6 de la sección 15 y las reglas de la sección 8 ya implementadas. Resultado: OK.
- **Ejecutar (desde `app/`):** `../.venv/bin/python manage.py test cuentas respaldos -v 2`.
- **Reglas sin test todavía:** RN-07, RN-12 y RN-14 (dependen de los bloques 3 y 4). Libre por día (ejemplo A) se prueba cuando exista.
- **Puesta en marcha:** con la app cerrada, apartar la base de pruebas, ejecutar `migrate` y `cargar_inicial`, cargar los saldos iniciales en la interfaz y **después** fijar la fecha del día de inicio (reemplazar `AAAA-MM-DD`):
  `../.venv/bin/python manage.py shell -c "from cuentas.models import Cuenta; Cuenta.objects.update(fecha_saldo_inicial='AAAA-MM-DD')"`

### 17.10 Notas del Bloque 2 (27-dic)

- **App nueva:** `reportes` (sin modelos propios; todo se calcula con consultas ORM en `reportes/servicio.py`).
- **En la app real ahora funcionan también:** **Inicio** (`/` y `/inicio/`, F-10) y **Resumen anual** (`/anual/`, F-11), ambos con gráficos **Chart.js** locales (F-15: dona, barras y línea de evolución total/por cuenta). Activados `inicio` y `anual` en `HECHAS` (`static/js/app.js`); `/` ya no redirige a `/registro/`.
- **Pendiente en Inicio (bloques 3 y 4):** libre por día (F-12), próximos pagos (F-13/R-11) y días sin registrar (N-03).
- **Cálculos verificados:** transferencias, ajustes y saldos iniciales no cuentan como ingresos ni gastos; acumulado anual sin saldos iniciales; promedio mensual sobre meses con movimientos; evolución del patrimonio considera `fecha_saldo_inicial`, movimientos previos al año, transferencias en ambos lados y ajustes con signo.
- **Tests:** `../.venv/bin/python manage.py test cuentas respaldos reportes -v 2` → **28 tests OK** (19 `cuentas`, 1 `respaldos`, 8 `reportes`).
- **Aviso de calendario (no es decisión):** hoy es 27-dic; quedan 5 días hasta el 1-ene con los bloques 3 y 4 pendientes. El orden de recorte de la sección 15 sigue vigente (`F-20 → F-14 → R-09 → N-03 → R-05`).

### 17.11 Notas del Bloque 3 (27-dic)

- **App nueva:** `planificacion` (modelo `Recurrente` con `dia_base` para conservar el día 31 tras febrero/años bisiestos; frecuencia quincenal `+15 días`).
- **Migraciones nuevas:** `movimientos.0002_etiqueta`, `planificacion.0001_initial`, `movimientos.0003_movimiento_recurrente_movimiento_etiquetas`.
- **En la app real ahora funcionan también:** **Calendario** (`/calendario/`, F-16 y F-18) y **Planificado** (`/planificado/`, F-13). Activados `calendario` y `planificado` en `HECHAS` (`static/js/app.js`).
- **Pantallas ampliadas:**
  - **Categorías y etiquetas** (`/categorias/`): panel de gestión de etiquetas (crear, archivar/restaurar).
  - **Registrar día** (`/registro/`) y **Movimientos** (`/movimientos/`): etiquetas al vuelo por línea (separadas por coma, `<datalist>`), filtros combinados en servidor (rango, tipo, categoría, cuenta incluyendo destino en transferencias, etiqueta, naturaleza, monto mín/máx y texto en nota) y edición de etiquetas.
  - **Resumen anual** (`/anual/`): selector **Año (mensual) / Mes (diaria)** y selector de mes en la evolución del patrimonio (`/anual/evolucion-diaria/`, días futuros en `null`).
  - **Inicio** (`/` y `/inicio/`): tarjeta **Libre por día** (alerta en `<= 0`, calculada como `Disponible ÷ días restantes` **sin descontar recurrentes todavía**) y panel **Próximos pagos** con enlace a `/planificado/`.
- **Pendiente para Bloque 4:** Metas (`R-05`), Día sin gastos y aviso de días sin registrar (`N-02`, `N-03`), panel de suscripciones (`R-09`), regla 50/30/20 (`F-14`) y proyección de fin de mes (`F-20`).
- **Tests:** `../.venv/bin/python manage.py test cuentas movimientos planificacion respaldos reportes -v 2` → **38 tests OK**.
- **Aviso de calendario (no es decisión):** hoy es 27-dic; quedan 5 días hasta el 1-ene con el Bloque 4 pendiente. El orden de recorte de la sección 15 sigue vigente (`F-20 → F-14 → R-09 → N-03 → R-05`).

### 17.12 Notas de correcciones del Bloque 3 (28-dic)

- **R-10 y F-12 (`reportes/servicio.py`):** `pendientes_gasto_mes` ahora suma los `Recurrente` activos de tipo `gasto` con `proximo_vencimiento <= fin_mes_actual`, incluidos atrasados y todas las repeticiones de semanales/quincenales dentro del mes. Solo aplica al mes actual (en otros meses: `pendientes = 0`, `disponible_real = disponible`, `libre_por_dia = None`).
- **Validaciones corregidas:**
  - `planificacion/views.py` (`recurrente_confirmar`): rechaza si la cuenta o categoría del recurrente está archivada.
  - `movimientos/views.py` (`_serializar_movimientos`): el filtro `naturaleza` solo incluye `ingreso` y `gasto` (excluye transferencias y ajustes).
  - `movimientos/views.py` (`movimiento_editar`) y `templates/movimientos.html`: permite cambiar `cuenta_destino` en transferencias (origen ≠ destino; no permite mover a otra cuenta archivada, sí conservar la actual si ya estaba archivada).
  - `templates/movimientos.html` (`sincronizarFiltrosUI`): no reescribe `fQ` mientras tiene el foco (corrige borrado del espacio al escribir).
- **Verificación offline:** confirmada existencia local de `static/bootstrap/`, `static/chartjs/` y `static/img/logo.png`; cero URLs externas en plantillas, CSS y JS propios; las 10 vistas principales responden HTTP 200.
- **Aprobados e implementados (28-dic):**
  - `movimientos/models.py` (`Movimiento.clean`): bloquea movimientos con fecha anterior a `fecha_saldo_inicial` de la cuenta (incluida `cuenta_destino` en transferencias).
  - `templates/inicio.html` y `reportes/views.py`: confirmar u omitir pagos planificados directamente desde Inicio (con `@ensure_csrf_cookie`).
- **Pospuesto:** admin de Django (sección 12.1) para después del 1-ene.
- **Tests:** `../.venv/bin/python manage.py test cuentas movimientos planificacion respaldos reportes -v 2` → **43 tests OK**.

### 17.13 Notas del Bloque 4 (28-dic)

- **Migraciones nuevas:** `planificacion.0002_meta`, `movimientos.0004_diasingastos_movimiento_meta`.
- **En la app real ahora funcionan las 11 pantallas** (`HECHAS` completo en `static/js/app.js`).
- **Funciones agregadas:**
  - **Metas (`R-05` / `RN-14`):** modelo `Meta`, FK `Movimiento.meta`, pantalla `/metas/` (crear, editar, archivar/restaurar, barra de progreso y aportes), selector opcional de meta en `Cuentas → Transferir` cuando solo una de las cuentas (origen o destino) es de tipo `ahorro`.
  - **Día sin gastos (`N-02` / `RN-12`):** modelo `DiaSinGastos`, endpoint `/registro/sin-gastos/`, botón habilitado en `/registro/` y etiqueta «Sin gastos» en `/calendario/`.
  - **Días sin registrar (`N-03`):** tarjeta en Inicio con los últimos 14 días (hasta ayer) sin movimientos ni marca de día sin gastos, con enlace directo a `/registro/?fecha=...`.
  - **Suscripciones (`R-09`):** panel en `/planificado/` con costo mensual y anual equivalente (solo gastos recurrentes activos con `es_suscripcion=True`).
  - **50/30/20 (`F-14`) y proyección de fin de mes (`F-20`):** pantalla `/reparto/` con navegación mensual; F-20 usa `Movimiento.naturaleza == "variable"`, días transcurridos `hoy.day`, días restantes incluyendo hoy y todas las ocurrencias de recurrentes activos hasta fin del mes actual.
- **Tests:** `../.venv/bin/python manage.py test cuentas movimientos planificacion respaldos reportes -v 2` → **49 tests OK**. (Quedan cubiertas todas las reglas RN-01 a RN-15, incluidas RN-07, RN-12 y RN-14.)
- **Siguiente paso:** pruebas finales con datos ficticios y puesta en marcha limpia, sin fecha límite.

### 17.4 Notas del chat del 14-dic (Bloque 0)

- **Calendario:** el plan asignaba el prototipo al 10–12 dic; sigue en curso el 14-dic. Es un aviso, no una decisión: el orden de recorte de la sección 15 sigue vigente.
- **Pendiente de revisión del dueño:** que el navbar quepa en una fila en su pantalla a partir de 1200 px; si se corta antes, se sube el punto de colapso.
- **Aún sin construir** (heredarán la identidad automáticamente): Planificado, Metas, 50/30/20, Categorías y Respaldos.

### 17.5 Notas del chat del 21-dic (Bloque 0, pantallas 3–6)

- **Aviso de calendario (no es decisión):** el plan asignaba el prototipo al 10–12 dic y el Bloque 1 al 13–19 dic; al 21-dic el prototipo está en 6 de 11 pantallas. Quedan 10 días hasta el 1-ene. El orden de recorte de la sección 15 sigue vigente.
- **Prototipo, solo en memoria:** editar, borrar, transferir y ajustar funcionan en la página pero no se guardan al recargar (no hay base de datos hasta el Bloque 1).
- **Datos de ejemplo:** "hoy" fijo en 15/01/2027; Inicio, Movimientos y Calendario comparten `datos.js`. El Resumen anual usa enero real del ejemplo y **meses ficticios de febrero a diciembre** solo para ver el diseño.
- **Supuestos del Resumen anual (✅ aprobados el 21-dic):** "Acumulado" = suma acumulada de balances mensuales, sin incluir saldos iniciales; "Promedio mensual" = promedio de los meses con movimientos.
- **Fuera de la pantalla 3:** filtro por etiqueta (F-07, Bloque 3). **Fuera de la pantalla 4:** editar/borrar desde el calendario (F-05 lo menciona; hoy solo se puede agregar).

### 17.6 Notas de las pantallas 7–11 (21-dic)

- **Planificado:** confirmar abre monto y fecha editables (la fecha no puede ser futura) y avanza el próximo vencimiento; omitir solo lo avanza. **No incluida** la creación de reglas nuevas (se hará con el modelo real).
- **Metas:** el avance se calcula de las transferencias con meta; sin botón de aporte propio (se aporta desde Cuentas → Transferir). Se puede crear una meta nueva.
- **Proyección (F-20):** el prototipo usa "días restantes" igual que F-12 (incluye hoy) y toma como gasto variable el que no es de categorías fijas. **Criterio por confirmar al construir el Bloque 4.**
- **Categorías:** crear, renombrar, color, clasificación, reordenar y archivar funcionan en memoria. Las etiquetas se crean y archivan aquí; en el formulario de registro siguen fuera hasta el Bloque 3.
- **Respaldos:** simulados (no hay archivo real hasta el Bloque 1). Se muestra la instrucción de restauración y el aviso de respaldo automático (R-17, versión simple).

### 17.7 Notas de las mejoras visuales (21-dic)

- **Verificado en navegador:** las 11 pantallas, a 1280 px y a 1000 px, sin desbordes ni errores de consola; navbar en una fila desde 1200 px y hamburguesa por debajo.
- **Texto de las tarjetas de resumen:** el icono ocupa el lado derecho, por lo que algunas líneas secundarias (p. ej. "Total con ahorro: …") pasan a dos líneas. Las dimensiones de las tarjetas no cambiaron.
- **Enlaces:** se corrigió el color de los enlaces (antes azul de Bootstrap) para usar el verde de la paleta (`--bs-link-color-rgb`).
- **Variable sin uso:** `--color-accent-available` está definida pero no se aplica hoy; se conserva por si se decide usarla en otro componente.
