import json
from pathlib import Path
import yaml


# ============================================================
# CONFIGURACIÓN
# ============================================================

CAMPOS_OBLIGATORIOS = [
    "codigo_archivo",
    "realidad",
    "tipo",
    "silo",
    "estado",
    "canon"
]

CAMPOS_OPCIONALES = [
    "corrida",
    "proposito"
]


# ============================================================
# EXTRAER EL BLOQUE DE PASAPORTE
# ============================================================

def extraer_pasaporte(texto):

    lineas = texto.splitlines()

    if not lineas:
        return None

    indice_inicio = 0

    while indice_inicio < len(lineas) and not lineas[indice_inicio].strip():
        indice_inicio += 1

    if (
        indice_inicio >= len(lineas)
        or lineas[indice_inicio].strip() != "---"
    ):
        return None

    lineas_pasaporte = []

    for indice in range(indice_inicio + 1, len(lineas)):

        linea = lineas[indice]

        if linea.strip() == "---":
            return "\n".join(lineas_pasaporte)

        lineas_pasaporte.append(linea)

    return None


# ============================================================
# REVISAR UN ARCHIVO
# ============================================================

def revisar_archivo(ruta_archivo):

    try:
        texto = ruta_archivo.read_text(encoding="utf-8")

    except Exception as error:
        return {
            "estado": "error_lectura",
            "mensaje": f"No se pudo leer el archivo: {error}"
        }

    bloque_pasaporte = extraer_pasaporte(texto)

    # --------------------------------------------------------
    # Sin pasaporte
    # --------------------------------------------------------

    if bloque_pasaporte is None:

        return {
            "estado": "sin_pasaporte",
            "mensaje": (
                "Este archivo no tiene ningún bloque de pasaporte "
                "(sin `---` al inicio). Debe activar la regla "
                "`sin_pasaporte`: se marca `[VALIDAR]` en vez de "
                "listar campos faltantes uno por uno."
            )
        }

    # --------------------------------------------------------
    # Leer YAML
    # --------------------------------------------------------

    try:
        datos = yaml.safe_load(bloque_pasaporte)

    except yaml.YAMLError as error:

        return {
            "estado": "yaml_invalido",
            "mensaje": (
                f"El bloque de pasaporte contiene YAML inválido: {error}"
            )
        }

    if datos is None:
        datos = {}

    if not isinstance(datos, dict):

        return {
            "estado": "yaml_invalido",
            "mensaje": (
                "El bloque de pasaporte existe, pero su contenido "
                "no tiene una estructura YAML válida."
            )
        }

    # --------------------------------------------------------
    # Campos obligatorios
    # --------------------------------------------------------

    campos_faltantes = [
        campo
        for campo in CAMPOS_OBLIGATORIOS
        if campo not in datos
    ]

    if campos_faltantes:

        campos_formateados = ", ".join(
            f"`{campo}`"
            for campo in campos_faltantes
        )

        return {
            "estado": "faltan_campos",
            "campos_faltantes": campos_faltantes,
            "mensaje": (
                f"A este archivo le falta el/los campo(s) "
                f"{campos_formateados}. "
                f"Debe fallar la validación."
            )
        }

    # --------------------------------------------------------
    # Campos opcionales
    # --------------------------------------------------------

    campos_opcionales_presentes = [
        campo
        for campo in CAMPOS_OPCIONALES
        if campo in datos
    ]

    if campos_opcionales_presentes:

        campos_formateados = ", ".join(
            f"`{campo}`"
            for campo in campos_opcionales_presentes
        )

        if len(campos_opcionales_presentes) == 1:

            mensaje = (
                f"Pasaporte completo, incluye además el campo opcional "
                f"{campos_formateados}. "
                f"Debe pasar la validación."
            )

        else:

            mensaje = (
                f"Pasaporte completo, incluye además los campos opcionales "
                f"{campos_formateados}. "
                f"Debe pasar la validación."
            )

        return {
            "estado": "pasaporte_completo_con_opcionales",
            "campos_opcionales": campos_opcionales_presentes,
            "mensaje": mensaje
        }

    return {
        "estado": "pasaporte_completo",
        "mensaje": (
            "Pasaporte completo con solo los campos obligatorios."
        )
    }


# ============================================================
# PROGRAMA PRINCIPAL
# ============================================================

def principal():

    print("REVISOR DE PASAPORTES")
    print()

    ruta_usuario = input(
        "Introduce la ruta de la carpeta que deseas revisar:\n> "
    ).strip()

    ruta_usuario = ruta_usuario.strip('"').strip("'")

    carpeta = Path(ruta_usuario)

    if not carpeta.exists():
        print("La carpeta no existe.")
        return

    if not carpeta.is_dir():
        print("La ruta indicada no corresponde a una carpeta.")
        return

    archivos = sorted(carpeta.rglob("*.md"))

    if not archivos:
        print("No se encontraron archivos .md.")
        return

    # Aquí guardaremos todos los resultados
    resultados = []

    # Contadores
    completos = 0
    completos_con_opcionales = 0
    con_campos_faltantes = 0
    sin_pasaporte = 0
    yaml_invalidos = 0
    errores_lectura = 0

    # --------------------------------------------------------
    # Revisar archivos
    # --------------------------------------------------------

    for archivo in archivos:

        resultado = revisar_archivo(archivo)

        # Agregar información del archivo
        resultado_archivo = {
            "archivo": archivo.name,
            "ruta": str(archivo),
            **resultado
        }

        resultados.append(resultado_archivo)

        estado = resultado["estado"]

        if estado == "pasaporte_completo":
            completos += 1

        elif estado == "pasaporte_completo_con_opcionales":
            completos_con_opcionales += 1

        elif estado == "faltan_campos":
            con_campos_faltantes += 1

        elif estado == "sin_pasaporte":
            sin_pasaporte += 1

        elif estado == "yaml_invalido":
            yaml_invalidos += 1

        elif estado == "error_lectura":
            errores_lectura += 1

    # --------------------------------------------------------
    # Crear resumen
    # --------------------------------------------------------

    archivos_validos = (
        completos
        + completos_con_opcionales
    )

    archivos_con_problemas = (
        con_campos_faltantes
        + sin_pasaporte
        + yaml_invalidos
        + errores_lectura
    )

    resumen = {
        "archivos_revisados": len(archivos),
        "pasaportes_completos": completos,
        "pasaportes_completos_con_opcionales":
            completos_con_opcionales,
        "archivos_con_campos_faltantes":
            con_campos_faltantes,
        "archivos_sin_pasaporte":
            sin_pasaporte,
        "archivos_con_yaml_invalido":
            yaml_invalidos,
        "errores_de_lectura":
            errores_lectura,
        "archivos_validos":
            archivos_validos,
        "archivos_que_requieren_atencion":
            archivos_con_problemas
    }

    # --------------------------------------------------------
    # Estructura final del reporte
    # --------------------------------------------------------

    reporte = {
        "resumen": resumen,
        "resultados": resultados
    }

    # --------------------------------------------------------
    # Guardar JSON
    # --------------------------------------------------------

    archivo_salida = carpeta / "reporte_validacion.json"

    with open(
        archivo_salida,
        "w",
        encoding="utf-8"
    ) as archivo_json:

        json.dump(
            reporte,
            archivo_json,
            ensure_ascii=False,
            indent=4
        )

    print()
    print("Revisión terminada.")
    print(f"Reporte creado en:")
    print(archivo_salida)


if __name__ == "__main__":
    principal()