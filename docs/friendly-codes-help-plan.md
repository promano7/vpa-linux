# Ayuda de friendly codes con F12 — plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** F12 en el mapa abre tres páginas de ayuda nuevas con los friendly
codes especiales de naves y planetas (PHost y HOST), navegables con F12 como
la ayuda general con F1.

**Architecture:** Las páginas son contenido del sistema de ayuda VHLP
(`VHLP/VPA.HHH`, `VHLP/VPA_RUS.HHH` → `make hlp`). En Pascal solo se añade la
tecla `$8600` al bucle del mapa y un procedimiento que abre la página de
entrada según lo seleccionado. Un comprobador estático en Python valida las
páginas (desbordes y teclas) sin necesidad de gráficos.

**Tech Stack:** Free Pascal 3.2.2, formato VHLP (`VHLP/VHLPMAKE.PAS`),
Python 3 (solo para la prueba), `TESTS/capture.sh` + `make visual-test`.

**Spec:** `docs/friendly-codes-help-design.md`

## Global Constraints

- Ids de página: **17** (naves 1), **18** (naves 2), **19** (planetas).
- Ciclo con F12 (`KEY $8600`): 17 → 18 → 19 → 17. En las tres páginas,
  además, `KEY 32 0` (Espacio) y `KEY $3B00 10` (F1). Esc sale (lo hace
  `ShowHelp` solo).
- Entrada desde el mapa: `LockS` → 17; `LockP` o `LockB` → 19; cualquier
  otro `ltype` (0, `LockM`, `LockI`, `LockA`, `LockW`, `LockU`) → 17.
- Páginas 0 y 10 de la ayuda general: `KEY $8600 17`.
- Ventana de 480×480, fuente 8×8: ninguna línea de texto puede pasar de la
  columna 479 (regla del comprobador: `x + 8*len(texto) <= 481`, porque la
  última columna de cada glifo va vacía; es lo que dejó pasar `61e734c`), ni
  bajar de la fila 479 (`y + 8 <= 480`).
- Marca de host al final de la línea de condiciones: `(PHost)` o `(HOST)` si
  el código solo existe en uno; sin marca si está en los dos.
- Colores, como la página 16: título 11, líneas de sección 9, código 15,
  texto 7.
- `VHLP/VPA_RUS.HHH` está en **CP866**: editarlo sin recodificar (escribir el
  texto en UTF-8 aparte y pasarlo con `iconv -f UTF-8 -t CP866`).
- Commits: identidad `Pablo Romano <promano7@users.noreply.github.com>`,
  `--no-gpg-sign`, sin líneas de atribución, mensaje en inglés explicando la
  causa; `git add` fichero a fichero.
- Comentarios del código Pascal en español.

## Review Focus

1. **Texto ruso más largo que el inglés:** la misma descripción en ruso suele
   ocupar más; el comprobador corre sobre los dos `.HHH` (Tarea 1).
2. **F12 dentro de una página que no la declara** (p. ej. en la ayuda de
   planeta `$0800`): no hace nada, como cualquier tecla no declarada. Es lo
   esperado; no se añade F12 a otras páginas que no sean 0, 10, 17-19.
3. **F12 mientras se escribe un friendly code** (`GetStr` del panel): la
   tecla la consume el campo de texto, no el mapa. Verificación manual en la
   Tarea 5.
4. **F12 en un turno pasado o sin nada seleccionado:** la ayuda no depende
   del turno; debe abrir la página 17 igual. Escena E23 (Tarea 5).
5. **Líneas legadas con CR suelto** en `VPA.HHH` (p. ej. página 10, líneas
   `Alt-C…`): el comprobador tiene que partir por `\r\n`, `\r` y `\n` o
   leerá mal esas páginas (Tarea 1).

---

### Task 1: Comprobador estático de las páginas de ayuda

**Files:**
- Create: `TESTS/hhh/hhhcheck.py`
- Create: `TESTS/hhh/test_hhh.py`
- Modify: `Makefile` (objetivo `hhh-check`, en `.PHONY` y con su `##` de ayuda)

**Interfaces:**
- Produces: `parse_hhh(path) -> dict[int, Page]` con
  `Page(id: int, texts: list[(x, y, text, lineno)], keys: dict[int, int])`
  (clave → página destino); `overflows(page) -> list[str]`;
  `make hhh-check` = `python3 TESTS/hhh/test_hhh.py -v`.

