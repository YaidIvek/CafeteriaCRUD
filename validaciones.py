"""
validaciones.py
---------------
Funciones reutilizables para capturar y validar datos desde el teclado.

Todas repiten la pregunta hasta que el usuario escribe un dato válido, igual
que ValidaNumero / ValidaFecha / ValidaForanea de los ejercicios de clase,
pero ahora son genéricas y se usan en todos los módulos.

Parámetro `actual`:
    Se usa al EDITAR un registro. Muestra el valor actual entre corchetes y,
    si el usuario sólo presiona Enter, se conserva ese valor.
"""
import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation

from conexion import Cur


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------
def _leer(mensaje, actual=None):
    """Muestra el mensaje (con el valor actual si existe) y regresa el texto sin espacios."""
    sufijo = f" [{actual}]" if actual not in (None, "") else ""
    return input(f"{mensaje}{sufijo}: ").strip()


def _fecha_a_texto(valor):
    """Convierte una fecha (date, datetime o 'aaaa-mm-dd') al formato dd-mm-aaaa para mostrarla."""
    if valor is None:
        return None
    if isinstance(valor, (date, datetime)):
        return valor.strftime("%d-%m-%Y")
    try:
        return datetime.strptime(str(valor)[:10], "%Y-%m-%d").strftime("%d-%m-%Y")
    except ValueError:
        return str(valor)


def confirmar(mensaje):
    """Pregunta sí/no. Regresa True sólo si el usuario escribe 's'."""
    return input(f"{mensaje} (s/n): ").strip().lower() == "s"


# ---------------------------------------------------------------------------
# Validadores por tipo de dato
# ---------------------------------------------------------------------------
def pedir_texto(mensaje, obligatorio=True, max_len=60, actual=None):
    """Texto libre. Si es obligatorio no acepta vacío; respeta la longitud máxima de la columna."""
    while True:
        texto = _leer(mensaje, actual)
        if texto == "" and actual is not None:
            return actual
        if texto == "":
            if obligatorio:
                print("El dato es obligatorio.")
                continue
            return None
        if len(texto) > max_len:
            print(f"Máximo {max_len} caracteres.")
            continue
        return texto


def pedir_entero(mensaje, minimo=1, actual=None):
    """Número entero mayor o igual a `minimo`."""
    while True:
        texto = _leer(mensaje, actual)
        if texto == "" and actual is not None:
            return actual
        try:
            valor = int(texto)
        except ValueError:
            print("El dato debe ser un número entero.")
            continue
        if valor < minimo:
            print(f"El valor debe ser mayor o igual a {minimo}.")
            continue
        return valor


def pedir_decimal(mensaje, minimo=0.01, actual=None):
    """Número con decimales (dinero). Se redondea a 2 decimales."""
    while True:
        texto = _leer(mensaje, actual)
        if texto == "" and actual is not None:
            return actual
        try:
            valor = Decimal(texto)
        except InvalidOperation:
            print("El dato debe ser numérico (ejemplo: 45.50).")
            continue
        if not valor.is_finite() or valor < Decimal(str(minimo)):
            print(f"El valor debe ser mayor o igual a {minimo}.")
            continue
        return valor.quantize(Decimal("0.01"))


def pedir_fecha(mensaje, actual=None, hoy_por_defecto=False):
    """
    Fecha en formato dd-mm-aaaa. Regresa 'aaaa-mm-dd' (formato que entiende MySQL).
    Si hoy_por_defecto=True, presionar Enter equivale a la fecha de hoy.
    """
    while True:
        texto = _leer(mensaje + " (dd-mm-aaaa)", _fecha_a_texto(actual))
        if texto == "" and actual is not None:
            return actual
        if texto == "" and hoy_por_defecto:
            return date.today().strftime("%Y-%m-%d")
        try:
            return datetime.strptime(texto, "%d-%m-%Y").strftime("%Y-%m-%d")
        except ValueError:
            print("Ingresa una fecha válida con el formato dd-mm-aaaa.")


