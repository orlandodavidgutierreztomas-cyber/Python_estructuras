"""
SiDiLosa v1.0 — Módulo de Formación y Visualización de Grilla 3D
================================================================
Autor(es): [Nombres de los autores]
Tesis: Automatización y optimización del diseño de losas macizas
       bidireccionales conforme a la normativa ACI 318-25
       mediante programación orientada a objetos en Python

Descripción:
    Este módulo implementa las clases fundamentales del sistema:
      - Material        : propiedades de concreto y acero
      - CondicionBorde  : enum de condiciones de apoyo
      - Pano            : paño individual con sus parámetros
      - GrillaLosas     : grilla de hasta 15×15 paños
      - VisualizadorGrilla3D : visualización interactiva matplotlib

Ejecución:
    python sidilosa_grilla_3d.py

Dependencias:
    pip install numpy matplotlib
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import Normalize
from matplotlib import cm
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional
import warnings

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────────────────────────
# ENUMERACIONES
# ─────────────────────────────────────────────────────────────────────────────

class CondicionBorde(Enum):
    """
    Condiciones de borde para cada lado del paño (N, S, E, O).
    Conforme a ACI 318-14 §13.6 (Tabla de coeficientes).
    """
    CONTINUO    = auto()   # Apoyo continuo sobre viga/muro
    DISCONTINUO = auto()   # Borde discontinuo (apoyo simple)
    LIBRE       = auto()   # Borde libre (sin apoyo)

# ─────────────────────────────────────────────────────────────────────────────
# CLASE: MATERIAL
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Material:
    """
    Propiedades mecánicas de los materiales según ACI 318-25.

    Atributos
    ----------
    fc : float
        Resistencia a compresión especificada del concreto f'c [MPa].
        ACI 318-25 §19.2.1.1 — mínimo 17 MPa.
    fy : float
        Resistencia a la fluencia del acero de refuerzo fy [MPa].
        ACI 318-25 §20.2.2.4 — típico 420 MPa (Grado 60).
    """
    fc: float = 28.0    # MPa
    fy: float = 420.0   # MPa

    # Constantes del modelo ACI
    ES: float = field(default=200_000.0, init=False)  # [MPa] §20.2.1
    EPSILON_U: float = field(default=0.003, init=False)  # §22.2.2.1

    def __post_init__(self):
        if self.fc < 17.0:
            raise ValueError(f"f'c = {self.fc} MPa no cumple el mínimo ACI 318-25 §19.2.1.1 (17 MPa).")
        if self.fy > 550.0:
            raise ValueError(f"fy = {self.fy} MPa excede el límite ACI 318-25 §20.2.2.4 (550 MPa).")

    @property
    def Ec(self) -> float:
        """Módulo de elasticidad del concreto [MPa]. ACI 318-25 §19.2.2.1."""
        wc = 2300.0  # kg/m³ — concreto peso normal
        return 0.043 * (wc ** 1.5) * (self.fc ** 0.5)

    @property
    def fr(self) -> float:
        """Módulo de rotura del concreto [MPa]. ACI 318-25 §19.2.3.1."""
        lam = 1.0  # λ = 1.0 para concreto peso normal
        return 0.62 * lam * (self.fc ** 0.5)

    @property
    def beta1(self) -> float:
        """Factor de bloque rectangular β₁. ACI 318-25 §22.2.2.4.3."""
        b1 = 0.85 - 0.05 * (self.fc - 28.0) / 7.0
        return max(0.65, min(0.85, b1))

    @property
    def epsilon_y(self) -> float:
        """Deformación de fluencia del acero εy."""
        return self.fy / self.ES

    def __repr__(self) -> str:
        return (f"Material(f'c={self.fc} MPa, fy={self.fy} MPa, "
                f"Ec={self.Ec:.0f} MPa, fr={self.fr:.2f} MPa, β₁={self.beta1:.3f})")


# ─────────────────────────────────────────────────────────────────────────────
# CLASE: PAÑO INDIVIDUAL
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Pano:
    """
    Paño individual de losa maciza bidireccional.

    Cada paño tiene parámetros propios de geometría, materiales y cargas,
    permitiendo grillas heterogéneas (distintos f'c, h, cargas por paño).

    Parámetros
    ----------
    id_fila : int
        Índice de fila en la grilla (0-based).
    id_col : int
        Índice de columna en la grilla (0-based).
    Lx : float
        Longitud del lado corto [m].
    Ly : float
        Longitud del lado largo [m].
    h : float
        Espesor de la losa [m].
    material : Material
        Objeto Material con las propiedades del concreto y acero.
    CM : float
        Carga muerta adicional (sin peso propio) [kN/m²].
    CV : float
        Carga viva [kN/m²].
    borde_N : CondicionBorde
        Condición del borde Norte.
    borde_S : CondicionBorde
        Condición del borde Sur.
    borde_E : CondicionBorde
        Condición del borde Este.
    borde_O : CondicionBorde
        Condición del borde Oeste.
    """
    id_fila : int
    id_col  : int
    Lx      : float
    Ly      : float
    h       : float
    material: Material
    CM      : float = 2.0   # kN/m²
    CV      : float = 2.0   # kN/m²
    borde_N : CondicionBorde = CondicionBorde.CONTINUO
    borde_S : CondicionBorde = CondicionBorde.CONTINUO
    borde_E : CondicionBorde = CondicionBorde.CONTINUO
    borde_O : CondicionBorde = CondicionBorde.CONTINUO

    # Estado del diseño (se actualiza tras el cálculo)
    disenado: bool = field(default=False, init=False)
    conforme: bool = field(default=False, init=False)

    def __post_init__(self):
        if self.Ly < self.Lx:
            self.Lx, self.Ly = self.Ly, self.Lx  # Convenio: Lx ≤ Ly

    @property
    def relacion(self) -> float:
        """Relación de aspecto β = Ly/Lx. Si β > 2 → comportamiento unidireccional."""
        return self.Ly / self.Lx

    @property
    def es_bidireccional(self) -> bool:
        """True si la losa actúa en dos direcciones (Ly/Lx ≤ 2)."""
        return self.relacion <= 2.0

    @property
    def peso_propio(self) -> float:
        """Peso propio de la losa [kN/m²]."""
        gamma_c = 24.0  # kN/m³
        return gamma_c * self.h

    @property
    def wu(self) -> float:
        """
        Carga última wu [kN/m²] — combinación ASCE 7-22.
        wu = max(1.4D, 1.2D + 1.6L)
        """
        D = self.CM + self.peso_propio
        combo1 = 1.4 * D
        combo2 = 1.2 * D + 1.6 * self.CV
        return max(combo1, combo2)

    @property
    def area(self) -> float:
        """Área del paño [m²]."""
        return self.Lx * self.Ly

    @property
    def h_minima_aci(self) -> float:
        """
        Espesor mínimo por deflexión según ACI 318-25 §8.3.1.1.
        Tabla 8.3.1.1 — losa bidireccional sin vigas interiores.
        Fórmula simplificada: h_min = L_max / 33  (bordes continuos).
        """
        L_max = max(self.Lx, self.Ly) * 1000  # mm
        if all(b == CondicionBorde.CONTINUO for b in
               [self.borde_N, self.borde_S, self.borde_E, self.borde_O]):
            divisor = 33.0
        else:
            divisor = 30.0
        h_min_mm = L_max / divisor
        # Ajuste por fy ≠ 420 MPa
        h_min_mm *= (0.8 + self.material.fy / 1400.0)
        return max(h_min_mm / 1000.0, 0.120)  # mínimo absoluto 120 mm

    @property
    def cumple_espesor(self) -> bool:
        """Verifica §8.3.1.1 — espesor mínimo."""
        return self.h >= self.h_minima_aci

    def bordes_continuos(self) -> int:
        """Número de bordes con condición CONTINUO."""
        return sum(1 for b in [self.borde_N, self.borde_S, self.borde_E, self.borde_O]
                   if b == CondicionBorde.CONTINUO)

    def __repr__(self) -> str:
        return (f"Pano({self.id_fila},{self.id_col}) "
                f"Lx={self.Lx:.1f}m Ly={self.Ly:.1f}m h={self.h*100:.0f}cm "
                f"wu={self.wu:.2f}kN/m² β={self.relacion:.2f}")


# ─────────────────────────────────────────────────────────────────────────────
# CLASE: GRILLA DE LOSAS
# ─────────────────────────────────────────────────────────────────────────────

class GrillaLosas:
    """
    Grilla de paños de losa maciza bidireccional — hasta 15×15 paños.

    La grilla es la clase contenedora principal del sistema SiDiLosa v1.0.
    Gestiona la colección de objetos Pano y expone métodos para:
      - Agregar y consultar paños
      - Verificar conformidad normativa
      - Obtener estadísticas de la grilla

    Atributos
    ----------
    n_filas : int
        Número de filas de la grilla (1–15).
    n_cols : int
        Número de columnas de la grilla (1–15).
    nombre : str
        Identificador del proyecto.
    """

    MAX_DIMENSION = 15

    def __init__(self, n_filas: int, n_cols: int, nombre: str = "Proyecto"):
        if not (1 <= n_filas <= self.MAX_DIMENSION):
            raise ValueError(f"n_filas debe estar entre 1 y {self.MAX_DIMENSION}.")
        if not (1 <= n_cols <= self.MAX_DIMENSION):
            raise ValueError(f"n_cols debe estar entre 1 y {self.MAX_DIMENSION}.")
        self.n_filas = n_filas
        self.n_cols  = n_cols
        self.nombre  = nombre
        # Grilla inicializada como None — se puebla con agregar_pano()
        self._panos: list[list[Optional[Pano]]] = [
            [None] * n_cols for _ in range(n_filas)
        ]

    def agregar_pano(self, pano: Pano) -> None:
        """Agrega un paño a la grilla en la posición (fila, col) del paño."""
        f, c = pano.id_fila, pano.id_col
        if not (0 <= f < self.n_filas and 0 <= c < self.n_cols):
            raise IndexError(f"Posición ({f},{c}) fuera de la grilla {self.n_filas}×{self.n_cols}.")
        self._panos[f][c] = pano

    def get_pano(self, fila: int, col: int) -> Optional[Pano]:
        """Devuelve el paño en la posición (fila, col) o None si está vacío."""
        return self._panos[fila][col]

    def panos_definidos(self) -> list[Pano]:
        """Lista de todos los paños definidos (no None)."""
        return [p for fila in self._panos for p in fila if p is not None]

    def verificar_espesores(self) -> dict[tuple, dict]:
        """
        Verifica el espesor mínimo de todos los paños.
        Retorna dict {(fila,col): {'cumple': bool, 'h_min': float, 'h_real': float}}.
        """
        resultado = {}
        for p in self.panos_definidos():
            resultado[(p.id_fila, p.id_col)] = {
                "cumple": p.cumple_espesor,
                "h_min_m": round(p.h_minima_aci, 4),
                "h_real_m": p.h,
                "diferencia_mm": round((p.h - p.h_minima_aci) * 1000, 1)
            }
        return resultado

    def estadisticas(self) -> dict:
        """Resumen estadístico de la grilla."""
        panos = self.panos_definidos()
        if not panos:
            return {}
        wu_vals = [p.wu for p in panos]
        h_vals  = [p.h  for p in panos]
        return {
            "total_panos"     : len(panos),
            "area_total_m2"   : round(sum(p.area for p in panos), 2),
            "wu_min_kNm2"     : round(min(wu_vals), 2),
            "wu_max_kNm2"     : round(max(wu_vals), 2),
            "wu_prom_kNm2"    : round(np.mean(wu_vals), 2),
            "h_min_m"         : round(min(h_vals), 4),
            "h_max_m"         : round(max(h_vals), 4),
            "panos_ok_espesor": sum(1 for p in panos if p.cumple_espesor),
            "panos_bidirec"   : sum(1 for p in panos if p.es_bidireccional),
        }

    def __repr__(self) -> str:
        n = len(self.panos_definidos())
        return (f"GrillaLosas '{self.nombre}' — "
                f"{self.n_filas}×{self.n_cols} ({n} paños definidos)")


# ─────────────────────────────────────────────────────────────────────────────
# CLASE: VISUALIZADOR 3D
# ─────────────────────────────────────────────────────────────────────────────

class VisualizadorGrilla3D:
    """
    Genera visualizaciones 2D y 3D de la grilla de losas.

    Produce:
      1. Vista 3D isométrica de los paños como sólidos extruidos.
      2. Mapa de calor 2D de carga última wu por paño.
      3. Mapa de espesor 2D por paño.
      4. Tabla resumen de parámetros.

    Uso
    ---
    viz = VisualizadorGrilla3D(grilla)
    viz.mostrar()
    viz.guardar("sidilosa_grilla.png", dpi=200)
    """

    # Paleta de colores para condición de borde
    COLOR_BORDE = {
        CondicionBorde.CONTINUO   : "#1F78B4",   # azul
        CondicionBorde.DISCONTINUO: "#FF7F00",   # naranja
        CondicionBorde.LIBRE      : "#E31A1C",   # rojo
    }
    GROSOR_BORDE = {
        CondicionBorde.CONTINUO   : 2.5,
        CondicionBorde.DISCONTINUO: 1.5,
        CondicionBorde.LIBRE      : 1.0,
    }

    def __init__(self, grilla: GrillaLosas):
        self.grilla = grilla

    # ── Utilidades internas ───────────────────────────────────────────────

    def _coordenadas_grilla(self) -> tuple[list, list]:
        """Calcula posiciones X/Y acumuladas de los paños."""
        panos = self.grilla._panos
        # Ancho de cada columna = Lx del primer paño de esa columna
        ancho_cols = []
        for c in range(self.grilla.n_cols):
            lx = next((panos[f][c].Lx for f in range(self.grilla.n_filas)
                        if panos[f][c] is not None), 5.0)
            ancho_cols.append(lx)
        # Alto de cada fila = Ly del primer paño de esa fila
        alto_filas = []
        for f in range(self.grilla.n_filas):
            ly = next((panos[f][c].Ly for c in range(self.grilla.n_cols)
                        if panos[f][c] is not None), 5.0)
            alto_filas.append(ly)
        xs = [0.0] + list(np.cumsum(ancho_cols))
        ys = [0.0] + list(np.cumsum(alto_filas))
        return xs, ys

    def _color_wu(self, wu: float, vmin: float, vmax: float) -> tuple:
        """Color RGBA para un valor de wu usando colormap viridis."""
        norm  = Normalize(vmin=vmin, vmax=vmax)
        cmap  = cm.get_cmap("YlOrRd")
        return cmap(norm(wu))

    # ── Subplots ──────────────────────────────────────────────────────────

    def _dibujar_3d(self, ax) -> None:
        """Vista 3D de la grilla con paños extruidos según su espesor."""
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        xs, ys = self._coordenadas_grilla()
        panos  = self.grilla._panos

        wu_vals = [p.wu for fila in panos for p in fila if p is not None]
        vmin, vmax = (min(wu_vals), max(wu_vals)) if wu_vals else (0, 1)

        for f in range(self.grilla.n_filas):
            for c in range(self.grilla.n_cols):
                p = panos[f][c]
                if p is None:
                    continue
                x0, x1 = xs[c], xs[c + 1]
                y0, y1 = ys[f], ys[f + 1]
                z0, z1 = 0.0, p.h

                color = self._color_wu(p.wu, vmin, vmax)

                # 6 caras del prisma rectangular
                verts = [
                    # Cara inferior
                    [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)],
                    # Cara superior
                    [(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],
                    # Cara frontal
                    [(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],
                    # Cara trasera
                    [(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)],
                    # Cara izquierda
                    [(x0,y0,z0),(x0,y1,z0),(x0,y1,z1),(x0,y0,z1)],
                    # Cara derecha
                    [(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],
                ]
                poly = Poly3DCollection(verts,
                                        facecolor=(*color[:3], 0.75),
                                        edgecolor="white",
                                        linewidth=0.4)
                ax.add_collection3d(poly)

                # Etiqueta encima del paño
                xc = (x0 + x1) / 2
                yc = (y0 + y1) / 2
                label = f"P({f},{c})\nh={p.h*100:.0f}cm"
                ax.text(xc, yc, z1 + 0.01, label,
                        fontsize=6, ha="center", va="bottom",
                        color="white" if p.wu > (vmin + vmax) / 2 else "black")

        # Límites y estética
        total_x = xs[-1]
        total_y = ys[-1]
        max_h   = max((p.h for fila in panos for p in fila if p), default=0.25)
        ax.set_xlim(0, total_x)
        ax.set_ylim(0, total_y)
        ax.set_zlim(0, max_h * 4)
        ax.set_xlabel("X [m]", fontsize=8, labelpad=4)
        ax.set_ylabel("Y [m]", fontsize=8, labelpad=4)
        ax.set_zlabel("Z [m]", fontsize=8, labelpad=4)
        ax.set_title("Vista 3D — Grilla de Losas\n(color = wu [kN/m²])",
                     fontsize=9, pad=6)
        ax.view_init(elev=28, azim=-55)
        ax.tick_params(labelsize=7)

    def _dibujar_mapa_wu(self, ax) -> None:
        """Mapa de calor 2D de carga última wu."""
        xs, ys = self._coordenadas_grilla()
        panos  = self.grilla._panos

        wu_vals = [p.wu for fila in panos for p in fila if p is not None]
        vmin, vmax = (min(wu_vals), max(wu_vals)) if wu_vals else (0, 1)
        norm = Normalize(vmin=vmin, vmax=vmax)
        cmap = cm.get_cmap("YlOrRd")

        for f in range(self.grilla.n_filas):
            for c in range(self.grilla.n_cols):
                p = panos[f][c]
                if p is None:
                    continue
                x0, x1 = xs[c], xs[c + 1]
                y0, y1 = ys[f], ys[f + 1]
                color  = cmap(norm(p.wu))
                rect   = mpatches.Rectangle((x0, y0), x1 - x0, y1 - y0,
                                             facecolor=color, edgecolor="white",
                                             linewidth=0.8)
                ax.add_patch(rect)
                xc = (x0 + x1) / 2
                yc = (y0 + y1) / 2
                lum = 0.299*color[0] + 0.587*color[1] + 0.114*color[2]
                tc  = "white" if lum < 0.5 else "black"
                ax.text(xc, yc, f"{p.wu:.1f}", fontsize=7,
                        ha="center", va="center", color=tc, fontweight="bold")

        ax.set_xlim(0, xs[-1])
        ax.set_ylim(0, ys[-1])
        ax.set_aspect("equal")
        ax.set_xlabel("X [m]", fontsize=8)
        ax.set_ylabel("Y [m]", fontsize=8)
        ax.set_title("Mapa wu [kN/m²]", fontsize=9)
        sm = cm.ScalarMappable(cmap=cmap, norm=norm)
        sm.set_array([])
        plt.colorbar(sm, ax=ax, shrink=0.85, pad=0.02, label="wu [kN/m²]")
        ax.tick_params(labelsize=7)

    def _dibujar_mapa_espesor(self, ax) -> None:
        """Mapa de espesor h por paño con marcador de conformidad."""
        xs, ys = self._coordenadas_grilla()
        panos  = self.grilla._panos

        h_vals = [p.h for fila in panos for p in fila if p is not None]
        vmin, vmax = (min(h_vals), max(h_vals)) if h_vals else (0.10, 0.30)
        norm = Normalize(vmin=vmin, vmax=vmax)
        cmap = cm.get_cmap("Blues")

        for f in range(self.grilla.n_filas):
            for c in range(self.grilla.n_cols):
                p = panos[f][c]
                if p is None:
                    continue
                x0, x1 = xs[c], xs[c + 1]
                y0, y1 = ys[f], ys[f + 1]
                color  = cmap(norm(p.h))
                ec     = "#2ecc71" if p.cumple_espesor else "#e74c3c"
                lw     = 2.0
                rect   = mpatches.Rectangle((x0, y0), x1 - x0, y1 - y0,
                                             facecolor=color, edgecolor=ec,
                                             linewidth=lw)
                ax.add_patch(rect)
                xc = (x0 + x1) / 2
                yc = (y0 + y1) / 2
                lum = 0.299*color[0] + 0.587*color[1] + 0.114*color[2]
                tc  = "white" if lum < 0.5 else "#1a252f"
                marca = "✓" if p.cumple_espesor else "✗"
                ax.text(xc, yc + 0.15, f"h={p.h*100:.0f}cm", fontsize=6.5,
                        ha="center", va="center", color=tc)
                ax.text(xc, yc - 0.15, marca, fontsize=9,
                        ha="center", va="center",
                        color="#27ae60" if p.cumple_espesor else "#c0392b")

        ax.set_xlim(0, xs[-1])
        ax.set_ylim(0, ys[-1])
        ax.set_aspect("equal")
        ax.set_xlabel("X [m]", fontsize=8)
        ax.set_ylabel("Y [m]", fontsize=8)
        ax.set_title("Mapa de espesor h [cm]\n(✓ cumple §8.3.1.1 · ✗ no cumple)", fontsize=9)
        sm = cm.ScalarMappable(cmap=cmap, norm=norm)
        sm.set_array([])
        plt.colorbar(sm, ax=ax, shrink=0.85, pad=0.02, label="h [m]")
        ax.tick_params(labelsize=7)

    def _dibujar_tabla(self, ax) -> None:
        """Tabla resumen de estadísticas de la grilla."""
        ax.axis("off")
        stats = self.grilla.estadisticas()
        rows  = [
            ["Parámetro", "Valor"],
            ["Grilla", f"{self.grilla.n_filas} × {self.grilla.n_cols}"],
            ["Paños definidos", str(stats.get("total_panos", 0))],
            ["Paños bidireccionales", str(stats.get("panos_bidirec", 0))],
            ["Área total", f"{stats.get('area_total_m2',0):.1f} m²"],
            ["wu mínimo", f"{stats.get('wu_min_kNm2',0):.2f} kN/m²"],
            ["wu máximo", f"{stats.get('wu_max_kNm2',0):.2f} kN/m²"],
            ["wu promedio", f"{stats.get('wu_prom_kNm2',0):.2f} kN/m²"],
            ["h mínimo", f"{stats.get('h_min_m',0)*100:.1f} cm"],
            ["h máximo", f"{stats.get('h_max_m',0)*100:.1f} cm"],
            ["Paños OK §8.3.1.1", str(stats.get("panos_ok_espesor", 0))],
        ]
        col_labels = rows[0]
        cell_text  = rows[1:]
        tbl = ax.table(cellText=cell_text, colLabels=col_labels,
                       loc="center", cellLoc="left")
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(8)
        tbl.scale(1.0, 1.35)
        for (r, c), cell in tbl.get_celld().items():
            if r == 0:
                cell.set_facecolor("#1F3864")
                cell.set_text_props(color="white", fontweight="bold")
            elif r % 2 == 0:
                cell.set_facecolor("#EBF5FB")
            cell.set_edgecolor("#D0D3D4")
        ax.set_title(f"Estadísticas — {self.grilla.nombre}", fontsize=9, pad=10)

    # ── API pública ───────────────────────────────────────────────────────

    def mostrar(self, figsize: tuple = (16, 11)) -> None:
        """Genera y muestra la figura completa con los 4 subplots."""
        fig = plt.figure(figsize=figsize)
        fig.suptitle(f"SiDiLosa v1.0 — {self.grilla.nombre}\n"
                     f"Grilla {self.grilla.n_filas}×{self.grilla.n_cols} paños",
                     fontsize=13, fontweight="bold", y=0.98)

        # Layout: 2×2 con el 3D ocupando posición (0,0)
        ax3d  = fig.add_subplot(2, 2, 1, projection="3d")
        ax_wu = fig.add_subplot(2, 2, 2)
        ax_h  = fig.add_subplot(2, 2, 3)
        ax_tb = fig.add_subplot(2, 2, 4)

        self._dibujar_3d(ax3d)
        self._dibujar_mapa_wu(ax_wu)
        self._dibujar_mapa_espesor(ax_h)
        self._dibujar_tabla(ax_tb)

        plt.tight_layout(rect=[0, 0, 1, 0.96])
        plt.show()

    def guardar(self, ruta: str = "sidilosa_grilla.png",
                dpi: int = 200, figsize: tuple = (16, 11)) -> None:
        """Guarda la figura en el archivo indicado."""
        fig = plt.figure(figsize=figsize)
        fig.suptitle(f"SiDiLosa v1.0 — {self.grilla.nombre}\n"
                     f"Grilla {self.grilla.n_filas}×{self.grilla.n_cols} paños",
                     fontsize=13, fontweight="bold", y=0.98)
        ax3d  = fig.add_subplot(2, 2, 1, projection="3d")
        ax_wu = fig.add_subplot(2, 2, 2)
        ax_h  = fig.add_subplot(2, 2, 3)
        ax_tb = fig.add_subplot(2, 2, 4)
        self._dibujar_3d(ax3d)
        self._dibujar_mapa_wu(ax_wu)
        self._dibujar_mapa_espesor(ax_h)
        self._dibujar_tabla(ax_tb)
        plt.tight_layout(rect=[0, 0, 1, 0.96])
        plt.savefig(ruta, dpi=dpi, bbox_inches="tight")
        plt.close()
        print(f"✅ Figura guardada en: {ruta}")


# ─────────────────────────────────────────────────────────────────────────────
# FUNCIÓN AUXILIAR: CREAR GRILLA DE EJEMPLO
# ─────────────────────────────────────────────────────────────────────────────

def crear_grilla_ejemplo(n_filas: int = 3, n_cols: int = 4) -> GrillaLosas:
    """
    Crea una grilla de ejemplo heterogénea para demostración.
    Varía f'c, h, cargas y condiciones de borde entre paños.
    """
    grilla = GrillaLosas(n_filas, n_cols, nombre="Edificio Ejemplo — Nivel 3")

    # Luces típicas en metros
    Lx_opciones = [4.5, 5.0, 5.5, 6.0]
    Ly_opciones = [5.0, 5.5, 6.0, 6.5]
    h_opciones  = [0.18, 0.20, 0.22, 0.25]
    fc_opciones = [21.0, 24.0, 28.0, 35.0]
    CM_opciones = [2.0, 2.5, 3.0, 3.5]
    CV_opciones = [2.0, 2.5, 3.0, 4.0]

    rng = np.random.default_rng(seed=42)

    for f in range(n_filas):
        for c in range(n_cols):
            # Determinar condiciones de borde según posición en la grilla
            b_N = CondicionBorde.DISCONTINUO if f == 0          else CondicionBorde.CONTINUO
            b_S = CondicionBorde.DISCONTINUO if f == n_filas - 1 else CondicionBorde.CONTINUO
            b_O = CondicionBorde.DISCONTINUO if c == 0          else CondicionBorde.CONTINUO
            b_E = CondicionBorde.DISCONTINUO if c == n_cols - 1  else CondicionBorde.CONTINUO

            idx = (f * n_cols + c) % 4
            mat = Material(
                fc = fc_opciones[idx % len(fc_opciones)],
                fy = 420.0
            )

            pano = Pano(
                id_fila  = f,
                id_col   = c,
                Lx       = Lx_opciones[c % len(Lx_opciones)],
                Ly       = Ly_opciones[f % len(Ly_opciones)],
                h        = h_opciones[idx % len(h_opciones)],
                material = mat,
                CM       = CM_opciones[idx % len(CM_opciones)],
                CV       = CV_opciones[c  % len(CV_opciones)],
                borde_N  = b_N,
                borde_S  = b_S,
                borde_E  = b_E,
                borde_O  = b_O,
            )
            grilla.agregar_pano(pano)

    return grilla


# ─────────────────────────────────────────────────────────────────────────────
# EJECUCIÓN PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":

    print("=" * 60)
    print("  SiDiLosa v1.0 — Módulo Grilla y Visualización 3D")
    print("=" * 60)

    # ── 1. Crear materiales ──────────────────────────────────────────────
    mat_std = Material(fc=28.0, fy=420.0)
    print(f"\n{mat_std}")
    print(f"  Ec  = {mat_std.Ec:.0f} MPa")
    print(f"  fr  = {mat_std.fr:.3f} MPa")
    print(f"  β₁  = {mat_std.beta1:.3f}")
    print(f"  εy  = {mat_std.epsilon_y:.5f}")

    # ── 2. Crear paño individual ─────────────────────────────────────────
    print("\n--- Paño de prueba ---")
    pano_prueba = Pano(
        id_fila=0, id_col=0,
        Lx=5.0, Ly=6.0, h=0.20,
        material=mat_std,
        CM=3.0, CV=2.0,
        borde_N=CondicionBorde.DISCONTINUO,
        borde_S=CondicionBorde.CONTINUO,
        borde_E=CondicionBorde.CONTINUO,
        borde_O=CondicionBorde.DISCONTINUO,
    )
    print(pano_prueba)
    print(f"  wu             = {pano_prueba.wu:.3f} kN/m²")
    print(f"  β = Ly/Lx      = {pano_prueba.relacion:.2f}  "
          f"({'bidireccional ✓' if pano_prueba.es_bidireccional else 'unidireccional'})")
    print(f"  h_mínima ACI   = {pano_prueba.h_minima_aci*100:.1f} cm")
    print(f"  Cumple §8.3.1.1: {'✓' if pano_prueba.cumple_espesor else '✗'}")

    # ── 3. Crear grilla de ejemplo ───────────────────────────────────────
    print("\n--- Grilla de ejemplo 3×4 ---")
    grilla = crear_grilla_ejemplo(n_filas=3, n_cols=4)
    print(grilla)

    # Verificar espesores
    print("\nVerificación de espesores:")
    verif = grilla.verificar_espesores()
    for pos, datos in verif.items():
        estado = "✓" if datos["cumple"] else "✗"
        print(f"  Paño {pos} | h={datos['h_real_m']*100:.0f}cm | "
              f"h_min={datos['h_min_m']*100:.1f}cm | "
              f"Δ={datos['diferencia_mm']:+.0f}mm | {estado}")

    # Estadísticas
    print("\nEstadísticas de la grilla:")
    for k, v in grilla.estadisticas().items():
        print(f"  {k:25s}: {v}")

    # ── 4. Visualizar ────────────────────────────────────────────────────
    print("\nGenerando visualización 3D...")
    viz = VisualizadorGrilla3D(grilla)

    # Guardar figura
    viz.guardar("sidilosa_grilla_3d_output.png", dpi=150)

    # Mostrar interactivo
    viz.mostrar()