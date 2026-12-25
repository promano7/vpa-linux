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

Steffen reúne 3.68-3.70 en un commit. La 3.68 sola únicamente traía Orbiter.

| Tipo | Cambio | En el port |
|---|---|---|
| Fallo | Saqueo (3.71): al prever el saqueo se perdían los suministros que ya llevaba la nave, y las cuentas de dinero y suministros del planeta no cuadraban | **sí** (`BUILDING.PAS`, `RSup`) |
| Fallo | Simulador de planetas F6 (3.70): el crecimiento dice «Clans» y muestra un porcentaje | **sí** (`PLANSIM.PAS`) |
| Fallo | Simulador F6 (3.70): cambio de felicidad y bajas por saqueo truncados de otra forma | **?** contrastar con las fórmulas de PHost y HOST |
| Fallo | Cuelgue después de clonar (3.70) | **no**: clonada una nave en una copia de la partida de referencia, sin fallo. El cambio es una línea; valorar con naves de Id mayor que 500 |
| Mejora | Tormentas leídas de `UTIL.DAT`, registro 17 (3.71) | hoy solo se leen de los mensajes |
| Mejora | Conexiones entre planetas (3.71): la distancia escrita se conserva al redibujar | hoy se dibuja una vez y se pierde |
| Mejora | Orbiter (3.68): add-on en el que los planetas se mueven; `i` marca posiciones | decidir |

### Bloque 2: 3.72 y 3.73

| Tipo | Cambio | En el port |
|---|---|---|
| Fallo | Nativos leídos de los bioescaneos | ? |
| Fallo | Merlin sin friendly code: la previsión reparte bien T, D y M | ? |
| Mejora | Naves rendidas y bases visitadas leídas de `UTIL.DAT` (registros 19 y 5) | rehacer la parte de la base |
| Mejora | Experiencia que ganará la nave el próximo turno, en su ficha (PHost) | |
| Mejora | Parámetros de experiencia leídos de `pconfig.src` | hace falta para la anterior |
| Mejora | Funciones del casco mejor escritas en la pantalla de construcción | |
| Mejora | Previsión de movimiento con las misiones extendidas 24 y 32 | |

### Bloque 3: 3.74 a 3.77

| Tipo | Cambio | En el port |
|---|---|---|
| Fallo | Memoria en la previsión de minas (Shift-F10) | ? |
| Fallo | Colonos y felicidad tras saqueo o RGA después del movimiento | ? |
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

`make build` sin avisos nuevos, `make hhh-check` si cambia la ayuda,
`make visual-test` y una prueba propia de cada fallo que falle antes del arreglo.
Después, partida real de Pablo y de Alexander antes de publicar.

## 6. Notas técnicas

- **`VerNum`** (`VPADATA.PAS`, hoy 367) se guarda en `VPA*.DB`. Al cambiarlo, el
  primer arranque vuelve a leer los mensajes del turno. Se decide al cerrar el
  bloque 1, comprobándolo con una partida ya empezada.
- **Licencia:** añadir a Steffen Frey y la MPL 2.0 en `LICENSE.md` con el primer
  cambio suyo que entre.

## 7. Decisiones de Pablo

| Fecha | Decisión |
|---|---|
| 2026-12-25 | Se incorpora lo clásico de 3.68-3.83a en rama aparte, por bloques, con fusión y publicación al acabar cada uno. planets.nu queda fuera |
| 2026-12-25 | La numeración deja de estar atada a 3.67.x y sigue la versión de DOS incorporada (p. ej. 3.68.1) |
