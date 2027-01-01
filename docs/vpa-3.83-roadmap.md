# De VPA 3.67 a 3.83a: hoja de ruta

Rama: `feature/vpa-3.83`. Abierta el 2026-12-25.

VPA-Linux partió de VPA 3.67. Steffen Frey (Quapla), autor de las versiones
DOS 3.67 a 3.83a, ha publicado para este port una rama con todos los cambios
posteriores, un commit por versión y sobre la misma 3.67:
<https://github.com/quapla/VPA64/tree/vpa-classic> (`b85b010`). Su `README.md`
separa lo del juego clásico (THost / PHost) de lo de planets.nu y autoriza a
usar los cambios bajo la MPL 2.0.

## 1. Reglas

- **Entra** lo del juego clásico. **Queda fuera** todo lo de planets.nu.
- **Los fallos corregidos entran por defecto.** Cada mejora se le explica antes
  a Pablo y decide él.
- **Por bloques.** Cada bloque se hace en la rama, se prueba, se fusiona en
  `main` y se publica. Antes de empezar un bloque se trae `main` a la rama.
- **Cambio a cambio, no fusión de ficheros enteros** (motivos en la sección 2).
  Un commit por cambio lógico, con la versión de DOS de la que sale y el autor
  («From VPA 3.71 by Steffen Frey»).
- **Cada fallo se comprueba primero en el port:** puede que no lo tengamos, que
  ya esté arreglado o que aquí se comporte de otra forma.
- `CHANGE.TXT` recoge cada cambio en la sección de la versión en que entra.
- `VPA/VPA.MSG` se queda el nuestro (el de 3.8x lleva mucho de planets.nu).

## 2. Por qué no se fusiona en bloque

La fusión a tres bandas de texto contra `main` (`019c943`) deja 16 conflictos,
casi todos en la constante `Version`, los créditos y las tormentas. Pero que el
texto encaje no basta. Leyendo los cambios han salido estos problemas:

| Dónde | Qué pasa |
|---|---|
| 3.80, `TransferCargo` (`VPA3.PAS`) | Al descargar en un planeta ajeno hace `p:=nil` y después lee `p^.Nrace`. En DOS devuelve basura; en Linux VPA se cierra |
| 3.80, `LoadForBuild` (`VPA3.PAS`) | Al adaptar la condición a planets.nu, la comprobación clásica deja de cortar con menos de 5 suministros, o con poca carga o minerales si hay suministros |
| 3.73, `CalcMassMove` (`VPADATA.PAS`) | Devuelve `mkt` sin inicializar si la nave no fabrica nada; ese valor entra en el cálculo de la masa y de la experiencia |
| 3.73, registro 5 de `UTIL.DAT` (`MSGREAD.PAS`) | Si el planeta no tiene base, `and 128` borra la actividad conocida y conserva la marca de base, justo lo contrario de lo que toca |
| 3.70, `PlanSim` (`PLANSIM.PAS`) | Quedaron dentro dos `write` de depuración |
| 3.70, Orbiter (`VPA4.PAS`) | Divide entre `2000 - Y`: con un planeta en Y=2000, división por cero |
| 3.83a, Alt-O | Rellena de color las tormentas a un turno. La nuestra (3.67.7) prevé dos turnos, con el rumbo de cada host |

Además hay cambios que la tabla de Steffen no menciona, como los de `PlanSim`
(F6), y funciones que se añaden en una versión y se rehacen en otra (la fórmula
del entrenamiento cambia en 3.78b). Por eso, de cada función se toma su forma
**final** (3.83a) y no la primera.

## 3. Bloques

Estado en el port: **sí** = visto en nuestro código, falta la prueba que lo
reproduzca; **no** = probado y no se reproduce; **?** = por comprobar al empezar
el bloque.

### Bloque 1: 3.68 a 3.71

**Cerrado el 2026-12-25**, probado por Pablo en una partida real; sale como
3.71.1. Steffen reúne 3.68-3.70 en un commit.

