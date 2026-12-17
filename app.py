import base64
import io
import os
import re
from itertools import groupby

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import qrcode
import streamlit as str_lit
from supabase import Client, create_client

# --- CONFIGURACIÓN DE PÁGINA ---
str_lit.set_page_config(
    page_title="Tracker de Espíritus",
    page_icon="✨",
    layout="wide",
)

# --- CONEXIÓN A SUPABASE ---
try:
    url: str = str_lit.secrets["supabase"]["url"]
    key: str = str_lit.secrets["supabase"]["key"]
    supabase: Client = create_client(url, key)
except Exception as e:
    supabase = None

# --- CONFIGURACIÓN DE CARPETAS Y ARCHIVOS ---
IMG_FOLDER = "imagenes"
IMAGEN_FONDO_EXPORT_PATH = os.path.join(IMG_FOLDER, "fondo_catalogo.png")
IMAGEN_FONDO_APP_PATH = os.path.join(IMG_FOLDER, "fondo_app.png")
IMAGEN_FONDO_CATEGORIA_PATH = os.path.join(IMG_FOLDER, "fondo_categoria.png")
IMAGEN_FONDO_VARIANTE_PATH = os.path.join(IMG_FOLDER, "fondo_variante.png")
CHECK_ICON_PATH = os.path.join(IMG_FOLDER, "check_verde.png")
CORONA_ICON_PATH = os.path.join(IMG_FOLDER, "corona.png")
NUEVO_ICON_PATH = os.path.join(IMG_FOLDER, "signo_exclamacion_vector.png")
NIVEL_ICON_PATHS = {
    nivel: os.path.join(IMG_FOLDER, f"Niv_{nivel}.png")
    for nivel in range(1, 6)
}
LINKTREE_URL = "https://linktr.ee/deibid_blitz"

# --- LISTA INTERNA DE ESPÍRITUS NUEVOS ---
CATEGORIAS_NUEVAS = {""}
VARIANTES_NUEVAS = {""}

VARIANTES_BASE = ["Normal", "Infinito", "Sin Tiempo"]
NIVELES_DISPONIBLES = [1, 2, 3, 4, 5]

# --- ESTILOS CSS Y TEMA OSCURO NAVIDEÑO ---
if os.path.exists(IMAGEN_FONDO_APP_PATH):
    with open(IMAGEN_FONDO_APP_PATH, "rb") as f:
        data = f.read()
    encoded_bg = base64.b64encode(data).decode()
    fondo_css_rule = f"""
        background-image:
            radial-gradient(circle at 14% 16%, rgba(34, 197, 94, 0.14), transparent 38%),
            radial-gradient(circle at 86% 18%, rgba(239, 68, 68, 0.14), transparent 40%),
            radial-gradient(circle at 50% 90%, rgba(250, 204, 21, 0.08), transparent 45%),
            linear-gradient(180deg, rgba(10, 18, 15, 0.86) 0%, rgba(14, 18, 22, 0.92) 100%),
            url("data:image/webp;base64,{encoded_bg}");
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        background-attachment: fixed;
    """
else:
    fondo_css_rule = """
        background-color: #0b1310;
        background-image:
            radial-gradient(circle at 14% 16%, rgba(34, 197, 94, 0.15), transparent 38%),
            radial-gradient(circle at 86% 18%, rgba(239, 68, 68, 0.15), transparent 40%);
    """

custom_css = f"""
<style>
.stApp {{
    {fondo_css_rule}
    color: #f3f6f4 !important;
}}

/* Barra lateral verde pino oscuro con toque dorado/rojo */
section[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #0f1b16 0%, #141216 100%) !important;
    border-right: 1px solid rgba(250, 204, 21, 0.22) !important;
}}

section[data-testid="stSidebar"] > div {{
    background-color: transparent !important;
}}

.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
.stApp p, .stApp span, .stApp label, .stMarkdown, .stCaption {{
    color: #f3f6f4 !important;
    text-shadow: 0px 1px 2px rgba(0, 0, 0, 0.75);
}}

/* Tarjetas de métricas */
div[data-testid="stMetric"] {{
    background: linear-gradient(145deg, rgba(16, 34, 27, 0.92), rgba(28, 16, 20, 0.92));
    border: 1px solid rgba(250, 204, 21, 0.25);
    border-radius: 12px;
    padding: 12px 16px;
}}

/* Inputs y selectores (elimina el tono marrón/naranja) */
div[data-baseweb="select"] {{
    max-width: 300px;
}}

div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div {{
    background-color: #111d18 !important;
    color: #f3f6f4 !important;
    border: 1px solid rgba(74, 222, 128, 0.28) !important;
    border-radius: 10px !important;
    box-shadow: none !important;
}}

div[data-baseweb="select"] > div:focus-within,
div[data-baseweb="input"] > div:focus-within {{
    border-color: rgba(250, 204, 21, 0.75) !important;
    box-shadow: 0 0 0 1px rgba(250, 204, 21, 0.35) !important;
}}

input {{
    color: #f3f6f4 !important;
    background-color: transparent !important;
}}

/* Menú desplegable flotante de opciones (Nox, Motitas, Cirujano, etc.) */
div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
ul[role="listbox"] {{
    background-color: #101b16 !important;
    color: #f3f6f4 !important;
    border: 1px solid rgba(74, 222, 128, 0.30) !important;
    border-radius: 10px !important;
}}

li[role="option"] {{
    background-color: transparent !important;
    color: #f3f6f4 !important;
}}

li[role="option"]:hover,
li[aria-selected="true"] {{
    background: linear-gradient(90deg, rgba(22, 101, 52, 0.55), rgba(153, 27, 27, 0.45)) !important;
    color: #fef08a !important;
}}

/* Checkboxes y expanders */
div.stCheckbox {{
    background-color: rgba(16, 29, 24, 0.86);
    border: 1px solid rgba(74, 222, 128, 0.22);
    padding: 6px 10px;
    border-radius: 10px;
    margin-bottom: 6px;
    transition: border-color 0.2s ease, background-color 0.2s ease;
}}

div.stCheckbox:hover {{
    border-color: rgba(250, 204, 21, 0.6);
    background-color: rgba(24, 42, 34, 0.95);
}}

div[data-testid="stExpander"] {{
    background-color: rgba(15, 26, 22, 0.88);
    border: 1px solid rgba(74, 222, 128, 0.22);
    border-radius: 12px;
}}

/* Botones navideños: verde festivo, rojo cereza y toque dorado */
div.stButton > button,
div.stDownloadButton > button {{
    background: linear-gradient(135deg, #15803d 0%, #b91c1c 100%) !important;
    color: #ffffff !important;
    border: 1px solid rgba(250, 204, 21, 0.42) !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    transition: filter 0.15s ease !important;
}}

div.stButton > button:hover,
div.stDownloadButton > button:hover {{
    filter: brightness(1.12) !important;
    border-color: rgba(254, 240, 138, 0.8) !important;
}}

div.stButton > button:disabled {{
    background: rgba(24, 34, 30, 0.75) !important;
    border-color: rgba(148, 163, 184, 0.15) !important;
    color: #8b9a92 !important;
}}

/* Popover de niveles */
div[data-testid="stPopoverBody"] {{
    background-color: #101b16 !important;
    border: 1px solid rgba(250, 204, 21, 0.45) !important;
    border-radius: 12px !important;
}}

/* File uploader */
section[data-testid="stFileUploaderDropzone"] {{
    background-color: rgba(16, 29, 24, 0.88) !important;
    border: 1px dashed rgba(248, 113, 113, 0.5) !important;
    border-radius: 12px !important;
}}
</style>
"""
str_lit.markdown(custom_css, unsafe_allow_html=True)

