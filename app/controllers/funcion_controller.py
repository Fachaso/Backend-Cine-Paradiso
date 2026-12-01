from datetime import datetime, timedelta, timezone
from decimal import Decimal

from flask import current_app, jsonify, request

from app.controllers.sucursal_controller import requiere_admin, respuesta_error
from app.services import funciones_service
from app.validators.funcion_validator import (
    validar_datos_funcion,
    validar_id_funcion,
)
from mysql.connector import Error

ZONA_HORARIA_ARGENTINA = timezone(timedelta(hours=-3))


def serializar_funcion(funcion):
    funcion_serializada = {}

    for campo, valor in funcion.items():
        if campo == "fecha_hora" and isinstance(valor, datetime):
            funcion_serializada[campo] = valor.replace(
                tzinfo=ZONA_HORARIA_ARGENTINA
            ).isoformat()
        elif isinstance(valor, Decimal):
            funcion_serializada[campo] = float(valor)
        else:
            funcion_serializada[campo] = valor

    return funcion_serializada


def listar_funciones():
    parametros = request.args
    filtros_permitidos = ("id_pelicula", "id_sucursal", "fecha", "vigentes")

    for nombre in parametros:
        if nombre not in filtros_permitidos:
            return respuesta_error(
                400,
                "DATOS_INVALIDOS",
                "Se recibieron parámetros de filtrado no válidos"
            )

        if len(parametros.getlist(nombre)) != 1:
            return respuesta_error(
                400,
                "DATOS_INVALIDOS",
                "Cada filtro debe recibirse una sola vez"
            )

    id_pelicula = None
    id_sucursal = None
    fecha = None

    valor_id_pelicula = parametros.get("id_pelicula")
    if valor_id_pelicula is not None:
        try:
            id_pelicula = int(valor_id_pelicula)
            if id_pelicula <= 0 or not valor_id_pelicula.isdigit():
                return respuesta_error(
                    400,
                    "DATOS_INVALIDOS",
                    "El id de película debe ser un entero positivo"
                )
        except (TypeError, ValueError):
            return respuesta_error(
                400,
                "DATOS_INVALIDOS",
                "El id de película debe ser un entero positivo"
            )

    valor_id_sucursal = parametros.get("id_sucursal")
    if valor_id_sucursal is not None:
        try:
            id_sucursal = int(valor_id_sucursal)
            if id_sucursal <= 0 or not valor_id_sucursal.isdigit():
                return respuesta_error(
                    400,
                    "DATOS_INVALIDOS",
                    "El id de sucursal debe ser un entero positivo"
                )
        except (TypeError, ValueError):
            return respuesta_error(
                400,
                "DATOS_INVALIDOS",
                "El id de sucursal debe ser un entero positivo"
            )

    valor_fecha = parametros.get("fecha")
    if valor_fecha is not None:
        try:
            fecha_convertida = datetime.strptime(valor_fecha, "%Y-%m-%d")
            if fecha_convertida.strftime("%Y-%m-%d") != valor_fecha:
                return respuesta_error(
                    400,
                    "DATOS_INVALIDOS",
                    "La fecha debe tener formato YYYY-MM-DD válido"
                )
            fecha = valor_fecha
        except (TypeError, ValueError):
            return respuesta_error(
                400,
                "DATOS_INVALIDOS",
                "La fecha debe tener formato YYYY-MM-DD válido"
            )

    solo_vigentes = False
    valor_vigentes = parametros.get("vigentes")
    if valor_vigentes is not None:
        if valor_vigentes not in ("true", "false"):
            return respuesta_error(
                400,
                "DATOS_INVALIDOS",
                "El filtro vigentes debe ser true o false"
            )
        solo_vigentes = valor_vigentes == "true"

    try:
        funciones, error, codigo_http = funciones_service.listar_funciones(
            id_pelicula, id_sucursal, fecha, solo_vigentes
        )

        if error is not None:
            return respuesta_error(
                codigo_http,
                "ERROR_CONSULTA",
                error
            )

        funciones_serializadas = [
            serializar_funcion(funcion) for funcion in funciones
        ]

        return jsonify({
            "status": "success",
            "data": funciones_serializadas
        }), codigo_http

    except Exception:
        current_app.logger.exception(
            "Error al obtener las funciones"
        )

        return respuesta_error(
            500,
            "ERROR_INTERNO",
            "No fue posible obtener las funciones"
        )


