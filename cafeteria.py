import os
from datetime import timedelta

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import mysql.connector as mc
import pandas as pd
from tabulate import tabulate

from conexion import Con, Cur, engine
from validaciones import (
    confirmar, pedir_campo, pedir_entero, pedir_fecha,
    pedir_foranea, pedir_opcion, pedir_texto,
)

# ===========================================================================
# 1. CONFIGURACIÓN Y UTILIDADES GENERALES
# ===========================================================================
NOMBRE_NEGOCIO = "CHIIKA-FFE"

METODOS_PAGO = ["Efectivo", "Tarjeta", "Transferencia"]
PRECIO_MIN_ESPECIAL = 35      # filtros de la "Tabla resumen especial" (opción 12)
PRECIO_MAX_ESPECIAL = 70

# Carpeta donde se guardan las gráficas (junto a este archivo)
CARPETA_GRAFICAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "graficas")

# Paleta café para las gráficas
COLOR_PRINCIPAL = "#6F4E37"
COLOR_SECUNDARIO = "#C8A27A"
PALETA = ["#6F4E37", "#A0724A", "#C8A27A", "#E3C9A3", "#8C9A6B", "#D9822B"]


def mostrar_tabla(registros, titulos, vacio="No hay registros para mostrar."):
    """Imprime una lista de tuplas como tabla con formato (tabulate)."""
    if not registros:
        print(vacio)
        return
    print()
    print(tabulate(registros, headers=titulos, tablefmt="grid", floatfmt=".2f"))
    print()


def mostrar_catalogo(tabla, campo_id, campo_desc, titulo):
    """Muestra una lista corta 'ID - descripción' para que el usuario sepa qué ID escribir."""
    Cur.execute(f"SELECT {campo_id}, {campo_desc} FROM {tabla} ORDER BY {campo_id}")
    filas = Cur.fetchall()
    print(f"\n{titulo}:")
    print("   " + " | ".join(f"{i}-{d}" for i, d in filas))


def guardar_y_mostrar_grafica(nombre_archivo):
    """Guarda la figura actual como PNG y luego la muestra en pantalla."""
    plt.tight_layout()
    os.makedirs(CARPETA_GRAFICAS, exist_ok=True)
    ruta = os.path.join(CARPETA_GRAFICAS, nombre_archivo)
    plt.savefig(ruta, dpi=150)
    print(f"Gráfica guardada en: {ruta}")
    plt.show()


def obtener_dataframe(sql):
    """Ejecuta un SELECT con SQLAlchemy y regresa un DataFrame de pandas."""
    return pd.read_sql(sql, engine)