- [ ] **Step 1: Escribir las pruebas que fallan**

`test_hhh.py` (unittest), sobre `VHLP/VPA.HHH` y `VHLP/VPA_RUS.HHH`:
  - `test_no_overflow`: `overflows()` vacío para **todas** las páginas de
    los dos ficheros (las actuales ya pasan el `outside.sh` de 3.67.7).
  - `test_key_targets_exist`: todo destino de `KEY` es una página definida.
  - `test_fcodes_cycle`: `keys[0x8600]` vale 18 en la 17, 19 en la 18 y 17
    en la 19; en las tres, `keys[32]==0` y `keys[0x3B00]==10`.
  - `test_general_help_f12`: `keys[0x8600]==17` en las páginas 0 y 10.

- [ ] **Step 2: Implementar `hhhcheck.py`** con la semántica de
  `VHLPMAKE.PAS`: primera línea `VHLP`; comentarios `;`; `PAGE id` reinicia
  `y=0`; `WIDTH`; en `T/L/F/R/C` el campo y puede ser absoluto o `+N`
  (relativo al y anterior, `+` = `+0`, `+-9` = −9); x `*` = centrado
  (`(480-8*len)//2`); el texto es el resto de la línea con `Trim`; valores
  `$hex` o decimales. Partir el fichero por `\r\n|\r|\n` y leerlo como bytes
  (latin-1) para no tropezar con CP866.

- [ ] **Step 3: Ejecutar** `make hhh-check`. Esperado: pasan
  `test_no_overflow` y `test_key_targets_exist`; fallan `test_fcodes_cycle`
  y `test_general_help_f12` (páginas 17-19 inexistentes). Si
  `test_no_overflow` falla en una página actual, revisar el parser contra
  `VHLPMAKE.PAS` antes de tocar la ayuda.

- [ ] **Step 4: Commit** (`TESTS/hhh/hhhcheck.py`, `TESTS/hhh/test_hhh.py`,
  `Makefile`): «Tests: static checker for the VHLP help sources».

### Task 2: Páginas 17 y 18 — friendly codes de naves (inglés y ruso)

**Files:**
- Modify: `VHLP/VPA.HHH`, `VHLP/VPA_RUS.HHH` (después de la página 16)

**Interfaces:**
- Consumes: `make hhh-check` (Tarea 1).
- Produces: páginas 17 y 18 con `KEY $8600 18` / `KEY $8600 19`.

- [ ] **Step 1: Escribir la página 17, «SHIP FRIENDLY CODES (1/2)»**, con
  el formato de la página 16 (código en x=0 color 15, efecto en x=72 color 7;
  condiciones en una segunda línea x=88 color 7). Grupos y códigos:
  - *Money and cargo:* `bdm` (todo el dinero al planeta en órbita), `btm`
    (dinero a naves extranjeras en el mismo punto, a partes iguales), `btt`
    (torpedos, a naves que puedan llevarlos), `btf` (cazas, a naves con
    bahías), `gsX` (regalar la nave a la raza X: 1-9, a, b; el receptor
    necesita una nave en el mismo punto — en HOST con colonos — o, en PHost,
    también un planeta).
  - *Mines* (misión Lay Mines / Lay Web Mines; registrados): `md1`-`md9`,
    `md0` (10-90 / 100 torpedos), `mdh`, `mdq` (mitad / cuarto), `miX`
    (minas a nombre de la raza X), `msc` (recoger un campo propio en
    torpedos; misión Mine Sweep, dentro del campo).
  - *Building:* `mkt` (torpedos con los minerales y el dinero de a bordo;
    registrados), `lfm` (cargar minerales y construir cazas; solo razas que
    los construyen), `cln` (clonar en una base propia, al doble de dinero;
    registrados; ni Privateers ni Crystals en HOST; `AllowShipCloning` en
    PHost).
  - Pie: «Next page (F12)», «General help (Spacebar or F1)», con sus teclas
    resaltadas en color 14 como en la página 16.
