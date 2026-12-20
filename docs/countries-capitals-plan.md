# Countries & Capitals — plan (aprobado por Arturo 2026-12-20)

Estado: **preparado y oculto** en la rama `countries-capitals-prep`.
No está en `master`, no se quitó ningún tema viejo, el juego en vivo
(Render) no cambia. Se activa cuando estén las figuras de Arturo y los
audios, y Arturo confirme quitar South America, Central America y
Mexico & Caribbean.
Figuras de los 5 fijos guardadas el 2026-12-20 (10: país + capital
de Colombia, Estados Unidos, México, España y Francia): Flet
512×512 en `assets/imagesp/countries/` (recorte; relleno
desenfocado en unitedstates, mexico, spain y france para no cortar
bandera ni sitio) y Roku 320×200 en
`memorygamelingo-roku/images/countries_rect/`, sin tocar el zip
vigente (build 51). El 2026-12-20 se guardaron también Italia,
Reino Unido y Alemania (6 figuras, mismo tratamiento; relleno
desenfocado en las tres de país). El 2026-12-20 se guardaron
también Brasil, Argentina, Perú y Chile (país + capital) y el
país Canadá (9 figuras, mismo tratamiento; relleno desenfocado en
las cinco de país; la de Canadá llegó pequeña, 298×167). El
2026-12-20 se guardó también Ottawa, capital de Canadá (recorte;
el Parlamento queda completo). El 2026-12-20 se guardaron también
Japón, China, Egipto y Australia (8 figuras, mismo tratamiento;
relleno desenfocado en las cuatro de país). El 2026-12-20 se
guardaron también India, Rusia y Cuba (6 figuras, mismo
tratamiento; relleno desenfocado en las tres de país):
**figuras completas, 40/40** en Flet y Roku. Faltan los audios
y la confirmación final de Arturo para activar.

## Regla aprobada

- Cada partida: 10 parejas = 5 países fijos + 5 que rotan de 15.
- Pareja = carta del país (bandera + sitio famoso) con carta de su
  capital. Ya no son dos cartas iguales.
- Frases: país «Este es Perú» / «This is Peru» / «C'est le Pérou»;
  capital «Su capital es Lima» / «Its capital is Lima» /
  «Sa capitale est Lima», con artículos/género por país en ES y FR.
- Pareja hecha repite turno (regla fija, intocable), humano y Robokob.

Fijos: Colombia–Bogotá, Estados Unidos–Washington,
México–Ciudad de México, España–Madrid, Francia–París.
Rotan: Italia–Roma, Reino Unido–Londres, Alemania–Berlín,
Brasil–Brasilia, Argentina–Buenos Aires, Perú–Lima, Chile–Santiago,
Canadá–Ottawa, Japón–Tokio, China–Pekín, Egipto–El Cairo,
Australia–Canberra, India–Nueva Delhi, Rusia–Moscú, Cuba–La Habana.

## Cómo quedó preparado (Flet/web)

- `shared/language.py`: `COUNTRIES` con los 20 países, frases
  EN/ES/FR de país y capital, listas `fixed`/`rotating` y
  `choose_country_keys()` (5 fijos + 5 al azar de los 15).
  **No está en `TOPICS`**, y el selector del home itera `TOPICS`:
  por eso el tema queda oculto sin tocar la UI.
- Truco central: las dos caras de la pareja comparten la misma
  `Card.key` (la clave del país) y se distinguen con `Card.face`
  (`"country"` / `"capital"`). Así la pareja se reconoce por key
  igual que siempre, la memoria de Robokob (por key) funciona sin
  cambios y la regla pareja = repite turno no se toca.
- `services/asset_service.py`: `LocalAssetService.get_country_pairs()`
  devuelve `[(país, capital), ...]` con rutas relativas a `assets/`.
- `models/deck.py`: `Deck.build_from_pairs()` arma las 20 cartas.
- `controllers/game_controller.py`: `start_game(topic="countries")`
  reparte 5+5; «Same cards» repite los mismos 10 países y
  «New mix» redibuja los 5 que rotan (los fijos siempre están).
- Tests: 44/44 (42 anteriores + 2 del tema nuevo).

## Assets que faltan y dónde van