ENTIDADES = {
    "productos": {
        "titulo": "Productos",
        "tabla": "tbl_productos",
        "pk": "id_producto",
        "campos": [
            {"campo": "nombre", "etiqueta": "Nombre", "tipo": "texto", "max": 60},
            {"campo": "id_categoria", "etiqueta": "ID de categoría", "tipo": "foranea",
             "ref": ("tbl_categorias", "id_categoria", "categoria")},
            {"campo": "id_proveedor", "etiqueta": "ID de proveedor", "tipo": "foranea",
             "ref": ("tbl_proveedores", "id_proveedor", "proveedor")},
            {"campo": "precio", "etiqueta": "Precio", "tipo": "decimal"},
            {"campo": "stock", "etiqueta": "Stock (existencias)", "tipo": "entero", "minimo": 0},
            {"campo": "stock_minimo", "etiqueta": "Stock mínimo", "tipo": "entero", "minimo": 0},
            {"campo": "activo", "etiqueta": "¿Producto activo?", "tipo": "booleano"},
        ],
        "sql_consulta": """
            SELECT p.id_producto, p.nombre, c.categoria, pr.proveedor,
                   p.precio, p.stock, p.stock_minimo,
                   CASE WHEN p.activo = 1 THEN 'Sí' ELSE 'No' END AS activo
            FROM tbl_productos p
            INNER JOIN tbl_categorias c  ON p.id_categoria = c.id_categoria
            INNER JOIN tbl_proveedores pr ON p.id_proveedor = pr.id_proveedor""",
        "where_id": "p.id_producto",
        "orden": "p.id_producto",
        "titulos": ["ID", "Producto", "Categoría", "Proveedor", "Precio", "Stock", "Mínimo", "Activo"],
    },
    "clientes": {
        "titulo": "Clientes",
        "tabla": "tbl_clientes",
        "pk": "id_cliente",
        "campos": [
            {"campo": "nombre", "etiqueta": "Nombre", "tipo": "texto", "max": 40},
            {"campo": "a_paterno", "etiqueta": "Apellido paterno", "tipo": "texto", "max": 40},
            {"campo": "telefono", "etiqueta": "Teléfono", "tipo": "telefono"},
            {"campo": "email", "etiqueta": "Correo electrónico", "tipo": "correo"},
        ],
        "sql_consulta": """
            SELECT id_cliente, nombre, a_paterno, telefono, email, fecha_registro
            FROM tbl_clientes""",
        "where_id": "id_cliente",
        "orden": "id_cliente",
        "titulos": ["ID", "Nombre", "Apellido", "Teléfono", "Correo", "Fecha de registro"],
    },
    "empleados": {
        "titulo": "Empleados",
        "tabla": "tbl_empleados",
        "pk": "id_empleado",
        "campos": [
            {"campo": "nombre", "etiqueta": "Nombre", "tipo": "texto", "max": 40},
            {"campo": "a_paterno", "etiqueta": "Apellido paterno", "tipo": "texto", "max": 40},
            {"campo": "puesto", "etiqueta": "Puesto", "tipo": "opcion",
             "opciones": ["Barista", "Cajero", "Cocinero", "Gerente"]},
            {"campo": "turno", "etiqueta": "Turno", "tipo": "opcion",
             "opciones": ["Matutino", "Vespertino"]},
            {"campo": "fecha_contratacion", "etiqueta": "Fecha de contratación", "tipo": "fecha"},
        ],
        "sql_consulta": """
            SELECT id_empleado, nombre, a_paterno, puesto, turno, fecha_contratacion
            FROM tbl_empleados""",
        "where_id": "id_empleado",
        "orden": "id_empleado",
        "titulos": ["ID", "Nombre", "Apellido", "Puesto", "Turno", "Contratación"],
    },
    "categorias": {
        "titulo": "Categorías",
        "tabla": "tbl_categorias",
        "pk": "id_categoria",
        "campos": [
            {"campo": "categoria", "etiqueta": "Nombre de la categoría", "tipo": "texto", "max": 40},
            {"campo": "descripcion", "etiqueta": "Descripción", "tipo": "texto",
             "obligatorio": False, "max": 100},
        ],
        "sql_consulta": "SELECT id_categoria, categoria, descripcion FROM tbl_categorias",
        "where_id": "id_categoria",
        "orden": "categoria",
        "titulos": ["ID", "Categoría", "Descripción"],
    },
    "proveedores": {
        "titulo": "Proveedores",
        "tabla": "tbl_proveedores",
        "pk": "id_proveedor",
        "campos": [
            {"campo": "proveedor", "etiqueta": "Nombre del proveedor", "tipo": "texto"},
            {"campo": "contacto", "etiqueta": "Persona de contacto", "tipo": "texto", "obligatorio": False},
            {"campo": "telefono", "etiqueta": "Teléfono", "tipo": "telefono"},
            {"campo": "email", "etiqueta": "Correo electrónico", "tipo": "correo"},
        ],
        "sql_consulta": "SELECT id_proveedor, proveedor, contacto, telefono, email FROM tbl_proveedores",
        "where_id": "id_proveedor",
        "orden": "proveedor",
        "titulos": ["ID", "Proveedor", "Contacto", "Teléfono", "Correo"],
    },
}


def crud_registrar(ent):
    """INSERT: pide cada campo (validado) y arma el INSERT con los campos de la configuración."""
    print(f".::Registro de {ent['titulo']}::.")
    while True:
        valores = []
        for campo in ent["campos"]:
            if campo["tipo"] == "foranea":
                tabla, campo_id, campo_desc = campo["ref"]
                mostrar_catalogo(tabla, campo_id, campo_desc, f"Opciones de {campo['etiqueta']}")
            valores.append(pedir_campo(campo))

        nombres = ", ".join(c["campo"] for c in ent["campos"])
        marcas = ", ".join(["%s"] * len(ent["campos"]))
        sql = f"INSERT INTO {ent['tabla']} ({nombres}) VALUES ({marcas})"
        try:
            Cur.execute(sql, tuple(valores))
            Con.commit()
            print(f"¡Registro guardado correctamente! (ID {Cur.lastrowid})")
        except mc.Error as error:
            Con.rollback()
            print("No se pudo guardar el registro:", error)

        if not confirmar("¿Otro registro?"):
            break


