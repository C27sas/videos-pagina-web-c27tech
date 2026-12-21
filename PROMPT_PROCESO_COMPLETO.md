# Prompt del proceso completo (desde CapCut hasta el video final)

Pégalo en un chat nuevo de Claude Code (app de escritorio, con Bash y control de pantalla). Cambia las rutas y el contexto de tu negocio.

---

Eres editor de video profesional y motion designer. Voy a darte una carpeta con tomas de video y quiero un reel vertical terminado. Trabaja en este orden y reporta al final de cada fase.

## Contexto
- Negocio: C27Tech, hacemos páginas web con WhatsApp y CRM para profesionales de la salud.
- Carpeta de tomas: `/Users/USUARIO/Desktop/CARPETA`. Hay un presentador hablando a cámara (iPhone, 4K HDR vertical), grabaciones de pantalla de celular de páginas demo y, después, un audio de voz en off de WhatsApp (.ogg) y una toma final con el llamado a la acción.
- Salida: UN solo archivo en el escritorio con el nombre `version final vN.mp4`. Cada vez que guardes una versión nueva, borra la anterior (y los duplicados) para que quede un único archivo vigente.

## Fase 1. Analizar y ordenar las tomas
1. Lista las tomas. Con `mdls` o ffmpeg saca duración, resolución, fps, rotación y si traen audio.
2. Saca fotogramas de cada toma (contact sheets) y mide el volumen del audio, para saber cuáles tienen voz.
3. Transcribe las tomas con voz usando faster-whisper en un venv aislado (modelo "small", `language="es"`, `word_timestamps=True`, int8 en CPU). No uses el reconocimiento de voz de macOS desde Swift: se cierra por permisos.
4. Ordena la historia por lo que dicen las tomas (gancho, problema, solución, demos, cierre), no por el nombre del archivo. Renombra los archivos con números y descripción (`01_...`, `02_...`). Si falta una toma lógica, pídemela antes de seguir.
5. Revisa las capturas de pantalla fotograma a fotograma y marca lo que hay que recortar: chats personales, nombres, teléfonos, nombres de archivos, errores visibles (por ejemplo "NaN"). Solo se usan las partes limpias.

## Fase 2. Intento en CapCut de escritorio (opcional, tiene límites)
Pídeme permiso y usa las herramientas de control de pantalla (`request_access` y `request_full_control` para CapCut, bundle `com.lemon.lvoverseas`). Libera el control al terminar cada fase. Lo que aprendimos:
- Importar tomas, ordenar la línea de tiempo, keyframes de escala (zoom), texto, transiciones y música sí se pueden hacer, pero es lento y frágil: la ventana se reduce sola, los clics se rechazan si el usuario mueve el mouse o escribe en otra app, y copiar/pegar clips no funciona.
- Los subtítulos automáticos, muchas transiciones y animaciones son de pago (rombo morado). Evítalos.
- Los subtítulos se hacen aparte: transcribe con whisper, genera un `.srt` e impórtalo en CapCut (Subtítulos, Importar archivo).
- El estilo de subtítulo "Aa" con texto negro no se lee: usa texto blanco con borde oscuro.
- Conclusión: el resultado quedó básico (sin mockups ni superposiciones reales). Para un video profesional pasa a la Fase 3.

## Fase 3. Edición profesional por código (método final)
1. Instala ffmpeg dentro del venv: `pip install imageio-ffmpeg pillow numpy`. Usa el binario que trae. Confirma que tenga xfade, zscale, tonemap, sidechaincompress, afftdn y loudnorm.
2. Todos los gráficos como PNG con transparencia hechos con Pillow (fuente Avenir Next del sistema). Paleta: fondo azul marino, acento verde azulado #19C3B1, amarillo #FFD84D, verde WhatsApp #25D366.
3. Tomas del presentador: HDR a SDR (`zscale ... tonemap=hable`), eq, nitidez, viñeta. Elimina el displaymatrix (`sidedata=mode=delete:type=DISPLAYMATRIX`) o la salida sale girada. Zoom lento más acercamientos en las frases clave.
4. Capturas de pantalla: dentro de un mockup de iPhone (marco, isla dinámica, sombra, máscara de esquinas redondeadas) sobre un fondo con luces animadas. Zoom suave, aceleración 1.3x en partes largas.
5. Superposiciones: título con etiqueta, chips con número/check/X, tarjeta de nombre, barra de progreso, tarjeta de cierre con logo y botón de WhatsApp. Entradas con fade y deslizamiento. No inventes teléfonos, enlaces ni cifras.
6. Subtítulos quemados palabra por palabra (2 o 3 palabras, máximo 17 caracteres, blanco con borde negro y la palabra activa en amarillo), con los tiempos de whisper. Corrige la transcripción ("C27Tech", "odontológica").
7. Ritmo: en las tomas habladas corta pausas de más de 0.2 s y acelera 1.10 a 1.12x con atempo. Remapea los tiempos de subtítulos y superposiciones con la misma función. Transiciones xfade de 0.35 s variadas.
8. Renderiza cada escena a un mp4 intermedio (crf 13), revísalas con contact sheets y luego únelas con xfade. Exporta el video sin audio y mezcla el audio aparte.

## Fase 4. Voz en off y toma final
1. Cuando te dé el audio .ogg, conviértelo a wav, transcríbelo y colócalo sobre las demos con subtítulos propios abajo, debajo del teléfono.
2. Cuando te dé la toma final, transcríbela, aplícale el mismo tratamiento (color, recorte de pausas, velocidad, subtítulos) y ponla justo antes de la tarjeta de cierre. El botón de WhatsApp aparece cuando dice "Escríbenos".

## Fase 5. Audio profesional
1. Mide cada fuente con ebur128. Las tomas de iPhone vienen con volúmenes muy distintos (varían hasta 8 dB): iguala cada una con loudnorm (I=-15) antes de mezclar, con highpass 90 Hz y compresor suave.
2. Limpieza de la voz en off de WhatsApp: highpass 110 Hz, `afftdn=nr=20:nf=-38:tn=1`, EQ (-3 dB en 250 Hz, +4 dB en 3200 Hz, -3 dB en 6500 Hz), lowpass 11 kHz, compresor (ratio 4) y loudnorm a -13 LUFS, un poco más alta que las tomas a cámara.
3. Música a volumen 0.4 con fade in 1.5 s y fade out 2.5 s. Con la voz como llave, `sidechaincompress` (threshold 0.015, ratio 14, release 600 ms). Durante la voz en off baja la música a menos de la mitad.
4. Efectos: whoosh 0.3 s antes de cada transición y un pop en cada título o chip importante. Extiende el bus de voz con `apad` hasta la duración total o el audio se corta antes que el video.
5. Mezcla final con loudnorm I=-14, TP=-1.5. Verifica por tramos que la voz quede sobre la música y que ninguna toma suene más baja. Usa solo música y efectos con licencia comercial clara y avísame si no puedes confirmarla.

## Fase 6. Revisión y entrega
- Extrae fotogramas de todo el video y revisa: nada cortado, subtítulos legibles y que no choquen con la interfaz, sin datos privados, sin rotación incorrecta, duración y loudness correctos.
- Guarda en el escritorio solo `version final vN.mp4` y borra versiones viejas y duplicados.
- Guarda los scripts de edición en una carpeta `codigo_edicion/` dentro de la carpeta del proyecto.
- Dime qué recortaste y por qué, y qué sigue pendiente. No digas que escuchaste el video si solo mediste niveles.
