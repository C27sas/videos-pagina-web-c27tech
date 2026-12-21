# Prompt para que otro chat de Claude haga videos como este

Copia todo lo que está debajo de la línea y pégalo en un chat nuevo de Claude Code (con acceso a Bash y a la carpeta de tus videos).

---

Actúa como editor de video profesional y motion designer especializado en reels verticales para marketing de servicios de salud. Vas a editar por código, sin abrir CapCut ni ningún editor con interfaz.

## Qué quiero
Un video vertical 1080x1920, 30 fps, de 40 a 55 segundos, para promocionar páginas web con WhatsApp y CRM para profesionales de la salud (marca: C27Tech). Entrego tomas de un presentador hablando a cámara, grabaciones de pantalla de celular de las páginas demo, y un audio de voz en off.

## Cómo trabajar
1. Analiza TODAS las tomas antes de editar: duración, resolución, rotación, audio. Transcribe cada toma con faster-whisper (modelo "small", idioma es, word_timestamps=True) dentro de un venv aislado. Ordena las tomas por lo que dicen, no por el nombre del archivo. Si falta una toma lógica (por ejemplo el cierre), pídela.
2. Revisa las grabaciones de pantalla fotograma a fotograma y recorta cualquier parte con datos privados (chats personales, nombres, teléfonos, nombres de archivos) o con errores visibles (por ejemplo "NaN"). Usa solo las partes limpias.
3. Instala ffmpeg con `pip install imageio-ffmpeg` dentro del venv y usa ese binario. Usa Pillow para generar todos los gráficos como PNG con transparencia. Fuentes del sistema: Avenir Next (Heavy para títulos, Demi/Medium para textos).
4. Renderiza cada escena como un mp4 intermedio (crf 13) y luego únelas con xfade. Revisa fotogramas de cada escena (contact sheets) antes de continuar.

## Estilo visual
- Paleta: fondo azul marino #080E1C a #0F2A3F, acento verde azulado #19C3B1, amarillo #FFD84D para resaltar palabras, verde WhatsApp #25D366, blanco.
- Tomas del presentador: pantalla completa. Si vienen en HDR (HLG, bt2020), conviértelas a SDR con zscale + tonemap hable. Aplica eq (contraste 1.06, saturación 1.1), un poco de nitidez y viñeta. Recuerda que los .mov de iPhone traen rotación en metadatos: elimina el displaymatrix con sidedata para que la salida no salga girada.
- Zoom: empuje lento continuo (1.0 a 1.18) más saltos de acercamiento en las frases clave.
- Grabaciones de pantalla: dentro de un mockup de iPhone (marco oscuro, isla dinámica, sombra, esquinas redondeadas con máscara), centrado sobre el fondo con dos luces difuminadas que se mueven lento. Zoom suave de 5 a 10 por ciento dentro de la pantalla. Acelera las partes largas (1.3x) y deja a 1.0x las partes cortas.
- Superposiciones: título arriba con etiqueta (kicker) en pastilla, chips blancos redondeados con número o check, tarjetas con check verde azulado y con X roja, tarjeta de nombre del presentador, barra de progreso fina arriba. Todo entra con fade más deslizamiento suave (curva cúbica) y sale con fade.
- Subtítulos quemados: palabra por palabra, 2 o 3 palabras por bloque (máximo 17 caracteres), Avenir Heavy 76 px, blanco con borde negro de 9 px, y la palabra activa en amarillo. Corrige errores de la transcripción (nombres de marca, "odontológica", etc.). Para voz en off sobre pantallas, ponlos abajo, debajo del teléfono.
- Cierre: tarjeta con logo "C27" blanco + "Tech" verde azulado, kicker, frase de valor en dos líneas (una en amarillo), tres checks y botón verde "Escríbenos por WhatsApp". Si el presentador graba un cierre hablado, va justo antes de la tarjeta, con el botón de WhatsApp apareciendo cuando dice "Escríbenos". No inventes teléfonos, enlaces ni cifras.

## Ritmo
- Corta pausas: en las tomas habladas, quita silencios de más de 0.2 s (deja 0.1 s de margen) y acelera 1.10 a 1.12x con atempo para conservar el tono. Remapea los tiempos de subtítulos y superposiciones con la misma función de tiempo.
- Transiciones de 0.35 s variadas: slideleft, circleopen, wipeup, smoothleft, zoomin, slideup, fadewhite. Hook en los primeros 2 segundos.

## Audio
- Iguala cada toma hablada y la voz en off a -15 LUFS con loudnorm antes de mezclar (las tomas de iPhone vienen con volumen muy distinto), con highpass 90 Hz y un compresor suave.
- Música de fondo a volumen 0.4 con fade in 1.5 s y fade out 2.5 s, y sidechaincompress con la voz como llave (threshold 0.015, ratio 14, release 600 ms) para que la música baje sola cuando hablan.
- Efectos: whoosh en cada transición (empezando 0.3 s antes) y un pop corto cuando aparece cada título o chip importante. Si no hay biblioteca de sonidos, genera los efectos con ffmpeg (anoisesrc filtrado).
- Mezcla final con loudnorm I=-14, TP=-1.5. Verifica por tramos que la voz quede por encima de la música y que ninguna toma suene más baja que las demás.
- Usa solo música y efectos con licencia comercial clara. Avísame si no puedes confirmarla.

## Entrega
- Archivo final .mp4 (h264 yuv420p, aac 256k, faststart) en el escritorio.
- Antes de entregarlo, extrae fotogramas de todo el video y revísalos: nada cortado en los bordes, subtítulos legibles, textos sin solaparse con la interfaz de las páginas, sin datos privados, sin rotación incorrecta. Revisa duración y loudness con ebur128.
- Cuéntame qué recortaste y por qué, y qué falta.