def crud_editar(ent):
    """UPDATE: busca el registro por ID, muestra los valores actuales y pide los nuevos."""
    print(f".::Editar {ent['titulo']}::.")
    id_reg = pedir_entero("ID del registro a editar", 1)

    columnas = ", ".join(c["campo"] for c in ent["campos"])
    Cur.execute(f"SELECT {columnas} FROM {ent['tabla']} WHERE {ent['pk']} = %s", (id_reg,))
    actual = Cur.fetchone()
    if not actual:
        print("No existe un registro con ese ID.")
        return

    print("Registro encontrado. Presiona Enter para conservar el valor actual.")
    nuevos = []
    for campo, valor_actual in zip(ent["campos"], actual):
        if campo["tipo"] == "foranea":
            tabla, campo_id, campo_desc = campo["ref"]
            mostrar_catalogo(tabla, campo_id, campo_desc, f"Opciones de {campo['etiqueta']}")
        nuevos.append(pedir_campo(campo, valor_actual))

    asignaciones = ", ".join(f"{c['campo']} = %s" for c in ent["campos"])
    sql = f"UPDATE {ent['tabla']} SET {asignaciones} WHERE {ent['pk']} = %s"
    try:
        Cur.execute(sql, tuple(nuevos) + (id_reg,))
        Con.commit()
        print("¡Registro actualizado correctamente!")
    except mc.Error as error:
        Con.rollback()
        print("No se pudo actualizar el registro:", error)


def crud_consultar(ent):
    """SELECT: ver todos los registros o buscar uno por ID."""
    print(f".::Consultar {ent['titulo']}::.")
    print("(1) Ver todos")
    print("(2) Buscar por ID")
    op = input("Opción: ").strip()

    if op == "1":
        Cur.execute(f"{ent['sql_consulta']} ORDER BY {ent['orden']}")
    elif op == "2":
        id_reg = pedir_entero("ID a buscar", 1)
        Cur.execute(f"{ent['sql_consulta']} WHERE {ent['where_id']} = %s", (id_reg,))
    else:
        print("Opción inválida.")
        return
    mostrar_tabla(Cur.fetchall(), ent["titulos"], "No se encontraron registros.")


def crud_eliminar(ent):
    """DELETE: pide confirmación y respeta las llaves foráneas (no borra si hay ventas relacionadas)."""
    print(f".::Eliminar {ent['titulo']}::.")
    id_reg = pedir_entero("ID del registro a eliminar", 1)

    Cur.execute(f"SELECT * FROM {ent['tabla']} WHERE {ent['pk']} = %s", (id_reg,))
    if not Cur.fetchone():
        print("No existe un registro con ese ID.")
        return

    if not confirmar("¿Seguro que deseas eliminarlo?"):
        print("Operación cancelada.")
        return
    try:
        Cur.execute(f"DELETE FROM {ent['tabla']} WHERE {ent['pk']} = %s", (id_reg,))
        Con.commit()
        print("Registro eliminado.")
    except mc.Error:
        # Error de integridad: otra tabla (ventas, productos...) depende de este registro
        Con.rollback()
        print("No se puede eliminar: el registro está relacionado con otros datos")
        print("(por ejemplo, un producto que ya se vendió o una categoría con productos).")


def menu_crud(clave):
    """Submenú Registrar / Editar / Consultar / Eliminar para la entidad indicada."""
    ent = ENTIDADES[clave]
    while True:
        print()
        print(f"---Control de {ent['titulo']}---")
        print("(1) Registrar")
        print("(2) Editar")
        print("(3) Consultar")
        print("(4) Eliminar")
        print("(0) Regresar a Inicio")
        op = input("Escribe la opción deseada: ").strip()

        if op == "0":
            break
        elif op == "1":
            crud_registrar(ent)
        elif op == "2":
            crud_editar(ent)
        elif op == "3":
            crud_consultar(ent)
        elif op == "4":
            crud_eliminar(ent)
        else:
            print("Opción inválida.")


# ===========================================================================
# 3. MÓDULO DE VENTAS
# ===========================================================================
def imprimir_ticket(id_venta):
    """Muestra el ticket de una venta: encabezado (con JOIN) + detalle de productos."""
    Cur.execute("""
        SELECT v.id_venta, v.fecha,
               CONCAT(e.nombre, ' ', e.a_paterno) AS atendio,
               COALESCE(CONCAT(c.nombre, ' ', c.a_paterno), 'Público en general') AS cliente,
               v.metodo_pago, v.total
        FROM tbl_ventas v
        INNER JOIN tbl_empleados e ON v.id_empleado = e.id_empleado
        LEFT JOIN  tbl_clientes  c ON v.id_cliente  = c.id_cliente
        WHERE v.id_venta = %s""", (id_venta,))
    venta = Cur.fetchone()
    if not venta:
        print("No existe una venta con ese folio.")
        return

    Cur.execute("""
        SELECT p.nombre, d.cantidad, d.precio_unitario, d.subtotal
        FROM tbl_detalle_venta d
        INNER JOIN tbl_productos p ON d.id_producto = p.id_producto
        WHERE d.id_venta = %s
        ORDER BY p.nombre""", (id_venta,))
    detalle = Cur.fetchall()

    print()
    print("=" * 46)
    print(f"{NOMBRE_NEGOCIO:^46}")
    print("=" * 46)
    print(f"Folio:   {venta[0]}")
    print(f"Fecha:   {venta[1]}")
    print(f"Atendió: {venta[2]}")
    print(f"Cliente: {venta[3]}")
    print(f"Pago:    {venta[4]}")
    print(tabulate(detalle, headers=["Producto", "Cant.", "Precio", "Subtotal"],
                   tablefmt="simple", floatfmt=".2f"))
    print("-" * 46)
    print(f"{'TOTAL:':>36} ${float(venta[5]):,.2f}")
    print("=" * 46)