# --- INICIALIZACIÓN DE ESTADOS DE SESIÓN ---
if "seleccionados" not in str_lit.session_state:
    str_lit.session_state.seleccionados = set()

if "dominados" not in str_lit.session_state:
    str_lit.session_state.dominados = set()

if "niveles" not in str_lit.session_state:
    str_lit.session_state.niveles = {}

if "file_uploader_key" not in str_lit.session_state:
    str_lit.session_state.file_uploader_key = 0

if "ultimo_bytes_leidos" not in str_lit.session_state:
    str_lit.session_state.ultimo_bytes_leidos = None

if "mensaje_restauracion" not in str_lit.session_state:
    str_lit.session_state.mensaje_restauracion = None

if "vista_anterior" not in str_lit.session_state:
    str_lit.session_state.vista_anterior = None

if not os.path.exists(IMG_FOLDER):
    os.makedirs(IMG_FOLDER)


# --- FUNCIONES AUXILIARES ---
def es_proximo(nombre_archivo):
    return (
        "proximo" in nombre_archivo.lower()
        or "prox_" in nombre_archivo.lower()
    )


def extraer_numero_orden(nombre_archivo):
    """Ordena por (#numero_espiritu, #numero_variante), ej. #70.1 -> (70, 1)."""
    match_nuevo = re.search(r"#?(\d+)\.(\d+)", nombre_archivo)
    if match_nuevo:
        return (int(match_nuevo.group(1)), int(match_nuevo.group(2)))
    match_simple = re.search(r"#?(\d+)", nombre_archivo)
    if match_simple:
        return (int(match_simple.group(1)), 0)
    return (9999, 0)


def limpiar_nombre_archivo(nombre_archivo):
    return os.path.splitext(nombre_archivo)[0]


def _formatear_etiqueta(texto_con_guiones):
    limpio = re.sub(r"[_-]+", " ", texto_con_guiones).strip()
    return limpio.title() if limpio else ""


def obtener_datos_archivo(nombre_archivo):
    """
    Soporta el formato '#<num>.<var>-<Categoria>_<Variante>' (ej. '#70.1-Nox_Normal.png',
    '#70.3-Nox_Sin_Tiempo.png') y mantiene compatibilidad con nombres anteriores.
    """
    nombre_limpio = limpiar_nombre_archivo(nombre_archivo)

    match_formato = re.match(r"^#?\d+\.\d+\s*-\s*(.+)$", nombre_limpio)
    if match_formato:
        cuerpo = match_formato.group(1).strip()
        if "_" in cuerpo:
            partes = cuerpo.split("_", 1)
            categoria = _formatear_etiqueta(partes[0])
            variante = _formatear_etiqueta(partes[1])
        else:
            categoria = _formatear_etiqueta(cuerpo)
            variante = "Normal"
        return (
            categoria if categoria else "General",
            variante if variante else "Normal",
        )

    nombre_sin_num = re.sub(
        r"^#?\d+(?:\.\d+)?\s*[-_]?\s*", "", nombre_limpio
    ).strip()
    nombre_lower = nombre_sin_num.lower()

    variantes_conocidas = [
        "sin_tiempo",
        "sin tiempo",
        "afortunado",
        "maldito",
        "dorado",
        "infinito",
        "normal",
    ]
    for var_key in variantes_conocidas:
        patron = rf"[\s_]+{re.escape(var_key)}$"
        if re.search(patron, nombre_lower):
            variante = _formatear_etiqueta(var_key)
            nombre_sin_var = re.sub(
                patron, "", nombre_sin_num, flags=re.IGNORECASE
            ).strip()
            categoria = _formatear_etiqueta(nombre_sin_var)
            return categoria if categoria else "General", variante

    categoria = _formatear_etiqueta(nombre_sin_num)
    return categoria if categoria else "General", "Normal"


def obtener_titulo_categoria(nombre_archivo):
    cat, _ = obtener_datos_archivo(nombre_archivo)
    return cat


def obtener_variante(nombre_archivo):
    _, var = obtener_datos_archivo(nombre_archivo)
    return var


def es_espiritu_nuevo(nombre_archivo):
    """Indica si el espíritu pertenece a una categoría o variante marcada como nueva."""
    cat, var = obtener_datos_archivo(nombre_archivo)
    return (
        cat.lower() in CATEGORIAS_NUEVAS
        or var.lower() in VARIANTES_NUEVAS
    )


def debe_mostrar_alerta_nuevo(
    archivo, seleccionados, dominados, mostrar_marcas=True
):
    """Oculta la alerta de espíritu nuevo en la plantilla si ya está marcado (obtenido o dominado)."""
    if not es_espiritu_nuevo(archivo):
        return False
    if mostrar_marcas:
        nombre_base = limpiar_nombre_archivo(archivo)
        if nombre_base in seleccionados or nombre_base in dominados:
            return False
    return True


def obtener_icono_nuevo_redimensionado(
    factor=0.07, tamano_max=22, tamano_min=14
):
    """Carga y redimensiona el ícono de nuevo al 7% del original con límites de legibilidad."""
    if not os.path.exists(NUEVO_ICON_PATH):
        return None
    try:
        img = Image.open(NUEVO_ICON_PATH).convert("RGBA")
        nuevo_w = max(
            tamano_min, min(tamano_max, int(round(img.width * factor)))
        )
        nuevo_h = max(
            tamano_min, min(tamano_max, int(round(img.height * factor)))
        )
        return img.resize((nuevo_w, nuevo_h), Image.Resampling.LANCZOS)
    except Exception as e:
        print(f"Error cargando ícono de nuevo: {e}")
        return None


def cargar_imagenes_nivel(ancho_max=66, alto_max=16):
    """Carga y redimensiona proporcionalmente las imágenes Niv_1.png a Niv_5.png."""
    iconos_nivel = {}
    for nivel, ruta in NIVEL_ICON_PATHS.items():
        if os.path.exists(ruta):
            try:
                img = Image.open(ruta).convert("RGBA")
                escala = min(ancho_max / img.width, alto_max / img.height)
                nuevo_w = max(1, int(round(img.width * escala)))
                nuevo_h = max(1, int(round(img.height * escala)))
                iconos_nivel[nivel] = img.resize(
                    (nuevo_w, nuevo_h), Image.Resampling.LANCZOS
                )
            except Exception as e:
                print(f"Error cargando {ruta}: {e}")
    return iconos_nivel