| Tipo | Cambio | Resultado |
|---|---|---|
| Fallo | Saqueo (3.71): se perdían los suministros que ya llevaba la nave y no cuadraban las cuentas del planeta | hecho y **rehecho**: con el arreglo original, sobre un planeta propio la nave cargaría dos veces lo que ya lleva |
| Fallo | Simulador F6 (3.70): el crecimiento dice «Clans» y muestra un porcentaje | hecho; la misma división cerraba VPA (error 217) al seguir sin colonos |
| Fallo | Simulador F6 (3.70): bajas por saqueo | hecho, también en la previsión: el 20 % se redondea hacia arriba en los dos hosts |
| Fallo | Simulador F6 (3.70): cambio de felicidad truncado | **no**: `DoNextTurn` ya lo trunca, no cambia nada |
| Fallo | Cuelgue después de clonar (3.70) | **no**: no se reproduce, y la línea que quita Steffen (`lock:=cloneID or LockS`) es correcta aquí con cualquier Id: `LockLo` llega a 2047 |
| Mejora | Tormentas leídas de `UTIL.DAT`, registro 17 (3.71) | hecho, sin que una tormenta herede las posiciones de otra |
| Mejora | Conexiones entre planetas (3.71): se conserva la distancia escrita | hecho y rehecho: Ctrl-L enciende la capa L; con 0 se vuelve a la de siempre |
| Mejora | Orbiter (3.68) | fuera |

`make visual-test` (X11): 23 de 23, con E15 vuelta a dorar por el texto del
crecimiento de F6.

Tormentas comprobadas con la partida de Alexander (PHost 4.1h, turno 46): los
cinco registros 17 coinciden en todos sus campos con su mensaje (Growth: 1 crece,
0 mengua), y VPA guarda lo mismo leyendo solo los mensajes, solo `UTIL.DAT` o los
dos, con y sin turnos anteriores.

### Bloque 2: 3.72 y 3.73

**Cerrado el 2027-01-01**, probado por Pablo en una partida real (TITAN25) y por
Alexander en la suya; sale como 3.73.1.

| Tipo | Cambio | Resultado |
|---|---|---|
| Fallo | Nativos leídos de los bioescaneos | **no**: lo estropeó la 3.70 de DOS («No Native Life») y el port sale de la 3.67. Quedan pruebas del mensaje y del registro 23 |
| Fallo | Merlin sin friendly code: la previsión reparte bien T, D y M | hecho y **rehecho**: solo fallaba con PHost. El arreglo original deja sin producir nada a `nat`, `nad` y `nam` en HOST |
| Mejora | Naves rendidas y bases visitadas leídas de `UTIL.DAT` (registros 19 y 5) | hecho y rehecho: se conserva la actividad industrial y se comprueban los números |
| Mejora | Experiencia que ganará la nave este turno, en su ficha (PHost) | hecho y **rehecho** con las fórmulas de `exp.html` de PHost. En 3.83a el entrenamiento da un punto por suministro hasta 25 y el Chunnel no se cuenta nunca |
| Mejora | Parámetros de experiencia leídos de `pconfig.src` | hecho |
| Mejora | Funciones del casco mejor escritas en la pantalla de construcción | **fuera** |
| Mejora | Previsión con las misiones extendidas 24 y 32 | hecho y **rehecho**: en 3.83a no hay 24, no se carga nada del planeta y la 32, que es solo de cazas, hace torpedos |

`make visual-test` (X11): 23 de 23, con E06 vuelta a dorar por la experiencia. La
partida de referencia tiene niveles de experiencia y sus propios valores EP. El
2026-12-27 se vuelve a dorar E03: ocho campos cuyas minas estallaron (9c2c41a).

Tres fallos más, de una partida real de Pablo (TITAN25, 2026-12-27); no vienen de
las versiones DOS posteriores:

- `VPA.MSG` tomaba por explosión entre dos campos el mensaje de PHost de un solo
  campo («Detected N explosions from minefield at (x, y)») y VPA se paraba.
- Las minas que estallan contra otro campo no se descontaban. Ahora se restan las
  de los registros 29 y 53 de `UTIL.DAT` posteriores al último informe del campo
  (registro 0). Sin informe de este turno, el campo solo se quita si ha estallado
  todo lo que podía quedar de él. HOST no manda esos registros: ahí no cambia nada.
- VPA borraba los campos cercanos a una nave que barre minas si el host no
  informaba de ellos, aunque la nave no tuviera combustible y por tanto no
  buscara nada (`missions.html` de PHost). En TITAN25, 23 campos en los turnos 35,
  42 y 45. Ahora no cuentan las naves que estaban a 0 y siguen a 0. La regla
  parecida que usa `KORE*.DAT` no se ha tocado.

De la experiencia no se cuentan el combate ni las tormentas, que no se saben de
antemano, ni la bonificación de las naves Academy: el modelo de funciones de
casco del port (`HullFunc^`, 0 a 19) no las distingue. Que una nave en
entrenamiento no se mueve solo lo sabe la experiencia; el resto de la previsión
es del bloque 3.

#### Minas ocultas por una tormenta (petición de Alexander, 2026-12-25)