def registrar_venta():
    """
    Registra una venta completa:
      1. Captura empleado, cliente (opcional) y método de pago.
      2. Arma un carrito validando existencias.
      3. Guarda encabezado + detalle + descuento de stock dentro de UNA TRANSACCIÓN:
         si algo falla, se hace rollback y no queda nada a medias.
    """
    print(".::Registro de Venta::.")

    mostrar_catalogo("tbl_empleados", "id_empleado", "nombre", "Empleados")
    id_empleado = pedir_foranea("ID del empleado que atiende", "tbl_empleados", "id_empleado")
    id_cliente = pedir_foranea("ID del cliente (0 = público en general)", "tbl_clientes",
                               "id_cliente", opcional=True)
    metodo = pedir_opcion("Método de pago", METODOS_PAGO)

    # Catálogo de productos disponibles para vender
    Cur.execute("""
        SELECT p.id_producto, p.nombre, c.categoria, p.precio, p.stock
        FROM tbl_productos p
        INNER JOIN tbl_categorias c ON p.id_categoria = c.id_categoria
        WHERE p.activo = 1 AND p.stock > 0
        ORDER BY p.id_producto""")
    mostrar_tabla(Cur.fetchall(), ["ID", "Producto", "Categoría", "Precio", "Stock"])

    carrito = {}   # id_producto -> [nombre, precio, cantidad]
    print("Agrega productos al carrito. Escribe 0 en el ID para terminar.")
    while True:
        id_prod = pedir_entero("ID del producto (0 = terminar)", 0)
        if id_prod == 0:
            break

        Cur.execute("SELECT nombre, precio, stock FROM tbl_productos "
                    "WHERE id_producto = %s AND activo = 1", (id_prod,))
        prod = Cur.fetchone()
        if not prod:
            print("Ese producto no existe o está inactivo.")
            continue

        nombre, precio, stock = prod
        ya_en_carrito = carrito[id_prod][2] if id_prod in carrito else 0
        cantidad = pedir_entero(f"Cantidad de '{nombre}' (disponibles: {stock - ya_en_carrito})", 1)
        if cantidad + ya_en_carrito > stock:
            print("Stock insuficiente para esa cantidad.")
            continue

        if id_prod in carrito:
            carrito[id_prod][2] += cantidad
        else:
            carrito[id_prod] = [nombre, precio, cantidad]

        # Mostrar el carrito acumulado
        filas = [(n, c, p, p * c) for n, p, c in carrito.values()]
        mostrar_tabla(filas, ["Producto", "Cant.", "Precio", "Subtotal"])

    if not carrito:
        print("Venta cancelada: no se agregaron productos.")
        return

    total = sum(p * c for _, p, c in carrito.values())
    print(f"TOTAL A PAGAR: ${float(total):,.2f}")
    if not confirmar("¿Confirmar la venta?"):
        print("Venta cancelada.")
        return

    try:
        Con.start_transaction()
        Cur.execute("""
            INSERT INTO tbl_ventas (fecha, id_cliente, id_empleado, metodo_pago, total)
            VALUES (NOW(), %s, %s, %s, %s)""", (id_cliente, id_empleado, metodo, total))
        id_venta = Cur.lastrowid

        for id_prod, (nombre, precio, cantidad) in carrito.items():
            Cur.execute("""
                INSERT INTO tbl_detalle_venta
                    (id_venta, id_producto, cantidad, precio_unitario, subtotal)
                VALUES (%s, %s, %s, %s, %s)""",
                        (id_venta, id_prod, cantidad, precio, precio * cantidad))
            # Descuenta inventario; la condición stock >= cantidad evita stock negativo
            Cur.execute("""
                UPDATE tbl_productos SET stock = stock - %s
                WHERE id_producto = %s AND stock >= %s""", (cantidad, id_prod, cantidad))
            if Cur.rowcount == 0:
                raise ValueError(f"Stock insuficiente de '{nombre}'.")

        Con.commit()
        print(f"¡Venta registrada correctamente! Folio {id_venta}")
        imprimir_ticket(id_venta)
    except (mc.Error, ValueError) as error:
        Con.rollback()
        print("No se pudo registrar la venta, no se guardó ningún cambio:", error)


