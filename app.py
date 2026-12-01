import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

app = Flask(__name__)

# Configuración directa
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "default_secret_key")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Habilitar CORS para permitir solicitudes del Frontend
CORS(app)

# Registro de Blueprints
from app.routes.auth_routes import auth_bp
from app.routes.peliculas_routes import pelicula_bp
from app.routes.sucursales_routes import sucursales_bp
from app.routes.funciones_routes import funciones_bp
from app.routes.servicios_routes import servicios_bp
from app.routes.perfil_routes import perfil_bp
from app.routes.compras_routes import compras_bp
from app.routes.control_acceso_routes import control_acceso_bp
from app.routes.estadisticas_routes import estadisticas_bp
from app.routes.recuperacion_routes import recuperacion_bp

app.register_blueprint(auth_bp)
app.register_blueprint(pelicula_bp)
app.register_blueprint(sucursales_bp)
app.register_blueprint(perfil_bp)
app.register_blueprint(funciones_bp)
app.register_blueprint(servicios_bp)
app.register_blueprint(compras_bp)
app.register_blueprint(control_acceso_bp)
app.register_blueprint(estadisticas_bp)
app.register_blueprint(recuperacion_bp)

# Ruta de chequeo de salud
@app.get("/api/health")
def health_check():
    return jsonify({
        "status": "success",
        "message": "Backend Cine Paradiso activo y funcionando correctamente"
    }), 200

# Manejo global de errores en formato JSON
def manejar_error(error):
    estado = getattr(error, "code", 500)

    mensajes = {
        400: ("SOLICITUD_INVALIDA", "Petición no válida (Bad Request)"),
        401: ("NO_AUTENTICADO", "No autorizado (Requiere autenticación)"),
        403: ("ACCESO_DENEGADO", "Acceso prohibido (Permisos insuficientes)"),
        404: ("RECURSO_NO_ENCONTRADO", "Recurso no encontrado"),
        405: ("METODO_NO_PERMITIDO", "Método HTTP no permitido para esta ruta"),
        409: ("CONFLICTO", "Conflicto con el estado actual del recurso"),
        500: ("ERROR_INTERNO", "Error interno del servidor"),
    }

    codigo, mensaje = mensajes.get(estado, mensajes[500])

    return jsonify({
        "status": "error",
        "code": codigo,
        "message": mensaje
    }), estado

def registrar_manejadores_de_error(app):
    for estado in (400, 401, 403, 404, 405, 409, 500):
        app.register_error_handler(estado, manejar_error)


registrar_manejadores_de_error(app)


if __name__ == "__main__":
    puerto = int(os.getenv("PORT", "5000"))
    try:
        from app.services.sincronizacion_peliculas_service import sincronizar_posteres_iniciales
        sincronizar_posteres_iniciales()
    except Exception as error:
        print(f"No se pudieron sincronizar los pósteres iniciales: {error}")
    debug_mode = os.getenv("FLASK_DEBUG", "True").lower() in ["true", "1", "t"]
    
    app.run(host="0.0.0.0", port=puerto, debug=debug_mode)