def imagen_a_data_uri(ruta_imagen):
    with open(ruta_imagen, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    ext = os.path.splitext(ruta_imagen)[1].lower().lstrip(".")
    mime = "jpeg" if ext == "jpg" else (ext or "png")
    return f"data:image/{mime};base64,{b64}"


def obtener_nombre_limpio(nombre_base):
    categoria = obtener_titulo_categoria(nombre_base + ".png")
    variante = obtener_variante(nombre_base + ".png")

    if variante == "Normal":
        return categoria
    return f"{categoria} {variante}"


def generar_qr_respaldo_bytes(
    seleccionados, dominados, lista_todos_archivos
):
    bin_sel = "".join(
        "1" if limpiar_nombre_archivo(f) in seleccionados else "0"
        for f in lista_todos_archivos
    )
    bin_dom = "".join(
        "1" if limpiar_nombre_archivo(f) in dominados else "0"
        for f in lista_todos_archivos
    )

    val_sel = int(bin_sel, 2) if bin_sel else 0
    val_dom = int(bin_dom, 2) if bin_dom else 0
    datos_qr = f"{val_sel:x},{val_dom:x}"

    qr_gen = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr_gen.add_data(datos_qr)
    qr_gen.make(fit=True)
    img_qr = qr_gen.make_image(
        fill_color="black", back_color="white"
    ).convert("RGB")

    buf = io.BytesIO()
    img_qr.save(buf, format="PNG")
    return buf.getvalue()


def leer_progreso_desde_imagen(imagen_bytes, lista_todos_archivos):
    try:
        np_arr = np.frombuffer(imagen_bytes, np.uint8)
        img_cv = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        detector = cv2.QRCodeDetector()
        data, _, _ = detector.detectAndDecode(img_cv)

        if data and "," in data:
            partes = data.split(",")
            val_sel = int(partes[0], 16)
            val_dom = int(partes[1], 16)

            total_archivos = len(lista_todos_archivos)
            bin_sel = bin(val_sel)[2:].zfill(total_archivos)
            bin_dom = bin(val_dom)[2:].zfill(total_archivos)

            todos_ids = [
                limpiar_nombre_archivo(f) for f in lista_todos_archivos
            ]

            sel_recuperados = [
                todos_ids[i]
                for i, bit in enumerate(bin_sel)
                if bit == "1"
            ]
            dom_recuperados = [
                todos_ids[i]
                for i, bit in enumerate(bin_dom)
                if bit == "1"
            ]

            return sel_recuperados, dom_recuperados
    except Exception as e:
        print(f"Error leyendo QR compacto: {e}")
    return None, None


def generar_imagen_coleccion(
    lista_ordenada_archivos,
    seleccionados,
    dominados,
    todos_los_archivos_global,
    titulo_personalizado=None,
    usar_fondo_app=False,
    imagen_custom=None,
    mostrar_marcas=True,
    tipo_tarjeta="general",
    usuario_id=None,
    niveles=None,
):
    if not lista_ordenada_archivos:
        img_vacia = Image.new(
            "RGBA", (400, 150), color=(20, 20, 20, 255)
        )
        buf = io.BytesIO()
        img_vacia.save(buf, format="PNG")
        return buf.getvalue()

    niveles_dict = niveles or {}

    columnas = 10
    ancho_celda = 96
    alto_celda = 128
    padding_lateral = 20
    padding_superior = 90
    filas = (len(lista_ordenada_archivos) // columnas) + 1

    ancho_total = (columnas * ancho_celda) + (padding_lateral * 2)
    alto_total = (filas * alto_celda) + padding_superior + 55

    if imagen_custom is not None:
        fondo_original = Image.open(imagen_custom).convert("RGBA")
        img_final = fondo_original.resize((ancho_total, alto_total))
    else:
        if usar_fondo_app and os.path.exists(IMAGEN_FONDO_APP_PATH):
            ruta_fondo = IMAGEN_FONDO_APP_PATH
        elif tipo_tarjeta == "categoria" and os.path.exists(
            IMAGEN_FONDO_CATEGORIA_PATH
        ):
            ruta_fondo = IMAGEN_FONDO_CATEGORIA_PATH
        elif tipo_tarjeta == "variante" and os.path.exists(
            IMAGEN_FONDO_VARIANTE_PATH
        ):
            ruta_fondo = IMAGEN_FONDO_VARIANTE_PATH
        else:
            ruta_fondo = IMAGEN_FONDO_EXPORT_PATH

        if ruta_fondo and os.path.exists(ruta_fondo):
            fondo_original = Image.open(ruta_fondo).convert("RGBA")
            img_final = fondo_original.resize((ancho_total, alto_total))
        else:
            img_final = Image.new(
                "RGBA", (ancho_total, alto_total), color=(20, 20, 20, 255)
            )

    capa_ui = Image.new("RGBA", (ancho_total, alto_total), (0, 0, 0, 0))
    d_ui = ImageDraw.Draw(capa_ui)

    d_ui.rectangle(
        [padding_lateral, 15, ancho_total - padding_lateral, 75],
        fill=(10, 25, 50, 230),
        outline=(0, 128, 255, 255),
        width=2,
    )

    for i in range(len(lista_ordenada_archivos)):
        x = padding_lateral + (i % columnas) * ancho_celda + 13
        y = padding_superior + (i // columnas) * alto_celda + 10
        nombre_base = limpiar_nombre_archivo(lista_ordenada_archivos[i])
        is_dom = nombre_base in dominados if mostrar_marcas else False

        if is_dom:
            d_ui.rectangle(
                [x - 5, y - 5, x + 75, y + 112],
                fill=(255, 215, 0, 50),
                outline=(255, 215, 0, 220),
                width=2,
            )
        else:
            d_ui.rectangle(
                [x - 5, y - 5, x + 75, y + 112],
                fill=(10, 20, 35, 160),
                outline=(0, 128, 255, 220),
                width=2,
            )

    img_final = Image.alpha_composite(img_final, capa_ui)

    qr_gen = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=2,
        border=1,
    )
    qr_gen.add_data(LINKTREE_URL)
    qr_gen.make(fit=True)
    img_qr_pil = qr_gen.make_image(
        fill_color="black", back_color="white"
    ).convert("RGBA")

    pos_qr_x = ancho_total - padding_lateral - img_qr_pil.width - 10
    pos_qr_y = alto_total - img_qr_pil.height - 15
    img_final.paste(img_qr_pil, (pos_qr_x, pos_qr_y), img_qr_pil)

    ruta_fuente = os.path.join(IMG_FOLDER, "BURBANK.ttf")
    try:
        font_principal = ImageFont.truetype(ruta_fuente, 28)
        font_id = ImageFont.truetype(ruta_fuente, 20)
        font_contador = ImageFont.truetype(ruta_fuente, 22)
        font_qr_msg = ImageFont.truetype(ruta_fuente, 13)
        font_nivel_fallback = ImageFont.truetype(ruta_fuente, 11)
    except IOError:
        font_principal = ImageFont.load_default()
        font_id = ImageFont.load_default()
        font_contador = ImageFont.load_default()
        font_qr_msg = ImageFont.load_default()
        font_nivel_fallback = ImageFont.load_default()

    d = ImageDraw.Draw(img_final)

    texto_qr_msg = "¡Crea tu propia plantilla!"
    bbox_msg = d.textbbox((0, 0), texto_qr_msg, font=font_qr_msg)
    w_msg = bbox_msg[2] - bbox_msg[0]
    h_msg = bbox_msg[3] - bbox_msg[1]

    pos_msg_x = pos_qr_x + (img_qr_pil.width - w_msg) // 2
    pos_msg_y = pos_qr_y - h_msg - 5

    d.text(
        (pos_msg_x + 1, pos_msg_y + 1),
        texto_qr_msg,
        fill=(0, 0, 0, 255),
        font=font_qr_msg,
    )
    d.text(
        (pos_msg_x, pos_msg_y),
        texto_qr_msg,
        fill=(255, 255, 255, 255),
        font=font_qr_msg,
    )

    texto_titulo = (
        titulo_personalizado
        if titulo_personalizado
        else "MI COLECCIÓN DE ESPÍRITUS"
    )

    d.text(
        (padding_lateral + 17, 30),
        texto_titulo,
        fill=(0, 0, 0, 255),
        font=font_principal,
    )
    d.text(
        (padding_lateral + 15, 28),
        texto_titulo,
        fill=(255, 255, 255, 255),
        font=font_principal,
    )

    if usuario_id and usuario_id.strip():
        texto_id_completo = f"ID: {usuario_id.strip()}"
        bbox_id = d.textbbox((0, 0), texto_id_completo, font=font_id)
        w_id = bbox_id[2] - bbox_id[0]
        pos_id_x = (ancho_total - w_id) // 2
        d.text(
            (pos_id_x + 1, 32),
            texto_id_completo,
            fill=(0, 0, 0, 255),
            font=font_id,
        )
        d.text(
            (pos_id_x, 31),
            texto_id_completo,
            fill=(200, 220, 255, 255),
            font=font_id,
        )

    total_items = len(lista_ordenada_archivos)

    if mostrar_marcas:
        obtenidos_totales = sum(
            1
            for f in lista_ordenada_archivos
            if limpiar_nombre_archivo(f) in seleccionados
        )
        dominados_totales = sum(
            1
            for f in lista_ordenada_archivos
            if limpiar_nombre_archivo(f) in dominados
        )

        pos_x_base = ancho_total - padding_lateral - 215
        pos_y_iconos = 32
        pos_y_texto = 33

        img_check_mini = (
            Image.open(CHECK_ICON_PATH).convert("RGBA").resize((22, 22))
            if os.path.exists(CHECK_ICON_PATH)
            else None
        )
        img_corona_mini = (
            Image.open(CORONA_ICON_PATH).convert("RGBA").resize((24, 24))
            if os.path.exists(CORONA_ICON_PATH)
            else None
        )

        current_x = pos_x_base
        if img_check_mini:
            img_final.paste(
                img_check_mini, (current_x, pos_y_iconos), img_check_mini
            )
            current_x += 26
        else:
            d.text(
                (current_x, pos_y_texto),
                "✓",
                fill=(0, 128, 255),
                font=font_contador,
            )
            current_x += 20

        d.text(
            (current_x, pos_y_texto),
            f"{obtenidos_totales}/{total_items}",
            fill=(255, 255, 255),
            font=font_contador,
        )
        current_x += 90
        if img_corona_mini:
            img_final.paste(
                img_corona_mini,
                (current_x, pos_y_iconos - 2),
                img_corona_mini,
            )
            current_x += 28
        else:
            d.text(
                (current_x, pos_y_texto),
                "👑",
                fill=(255, 215, 0),
                font=font_contador,
            )
            current_x += 25

        d.text(
            (current_x, pos_y_texto),
            f"{dominados_totales}/{total_items}",
            fill=(255, 255, 255),
            font=font_contador,
        )

    img_check = (
        Image.open(CHECK_ICON_PATH).convert("RGBA").resize((22, 22))
        if os.path.exists(CHECK_ICON_PATH)
        else None
    )
    img_corona = (
        Image.open(CORONA_ICON_PATH).convert("RGBA").resize((26, 26))
        if os.path.exists(CORONA_ICON_PATH)
        else None
    )
    img_nuevo = obtener_icono_nuevo_redimensionado(
        factor=0.07, tamano_max=20, tamano_min=14
    )
    iconos_nivel = cargar_imagenes_nivel(ancho_max=66, alto_max=15)

    for i, archivo in enumerate(lista_ordenada_archivos):
        ruta = os.path.join(IMG_FOLDER, archivo)
        img_espiritu = (
            Image.open(ruta).convert("RGBA").resize((70, 70))
        )
        x = padding_lateral + (i % columnas) * ancho_celda + 13
        y = padding_superior + (i // columnas) * alto_celda + 10
        img_final.paste(img_espiritu, (x, y), img_espiritu)

        if debe_mostrar_alerta_nuevo(
            archivo, seleccionados, dominados, mostrar_marcas
        ):
            if img_nuevo:
                pos_nuevo_x = x + 70 - img_nuevo.width + 2
                pos_nuevo_y = y - 3
                img_final.paste(
                    img_nuevo, (pos_nuevo_x, pos_nuevo_y), img_nuevo
                )
            else:
                d.ellipse(
                    [x + 56, y - 2, x + 72, y + 14],
                    fill=(255, 220, 0, 255),
                    outline=(0, 0, 0, 255),
                )
                d.text((x + 62, y), "!", fill=(0, 0, 0, 255))

        if mostrar_marcas:
            nombre_base = limpiar_nombre_archivo(archivo)
            is_checked = nombre_base in seleccionados
            is_dom = nombre_base in dominados
            nivel_actual = niveles_dict.get(nombre_base)

            if is_dom:
                d.rectangle(
                    [x + 21, y + 71, x + 49, y + 92],
                    fill=(50, 40, 0, 220),
                    outline=(255, 215, 0),
                    width=2,
                )
                if img_corona:
                    img_final.paste(
                        img_corona, (x + 22, y + 69), img_corona
                    )
                else:
                    d.text((x + 24, y + 73), "👑", fill=(255, 215, 0))
            elif is_checked:
                d.rectangle(
                    [x + 23, y + 72, x + 47, y + 91],
                    outline=(0, 128, 255),
                    width=1,
                )
                if img_check:
                    img_final.paste(
                        img_check, (x + 24, y + 71), img_check
                    )
                else:
                    d.text((x + 28, y + 74), "✓", fill=(0, 128, 255))

            if is_checked and nivel_actual in NIVELES_DISPONIBLES:
                img_niv = iconos_nivel.get(nivel_actual)
                if img_niv:
                    pos_niv_x = x + (70 - img_niv.width) // 2
                    pos_niv_y = y + 93
                    img_final.paste(
                        img_niv, (pos_niv_x, pos_niv_y), img_niv
                    )
                else:
                    d.text(
                        (x + 14, y + 94),
                        f"NIV {nivel_actual}",
                        fill=(255, 255, 255),
                        font=font_nivel_fallback,
                    )

    buf = io.BytesIO()
    img_final.save(buf, format="PNG")
    return buf.getvalue()


# --- CARGA Y PROCESAMIENTO INICIAL ---
if os.path.exists(IMG_FOLDER):
    archivos_ignorar = {
        "check_verde.png",
        "corona.png",
        "signo_exclamacion_vector.png",
        "fondo_app.png",
        "fondo_catalogo.png",
        "fondo_categoria.png",
        "fondo_variante.png",
        "niv_1.png",
        "niv_2.png",
        "niv_3.png",
        "niv_4.png",
        "niv_5.png",
    }
    archivos_crudos = sorted(
        [
            f
            for f in os.listdir(IMG_FOLDER)
            if f.lower().endswith((".png", ".jpg", ".jpeg"))
            and not f.startswith("num_")
            and not f.lower().startswith("fondo_")
            and f.lower() not in archivos_ignorar
        ],
        key=extraer_numero_orden,
    )

    archivos_ordenados = list(archivos_crudos)

    archivos_activos_tarjeta = [
        f for f in archivos_ordenados if not es_proximo(f)
    ]
    todos_los_ids = [limpiar_nombre_archivo(f) for f in archivos_ordenados]
    todos_los_ids_activos = [
        limpiar_nombre_archivo(f) for f in archivos_activos_tarjeta
    ]

    categorias_disponibles = []
    for f in archivos_crudos:
        cat = obtener_titulo_categoria(f)
        if cat not in categorias_disponibles:
            categorias_disponibles.append(cat)

    variantes_disponibles = list(VARIANTES_BASE)
    for f in archivos_crudos:
        var = obtener_variante(f)
        if var and var not in variantes_disponibles:
            variantes_disponibles.append(var)

    cat_to_ids = {}
    var_to_ids = {v: [] for v in variantes_disponibles}

    for f in archivos_crudos:
        cat = obtener_titulo_categoria(f)
        f_id = limpiar_nombre_archivo(f)
        if cat not in cat_to_ids:
            cat_to_ids[cat] = []
        cat_to_ids[cat].append(f_id)
        var = obtener_variante(f)
        if var in var_to_ids:
            var_to_ids[var].append(f_id)

    # --- BARRA LATERAL ---
    with str_lit.sidebar:
        str_lit.header("⚙️ Opciones")

        if supabase:
            with str_lit.expander("☁️ Guardar / Cargar en la Nube"):
                user_cloud = str_lit.text_input(
                    "ID o Usuario Fortnite:",
                    key="input_user_sb",
                    placeholder="Ej. id_epic",
                )

                col_sb1, col_sb2 = str_lit.columns(2)

                with col_sb1:
                    if str_lit.button(
                        "💾 Guardar", use_container_width=True
                    ):
                        if user_cloud and user_cloud.strip():
                            try:
                                niveles_limpios = {
                                    k: int(v)
                                    for k, v in str_lit.session_state.niveles.items()
                                    if k
                                    in str_lit.session_state.seleccionados
                                    and v in NIVELES_DISPONIBLES
                                }
                                datos_json = {
                                    "seleccionados": list(
                                        str_lit.session_state.seleccionados
                                    ),
                                    "dominados": list(
                                        str_lit.session_state.dominados
                                    ),
                                    "niveles": niveles_limpios,
                                }
                                data_upsert = {
                                    "usuario": user_cloud.strip(),
                                    "puntuacion": len(
                                        str_lit.session_state.seleccionados
                                    ),
                                    "datos": datos_json,
                                }
                                supabase.table(
                                    "progreso_usuarios"
                                ).upsert(
                                    data_upsert, on_conflict="usuario"
                                ).execute()
                                str_lit.success("¡Guardado exitoso!")
                            except Exception as err:
                                str_lit.error(f"Error al guardar: {err}")
                        else:
                            str_lit.warning("Escribe tu ID o usuario.")

                with col_sb2:
                    if str_lit.button(
                        "📂 Cargar", use_container_width=True
                    ):
                        if user_cloud and user_cloud.strip():
                            try:
                                res_sb = (
                                    supabase.table("progreso_usuarios")
                                    .select("*")
                                    .eq("usuario", user_cloud.strip())
                                    .execute()
                                )
                                if res_sb.data and len(res_sb.data) > 0:
                                    registro = res_sb.data[0]
                                    datos = registro.get("datos") or {}

                                    sel_cargados = set(
                                        datos.get("seleccionados", [])
                                    )
                                    dom_cargados = set(
                                        datos.get("dominados", [])
                                    )
                                    niveles_raw = datos.get("niveles") or {}

                                    niveles_cargados = {}
                                    if isinstance(niveles_raw, dict):
                                        for k, v in niveles_raw.items():
                                            try:
                                                v_int = int(v)
                                            except (TypeError, ValueError):
                                                continue
                                            if (
                                                k in sel_cargados
                                                and v_int
                                                in NIVELES_DISPONIBLES
                                            ):
                                                niveles_cargados[k] = v_int

                                    str_lit.session_state.seleccionados = (
                                        sel_cargados
                                    )
                                    str_lit.session_state.dominados = (
                                        dom_cargados
                                    )
                                    str_lit.session_state.niveles = (
                                        niveles_cargados
                                    )
                                    str_lit.session_state.mensaje_restauracion = (
                                        f"¡Progreso de {user_cloud} cargado desde la nube!"
                                    )
                                    str_lit.rerun()
                                else:
                                    str_lit.error(
                                        "Usuario no encontrado."
                                    )
                            except Exception as err:
                                str_lit.error(f"Error al cargar: {err}")
                        else:
                            str_lit.warning("Escribe un usuario.")

        def al_cambiar_modo():
            if "busqueda_texto" in str_lit.session_state:
                str_lit.session_state.busqueda_texto = ""

        str_lit.markdown("**Modo de Visualización**")
        modo_visualizacion = str_lit.selectbox(
            "Modo",
            ["Por Categoría", "Por Variante"],
            label_visibility="collapsed",
            key="modo_visualizacion",
            on_change=al_cambiar_modo,
        )

        str_lit.markdown("---")

        is_all_checked = all(
            id_esp in str_lit.session_state.seleccionados
            for id_esp in todos_los_ids_activos
        )
        is_all_dom = all(
            id_esp in str_lit.session_state.dominados
            for id_esp in todos_los_ids_activos
        )

        def toggle_global_chk():
            current_all = all(
                id_esp in str_lit.session_state.seleccionados
                for id_esp in todos_los_ids_activos
            )
            if current_all:
                for id_esp in todos_los_ids_activos:
                    str_lit.session_state.seleccionados.discard(id_esp)
                    str_lit.session_state.dominados.discard(id_esp)
                    str_lit.session_state.niveles.pop(id_esp, None)
            else:
                for id_esp in todos_los_ids_activos:
                    str_lit.session_state.seleccionados.add(id_esp)

        str_lit.checkbox(
            "✅ Marcar Todos",
            value=is_all_checked,
            key="global_chk",
            on_change=toggle_global_chk,
        )

        def toggle_global_dom():
            current_all = all(
                id_esp in str_lit.session_state.dominados
                for id_esp in todos_los_ids_activos
            )
            if current_all:
                for id_esp in todos_los_ids_activos:
                    str_lit.session_state.dominados.discard(id_esp)
            else:
                for id_esp in todos_los_ids_activos:
                    str_lit.session_state.seleccionados.add(id_esp)
                    str_lit.session_state.dominados.add(id_esp)

        str_lit.checkbox(
            "👑 Dominar Todos",
            value=is_all_dom,
            key="global_dom",
            on_change=toggle_global_dom,
        )
        str_lit.markdown("---")

        with str_lit.expander("📌 Marcar por categoría"):
            for cat in categorias_disponibles:
                ids_cat = [
                    i
                    for i in cat_to_ids[cat]
                    if not es_proximo(i + ".png")
                ]
                if not ids_cat:
                    continue
                cat_checked_all = all(
                    id_esp in str_lit.session_state.seleccionados
                    for id_esp in ids_cat
                )

                def make_toggle_cat_chk(c_ids):
                    def callback():
                        curr_all = all(
                            i in str_lit.session_state.seleccionados
                            for i in c_ids
                        )
                        if curr_all:
                            for i in c_ids:
                                str_lit.session_state.seleccionados.discard(
                                    i
                                )
                                str_lit.session_state.dominados.discard(
                                    i
                                )
                                str_lit.session_state.niveles.pop(
                                    i, None
                                )
                        else:
                            for i in c_ids:
                                str_lit.session_state.seleccionados.add(i)

                    return callback

                str_lit.checkbox(
                    f"{cat}",
                    value=cat_checked_all,
                    key=f"exp_chk_{cat}",
                    on_change=make_toggle_cat_chk(ids_cat),
                )

        with str_lit.expander("👑 Dominar por categoría"):
            for cat in categorias_disponibles:
                ids_cat = [
                    i
                    for i in cat_to_ids[cat]
                    if not es_proximo(i + ".png")
                ]
                if not ids_cat:
                    continue
                cat_dom_all = all(
                    id_esp in str_lit.session_state.dominados
                    for id_esp in ids_cat
                )

                def make_toggle_cat_dom(c_ids):
                    def callback():
                        curr_all = all(
                            i in str_lit.session_state.dominados
                            for i in c_ids
                        )
                        if curr_all:
                            for i in c_ids:
                                str_lit.session_state.dominados.discard(
                                    i
                                )
                        else:
                            for i in c_ids:
                                str_lit.session_state.seleccionados.add(i)
                                str_lit.session_state.dominados.add(i)

                    return callback

                str_lit.checkbox(
                    f"{cat}",
                    value=cat_dom_all,
                    key=f"exp_dom_{cat}",
                    on_change=make_toggle_cat_dom(ids_cat),
                )

        str_lit.markdown("---")

        with str_lit.expander("📌 Marcar por variante"):
            for var in variantes_disponibles:
                ids_var = [
                    i
                    for i in var_to_ids[var]
                    if not es_proximo(i + ".png")
                ]
                if not ids_var:
                    continue
                var_checked_all = all(
                    id_esp in str_lit.session_state.seleccionados
                    for id_esp in ids_var
                )

                def make_toggle_var_chk(v_ids):
                    def callback():
                        curr_all = all(
                            i in str_lit.session_state.seleccionados
                            for i in v_ids
                        )
                        if curr_all:
                            for i in v_ids:
                                str_lit.session_state.seleccionados.discard(
                                    i
                                )
                                str_lit.session_state.dominados.discard(
                                    i
                                )
                                str_lit.session_state.niveles.pop(
                                    i, None
                                )
                        else:
                            for i in v_ids:
                                str_lit.session_state.seleccionados.add(i)

                    return callback

                str_lit.checkbox(
                    f"{var}",
                    value=var_checked_all,
                    key=f"exp_chk_var_{var}",
                    on_change=make_toggle_var_chk(ids_var),
                )

        with str_lit.expander("👑 Dominar por variante"):
            for var in variantes_disponibles:
                ids_var = [
                    i
                    for i in var_to_ids[var]
                    if not es_proximo(i + ".png")
                ]
                if not ids_var:
                    continue
                var_dom_all = all(
                    id_esp in str_lit.session_state.dominados
                    for id_esp in ids_var
                )

                def make_toggle_var_dom(v_ids):
                    def callback():
                        curr_all = all(
                            i in str_lit.session_state.dominados
                            for i in v_ids
                        )
                        if curr_all:
                            for i in v_ids:
                                str_lit.session_state.dominados.discard(
                                    i
                                )
                        else:
                            for i in v_ids:
                                str_lit.session_state.seleccionados.add(i)
                                str_lit.session_state.dominados.add(i)

                    return callback

                str_lit.checkbox(
                    f"{var}",
                    value=var_dom_all,
                    key=f"exp_dom_var_{var}",
                    on_change=make_toggle_var_dom(ids_var),
                )

        str_lit.markdown("---")
        str_lit.subheader("💾 Respaldo de Progreso")

        qr_bytes_respaldo = generar_qr_respaldo_bytes(
            str_lit.session_state.seleccionados,
            str_lit.session_state.dominados,
            archivos_activos_tarjeta,
        )
        str_lit.download_button(
            label="📥 Descargar QR de Respaldo",
            data=qr_bytes_respaldo,
            file_name="qr_respaldo_espiritus.png",
            mime="image/png",
            help="Guarda esta imagen para restaurar tu progreso más adelante.",
        )

        str_lit.markdown("")
        str_lit.subheader("📱 Restaurar Progreso")

        tarjeta_subida = str_lit.file_uploader(
            "Sube tu QR de respaldo o tarjeta",
            type=["png", "jpg", "jpeg"],
            key=f"uploader_{str_lit.session_state.file_uploader_key}",
        )

        if tarjeta_subida is not None:
            bytes_actuales = tarjeta_subida.getvalue()
            if (
                str_lit.session_state.ultimo_bytes_leidos
                != bytes_actuales
            ):
                str_lit.session_state.ultimo_bytes_leidos = bytes_actuales

                sel_recuperados, dom_recuperados = (
                    leer_progreso_desde_imagen(
                        bytes_actuales, archivos_activos_tarjeta
                    )
                )

                if sel_recuperados is not None:
                    str_lit.session_state.seleccionados = set(
                        sel_recuperados
                    )
                    str_lit.session_state.dominados = set(dom_recuperados)
                    str_lit.session_state.niveles = {
                        k: v
                        for k, v in str_lit.session_state.niveles.items()
                        if k in str_lit.session_state.seleccionados
                    }
                    str_lit.session_state.file_uploader_key += 1
                    str_lit.session_state.mensaje_restauracion = (
                        "Se ha leído correctamente. ¡Progreso restaurado!"
                        f" ({len(sel_recuperados)} obtenidos,"
                        f" {len(dom_recuperados)} dominados)"
                    )
                    str_lit.rerun()
                else:
                    str_lit.session_state.mensaje_restauracion = None
                    str_lit.error(
                        "No se pudo detectar ningún código QR válido de"
                        " progreso en esta imagen."
                    )

        if str_lit.session_state.mensaje_restauracion:
            str_lit.success(str_lit.session_state.mensaje_restauracion)

        str_lit.markdown("---")
        str_lit.info("Marca tus progresos y genera tu tarjeta abajo.")

    # --- CONTENIDO PRINCIPAL ---
    str_lit.title("✨ Tracker de Espíritus - Fortnite")
    str_lit.markdown(
        "Lleva el control de tus espíritus obtenidos y dominados, y"
        " genera tu tarjeta personalizada."
    )

    total_espiritus = len(todos_los_ids_activos)
    obtenidos_count = len(str_lit.session_state.seleccionados)
    dominados_count = len(str_lit.session_state.dominados)

    col_m1, col_m2, col_m3 = str_lit.columns(3)
    with col_m1:
        str_lit.metric(
            label="Total Registrados", value=total_espiritus
        )
    with col_m2:
        porcentaje_obtenidos = (
            (obtenidos_count / total_espiritus) * 100
            if total_espiritus > 0
            else 0
        )
        str_lit.metric(
            label=f"Obtenidos ({porcentaje_obtenidos:.1f}%)",
            value=obtenidos_count,
        )
    with col_m3:
        porcentaje_dominados = (
            (dominados_count / total_espiritus) * 100
            if total_espiritus > 0
            else 0
        )
        str_lit.metric(
            label=f"Dominados ({porcentaje_dominados:.1f}%)",
            value=dominados_count,
        )

    str_lit.markdown("---")

    busqueda_texto = str_lit.text_input(
        "🔍 Buscar espíritu por nombre",
        value="",
        key="busqueda_texto",
        placeholder="Escribe el nombre del espíritu...",
    )

    str_lit.subheader("📋 Lista de Colección")

    if modo_visualizacion == "Por Categoría":
        str_lit.markdown("📂 **Selecciona la categoría a visualizar:**")
        cat_seleccionada_principal = str_lit.selectbox(
            "Categoría principal",
            categorias_disponibles,
            key="select_cat_principal_vista",
            label_visibility="collapsed",
        )
        str_lit.markdown(f"### Categoría: {cat_seleccionada_principal}")
        archivos_fuente = [
            f
            for f in archivos_ordenados
            if obtener_titulo_categoria(f) == cat_seleccionada_principal
        ]
    else:
        str_lit.markdown("🎨 **Selecciona la variante a visualizar:**")
        var_seleccionada_principal = str_lit.selectbox(
            "Variante principal",
            variantes_disponibles,
            key="select_var_principal_vista",
            label_visibility="collapsed",
        )
        str_lit.markdown(f"### Variante: {var_seleccionada_principal}")
        archivos_fuente = [
            f
            for f in archivos_ordenados
            if obtener_variante(f) == var_seleccionada_principal
        ]

    vista_actual = (
        f"{modo_visualizacion}|{cat_seleccionada_principal}"
        if modo_visualizacion == "Por Categoría"
        else f"{modo_visualizacion}|{var_seleccionada_principal}"
    )
    contenedor_lista = str_lit.empty()
    if str_lit.session_state.vista_anterior != vista_actual:
        contenedor_lista.empty()
        str_lit.session_state.vista_anterior = vista_actual

    grupo_filtrado = []
    for archivo in archivos_fuente:
        nombre_base = limpiar_nombre_archivo(archivo)
        nombre_mostrado = obtener_nombre_limpio(nombre_base)
        if (
            busqueda_texto
            and busqueda_texto.lower() not in nombre_mostrado.lower()
            and busqueda_texto.lower() not in nombre_base.lower()
        ):
            continue
        grupo_filtrado.append(archivo)

    with contenedor_lista.container():
        if not grupo_filtrado:
            str_lit.info(
                "No hay espíritus que coincidan con los filtros actuales."
            )
        else:
            cols = str_lit.columns(5)
            for i, archivo in enumerate(grupo_filtrado):
                nombre_base = limpiar_nombre_archivo(archivo)
                nombre_mostrado = obtener_nombre_limpio(nombre_base)
                proximo_lanzamiento = es_proximo(archivo)

                with cols[i % 5]:
                    ruta_espiritu = os.path.join(IMG_FOLDER, archivo)
                    es_nuevo = es_espiritu_nuevo(archivo)
                    badge_nuevo_html = ""
                    if es_nuevo and os.path.exists(NUEVO_ICON_PATH):
                        badge_nuevo_html = (
                            "<img"
                            f" src='{imagen_a_data_uri(NUEVO_ICON_PATH)}'"
                            " style='position: absolute; top: -4px;"
                            " right: -4px; width: 18px; height: 18px;"
                            " object-fit: contain; pointer-events:"
                            " none;'>"
                        )

                    if proximo_lanzamiento:
                        str_lit.markdown(
                            f"""<div style="text-align:center;opacity:0.35;margin-bottom:6px;"><div style="position:relative;display:inline-block;width:100px;"><img src="{imagen_a_data_uri(ruta_espiritu)}" width="100" style="border-radius:8px;display:block;">{badge_nuevo_html}</div></div>""",
                            unsafe_allow_html=True,
                        )
                        str_lit.markdown(
                            f"<p style='text-align:center;font-weight:bold;font-size:13px;color:white;margin:2px 0;'>{nombre_mostrado}</p><p style='text-align:center;font-size:11px;color:#aaa;margin:0 0 8px 0;'>🔒 Próximamente</p>",
                            unsafe_allow_html=True,
                        )
                    else:
                        str_lit.markdown(
                            f"""<div style="text-align:center;margin-bottom:4px;"><div style="position:relative;display:inline-block;width:100px;"><img src="{imagen_a_data_uri(ruta_espiritu)}" width="100" style="border-radius:8px;display:block;">{badge_nuevo_html}</div></div>""",
                            unsafe_allow_html=True,
                        )
                        str_lit.markdown(
                            f"<p style='text-align:center;font-weight:bold;font-size:13px;color:white;margin:2px 0 6px 0;'>{nombre_mostrado}</p>",
                            unsafe_allow_html=True,
                        )

                        is_checked = (
                            nombre_base
                            in str_lit.session_state.seleccionados
                        )
                        is_dom = (
                            nombre_base in str_lit.session_state.dominados
                        )
                        nivel_actual = (
                            str_lit.session_state.niveles.get(
                                nombre_base
                            )
                        )

                        c_btn1, c_btn2 = str_lit.columns(2)

                        with c_btn1:
                            etiqueta_chk = (
                                "Obtenido ✅"
                                if is_checked
                                else "Obtener ⬜"
                            )
                            if str_lit.button(
                                etiqueta_chk,
                                key=f"chk_{nombre_base}",
                                use_container_width=True,
                                help="Marcar como obtenido",
                            ):
                                (
                                    str_lit.session_state.mensaje_restauracion
                                ) = None
                                if is_checked:
                                    str_lit.session_state.seleccionados.remove(
                                        nombre_base
                                    )
                                    if (
                                        nombre_base
                                        in str_lit.session_state.dominados
                                    ):
                                        str_lit.session_state.dominados.remove(
                                            nombre_base
                                        )
                                    str_lit.session_state.niveles.pop(
                                        nombre_base, None
                                    )
                                else:
                                    str_lit.session_state.seleccionados.add(
                                        nombre_base
                                    )
                                str_lit.rerun()

                        with c_btn2:
                            etiqueta_dom = (
                                "Dominado 👑" if is_dom else "Dominar ⬜"
                            )
                            if is_checked:
                                if str_lit.button(
                                    etiqueta_dom,
                                    key=f"dom_{nombre_base}",
                                    use_container_width=True,
                                    help="Marcar como dominado",
                                ):
                                    (
                                        str_lit.session_state.mensaje_restauracion
                                    ) = None
                                    if is_dom:
                                        str_lit.session_state.dominados.remove(
                                            nombre_base
                                        )
                                    else:
                                        str_lit.session_state.dominados.add(
                                            nombre_base
                                        )
                                    str_lit.rerun()
                            else:
                                str_lit.button(
                                    "Bloqueado 🔒",
                                    key=f"dom_{nombre_base}",
                                    disabled=True,
                                    use_container_width=True,
                                    help=(
                                        "Primero debes marcarlo como"
                                        " obtenido"
                                    ),
                                )

                        if is_checked:
                            etiqueta_pop = (
                                f"⭐ Nivel {nivel_actual}"
                                if nivel_actual in NIVELES_DISPONIBLES
                                else "⭐ Seleccionar nivel"
                            )
                            with str_lit.popover(
                                etiqueta_pop, use_container_width=True
                            ):
                                str_lit.caption(
                                    "Elige el nivel actual (1 a 5):"
                                )
                                for niv in NIVELES_DISPONIBLES:
                                    marca_niv = (
                                        " ✓" if nivel_actual == niv else ""
                                    )
                                    if str_lit.button(
                                        f"Nivel {niv}{marca_niv}",
                                        key=f"niv_{nombre_base}_{niv}",
                                        use_container_width=True,
                                    ):
                                        str_lit.session_state.niveles[
                                            nombre_base
                                        ] = niv
                                        str_lit.rerun()
                                if nivel_actual is not None:
                                    if str_lit.button(
                                        "✖ Quitar nivel",
                                        key=f"niv_clear_{nombre_base}",
                                        use_container_width=True,
                                    ):
                                        str_lit.session_state.niveles.pop(
                                            nombre_base, None
                                        )
                                        str_lit.rerun()

    str_lit.markdown("---")
    str_lit.subheader("🖼️ Generar Tarjetas de Colección")

    modo_plantilla = str_lit.checkbox(
        "🖨️ Modo Plantilla Limpia (Ocultar marcados, coronas y contadores"
        " de progreso)",
        value=False,
        help=(
            "Activa esta opción para exportar las tarjetas en blanco, sin"
            " mostrar qué espíritus tienes obtenidos o dominados."
        ),
    )

    usuario_id_input = str_lit.text_input(
        "🆔 (Opcional) Tu ID o Nombre de Usuario para mostrar en las"
        " tarjetas",
        value="",
        placeholder="Ej. id_epic",
    )

    fondo_custom_usuario = str_lit.file_uploader(
        "🎨 (Opcional) Subir imagen de fondo personalizada para la"
        " tarjeta",
        type=["png", "jpg", "jpeg", "webp"],
        key="fondo_personalizado_uploader",
    )

    if archivos_ordenados:
        img_bytes = generar_imagen_coleccion(
            archivos_activos_tarjeta,
            str_lit.session_state.seleccionados,
            str_lit.session_state.dominados,
            archivos_activos_tarjeta,
            usar_fondo_app=False,
            imagen_custom=fondo_custom_usuario,
            mostrar_marcas=not modo_plantilla,
            tipo_tarjeta="general",
            usuario_id=usuario_id_input,
            niveles=str_lit.session_state.niveles,
        )
        str_lit.download_button(
            label=(
                "📥 Crear y Descargar Tarjeta General (Con QR de Linktree"
                " integrado)"
            ),
            data=img_bytes,
            file_name="catalogo_espiritus.png",
            mime="image/png",
        )

        str_lit.markdown("---")

        # --- EXPANSOR DE TARJETAS POR CATEGORÍA ---
        with str_lit.expander("📁 Tarjetas por Categoría"):
            str_lit.markdown(
                "Despliega y genera únicamente la tarjeta de la categoría"
                " que necesites para optimizar el rendimiento:"
            )

            for cat in categorias_disponibles:
                archivos_cat = [
                    f
                    for f in archivos_activos_tarjeta
                    if obtener_titulo_categoria(f) == cat
                ]
                if archivos_cat:
                    with str_lit.container():
                        col_info, col_btn = str_lit.columns([2, 1])
                        with col_info:
                            str_lit.markdown(
                                f"**Categoría: {cat}**"
                                f" ({len(archivos_cat)} espíritus)"
                            )

                        with col_btn:
                            if str_lit.button(
                                f"📥 Generar {cat}",
                                key=f"gen_btn_cat_{cat}",
                            ):
                                with str_lit.spinner(
                                    f"Generando tarjeta de {cat}..."
                                ):
                                    img_cat_bytes = generar_imagen_coleccion(
                                        archivos_cat,
                                        str_lit.session_state.seleccionados,
                                        str_lit.session_state.dominados,
                                        archivos_activos_tarjeta,
                                        titulo_personalizado=(
                                            f"CATEGORÍA: {cat.upper()}"
                                        ),
                                        usar_fondo_app=False,
                                        imagen_custom=fondo_custom_usuario,
                                        mostrar_marcas=not modo_plantilla,
                                        tipo_tarjeta="categoria",
                                        usuario_id=usuario_id_input,
                                        niveles=str_lit.session_state.niveles,
                                    )
                                str_lit.download_button(
                                    label=f"💾 Descargar {cat}.png",
                                    data=img_cat_bytes,
                                    file_name=f"catalogo_{cat.lower().replace(' ', '_')}.png",
                                    mime="image/png",
                                    key=f"dl_cat_file_{cat}",
                                )
                    str_lit.markdown("---")

        # --- EXPANSOR DE TARJETAS POR VARIANTE ---
        with str_lit.expander("🎨 Tarjetas por Variante"):
            str_lit.markdown(
                "Despliega y genera únicamente la tarjeta de la variante"
                " que necesites:"
            )

            for var in variantes_disponibles:
                archivos_var = [
                    f
                    for f in archivos_activos_tarjeta
                    if obtener_variante(f) == var
                ]
                if archivos_var:
                    with str_lit.container():
                        col_info_v, col_btn_v = str_lit.columns([2, 1])
                        with col_info_v:
                            str_lit.markdown(
                                f"**Variante: {var}**"
                                f" ({len(archivos_var)} espíritus)"
                            )

                        with col_btn_v:
                            if str_lit.button(
                                f"📥 Generar {var}",
                                key=f"gen_btn_var_{var}",
                            ):
                                with str_lit.spinner(
                                    f"Generando tarjeta de {var}..."
                                ):
                                    img_var_bytes = generar_imagen_coleccion(
                                        archivos_var,
                                        str_lit.session_state.seleccionados,
                                        str_lit.session_state.dominados,
                                        archivos_activos_tarjeta,
                                        titulo_personalizado=(
                                            f"VARIANTE: {var.upper()}"
                                        ),
                                        usar_fondo_app=False,
                                        imagen_custom=fondo_custom_usuario,
                                        mostrar_marcas=not modo_plantilla,
                                        tipo_tarjeta="variante",
                                        usuario_id=usuario_id_input,
                                        niveles=str_lit.session_state.niveles,
                                    )
                                str_lit.download_button(
                                    label=f"💾 Descargar {var}.png",
                                    data=img_var_bytes,
                                    file_name=f"catalogo_variante_{var.lower().replace(' ', '_')}.png",
                                    mime="image/png",
                                    key=f"dl_var_file_{var}",
                                )
                        str_lit.markdown("---")

        str_lit.markdown(
            "#### ✨ Crear Tarjeta Personalizada (Múltiples"
            " Categorías/Variantes)"
        )

        # --- MENÚS PLEGABLES PARA SELECCIONAR CATEGORÍAS Y VARIANTES ---
        with str_lit.expander(
            "🛠 Seleccionar categorías y variantes para tarjeta a medida"
        ):
            str_lit.markdown(
                "Selecciona las categorías y/o variantes que desees incluir"
                " en tu tarjeta personalizada:"
            )

            str_lit.markdown("### 📁 Seleccionar por Categoría")
            categorias_custom_seleccionadas = []
            for cat in categorias_disponibles:
                if str_lit.checkbox(
                    f"Categoría: {cat}", key=f"custom_cat_{cat}"
                ):
                    categorias_custom_seleccionadas.append(cat)

            str_lit.markdown("---")
            str_lit.markdown("### 🎨 Seleccionar por Variante")
            variantes_custom_seleccionadas = []
            for var in variantes_disponibles:
                if str_lit.checkbox(
                    f"Variante: {var}", key=f"custom_var_{var}"
                ):
                    variantes_custom_seleccionadas.append(var)

        ids_custom_dinamicos = set()
        for archivo in archivos_activos_tarjeta:
            f_id = limpiar_nombre_archivo(archivo)
            cat_actual = obtener_titulo_categoria(archivo)
            var_actual = obtener_variante(archivo)
            if (
                cat_actual in categorias_custom_seleccionadas
                or var_actual in variantes_custom_seleccionadas
            ):
                ids_custom_dinamicos.add(f_id)

        archivos_custom_finales = [
            f
            for f in archivos_activos_tarjeta
            if limpiar_nombre_archivo(f) in ids_custom_dinamicos
        ]

        titulo_custom_input = str_lit.text_input(
            "🏷️ Título para la tarjeta personalizada",
            value="MI SELECCIÓN DE ESPÍRITUS",
        )

        img_custom_bytes = generar_imagen_coleccion(
            archivos_custom_finales,
            str_lit.session_state.seleccionados,
            str_lit.session_state.dominados,
            archivos_activos_tarjeta,
            titulo_personalizado=titulo_custom_input,
            usar_fondo_app=False,
            imagen_custom=fondo_custom_usuario,
            mostrar_marcas=not modo_plantilla,
            tipo_tarjeta="general",
            usuario_id=usuario_id_input,
            niveles=str_lit.session_state.niveles,
        )
        str_lit.download_button(
            label=(
                "📥 Descargar Tarjeta Personalizada"
                f" ({len(archivos_custom_finales)} espíritus seleccionados)"
            ),
            data=img_custom_bytes,
            file_name="tarjeta_personalizada_espiritus.png",
            mime="image/png",
        )
    else:
        str_lit.info("No hay espíritus disponibles para descargar.")
else:
    str_lit.warning("Aún no he encontrado la carpeta de imágenes.")