- [ ] **Step 2: Escribir la página 18, «SHIP FRIENDLY CODES (2/2)»:**
  - *Devices:* `ald`/`alt`/`alm` (la alquimia produce solo Dur/Trit/Mol;
    registrados), `nad`/`nat`/`nam` (produce los otros dos; registrados;
    `(PHost)`), `NAL` (alquimia apagada), `HYP` (hipersalto ~350 ly, 50 kt de
    combustible, waypoint a más de 20 ly), Chunnel `001`-`999` (la Firecloud
    salta a la Firecloud de ese Id, con ceros delante; las dos a warp 0,
    50 kt), `pop` (el Glory Device explota tras el movimiento; con
    combustible), `trg` (explota si hay una nave enemiga camuflada).
  - *Wormholes* `(PHost)`: `WRT` (viajar por el agujero), `WRS` (buscar
    agujeros; resultado al turno siguiente).
  - *Combat and other:* `NTP` (no dispara torpedos ni lanza cazas), `nbr`
    (los barcos con rayo tractor de abordaje no abordan), `ffX` / `FFX` /
    `eeX` (ofrecer alianza / alianza fuerte / cancelarla con la raza X;
    `(HOST)`).
  - Pie: «Planet friendly codes (F12)», «General help (Spacebar or F1)».
- [ ] **Step 3: Teclas** de las dos páginas: `KEY 32 0`, `KEY $3B00 10` y
  `KEY $8600 18` (en la 17) / `KEY $8600 19` (en la 18).
- [ ] **Step 4: Las mismas dos páginas en `VPA_RUS.HHH`**, traducidas
  (códigos y nombres de opciones de pconfig sin traducir), en CP866.
- [ ] **Step 5: Ejecutar** `make hhh-check`: sin desbordes en 17 y 18 (los
  dos idiomas); sigue fallando solo lo de la página 19 y las páginas 0/10.
  Si no caben, acortar texto, no cambiar la fuente ni los márgenes.
- [ ] **Step 6: Commit** (`VHLP/VPA.HHH`, `VHLP/VPA_RUS.HHH`): «Help: ship
  friendly code pages (17, 18), PHost and HOST».

### Task 3: Página 19 — friendly codes de planetas y reglas generales

**Files:**
- Modify: `VHLP/VPA.HHH`, `VHLP/VPA_RUS.HHH`

- [ ] **Step 1: Escribir la página 19, «PLANET FRIENDLY CODES»:**
  - *Defense:* `ATT` (el planeta ataca a las naves enemigas en órbita con
    combustible; Klingons y Rebels inmunes; el host puede desactivarlo),
    `NUK` (como ATT, también a las que no tienen combustible).
  - *Starbase* (la base usa el código del planeta): `PB1`-`PB9`
    (prioridad de construcción, PB1 la más alta; HOST 3.22.011+,
    `AllowPriorityBuild` en PHost), `dmp` (recicla las piezas almacenadas;
    registrados).
  - *Minefields:* `mfX` (código universal para tus campos de minas; con
    varios planetas, manda el de Id más alto).
  - *Other:* `bum` (sube el dinero del planeta a las naves extranjeras en
    órbita), `con` (envía la configuración: en PHost en `util.dat`, en HOST
    como mensajes), `noc` (no enviar los mensajes de configuración;
    `(HOST)`).
  - *General rules:* distinguen mayúsculas; los códigos especiales nunca
    hacen «match»; un código que empieza por cifra fija el orden de combate
    (ataca antes el valor más bajo; `xxx` = 1000 en HOST; PHost tiene sus
    reglas); caracteres no imprimibles no valen (HOST los cambia a `AAA`).
  - Pie: «Ship friendly codes (F12)», «General help (Spacebar or F1)».
  - Teclas: `KEY 32 0`, `KEY $3B00 10`, `KEY $8600 17`.
- [ ] **Step 2: La misma página en ruso**, en CP866.
- [ ] **Step 3: Ejecutar** `make hhh-check`: pasa `test_fcodes_cycle`; solo
  falla `test_general_help_f12`.
- [ ] **Step 4: Commit**: «Help: planet friendly code page (19) with the
  general rules».

### Task 4: F12 en la ayuda general (páginas 0 y 10)

**Files:**
- Modify: `VHLP/VPA.HHH`, `VHLP/VPA_RUS.HHH`, `VPA.HLP`, `DOC/KEYS.TXT`

- [ ] **Step 1:** `KEY $8600 17` en las páginas 0 y 10 de los dos ficheros.
- [ ] **Step 2:** Página 10: línea `F12` «- friendly codes of ships and
  planets» en la lista de teclas, tras `Shift-F11`; ganar los 9 px con un
  `+18` de esa lista convertido en `+9` (p. ej. el de `Alt-A`), sin mover
  «See also» de y=393. En «See also», «Ion storms (I), Friendly codes (F12)»
  en la misma línea, con su resaltado. Lo mismo en ruso (allí hay sitio).
