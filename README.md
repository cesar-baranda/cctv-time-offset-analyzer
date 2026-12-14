# cctv-time-offset-analyzer
Herramienta en Python para analizar desfases horarios en videos CCTV mediante OCR, detección de luminosidad y comparación con horarios solares locales. Genera un reporte en Excel sin modificar los archivos originales.
<div align="center">

# CCTV Time Offset Analyzer

### OCR and luminosity-based analysis for correcting timestamps in CCTV recordings

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg?logo=python&logoColor=white)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Analiza desfases horarios en videos CCTV y genera reportes Excel sin modificar los archivos originales.**

</div>

---

## Descripción

**CCTV Time Offset Analyzer** procesa videos `.mp4` capturados por cámaras de seguridad. El programa:

- Lee la fecha y hora incrustadas en el video mediante OCR.
- Mide la luminosidad de una región configurable de la imagen.
- Detecta posibles transiciones entre claridad y oscuridad.
- Calcula los horarios solares aproximados para Villeta, Paraguay.
- Compara las transiciones detectadas con el crepúsculo civil.
- Exporta los resultados en un archivo Excel.

> La luminosidad no identifica automáticamente un evento solar exacto. Las transiciones detectadas deben revisarse visualmente antes de corregir horarios o conteos.

---

## Funcionamiento

```text
Videos MP4
   │
   ▼
Muestreo cada 10 segundos
   │
   ├──► OCR del reloj mostrado por la cámara
   │
   └──► Medición de luminosidad en una región configurable
   │
   ▼
Interpolación de lecturas OCR incompletas
   │
   ▼
Aplicación del desfase de fecha configurado
   │
   ▼
Detección de cambios aproximados de claridad/oscuridad
   │
   ▼
Comparación con amanecer y atardecer astronómicos
   │
   ▼
Generación de análisis_desfase_horario.xlsx
