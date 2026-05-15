import matplotlib.pyplot as plt
import matplotlib.patches as patches
import math 
import numpy as np

#math.ceil(4.1)  → 5   # sube al siguiente entero
#math.ceil(4.9)  → 5   # también sube
#math.ceil(4.0)  → 4   # ya es entero, se queda
#math.ceil(3.01) → 4   # cualquier decimal sube

# valor = 4.3

# math.ceil(4.3)   →  5   # siempre sube  ⬆
# round(4.3)       →  4   # al más cercano ↕
# math.floor(4.3)  →  4   # siempre baja  ⬇
# dibujar un rectángulo

fig, ax = plt.subplots(1, 1, figsize=(12, 8))


ax.add_patch(patches.Rectangle(
    (0, 0),      # esquina inferior izquierda (x, y)
    150,         # ancho
    300,         # alto
    linewidth=2,
    edgecolor='blue',
    facecolor='none'
))

ax.add_patch(patches.Rectangle(
    (0,5),      #esquina inferir izquierda (x, y)
    280,        #ancho
    290,        #alto
    linewidth  = 2,
    edgecolor = "none",
    facecolor = "blue"
))

ax.set_xlim(-50, 500)
ax.set_ylim(-50, 400)
ax.set_aspect('equal')
ax.grid(True)
plt.show()