def consultar_ventas_por_fecha():
    """Lista las ventas de un día y calcula cantidad de ventas, total y ticket promedio."""
    print(".::Ventas por Fecha::.")
    fecha = pedir_fecha("Fecha a consultar (Enter = hoy)", hoy_por_defecto=True)

    Cur.execute("""
        SELECT v.id_venta, TIME(v.fecha) AS hora,
               COALESCE(CONCAT(c.nombre, ' ', c.a_paterno), 'Público en general') AS cliente,
               CONCAT(e.nombre, ' ', e.a_paterno) AS atendio,
               v.metodo_pago, v.total
        FROM tbl_ventas v
        INNER JOIN tbl_empleados e ON v.id_empleado = e.id_empleado
        LEFT JOIN  tbl_clientes  c ON v.id_cliente  = c.id_cliente
        WHERE DATE(v.fecha) = %s
        ORDER BY v.fecha""", (fecha,))
    registros = Cur.fetchall()
    mostrar_tabla(registros, ["Folio", "Hora", "Cliente", "Atendió", "Pago", "Total"],
                  f"No hay ventas registradas el {fecha}.")

    if registros:
        # Funciones de agregación: COUNT, SUM y AVG
        Cur.execute("""
            SELECT COUNT(*), SUM(total), ROUND(AVG(total), 2)
            FROM tbl_ventas WHERE DATE(fecha) = %s""", (fecha,))
        n, suma, promedio = Cur.fetchone()
        print(f"Ventas del día: {n}   |   Total vendido: ${float(suma):,.2f}   |   "
              f"Ticket promedio: ${float(promedio):,.2f}")


def consultar_ticket():
    """Busca una venta por folio y reimprime su ticket."""
    print(".::Detalle de Venta (Ticket)::.")
    folio = pedir_entero("Folio de la venta", 1)
    imprimir_ticket(folio)


# ===========================================================================
# 4. CONSULTAS SQL
# ===========================================================================
def productos_por_categoria():
    """GROUP BY con LEFT JOIN: cantidad de productos, existencias y precio promedio por categoría."""
    print(".::Productos por Categoría::.")
    Cur.execute("""
        SELECT c.id_categoria, c.categoria,
               COUNT(p.id_producto)           AS productos,
               COALESCE(SUM(p.stock), 0)      AS existencias,
               COALESCE(ROUND(AVG(p.precio), 2), 0) AS precio_promedio
        FROM tbl_categorias c
        LEFT JOIN tbl_productos p ON c.id_categoria = p.id_categoria
        GROUP BY c.id_categoria, c.categoria
        ORDER BY c.categoria""")
    mostrar_tabla(Cur.fetchall(), ["ID", "Categoría", "Productos", "Existencias", "Precio promedio"])

    # Detalle opcional de una categoría
    if confirmar("¿Ver los productos de una categoría?"):
        id_cat = pedir_foranea("ID de la categoría", "tbl_categorias", "id_categoria")
        Cur.execute("""
            SELECT id_producto, nombre, precio, stock
            FROM tbl_productos WHERE id_categoria = %s ORDER BY nombre""", (id_cat,))
        mostrar_tabla(Cur.fetchall(), ["ID", "Producto", "Precio", "Stock"])


def alerta_inventario():
    """Productos activos cuyo stock es menor o igual al mínimo (hay que reabastecer)."""
    print(".::Alerta de Inventario (Stock Bajo)::.")
    Cur.execute("""
        SELECT p.id_producto, p.nombre, pr.proveedor, pr.telefono,
               p.stock, p.stock_minimo, (p.stock_minimo - p.stock) AS faltante
        FROM tbl_productos p
        INNER JOIN tbl_proveedores pr ON p.id_proveedor = pr.id_proveedor
        WHERE p.activo = 1 AND p.stock <= p.stock_minimo
        ORDER BY faltante DESC, p.nombre""")
    mostrar_tabla(Cur.fetchall(),
                  ["ID", "Producto", "Proveedor", "Teléfono", "Stock", "Mínimo", "Faltante"],
                  "Todos los productos tienen existencias suficientes.")


