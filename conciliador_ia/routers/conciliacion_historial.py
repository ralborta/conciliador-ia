from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Any, Optional
import logging
from services.conciliacion_manager import ConciliacionManager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/conciliacion", tags=["conciliacion-historial"])

# Instancia global del manager
conciliacion_manager = ConciliacionManager()

@router.post("/guardar")
async def guardar_conciliacion(
    empresa_id: str,
    conciliacion_data: Dict[str, Any],
    banco: Optional[str] = None
):
    """
    Guarda una conciliación individual
    
    Args:
        empresa_id: ID de la empresa
        conciliacion_data: Datos de la conciliación
        banco: Nombre del banco (opcional)
        
    Returns:
        ID de la conciliación guardada
    """
    try:
        logger.info(f"Guardando conciliación para empresa: {empresa_id}")
        
        conciliacion_id = conciliacion_manager.guardar_conciliacion(
            empresa_id=empresa_id,
            conciliacion_data=conciliacion_data,
            banco=banco
        )
        
        return {
            "success": True,
            "conciliacion_id": conciliacion_id,
            "message": "Conciliación guardada exitosamente"
        }
        
    except Exception as e:
        logger.error(f"Error guardando conciliación: {e}")
        raise HTTPException(status_code=500, detail=f"Error guardando conciliación: {str(e)}")

@router.get("/historial/{empresa_id}")
async def obtener_historial_empresa(empresa_id: str):
    """
    Obtiene el historial completo de conciliaciones de una empresa
    
    Args:
        empresa_id: ID de la empresa
        
    Returns:
        Lista de conciliaciones ordenadas por fecha
    """
    try:
        logger.info(f"Obteniendo historial para empresa: {empresa_id}")
        
        conciliaciones = conciliacion_manager.obtener_conciliaciones_empresa(empresa_id)
        
        return {
            "success": True,
            "empresa_id": empresa_id,
            "total_conciliaciones": len(conciliaciones),
            "conciliaciones": conciliaciones
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo historial para empresa {empresa_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Error obteniendo historial: {str(e)}")

@router.get("/totales/{empresa_id}")
async def obtener_totales_acumulados(empresa_id: str):
    """
    Obtiene totales acumulados de todas las conciliaciones de una empresa
    
    Args:
        empresa_id: ID de la empresa
        
    Returns:
        Totales acumulados y estadísticas
    """
    try:
        logger.info(f"Obteniendo totales acumulados para empresa: {empresa_id}")
        
        totales = conciliacion_manager.obtener_totales_acumulados(empresa_id)
        
        return {
            "success": True,
            "empresa_id": empresa_id,
            "totales": totales
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo totales para empresa {empresa_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Error obteniendo totales: {str(e)}")

@router.get("/individual/{empresa_id}/{conciliacion_id}")
async def obtener_conciliacion_individual(empresa_id: str, conciliacion_id: str):
    """
    Obtiene una conciliación específica
    
    Args:
        empresa_id: ID de la empresa
        conciliacion_id: ID de la conciliación
        
    Returns:
        Datos de la conciliación específica
    """
    try:
        logger.info(f"Obteniendo conciliación {conciliacion_id} para empresa {empresa_id}")
        
        conciliacion = conciliacion_manager.obtener_conciliacion_individual(empresa_id, conciliacion_id)
        
        if not conciliacion:
            raise HTTPException(status_code=404, detail="Conciliación no encontrada")
        
        return {
            "success": True,
            "conciliacion": conciliacion
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo conciliación individual: {e}")
        raise HTTPException(status_code=500, detail=f"Error obteniendo conciliación: {str(e)}")

@router.delete("/eliminar/{empresa_id}/{conciliacion_id}")
async def eliminar_conciliacion(empresa_id: str, conciliacion_id: str):
    """
    Elimina una conciliación específica
    
    Args:
        empresa_id: ID de la empresa
        conciliacion_id: ID de la conciliación
        
    Returns:
        Confirmación de eliminación
    """
    try:
        logger.info(f"Eliminando conciliación {conciliacion_id} de empresa {empresa_id}")
        
        eliminado = conciliacion_manager.eliminar_conciliacion(empresa_id, conciliacion_id)
        
        if not eliminado:
            raise HTTPException(status_code=404, detail="Conciliación no encontrada")
        
        return {
            "success": True,
            "message": "Conciliación eliminada exitosamente"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error eliminando conciliación: {e}")
        raise HTTPException(status_code=500, detail=f"Error eliminando conciliación: {str(e)}")

@router.get("/resumen/{empresa_id}")
async def obtener_resumen_final(empresa_id: str):
    """
    Obtiene un resumen final completo de todas las conciliaciones de una empresa
    
    Args:
        empresa_id: ID de la empresa
        
    Returns:
        Resumen completo con historial y totales
    """
    try:
        logger.info(f"Generando resumen final para empresa: {empresa_id}")
        
        # Obtener historial y totales
        conciliaciones = conciliacion_manager.obtener_conciliaciones_empresa(empresa_id)
        totales = conciliacion_manager.obtener_totales_acumulados(empresa_id)
        
        # Generar resumen detallado
        resumen = {
            "empresa_id": empresa_id,
            "fecha_generacion": conciliacion_manager._get_current_timestamp(),
            "resumen_general": totales,
            "detalle_conciliaciones": conciliaciones,
            "analisis": {
                "mejor_conciliacion": max(conciliaciones, key=lambda x: x["estadisticas"]["movimientos_conciliados"]) if conciliaciones else None,
                "peor_conciliacion": min(conciliaciones, key=lambda x: x["estadisticas"]["movimientos_conciliados"]) if conciliaciones else None,
                "bancos_mas_procesados": conciliacion_manager._get_banco_mas_procesado(conciliaciones),
                "tendencia_conciliacion": conciliacion_manager._calcular_tendencia(conciliaciones)
            }
        }
        
        return {
            "success": True,
            "resumen": resumen
        }
        
    except Exception as e:
        logger.error(f"Error generando resumen final para empresa {empresa_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Error generando resumen: {str(e)}")
