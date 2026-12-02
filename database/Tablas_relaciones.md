# Documentación del Esquema de Base de Datos — Cine Paradiso

* **Base de datos:** `cine_paradiso`
* **Motor:** MySQL 8.0+
* **Estrategia temporal:** Uso unificado de `DATETIME` para fechas y horarios de funciones, compras, bloqueos y reseñas.
* **Total de tablas:** 12 tablas relacionales + 1 evento programado (`expirar_compras_pendientes`).

---

## 1. Diagrama Entidad-Relación (ERD)

```mermaid
flowchart TD
    SUCURSALES ---|contiene| SALAS
    SALAS ---|posee| ASIENTOS
    SALAS ---|alberga| FUNCIONES
    PELICULAS ---|proyecta| FUNCIONES
    PELICULAS ---|recibe| RESENAS

    USUARIOS ---|realiza| COMPRAS
    USUARIOS ---|escribe| RESENAS

    COMPRAS ---|incluye| ENTRADAS
    COMPRAS ---|contrata| DETALLE_COMPRA_SERVICIOS
    COMPRAS ---|reserva_temporalmente| BLOQUEOS_ASIENTOS

    FUNCIONES ---|emite| ENTRADAS
    FUNCIONES ---|bloquea| BLOQUEOS_ASIENTOS

    ASIENTOS ---|asigna| ENTRADAS
    ASIENTOS ---|ocupa_temporalmente| BLOQUEOS_ASIENTOS

    SERVICIOS ---|detalla| DETALLE_COMPRA_SERVICIOS
```