Con `IonStormsHideMines`, PHost no informa de un campo ajeno si una tormenta
mayor que él le tapa el centro. Lo único que llega es el mensaje de la nave:

    (-s0030)<<< SUBSPACE MESSAGE >>>
    <línea en blanco>
    Destructor 30
    We have passed through a
    mine field.
    We passed through  43
    light years of mines last turn.

No hay registro de `UTIL.DAT` para esto. Lo que hace VPA:

- `VPA.MSG` lo reconoce con el tipo nuevo `MinePassage` y guarda la distancia en
  un bloque `MPAS` de `VPA*.DB`, uno por turno. Por eso hace falta el `VPA.MSG`
  nuevo, y un turno ya leído con la versión anterior no lo tiene: hay que volver
  a leer sus mensajes (opción `/M`).
- `DrawPath` dibuja esa parte del último trayecto en rojo y con trazo grueso,
  desde la salida. **Alt-M** la cuenta desde la llegada, y se recuerda por nave.
- `MarkHiddenMines` pone una bandera amarilla solo si los campos ajenos del mapa
  no explican la distancia, con 5 al de margen.
- VPA ya no borra un campo conocido porque nadie informe de él, si lo tapa una
  tormenta (`HiddenByStorm`). Cuentan las tormentas del turno anterior y las de
  hoy: PHost informa de las minas (MinefieldScan) antes de mover las tormentas
  (MoveIonStorms), así que la que tapaba el campo puede haberse apartado ya.

**Comprobado** con el turno 45 de Pablo: el Destructor 30 voló 64,6 al, 43 entre
minas, y el tramo rojo acaba a 0,4 al del borde del campo, que ese turno sí se
veía. La salida se dedujo de los impactos y de un planeta que está en esa recta.
Los campos propios no cuentan y hay un mensaje por nave, también para las que
viajan juntas.

**Por saber:** qué distancia da si la nave cruza varios campos (Alexander no ha
visto ningún caso). Si los sumara, el
tramo solo valdría para el primero.

#### Campos ocultos que estallan (método de Alexander, 2027-01-01)

Si un campo que el host no enseña estalla contra otro que sí se ve, el registro 29
de `UTIL.DAT` da su Id y su centro. En el momento en que dejan de solaparse, su
radio es la distancia entre centros menos el radio del otro. `EstimateFields`
(`MSGREAD.PAS`) lo guarda como un campo más, con el bit 3 de `web`.

Ese momento se sabe: PHost quita minas de todos los solapes a la vez y al mismo
ritmo (`formulas.html`), así que las minas del registro son también el tiempo que
duró ese solape. Cada campo sigue perdiendo minas en los que duran más
(`LostAfter`). Con `AlternativeMinesDestroyMines = Yes` estallan de uno en uno y
no hay reloj común: se usan los radios finales, y el resultado es un máximo.

- No tiene tecla propia: se ve con los demás campos (Shift-M), **a rayas**
  (`DrawWDashedCircle`, petición de Alexander del 2027-01-01) para no confundirlo
  con los que enseña el host; los puntos son de Alt-O. Su ficha dice
  «(from explosions)». El dueño es «Someone's», salvo que el campo ya estuviera en
  el mapa: el registro no lo dice.
- Mandan los datos del host (registro 0) y los de `KORE*.DAT`, si los hay.
- **Comprobado** con la partida de referencia de las pruebas visuales (turno 90):
  quitando el informe de cada uno de los 10 campos que chocaron y que el host sí
  enseña, el radio calculado queda a 0,14 al o menos del real, y los cinco que
  quedaron destruidos salen destruidos. Con los radios finales, sin el reloj, el
  campo 27 daba 101,4 en vez de 77,6.
- Alexander lo ha probado con su partida (2027-01-01): el círculo de VPA coincide
  con el suyo. Supo que era de los Robots porque el turno anterior había en el
  centro del campo un «robot torpedo» (se entiende que una nave torpedera); VPA
  no lo deduce.
- En la captura de Alexander, el cálculo y el círculo que él dibujó difieren un 1 %,
  y el tramo entre minas de su nave acaba en ese mismo círculo.
- Sale de más si alguien barre el campo después de los choques.
- HOST no manda el registro 29, y su mensaje no trae los Id: ahí no cambia nada.

### Bloque 3: 3.74 a 3.77

| Tipo | Cambio | En el port |
|---|---|---|
| Fallo | Memoria en la previsión de minas (Shift-F10) | ? |
| Fallo | Colonos y felicidad tras saqueo o RGA después del movimiento | ? Mirar también dos cosas que siguen así en 3.83a: `CalcMaxPop` calcula los nativos muertos con los colonos (`colo*0.2`), y tras un RGA la felicidad de los nativos sube 40 en PHost y no 30 |
| Fallo | Common Mistakes: avisos falsos `S-LayMin` con los Crystals | ? |
| Mejora | Simulación de minas rehecha; combustible al recoger minas | arrastra el orden del decaimiento en THost, pendiente de Alt-M |
| Mejora | Niveles de experiencia en la flota (Ctrl-F11) y en misiones | |
| Mejora | Chunnel según la experiencia y misión Training (PHost) | |
| Mejora | Funciones de la nave en Shift-Q (hoy, Shift-F) | cambia una tecla |

