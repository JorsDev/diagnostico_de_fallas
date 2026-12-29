from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from collections import defaultdict
import mysql.connector
from pyswip import Prolog

app = FastAPI(title="Sistema Expertos para Diagnóstico de Tecnologia de la Información")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

prolog = Prolog()
prolog.consult("motor.pl")


def obtener_conexion():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="root2501",
        database="diagnostico_de_fallas",
    )


def sincronizar_reglas_desde_mysql():
    # lee la tabla reglas_fallas y carga las reglas dinamicamente en Prolog
    prolog.retractall("regla(_, _)")  # Elimina todas las reglas existentes en Prolog

    conn = obtener_conexion()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT codigo_falla, grupo_regla, codigo_sintoma
        FROM reglas_fallas
        ORDER BY codigo_falla, grupo_regla
    """)
    filas = cursor.fetchall()
    cursor.close()
    conn.close()

    grupos = defaultdict(list)
    for f in filas:
        clave = (f["codigo_falla"], f["grupo_regla"])
        grupos[clave].append(f["codigo_sintoma"])

    for (codigo_falla, _), lista_sintomas in grupos.items():
        sintomas_prolog = ", ".join(lista_sintomas)
        prolog.assertz(f"regla({codigo_falla}, [{sintomas_prolog}])")

    return len(grupos)  # Retorna el número de reglas cargadas


# cargar reglas al iniciar el servidor
@app.on_event("startup")
def iniciar():
    sincronizar_reglas_desde_mysql()


class SolicitudDiagnostico(BaseModel):
    equipo_nombre: str
    sintomas: List[str]


@app.get("/api/sintomas")
def listar_sintomas():
    conn = obtener_conexion()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT codigo, descripcion, categoria FROM sintomas ORDER BY categoria, descripcion"
    )
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos


@app.post("/api/recargar-reglas")
def recargar_reglas():
    """Endpoint útil para aplicar nuevas reglas en MySQL sin reiniciar el servidor."""

    total = sincronizar_reglas_desde_mysql()
    return {"mensaje": "Reglas sincronizadas en Prolog", "total_reglas": total}


@app.post("/api/diagnosticar")
def diagnosticar(solicitud: SolicitudDiagnostico):
    prolog.retractall("sintoma(_)")
    for s in solicitud.sintomas:
        prolog.assertz(f"sintoma({s})")

    # Obtener TODAS las fallas coincidentes sin duplicados
    resultados = list(prolog.query("falla(X)"))
    codigos = list(dict.fromkeys(str(r["X"]) for r in resultados))

    if len(codigos) > 1 and "desconocida" in codigos:
        codigos.remove("desconocida")

    conn = obtener_conexion()
    cursor = conn.cursor(dictionary=True)

    placeholders = ", ".join(["%s"] * len(codigos))
    cursor.execute(
        f"SELECT codigo_falla, titulo, descripcion, pasos_solucion, gravedad FROM soluciones WHERE codigo_falla IN ({placeholders})",
        tuple(codigos),
    )
    soluciones = cursor.fetchall()

    sintomas_str = ", ".join(solicitud.sintomas)
    for sol in soluciones:
        cursor.execute(
            "INSERT INTO historial_diagnosticos (equipo_nombre, sintomas_reportados, codigo_falla) VALUES (%s, %s, %s)",
            (solicitud.equipo_nombre, sintomas_str, sol["codigo_falla"]),
        )
    conn.commit()
    cursor.close()
    conn.close()

    return {"diagnosticos": soluciones}


@app.get("/api/historial")
def listar_historial():
    conn = obtener_conexion()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT h.id, h.equipo_nombre, h.sintomas_reportados, s.titulo, s.gravedad, h.fecha_registro
        FROM historial_diagnosticos h
        JOIN soluciones s ON h.codigo_falla = s.codigo_falla
        ORDER BY h.fecha_registro DESC
        LIMIT 15
    """)
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos
