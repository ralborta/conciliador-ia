import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import uuid

logger = logging.getLogger(__name__)

class ConciliacionManager:
    """Gestor de conciliaciones para acumular y persistir resultados"""
    
    def __init__(self, base_dir: str = "data/conciliaciones"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
    
    def guardar_conciliacion(self, 
                           empresa_id: str, 
                           conciliacion_data: Dict[str, Any],
                           banco: Optional[str] = None) -> str:
        """
        Guarda una conciliación individual
        
        Args:
            empresa_id: ID de la empresa
            conciliacion_data: Datos de la conciliación
            banco: Nombre del banco (opcional)
            
        Returns:
            ID único de la conciliación guardada
        """
        try:
            # Crear directorio de la empresa
            empresa_dir = self.base_dir / empresa_id
            empresa_dir.mkdir(parents=True, exist_ok=True)
            
            # Generar ID único para la conciliación
            conciliacion_id = f"conciliacion_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
            
            # Preparar datos para guardar
            datos_guardar = {
                "id": conciliacion_id,
                "empresa_id": empresa_id,
                "banco": banco or "No especificado",
                "fecha_creacion": datetime.now().isoformat(),
                "datos_conciliacion": conciliacion_data,
                "estadisticas": {
                    "total_movimientos": conciliacion_data.get("total_movimientos", 0),
                    "movimientos_conciliados": conciliacion_data.get("movimientos_conciliados", 0),
                    "movimientos_pendientes": conciliacion_data.get("movimientos_pendientes", 0),
                    "movimientos_parciales": conciliacion_data.get("movimientos_parciales", 0),
                    "tiempo_procesamiento": conciliacion_data.get("tiempo_procesamiento", 0)
                }
            }
            
            # Guardar archivo individual
            archivo_conciliacion = empresa_dir / f"{conciliacion_id}.json"
            with open(archivo_conciliacion, 'w', encoding='utf-8') as f:
                json.dump(datos_guardar, f, indent=2, ensure_ascii=False)
            
            # Actualizar índice de conciliaciones de la empresa
            self._actualizar_indice_empresa(empresa_id, conciliacion_id, datos_guardar)
            
            logger.info(f"Conciliación guardada: {conciliacion_id} para empresa {empresa_id}")
            return conciliacion_id
            
        except Exception as e:
            logger.error(f"Error guardando conciliación: {e}")
            raise
    
    def obtener_conciliaciones_empresa(self, empresa_id: str) -> List[Dict[str, Any]]:
        """
        Obtiene todas las conciliaciones de una empresa
        
        Args:
            empresa_id: ID de la empresa
            
        Returns:
            Lista de conciliaciones ordenadas por fecha
        """
        try:
            empresa_dir = self.base_dir / empresa_id
            if not empresa_dir.exists():
                return []
            
            # Cargar índice de la empresa
            indice_file = empresa_dir / "indice.json"
            if not indice_file.exists():
                return []
            
            with open(indice_file, 'r', encoding='utf-8') as f:
                indice = json.load(f)
            
            # Ordenar por fecha de creación (más reciente primero)
            conciliaciones = indice.get("conciliaciones", [])
            conciliaciones.sort(key=lambda x: x["fecha_creacion"], reverse=True)
            
            return conciliaciones
            
        except Exception as e:
            logger.error(f"Error obteniendo conciliaciones de empresa {empresa_id}: {e}")
            return []
    
    def obtener_totales_acumulados(self, empresa_id: str) -> Dict[str, Any]:
        """
        Obtiene totales acumulados de todas las conciliaciones de una empresa
        
        Args:
            empresa_id: ID de la empresa
            
        Returns:
            Diccionario con totales acumulados
        """
        try:
            conciliaciones = self.obtener_conciliaciones_empresa(empresa_id)
            
            if not conciliaciones:
                return {
                    "total_conciliaciones": 0,
                    "total_movimientos": 0,
                    "total_conciliados": 0,
                    "total_pendientes": 0,
                    "total_parciales": 0,
                    "tiempo_total_procesamiento": 0,
                    "bancos_procesados": [],
                    "fecha_primera": None,
                    "fecha_ultima": None
                }
            
            # Calcular totales
            total_movimientos = sum(c["estadisticas"]["total_movimientos"] for c in conciliaciones)
            total_conciliados = sum(c["estadisticas"]["movimientos_conciliados"] for c in conciliaciones)
            total_pendientes = sum(c["estadisticas"]["movimientos_pendientes"] for c in conciliaciones)
            total_parciales = sum(c["estadisticas"]["movimientos_parciales"] for c in conciliaciones)
            tiempo_total = sum(c["estadisticas"]["tiempo_procesamiento"] for c in conciliaciones)
            
            # Obtener bancos únicos
            bancos = list(set(c["banco"] for c in conciliaciones))
            
            # Fechas
            fechas = [c["fecha_creacion"] for c in conciliaciones]
            fecha_primera = min(fechas) if fechas else None
            fecha_ultima = max(fechas) if fechas else None
            
            return {
                "total_conciliaciones": len(conciliaciones),
                "total_movimientos": total_movimientos,
                "total_conciliados": total_conciliados,
                "total_pendientes": total_pendientes,
                "total_parciales": total_parciales,
                "tiempo_total_procesamiento": round(tiempo_total, 2),
                "bancos_procesados": bancos,
                "fecha_primera": fecha_primera,
                "fecha_ultima": fecha_ultima,
                "tasa_conciliacion_promedio": round((total_conciliados / total_movimientos * 100) if total_movimientos > 0 else 0, 2)
            }
            
        except Exception as e:
            logger.error(f"Error calculando totales acumulados para empresa {empresa_id}: {e}")
            return {}
    
    def obtener_conciliacion_individual(self, empresa_id: str, conciliacion_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtiene una conciliación específica
        
        Args:
            empresa_id: ID de la empresa
            conciliacion_id: ID de la conciliación
            
        Returns:
            Datos de la conciliación o None si no existe
        """
        try:
            archivo_conciliacion = self.base_dir / empresa_id / f"{conciliacion_id}.json"
            if not archivo_conciliacion.exists():
                return None
            
            with open(archivo_conciliacion, 'r', encoding='utf-8') as f:
                return json.load(f)
                
        except Exception as e:
            logger.error(f"Error obteniendo conciliación {conciliacion_id}: {e}")
            return None
    
    def _actualizar_indice_empresa(self, empresa_id: str, conciliacion_id: str, datos: Dict[str, Any]):
        """Actualiza el índice de conciliaciones de una empresa"""
        try:
            empresa_dir = self.base_dir / empresa_id
            indice_file = empresa_dir / "indice.json"
            
            # Cargar índice existente o crear nuevo
            if indice_file.exists():
                with open(indice_file, 'r', encoding='utf-8') as f:
                    indice = json.load(f)
            else:
                indice = {
                    "empresa_id": empresa_id,
                    "fecha_creacion": datetime.now().isoformat(),
                    "conciliaciones": []
                }
            
            # Agregar nueva conciliación al índice
            indice["conciliaciones"].append({
                "id": conciliacion_id,
                "banco": datos["banco"],
                "fecha_creacion": datos["fecha_creacion"],
                "estadisticas": datos["estadisticas"]
            })
            
            # Actualizar fecha de última modificación
            indice["fecha_ultima_modificacion"] = datetime.now().isoformat()
            
            # Guardar índice actualizado
            with open(indice_file, 'w', encoding='utf-8') as f:
                json.dump(indice, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            logger.error(f"Error actualizando índice de empresa {empresa_id}: {e}")
            raise
    
    def eliminar_conciliacion(self, empresa_id: str, conciliacion_id: str) -> bool:
        """
        Elimina una conciliación específica
        
        Args:
            empresa_id: ID de la empresa
            conciliacion_id: ID de la conciliación
            
        Returns:
            True si se eliminó correctamente
        """
        try:
            # Eliminar archivo de conciliación
            archivo_conciliacion = self.base_dir / empresa_id / f"{conciliacion_id}.json"
            if archivo_conciliacion.exists():
                archivo_conciliacion.unlink()
            
            # Actualizar índice
            empresa_dir = self.base_dir / empresa_id
            indice_file = empresa_dir / "indice.json"
            
            if indice_file.exists():
                with open(indice_file, 'r', encoding='utf-8') as f:
                    indice = json.load(f)
                
                # Remover de la lista
                indice["conciliaciones"] = [
                    c for c in indice["conciliaciones"] 
                    if c["id"] != conciliacion_id
                ]
                
                # Guardar índice actualizado
                with open(indice_file, 'w', encoding='utf-8') as f:
                    json.dump(indice, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Conciliación {conciliacion_id} eliminada de empresa {empresa_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error eliminando conciliación {conciliacion_id}: {e}")
            return False
