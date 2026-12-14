<div align="center">

# CCTV Time Offset Analyzer

### OCR and luminosity-based analysis for correcting timestamps in CCTV recordings

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg?logo=python&logoColor=white)](#)

**Analiza desfases horarios en videos CCTV y genera reportes Excel sin modificar los archivos originales.**

</div>

---


# CCTV Time Offset Analyzer

Herramienta en Python para analizar desfases horarios en videos CCTV mediante OCR y medición de luminosidad.

## Descripción

El programa procesa videos MP4 y:

- Lee la fecha y hora incrustadas con OCR.
- Mide la luminosidad de una región configurable.
- Detecta posibles cambios entre claridad y oscuridad.
- Compara las transiciones con amanecer y atardecer.
- Genera un archivo Excel con las muestras y resultados.

La luminosidad no identifica por sí sola un evento solar exacto. Las transiciones deben revisarse visualmente antes de corregir el reloj o los conteos.

## Flujo

```text
Seleccionar carpeta
        |
        v
Buscar videos MP4
        |
        v
Extraer muestras cada 10 segundos
        |
        +-- Leer reloj con OCR
        |
        +-- Medir luminosidad
        |
        v
Interpolar lecturas OCR incompletas
        |
        v
Detectar transiciones de claridad/oscuridad
        |
        v
Comparar con horarios solares
        |
        v
Exportar archivo Excel
```

## Archivos generados

El programa genera `analisis_desfase_horario.xlsx` con estas hojas:

| Hoja | Contenido |
|---|---|
| Resumen | Duración, muestras, porcentaje OCR y desfases |
| Muestras OCR y luz | Tiempo del video, reloj OCR y luminosidad |
| Referencias solares | Amanecer, atardecer y crepúsculos civiles |

## Requisitos

- Python 3.10 o superior
- OpenCV
- Tesseract OCR
- NumPy
- Pandas
- Pytesseract
- Astral
- OpenPyXL
- Tkinter

## Instalación

Clona el repositorio:

```bash
git clone https://github.com/TU-USUARIO/cctv-time-offset-analyzer.git
cd cctv-time-offset-analyzer
```

Crea el entorno virtual:

```bash
python -m venv .venv
```

Actívalo:

**Windows (PowerShell):**

```powershell
.venv\Scripts\activate
```

**Linux o macOS:**

```bash
source .venv/bin/activate
```

Instala las dependencias:

```bash
pip install opencv-python numpy pandas pytesseract astral openpyxl tzdata
```

### Tesseract OCR en Windows

Instala Tesseract OCR y configura su ruta si es necesario:

```python
TESSERACT_EXE = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
```

Si Tesseract está disponible en `PATH`, usa:

```python
TESSERACT_EXE = None
```

## Uso

1. Ejecuta el programa:

```bash
python cctv_time_offset_analyzer.py
```

2. Selecciona una carpeta que contenga archivos MP4.
3. Espera a que termine el procesamiento.
4. Abre `analisis_desfase_horario.xlsx`.

El Excel se crea dentro de la carpeta seleccionada.

## Configuración

Los parámetros principales se encuentran al inicio del código:

```python
DESFASE_FECHA_DIAS = 4
LATITUD = -25.50
LONGITUD = -57.45
ZONA_HORARIA = "America/Asuncion"
INTERVALO_SEGUNDOS = 10
```

### Región de luminosidad

```python
ROI_LUMINOSIDAD = (0.10, 0.25, 0.80, 0.90)
```

Los valores representan porcentajes de la imagen:

- `0.10`: borde izquierdo
- `0.25`: borde superior
- `0.80`: borde derecho
- `0.90`: borde inferior

### Región del reloj

```python
ROI_RELOJ = (0.00, 0.00, 0.48, 0.16)
```

### Rango de años aceptados

```python
ANIO_MINIMO_VALIDO = 2025
ANIO_MAXIMO_VALIDO = 2027
```

## Método

El programa toma una muestra cada 10 segundos y:

1. Recorta la región del reloj.
2. Convierte el cuadro a escala de grises.
3. Ejecuta OCR mediante Tesseract.
4. Interpola las lecturas OCR fallidas.
5. Calcula la luminosidad mediana.
6. Suaviza la serie con una mediana móvil.
7. Calcula un umbral basado en los percentiles 10 y 90.
8. Busca cruces entre los niveles oscuro y claro.
9. Compara los resultados con horarios solares locales.

El umbral se calcula así:

```python
rango = percentil90 - percentil10
umbral = percentil10 + 0.50 * rango
```

## Ejemplo de resumen

| Archivo | Duración | Muestras | Lecturas OCR |
|---|---:|---:|---:|
| video.mp4 | 125.40 minutos | 753 | 624 |

El resumen también puede incluir:

- Fecha estimada real
- Segundo de transición hacia la claridad
- Segundo de transición hacia la oscuridad
- Hora corregida
- Hora solar esperada
- Desfase provisional en horas

## Limitaciones

- El OCR puede fallar por resolución, compresión o fuente del reloj.
- La fecha debe coincidir con el formato esperado por el programa.
- El reloj incrustado se interpreta actualmente como MM-DD-YYYY.
- La luminosidad puede verse afectada por sombras, reflejos o lluvia.
- Las regiones configuradas deben ajustarse a cada cámara.
- Los resultados son aproximados y requieren revisión visual.

El programa no modifica los videos ni los resultados de conteo originales.

## Autor

Cesar Baranda

GitHub: [https://github.com/cesar-baranda](https://github.com/cesar-baranda)
