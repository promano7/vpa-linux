# Ayuda de friendly codes con F12 — diseño

Fecha: 2026-12-20. Versión de destino: 3.67.8. Propuesta de Alexander.

## Para qué

Tener a mano, sin salir del juego, todos los friendly codes especiales de
naves y de planetas y para qué sirve cada uno. Es una ayuda para recordar,
no una herramienta para poner códigos.

## Objetivos

- F12 en el mapa abre páginas de ayuda de friendly codes.
- Códigos de PHost 4.1h y de HOST 3.22, marcando en cuál funciona cada uno.
- En inglés (`VHLP/VPA.HHH`) y en ruso (`VHLP/VPA_RUS.HHH`), como el resto de
  la ayuda.

## Fuera de alcance

- Add-ons (Imperial Bank, `xtrfcode.txt`): dependen de cada partida y el
  Imperial Bank ya no funciona con el Java actual.
- Filtrar la lista por host, raza o nave, y poner un código desde la ayuda.

## Lo que la estropearía aunque funcione

- Que no se navegue como el resto de la ayuda.
- Datos equivocados sobre en qué host funciona un código: mejor sin marca que
  con una marca dudosa (ver «Para quien lo construya»).
- Texto que se salga de la ventana de 480×480 o pise el panel derecho (el
  fallo que se arregló en 3.67.7 con `61e734c`).

## Enfoques

- **A. Páginas nuevas en el sistema de ayuda + F12 en el mapa** — elegido
  por Pablo, por coherencia con el resto de la ayuda: mismo aspecto, misma
  navegación por `KEY`, bilingüe sin código de dibujo nuevo.
- B. Pantalla propia dibujada por código, con filtro por host o nave:
  descartado (otra navegación, más código, dos idiomas a mano, y filtrar
  esconde justo lo que se quiere recordar).
- C. Una sola página apretada: no cabe a 8×8 sin dejar las descripciones
  inútiles.

## Decidido con Pablo

- **Entrada con F12 desde el mapa** (`$8600`, libre hoy en la tabla de
  teclas de `VPA2.PAS`):
  - nave seleccionada (`LockS`) → primera página de naves;
  - planeta (`LockP`) o base (`LockB`) → página de planetas (los códigos de
    base son los del planeta en órbita);
  - nada seleccionado u otra cosa (campo de minas, tormenta, marcador,
    agujero de gusano, UFO) → primera página de naves.
- **Navegación como en la ayuda general con F1:** dentro de estas páginas
  F12 pasa a la siguiente, en ciclo: naves 1 → naves 2 → planetas → naves 1.
  Espacio lleva a la página 0 y F1 a la 10, como en las demás páginas; Esc
  sale. Las teclas son de cada página, así que el ciclo es el mismo entres
  por donde entres; solo cambia la página de partida.
- **Contenido:** PHost y HOST; sin add-ons.

## Llamadas mías (corregibles)

- **Ids de página:** 17 (naves 1), 18 (naves 2) y 19 (planetas). Si las
  naves caben en una página, se quedan 17 y 19 y el ciclo es naves ⇄
  planetas.
- **Formato de cada entrada,** como la página de tormentas: el código en
  blanco (color 15) a la izquierda y su efecto en gris (7) a su derecha; si
  hace falta, una segunda línea gris con las condiciones (registrado, opción
  de pconfig, misión, dispositivo) y la marca de host al final: `(PHost)` o
  `(HOST)` si solo existe en uno; sin marca si está en los dos. Las
  diferencias de comportamiento entre hosts, en pocas palabras en esa misma
  línea.
- **Agrupado:** naves — dinero y carga (`bdm`, `btm`, `btt`, `btf`), minas
  (`md#`, `mdh`, `mdq`, `miX`, `msc`), construcción (`mkt`, `lfm`, `cln`),
  dispositivos (alquimia, `HYP`, Chunnel, `pop`, `trg`), agujeros de gusano
  (`WRT`, `WRS`), combate y varios (`NTP`, `nbr`, `gsX`), y las alianzas de
  HOST (`ffX`, `FFX`, `eeX`), que en HOST son códigos de nave. Planetas —
  defensa (`ATT`, `NUK`), base (`PB1`–`PB9`, `dmp`), minas (`mfX`) y varios
  (`bum`, `con`, y `noc`, solo de HOST).
- **Reglas generales al pie** de la página de planetas (o de la última de
  naves si sobra sitio): los códigos distinguen mayúsculas en PHost; los
  especiales nunca hacen «match»; con varios `mfX`, manda el planeta de Id
  más alto; un código que empieza por cifra fija el orden de combate (el
  valor más bajo ataca antes, `xxx` cuenta como 1000 en HOST; PHost tiene
  sus propias reglas). Decidido con Pablo el 2026-12-20.
- **«See also»** al pie de cada página, como en las demás: ayuda general
  (Espacio/F1) y la siguiente página (F12).
- **Ayuda general:** `KEY $8600 17` en las páginas 0 y 10, una línea F12 en
  la lista de teclas de la 10 (la página está llena: ganar los 9 px de algún
  `+18`, como se hizo con Alt-O) y «Friendly codes (F12)» en su «See also».
  Lo mismo en la página rusa.
- **Texto ruso:** lo escribo yo; Alexander puede revisarlo.
- **Además:** entrada en `CHANGE.TXT` (abre la sección 3.67.8), `DOC/KEYS.TXT`
  si lista las teclas de función, `VPA.HLP` regenerado con `make hlp`, y
  volver a dorar E05 si cambia la página 10.

## Para quien lo construya

- Fuentes:
  - PHost: <https://www.phost.de/phost4doc/fcodes.html> (PHost 4.1h,
    31-05-2015).
  - HOST: `HOST320.DOC`, la documentación original de HOST 3.20 que aportó
    Pablo (secciones 3.0, 40.0, 41.0 y 47.0; no está en el repo), y para lo
    añadido en 3.22 (`PB1`–`PB9` desde 3.22.011, alianzas, `noc`, `mfX`) la
    página de Donovan basada en HOST 3.22.047,
    <https://donovansvgap.com/help/friendlycodes.htm>.
  - Lo que no se pueda confirmar va sin marca de host y se le comenta a
    Pablo.
- Comprobar que ninguna línea pasa de la columna 479 (el `outside.sh` de las
  pruebas de 3.67.7) y que las teclas de cada página llevan a donde deben, en
  los dos idiomas.
- En `Help` (`SCREEN.PAS`) está ya el patrón para abrir la ayuda desde el
  mapa (ratón apagado, `ShowHelp(helpfile, página)`, restaurar ratón); la
  función de F12 debería seguirlo.