def obtener_funcion_por_id(id_funcion):
    id_valido, mensaje = validar_id_funcion(id_funcion)
    if mensaje is not None:
        return respuesta_error(
            400,
            "DATOS_INVALIDOS",
            mensaje
        )

    try:
        funcion, error, codigo_http = funciones_service.obtener_funcion_por_id(
            id_valido
        )
        if error is not None:
            return respuesta_error(codigo_http, "FUNCION_NO_ENCONTRADA", error)
        return jsonify({
            "status": "success",
            "data": serializar_funcion(funcion)
        }), codigo_http
    except Exception:
        current_app.logger.exception("Error al obtener la función %s", id_funcion)
        return respuesta_error(500, "ERROR_INTERNO", "No fue posible obtener la función")


@requiere_admin
def eliminar_funcion(id_funcion):
    respuesta = None
    codigo_http = 200

    id_valido, mensaje = validar_id_funcion(id_funcion)

    if mensaje is not None:
        respuesta, codigo_http = respuesta_error(
            400,
            "ID_INVALIDO",
            mensaje
        )

    else:
        try:
            resultado, error, codigo_http = funciones_service.eliminar_funcion(
                id_valido
            )

            if codigo_http == 404:
                respuesta, codigo_http = respuesta_error(
                    404,
                    "FUNCION_NO_ENCONTRADA",
                    error
                )

            elif codigo_http == 409:
                respuesta, codigo_http = respuesta_error(
                    409,
                    "FUNCION_CON_ENTRADAS",
                    error
                )

            elif error is not None:
                respuesta, codigo_http = respuesta_error(
                    codigo_http,
                    "ERROR_ELIMINAR_FUNCION",
                    error
                )

            else:
                respuesta = jsonify({
                    "status": "success",
                    "data": resultado,
                    "message": "Función eliminada correctamente"
                })

        except Error as error:
            current_app.logger.exception(
                "Error de MySQL al eliminar la función %s",
                id_funcion
            )

            if error.errno == 1451:
                respuesta, codigo_http = respuesta_error(
                    409,
                    "FUNCION_CON_DEPENDENCIAS",
                    "No se puede eliminar la función porque tiene recursos asociados"
                )
            else:
                respuesta, codigo_http = respuesta_error(
                    500,
                    "ERROR_INTERNO",
                    "No fue posible eliminar la función"
                )

        except Exception:
            current_app.logger.exception(
                "Error al eliminar la función %s",
                id_funcion
            )

            respuesta, codigo_http = respuesta_error(
                500,
                "ERROR_INTERNO",
                "No fue posible eliminar la función"
            )

    return respuesta, codigo_http

def obtener_asientos_por_funcion(id_funcion):
    id_valido, mensaje = validar_id_funcion(id_funcion)
    if mensaje is not None:
        return respuesta_error(
            400,
            "DATOS_INVALIDOS",
            mensaje
        )

    try:
        asientos, error, codigo_http = funciones_service.obtener_asientos_por_funcion(
            id_valido
        )

        if error is not None:
            return respuesta_error(
                codigo_http,
                "FUNCION_NO_ENCONTRADA" if codigo_http == 404 else "ERROR_CONSULTA",
                error
            )

        return jsonify({
            "status": "success",
            "data": asientos
        }), codigo_http

    except Exception:
        current_app.logger.exception(
            "Error al consultar disponibilidad de asientos de la función %s",
            id_funcion
        )

        return respuesta_error(
            500,
            "ERROR_INTERNO",
            "No fue posible consultar la disponibilidad de asientos"
        )


@requiere_admin
def crear_funcion():
    datos_funcion, mensaje = validar_datos_funcion(
        request.get_json(silent=True)
    )

    if mensaje is not None:
        return respuesta_error(
            400,
            "DATOS_INVALIDOS",
            mensaje
        )

    try:
        funcion, error, codigo_http = funciones_service.crear_funcion(
            datos_funcion
        )

        if error == "La película no existe":
            return respuesta_error(
                404,
                "PELICULA_NO_ENCONTRADA",
                error
            )

        if error == "La sala no existe":
            return respuesta_error(
                404,
                "SALA_NO_ENCONTRADA",
                error
            )

        if codigo_http == 409:
            return respuesta_error(
                409,
                "SUPERPOSICION_HORARIA",
                error
            )

        if error is not None:
            return respuesta_error(
                codigo_http,
                "ERROR_CREAR_FUNCION",
                error
            )

        return jsonify({
            "status": "success",
            "data": serializar_funcion(funcion)
        }), codigo_http

    except Exception:
        current_app.logger.exception(
            "Error al crear la función"
        )

        return respuesta_error(
            500,
            "ERROR_INTERNO",
            "No fue posible crear la función"
        )