def pedir_opcion(mensaje, opciones, actual=None):
    """El usuario elige una opción de la lista escribiendo el texto o su número."""
    detalle = "  ".join(f"{i}) {op}" for i, op in enumerate(opciones, start=1))
    while True:
        texto = _leer(f"{mensaje}\n   {detalle}\n   Elige", actual)
        if texto == "" and actual is not None:
            return actual
        if texto.isdigit() and 1 <= int(texto) <= len(opciones):
            return opciones[int(texto) - 1]
        for op in opciones:
            if texto.lower() == op.lower():
                return op
        print("Opción inválida. Elige una de la lista.")


def pedir_booleano(mensaje, actual=None):
    """Pregunta sí/no y regresa 1 o 0 (para columnas TINYINT)."""
    mostrar = None if actual is None else ("s" if int(actual) == 1 else "n")
    while True:
        texto = _leer(f"{mensaje} (s/n)", mostrar).lower()
        if texto == "" and actual is not None:
            return int(actual)
        if texto in ("s", "n"):
            return 1 if texto == "s" else 0
        print("Escribe s o n.")


def pedir_telefono(mensaje, actual=None):
    """Teléfono de 10 dígitos (opcional)."""
    while True:
        texto = _leer(mensaje + " (10 dígitos, Enter para omitir)", actual)
        if texto == "" and actual is not None:
            return actual
        if texto == "":
            return None
        if re.fullmatch(r"\d{10}", texto):
            return texto
        print("El teléfono debe tener exactamente 10 dígitos.")


def pedir_correo(mensaje, actual=None):
    """Correo electrónico con formato básico usuario@dominio.ext (opcional)."""
    while True:
        texto = _leer(mensaje + " (Enter para omitir)", actual)
        if texto == "" and actual is not None:
            return actual
        if texto == "":
            return None
        if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", texto) and len(texto) <= 80:
            return texto
        print("Correo inválido (ejemplo: nombre@correo.com).")


def pedir_foranea(mensaje, tabla, campo_id, opcional=False, actual=None):
    """
    Pide un ID y comprueba que EXISTA en la tabla referenciada (llave foránea).
    Si opcional=True, escribir 0 regresa None (se guardará NULL).
    Es la versión genérica de ValidaForanea de los ejercicios de clase,
    pero usando consulta parametrizada.
    """
    while True:
        texto = _leer(mensaje, actual)
        if texto == "" and actual is not None:
            return actual
        if opcional and texto == "0":
            return None
        if not texto.isdigit() or int(texto) < 1:
            print("El dato debe ser un número entero positivo.")
            continue
        valor = int(texto)
        # Los nombres de tabla/campo vienen del propio programa (nunca del usuario);
        # el valor sí viaja como parámetro (%s) para evitar inyección SQL.
        Cur.execute(f"SELECT {campo_id} FROM {tabla} WHERE {campo_id} = %s", (valor,))
        if Cur.fetchone():
            return valor
        print(f"El valor {valor} no existe en la tabla {tabla}.")


# ---------------------------------------------------------------------------
# Despachador: decide qué validador usar según el "tipo" del campo
# ---------------------------------------------------------------------------
def pedir_campo(campo, actual=None):
    """
    `campo` es un diccionario de la configuración de cada entidad, por ejemplo:
        {"campo": "precio", "etiqueta": "Precio", "tipo": "decimal"}
    """
    tipo = campo["tipo"]
    et = campo["etiqueta"]

    if tipo == "texto":
        return pedir_texto(et, campo.get("obligatorio", True), campo.get("max", 60), actual)
    if tipo == "entero":
        return pedir_entero(et, campo.get("minimo", 1), actual)
    if tipo == "decimal":
        return pedir_decimal(et, campo.get("minimo", 0.01), actual)
    if tipo == "fecha":
        return pedir_fecha(et, actual)
    if tipo == "opcion":
        return pedir_opcion(et, campo["opciones"], actual)
    if tipo == "booleano":
        return pedir_booleano(et, actual)
    if tipo == "telefono":
        return pedir_telefono(et, actual)
    if tipo == "correo":
        return pedir_correo(et, actual)
    if tipo == "foranea":
        tabla, campo_id, _ = campo["ref"]
        return pedir_foranea(et, tabla, campo_id, actual=actual)
    raise ValueError(f"Tipo de campo desconocido: {tipo}")