def ventas_por_empleado():
    """Número de ventas, total vendido y ticket promedio de cada empleado."""
    print(".::Ventas por Empleado::.")
    Cur.execute("""
        SELECT e.id_empleado, CONCAT(e.nombre, ' ', e.a_paterno) AS empleado, e.puesto,
               COUNT(v.id_venta)                    AS ventas,
               COALESCE(SUM(v.total), 0)            AS total_vendido,
               COALESCE(ROUND(AVG(v.total), 2), 0)  AS ticket_promedio
        FROM tbl_empleados e
        LEFT JOIN tbl_ventas v ON e.id_empleado = v.id_empleado
        GROUP BY e.id_empleado, e.nombre, e.a_paterno, e.puesto
        ORDER BY total_vendido DESC""")
    mostrar_tabla(Cur.fetchall(),
                  ["ID", "Empleado", "Puesto", "Ventas", "Total vendido", "Ticket promedio"])


def tabla_resumen_especial():
    """
    Tabla especial con varios filtros combinados (equivalente a la opción 13 del ejercicio de
    la universidad). Filtros:
        * categoría capturada por el usuario (se valida que exista)
        * productos activos
        * precio entre PRECIO_MIN_ESPECIAL y PRECIO_MAX_ESPECIAL
        * con al menos una unidad vendida (HAVING)
    """
    print(".::Tabla Resumen Especial::.")
    categoria = pedir_texto("Ingrese el nombre de la categoría (ej. Panadería)")

    Cur.execute("SELECT id_categoria FROM tbl_categorias WHERE categoria = %s", (categoria,))
    if Cur.fetchone() is None:
        print("No se encontró la categoría solicitada.")
        return

    Cur.execute("""
        SELECT p.id_producto, p.nombre, c.categoria, p.precio,
               SUM(d.cantidad) AS unidades_vendidas,
               SUM(d.subtotal) AS ingreso
        FROM tbl_productos p
        INNER JOIN tbl_categorias c     ON p.id_categoria = c.id_categoria
        INNER JOIN tbl_detalle_venta d  ON p.id_producto  = d.id_producto
        WHERE c.categoria = %s
          AND p.activo = 1
          AND p.precio BETWEEN %s AND %s
        GROUP BY p.id_producto, p.nombre, c.categoria, p.precio
        HAVING SUM(d.cantidad) > 0
        ORDER BY ingreso DESC""", (categoria, PRECIO_MIN_ESPECIAL, PRECIO_MAX_ESPECIAL))
    registros = Cur.fetchall()
    mostrar_tabla(registros,
                  ["ID", "Producto", "Categoría", "Precio", "Unidades vendidas", "Ingreso"],
                  "La categoría existe, pero no hay productos que cumplan los filtros "
                  f"(precio ${PRECIO_MIN_ESPECIAL}-${PRECIO_MAX_ESPECIAL}).")


# ===========================================================================
# 5. ANÁLISIS DE DATOS CON PANDAS + GRÁFICAS
# ===========================================================================
def analisis_top_productos():
    """Top de productos más vendidos y clasificación de rotación (Alta / Baja)."""
    print(".::Productos Más Vendidos y Rotación::.")

    df = obtener_dataframe("""
        SELECT p.nombre AS producto, c.categoria,
               SUM(d.cantidad) AS unidades, SUM(d.subtotal) AS ingreso
        FROM tbl_detalle_venta d
        INNER JOIN tbl_productos p  ON d.id_producto  = p.id_producto
        INNER JOIN tbl_categorias c ON p.id_categoria = c.id_categoria
        GROUP BY p.id_producto, p.nombre, c.categoria""")
    if df.empty:
        print("Aún no hay ventas registradas.")
        return

    # MySQL regresa SUM() como Decimal; se convierte a número para poder operar.
    df["unidades"] = pd.to_numeric(df["unidades"])
    df["ingreso"] = pd.to_numeric(df["ingreso"])
    df = df.sort_values("unidades", ascending=False).reset_index(drop=True)

    # Clasificación: rotación Alta si vende igual o más que la mediana (misma idea que Aprobado/Reprobado)
    mediana = df["unidades"].median()
    df["rotacion"] = df["unidades"].apply(lambda u: "Alta" if u >= mediana else "Baja")
    frecuencias = df["rotacion"].value_counts().reindex(["Alta", "Baja"], fill_value=0)

    print(f"\nTop 10 productos por unidades vendidas (mediana = {mediana:.0f} unidades):")
    top10 = df.head(10)
    print(tabulate(top10, headers=["#", "Producto", "Categoría", "Unidades", "Ingreso", "Rotación"],
                   tablefmt="fancy_grid", floatfmt=".2f", showindex=range(1, len(top10) + 1)))
    print("\nTabla de frecuencias: productos por rotación")
    print(frecuencias.to_string())
    print(f"\nProducto estrella: {df.loc[0, 'producto']} ({int(df.loc[0, 'unidades'])} unidades)")

    # Gráfica: barras horizontales del Top 10 + barras de la rotación
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.8), gridspec_kw={"width_ratios": [2.2, 1]})
    top = df.head(10).iloc[::-1]
    ax1.barh(top["producto"], top["unidades"], color=COLOR_PRINCIPAL)
    ax1.set_title("Top 10 productos más vendidos")
    ax1.set_xlabel("Unidades vendidas")
    for y, v in enumerate(top["unidades"]):
        ax1.text(v + 0.5, y, int(v), va="center", fontsize=8)
    ax2.bar(frecuencias.index, frecuencias.values, color=[COLOR_PRINCIPAL, COLOR_SECUNDARIO])
    ax2.set_title("Productos por rotación")
    ax2.set_ylabel("Cantidad de productos")
    for x, v in enumerate(frecuencias.values):
        ax2.text(x, v + 0.2, int(v), ha="center")
    guardar_y_mostrar_grafica("top_productos.png")