Figuras de Arturo (Nano Banana, 16:9, dos por país = 40):
- Flet/web: recorte central a JPEG 512×512 calidad ~85 en
  `assets/imagesp/countries/<clave>.jpg` (país) y
  `assets/imagesp/countries/<clave>_capital.jpg` (capital).
  Ojo al recortar: la bandera/sitio y la capital deben quedar
  completos en el cuadrado; si no caben, relleno desenfocado.
- Claves: colombia, unitedstates, mexico, spain, france, italy,
  unitedkingdom, germany, brazil, argentina, peru, chile, canada,
  japan, china, egypt, australia, india, russia, cuba.

Audios: Arturo corre `audios_countries.py` en su PC (gTTS frena a
Karla con 429) y manda `audios_countries.zip` con 120 MP3
(`<idioma>-<clave>.mp3` y `<idioma>-<clave>-capital.mp3`).
Al integrar: `assets/audio/countries/<clave>.mp3` y
`<clave>_capital.mp3` (EN), `audio/es/countries/`, `audio/fr/countries/`,
y duraciones reales medidas en `AUDIO_DURATIONS`.

## Activación (cuando Arturo confirme)

1. Integrar figuras y audios como arriba; duraciones en
   `AUDIO_DURATIONS`.
2. Quitar de `TOPICS` southamerica, centralamerica y
   mexicocaribbean; agregar la entrada visible del tema nuevo para
   el selector del home (pill «Countries & Capitals» + figuras de
   vista previa desde `imagesp/countries/<clave>.jpg`). El tablero
   ya se arma por la rama `topic == "countries"` del controlador;
   no usar `get_items` para este tema.
3. Actualizar tests: lista de categorías (27 temas), conteo de
   temas/ítems, y que los 40 assets + 120 audios existen con
   duración registrada.
4. Decidir con Arturo si los assets de los 3 temas viejos se borran
   del repo o quedan guardados (borrarlos adelgaza el APK; el
   historial de git los conserva).
5. Tests verdes, merge a `master`, Render despliega solo; APK nuevo
   cuando Arturo lo pida.

## Plan Roku (sin tocar el zip vigente, build_version=51)

Misma idea: las dos caras comparten `key` (el país) y se distinguen
con un campo `face` (`""` país, `"_capital"` capital), para que
pareja por key, memoria de Robokob y repetir turno no cambien.

- `source/data.brs`: reemplazar los 3 temas viejos por
  `{key: "countries", label: "Countries & Capitals", fixed: [...5],
  rotating: [...15]}` (o items con marca de fijo), y duraciones
  `"<idioma>/countries/<clave>"` y `"<idioma>/countries/<clave>_capital"`.
- `components/MainScene.brs`:
  - `startGame`: si el tema es countries, tomar los 5 fijos +
    barajar los 15 que rotan y tomar 5; por cada país crear dos
    cartas `{key: clave, face: "", ...}` y
    `{key: clave, face: "_capital", ...}`. «Same cards» conserva
    los 10 países (`m.boardKeys` guarda países, no cartas);
    «New mix» redibuja los 5 que rotan.
  - `setCardPoster`: uri `pkg:/images/countries_rect/<clave><face>.jpg`
    (320×200, desde el 16:9 de Arturo con recorte mínimo).
  - `playClip`/`clipDuration`: clave de audio/duración
    `<clave><face>`.
  - Memoria de Robokob y comparación de pareja: sin cambios
    (siguen por `key`).
- Assets Roku: figuras 320×200 en `images/countries_rect/`
  (40 JPG); audios 44.1 kHz estéreo 64 kbps con 0.15 s de silencio
  inicial en `audio/<idioma>/countries/` (120 MP3).
- Paquete liviano: al activar, excluir del zip las carpetas de los
  3 temas viejos (`images/*_rect/` y `audio/*/southamerica/` etc.)
  igual que hoy se excluyen las figuras cuadradas; verificar que el
  zip quede ~34 MB o menos, manifest en raíz, integridad y
  BrighterScript sin errores; subir `build_version`.
- No tocar nada de esto hasta que figuras y audios estén listos y
  Arturo confirme quitar los 3 temas viejos también en el TV.