### Bloque 4: 3.78 y 3.78b

| Tipo | Cambio | En el port |
|---|---|---|
| Fallo | La simulación de minas sabe si la nave está dentro del campo | depende del bloque 3 |
| Fallo | Reparación con suministros; experiencia de la misión 18 | ? |
| Fallo | Densidad de minerales de planetas aliados | ? (puede ser un fallo de 3.7x que no tengamos) |
| Mejora | Datos más recientes de planetas aliados, de `UTIL.DAT` | |
| Mejora | Simular el barrido de minas de una nave enemiga (`S`) | |

### Bloque 5: 3.80 a 3.83a

El más mezclado con planets.nu: aquí se elige línea a línea.

| Tipo | Cambio | En el port |
|---|---|---|
| Fallo | Memoria en las misiones | ? |
| Fallo | Trayecto de naves remolcadas mientras otras usan el Chunnel | ? |
| Mejora | Mapa mínimo de 500 en vez de 1000 | |
| Mejora | Nativos de planetas sin dueño al descargar | rehacer: es el `p:=nil` de la sección 2 |
| Mejora | Common Mistakes avisa de naves en tormentas peligrosas | |
| Mejora | Alt-I rehecho | comparar con el nuestro, ya corregido en 3.67.7 |
| Mejora | Campos de telaraña rayados en el mapa | |

## 4. Fuera

Todo lo que cuelga de `Addon.NU*`, los 220 cascos, `MISSION.NU`, los torpedos
Quantum, las nubes de iones, los mensajes de planets.nu en `VPA.MSG`, el
interruptor Ctrl-U «Host NU» y el Alt-O de 3.83a.

## 5. Pruebas de cada bloque

`make build` sin avisos nuevos, `make game-test` (partidas sintéticas, sin
pantalla ni partida de referencia), `make hhh-check` si cambia la ayuda,
`make visual-test` y una prueba propia de cada fallo que falle antes del arreglo.
Después, partida real de Pablo y de Alexander antes de publicar.

## 6. Notas técnicas

- **`VerNum`** (`VPADATA.PAS`, hoy 367) se guarda en `VPA*.DB`. Al cambiarlo, el
  primer arranque vuelve a leer los mensajes del turno. En el bloque 1 se queda
  en 367: no cambia nada de lo que se guarda.
- **Licencia:** Steffen Frey y la MPL 2.0 de sus cambios constan en `LICENSE.md`.

## 7. Decisiones de Pablo

| Fecha | Decisión |
|---|---|
| 2026-12-25 | Se incorpora lo clásico de 3.68-3.83a en rama aparte, por bloques, con fusión y publicación al acabar cada uno. planets.nu queda fuera |
| 2026-12-25 | La numeración deja de estar atada a 3.67.x y sigue la versión de DOS incorporada (p. ej. 3.68.1) |
| 2026-12-25 | Las tormentas de iones se leen también de `UTIL.DAT` |
| 2026-12-25 | La distancia escrita para ver las conexiones se conserva en el mapa |
| 2026-12-25 | Orbiter, add-on de HOST, queda fuera |
| 2026-12-25 | La 3.67.8 se publica antes que el bloque 1, que será la 3.71.1 |
| 2026-12-25 | Ctrl-L enciende la capa L de las conexiones |
| 2026-12-26 | Bloque 2: entra todo menos las funciones del casco mejor escritas |
| 2026-12-26 | Se corrige el borrado de campos tapados por una tormenta. La marca de minas ocultas, solo si el campo no está en el mapa. Alt-M cambia entre salida y llegada |
| 2026-12-27 | Se descuentan las minas que explotan, dentro de la 3.73.1 |
| 2026-12-27 | Una nave sin combustible no hace borrar campos de minas, también en la 3.73.1 |
| 2027-01-01 | Los campos ocultos se dibujan a partir de sus explosiones, dentro de la 3.73.1 |
| 2027-01-01 | Alexander pide distinguir esos campos por el color o con un trazo de puntos o rayas: se dibujan a rayas y el color sigue siendo el del dueño |
| 2027-01-01 | Alt-O sigue con una sola cruz, la más probable, y el panel lo dice: «Cross: likely centre». No se dibujan los tres centros posibles |