def analisis_ingresos_categoria():
    """Ingresos por categoría: se agrupa en pandas y se grafica con una gráfica de pastel."""
    print(".::Ingresos por Categoría::.")

    # Se traen las líneas de detalle y pandas hace el agrupamiento (groupby)
    df = obtener_dataframe("""
        SELECT c.categoria, d.cantidad, d.subtotal
        FROM tbl_detalle_venta d
        INNER JOIN tbl_productos p  ON d.id_producto  = p.id_producto
        INNER JOIN tbl_categorias c ON p.id_categoria = c.id_categoria""")
    if df.empty:
        print("Aún no hay ventas registradas.")
        return
    df["cantidad"] = pd.to_numeric(df["cantidad"])
    df["subtotal"] = pd.to_numeric(df["subtotal"])

    resumen = df.groupby("categoria").agg(unidades=("cantidad", "sum"),
                                          ingreso=("subtotal", "sum")).reset_index()
    resumen["porcentaje"] = (resumen["ingreso"] / resumen["ingreso"].sum() * 100).round(1)
    resumen = resumen.sort_values("ingreso", ascending=False)

    print()
    print(tabulate(resumen, headers=["#", "Categoría", "Unidades", "Ingreso", "% del total"],
                   tablefmt="fancy_grid", floatfmt=".2f", showindex=range(1, len(resumen) + 1)))
    print(f"\nIngreso total por productos vendidos: ${resumen['ingreso'].sum():,.2f}")

    plt.figure(figsize=(7, 5.2))
    plt.pie(resumen["ingreso"], labels=resumen["categoria"], autopct="%1.1f%%",
            colors=PALETA, startangle=90, wedgeprops={"edgecolor": "white"})
    plt.title("Ingresos por categoría")
    guardar_y_mostrar_grafica("ingresos_categoria.png")


def analisis_ventas_por_dia():
    """Tendencia diaria de ventas (con promedio móvil de 7 días) y horas pico."""
    print(".::Ventas por Día::.")
    dias = pedir_entero("¿Cuántos días recientes analizar? (ej. 30)", 1)

    df = obtener_dataframe("SELECT fecha, total FROM tbl_ventas")
    if df.empty:
        print("Aún no hay ventas registradas.")
        return
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["total"] = pd.to_numeric(df["total"])

    # Se cuentan los días hacia atrás desde la última venta registrada
    limite = df["fecha"].max().normalize() - timedelta(days=dias - 1)
    df = df[df["fecha"] >= limite]

    # resample("D") crea una fila por cada día (aunque no haya ventas -> 0)
    serie = df.set_index("fecha")["total"].resample("D").sum()
    tickets = df.set_index("fecha")["total"].resample("D").count()
    promedio_movil = serie.rolling(window=7, min_periods=1).mean()
    por_hora = df.groupby(df["fecha"].dt.hour)["total"].agg(["count", "sum"])

    print(f"\nPeriodo analizado: {serie.index.min():%d-%m-%Y} a {serie.index.max():%d-%m-%Y}")
    print(f"Total vendido:        ${serie.sum():,.2f}")
    print(f"Ventas (tickets):     {int(tickets.sum())}")
    print(f"Promedio diario:      ${serie.mean():,.2f}")
    print(f"Mejor día:            {serie.idxmax():%d-%m-%Y} (${serie.max():,.2f})")
    print(f"Hora con más ventas:  {int(por_hora['count'].idxmax())}:00 h "
          f"({int(por_hora['count'].max())} ventas)")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5), gridspec_kw={"width_ratios": [2.2, 1]})
    ax1.plot(serie.index, serie.values, color=COLOR_SECUNDARIO, marker="o", markersize=3,
             linewidth=1, label="Venta diaria")
    ax1.plot(promedio_movil.index, promedio_movil.values, color=COLOR_PRINCIPAL, linewidth=2.5,
             label="Promedio móvil 7 días")
    ax1.set_title("Ventas por día")
    ax1.set_ylabel("Pesos ($)")
    ax1.legend()
    ax1.tick_params(axis="x", rotation=30)
    ax2.bar(por_hora.index, por_hora["count"], color=COLOR_PRINCIPAL)
    ax2.set_title("Ventas por hora del día")
    ax2.set_xlabel("Hora")
    ax2.set_ylabel("Número de ventas")
    ax2.xaxis.set_major_locator(MaxNLocator(integer=True))   # horas enteras en el eje X
    guardar_y_mostrar_grafica("ventas_por_dia.png")