- [ ] **Step 3:** `DOC/KEYS.TXT`: línea `F12` junto a F11/Shift-F11.
- [ ] **Step 4: Ejecutar** `make hhh-check` (todo pasa) y `make hlp`;
  copiar `build/VPA.HLP` a `VPA.HLP` (el de la raíz es el versionado).
- [ ] **Step 5: Commit** (`VHLP/VPA.HHH`, `VHLP/VPA_RUS.HHH`, `VPA.HLP`,
  `DOC/KEYS.TXT`): «Help: F12 in the general help, rebuild VPA.HLP».

### Task 5: Tecla F12 en el mapa

**Files:**
- Modify: `VPA/SCREEN.PAS` (interfaz y cuerpo), `VPA/VPA2.PAS`
- Modify: `TESTS/capture.sh`, `docs/reference-scenes.md`
- Test: escena visual nueva **E23**

**Interfaces:**
- Consumes: páginas 17 y 19 (Tareas 2-3), `VPA.HLP` (Tarea 4).
- Produces: `procedure FCodeHelp;` en `SCREEN.PAS`.

- [ ] **Step 1: Escena que falla.** Añadir `E23|F12|park` a `SCENES` de
  `capture.sh` y su fila a las tablas de `docs/reference-scenes.md`
  («Friendly codes de naves», `F12`, página 17 de la ayuda). Capturarla con
  el binario actual: sale el mapa sin ayuda (F12 no hace nada).
- [ ] **Step 2: Implementar `FCodeHelp`** en `SCREEN.PAS`, con el mismo
  tratamiento del ratón que `Help` (`MouseOff`/`MouseDisabled`, guardar y
  restaurar la posición, `ch:=2` al salir) y
  `ShowHelp(helpfile, IIF(ltype in [LockP,LockB], 19, 17))` (o un `if`
  equivalente). Constantes `FCodeShipPage = 17` y `FCodePlanetPage = 19`.
- [ ] **Step 3:** En la tabla de teclas del mapa (`VPA2.PAS`, tras
  `{_f11} $8700`): `{f12}   $8600   : FCodeHelp;`.
- [ ] **Step 4: Verificar:** `make build` sin avisos nuevos; capturar E23
  (página 17 en pantalla) y comprobar a mano, en el contenedor con xdotool:
  planeta seleccionado + F12 → página 19; F12 F12 F12 desde la 17 vuelve a
  la 17; Espacio → ayuda general; F1 → página 10; Esc → mapa con el panel
  intacto; F12 mientras se edita un friendly code (tecla F del panel) no
  abre nada.
- [ ] **Step 5: Commit** (`VPA/SCREEN.PAS`, `VPA/VPA2.PAS`,
  `TESTS/capture.sh`, `docs/reference-scenes.md`): «Map: F12 opens the
  friendly code help».

### Task 6: Doradas, CHANGE.TXT y cierre

**Files:**
- Modify: `CHANGE.TXT`, `TESTS/golden/README.md`, `TESTS/golden/SHA256SUMS`

- [ ] **Step 1:** `CHANGE.TXT`: abrir `2026-12-20  		VPA-Linux 3.67.8 (Pablo
  Romano) - in development` (mismo separador: dos espacios y dos
  tabuladores) con la entrada `+ F12 shows the special friendly codes…`,
  «Proposed by Alexander»; el fichero es ISO-8859, sin caracteres fuera de
  ASCII.
- [ ] **Step 2: Doradas.** Volver a dorar E05 (cambia la página 10) y dorar
  E23. Hace falta la partida de referencia (`fixture_tar.gz`) y
  `RESOURCE.PLN` de Pablo; si no están en el chat, se le pide que lo haga en
  `pc-arch` con `VPA_VISUAL_BACKENDS=x11 VPA_RESOURCE=~/PLANETS/RESOURCE.PLN
  make visual-test` y se deja anotado.
- [ ] **Step 3: Verificar:** `make hhh-check`, `make build` y
  `make visual-test` (si hay doradas): todo pasa, 23 de 23.
- [ ] **Step 4: Commit**: «CHANGE.TXT: open 3.67.8 with the F12 friendly
  code help; regold E05, gold E23».