def analisis_metodos_pago():
    """Tabla de frecuencias y gráficas de los métodos de pago."""
    print(".::Ventas por Método de Pago::.")
    df = obtener_dataframe("SELECT metodo_pago, total FROM tbl_ventas")
    if df.empty:
        print("Aún no hay ventas registradas.")
        return
    df["total"] = pd.to_numeric(df["total"])

    resumen = df.groupby("metodo_pago")["total"].agg(ventas="count", ingreso="sum")
    resumen = resumen.reindex(METODOS_PAGO, fill_value=0)       # mantiene los tres métodos
    resumen["% de ventas"] = (resumen["ventas"] / resumen["ventas"].sum() * 100).round(1)

    print("\nTABLA DE MÉTODOS DE PAGO")
    print(tabulate(resumen.reset_index(), headers=["Método", "Ventas", "Ingreso", "% de ventas"],
                   tablefmt="fancy_grid", showindex=False, floatfmt=".2f"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 4.2))
    ax1.bar(resumen.index, resumen["ventas"], color=PALETA[:3])
    ax1.set_title("Cantidad de ventas")
    ax1.set_ylabel("Ventas")
    ax2.bar(resumen.index, resumen["ingreso"], color=PALETA[:3])
    ax2.set_title("Ingreso por método de pago")
    ax2.set_ylabel("Pesos ($)")
    for ax in (ax1, ax2):
        ax.tick_params(axis="x", rotation=0)
    guardar_y_mostrar_grafica("metodos_pago.png")


# ===========================================================================
# MENÚ PRINCIPAL
# ===========================================================================
def mostrar_menu():
    print()
    print("---------------------------------------")
    print(f"        {NOMBRE_NEGOCIO}  -  Sistema de Gestión")
    print("---------------------------------------")
    print("-----INICIO-----")
    print("(1)  Control de Productos")
    print("(2)  Control de Clientes")
    print("(3)  Control de Empleados")
    print("(4)  Control de Categorías")
    print("(5)  Control de Proveedores")
    print("(6)  Registrar Venta")
    print("(7)  Consultar Ventas por Fecha")
    print("(8)  Consultar Ticket de una Venta")
    print("(9)  Consulta Productos por Categoría")
    print("(10) Alerta de Inventario (Stock Bajo)")
    print("(11) Consulta Ventas por Empleado")
    print("(12) Tabla Resumen Especial")
    print("(13) Análisis: Productos Más Vendidos y Rotación (gráfica)")
    print("(14) Análisis: Ingresos por Categoría (gráfica)")
    print("(15) Análisis: Ventas por Día (gráfica)")
    print("(16) Análisis: Métodos de Pago (gráfica)")
    print("(0)  SALIR")


# Diccionario opción -> función (evita una cadena larga de if/elif)
ACCIONES = {
    "1": lambda: menu_crud("productos"),
    "2": lambda: menu_crud("clientes"),
    "3": lambda: menu_crud("empleados"),
    "4": lambda: menu_crud("categorias"),
    "5": lambda: menu_crud("proveedores"),
    "6": registrar_venta,
    "7": consultar_ventas_por_fecha,
    "8": consultar_ticket,
    "9": productos_por_categoria,
    "10": alerta_inventario,
    "11": ventas_por_empleado,
    "12": tabla_resumen_especial,
    "13": analisis_top_productos,
    "14": analisis_ingresos_categoria,
    "15": analisis_ventas_por_dia,
    "16": analisis_metodos_pago,
}


def main():
    while True:
        mostrar_menu()
        opcion = input("Opción deseada: ").strip()

        if opcion == "0":
            break
        accion = ACCIONES.get(opcion)
        if accion is None:
            print("Opción Inválida.")
            continue
        try:
            accion()
        except mc.Error as error:
            # Cualquier error de base de datos no esperado se informa sin cerrar el programa
            print("Error de base de datos:", error)

    print("Programa terminado.")
    Cur.close()
    Con.close()


if __name__ == "__main__":
    main()
