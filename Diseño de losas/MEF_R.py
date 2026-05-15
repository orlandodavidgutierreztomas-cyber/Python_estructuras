import openseespy.opensees as ops
import opsvis as opsv
import matplotlib.pyplot as plt

# Parámetros de la losa
L = 5               # Longitud de la losa (en metros)
n = 2              # Número de divisiones por lado (elementos = n x n)
z = 3.5             # Coordenada Z fija para todos los nodos (altura)
thickness = 0.2     # Espesor de la losa
E = 1000            # Módulo de elasticidad del material (MPa)
nu = 0.3            # Coeficiente de Poisson

# Propiedades de la sección transversal para elementos frame
A = 100             # Área de la sección transversal (ajusta según sea necesario)
G = E / (2 * (1 + nu))  # Módulo de cortante (relación con E y nu)
J = 1000            # Constante de torsión (ajusta según sea necesario)
Iy = 1000           # Momento de inercia en Y (ajusta según sea necesario)
Iz = 1000           # Momento de inercia en Z (ajusta según sea necesario)


def generar_nodos(L, n, z):
    ops.wipe()
    ops.model('basic', '-ndm', 3, '-ndf', 6)

    dx = L / n  # Espaciado entre nodos en X e Y

    # Generar nodos
    node_tag = 1
    for i in range(n+1):
        x = i * dx
        for j in range(n+1):
            y = j * dx
            ops.node(node_tag, x, y, z)
            node_tag += 1


def generar_elementos(n):
    # Definir material y sección
    ops.nDMaterial('ElasticIsotropic', 1, E, nu)
    ops.section('PlateFiber', 1, 1, thickness)  # (secTag, matTag, thickness)

    # Generar elementos ShellMITC4
    ele_tag = 1
    for i in range(n):
        for j in range(n):
            # Nodos del elemento (en sentido antihorario)
            n1 = i*(n+1) + j + 1
            n2 = n1 + 1
            n3 = n1 + (n+1) + 1
            n4 = n1 + (n+1)

            ops.element('ShellMITC4', ele_tag, n1, n2, n3, n4, 1)
            ele_tag += 1

# Generar la losa
generar_nodos(L, n, z)
generar_elementos(n)

# Definir nodos adicionales y conectarlos con las esquinas de la losa
esquinas = [1, (n+1), (n*(n+1)+1), (n+1)*(n+1)]
q = (n+1)**2  # Último tag de nodo usado en la losa

# Crear nodos adicionales
ops.node(q+1, 0, 0, 0)
ops.node(q+2, 0, L, 0)
ops.node(q+3, L, 0, 0)
ops.node(q+4, L, L, 0)

# Fijar los nodos adicionales
ops.fix(q+1, 1, 1, 1, 1, 1, 1)
ops.fix(q+2, 1, 1, 1, 1, 1, 1)
ops.fix(q+3, 1, 1, 1, 1, 1, 1)
ops.fix(q+4, 1, 1, 1, 1, 1, 1)

# Crear el material y la transformación geométrica para elementos frame
ops.uniaxialMaterial('Elastic', 2, E)  # Usar un tag diferente para evitar conflictos
ops.geomTransf('Linear', 1, *[0, 1, 0])  # Vector y para la transformación geométrica

# Crear los elementos frame que conectan los nodos nuevos con los nodos existentes
for i in range(len(esquinas)):
    # Conectar el nodo nuevo (q+1, q+2, q+3, q+4) con el nodo existente (esquinas[i])
    ops.element('elasticBeamColumn', q+(i+1), q+(i+1), esquinas[i], A, E, G, J, Iy, Iz, 1)

# Aplicar carga (ejemplo: carga en el centro)
nodo_central = (n//2)*(n+1) + (n//2) + 1
ops.timeSeries('Linear', 1)
ops.pattern('Plain', 1, 1)
ops.load(nodo_central, 0, 0, -10, 0, 0, 0)  # Carga vertical de -10 kN

# Configurar análisis
ops.algorithm('Newton')
ops.numberer('RCM')
ops.system('ProfileSPD')
ops.integrator('LoadControl', 0.1)
ops.analysis('Static')
ops.analyze(1)

# ── Visualización ──────────────────────────────────────────────────────────────
az_el = (-60.0, 30.0)
fig_wi_he = (30, 22.5)

# Plot the model
opsv.plot_model(
    node_labels=1,
    element_labels=1,
    offset_nd_label=False,
    axis_off=0,
    az_el=az_el,
    fig_wi_he=fig_wi_he,
    fig_lbrt=(0.1, 0.1, 0.9, 0.9),
    local_axes=True,
    nodes_only=False,
    fmt_model={'color': 'blue', 'linestyle': 'solid', 'linewidth': 1.2, 'marker': '.', 'markersize': 6},
    fmt_model_nodes_only={'color': 'blue', 'linestyle': 'solid', 'linewidth': 1.2, 'marker': '.', 'markersize': 6},
    node_supports=True,
    gauss_points=True,
    fmt_gauss_points={'color': 'firebrick', 'linestyle': 'None', 'linewidth': 2.0, 'marker': 'X', 'markersize': 5},
    fmt_model_truss={'color': 'green', 'linestyle': 'solid', 'linewidth': 1.2, 'marker': 'o', 'markerfacecolor': 'white', 'markersize': 6},
    truss_node_offset=0.96,
    ax=False
)

opsv.plot_defo(
    sfac=False,
    nep=17,
    unDefoFlag=1,
    fmt_defo={'color': 'blue', 'linestyle': 'solid', 'linewidth': 1.2, 'marker': '', 'markersize': 1},
    fmt_undefo={'color': 'green', 'linestyle': (0, (1, 5)), 'linewidth': 1.2, 'marker': '', 'markersize': 1},
    fmt_defo_faces={'alpha': 0.5, 'edgecolors': 'k', 'linewidths': 1},
    fmt_undefo_faces={'alpha': 0.5, 'edgecolors': 'g', 'facecolors': 'w', 'linestyles': 'dotted', 'linewidths': 1},
    interpFlag=1,
    endDispFlag=0,
    fmt_nodes={'color': 'red', 'linestyle': 'None', 'linewidth': 1.2, 'marker': 's', 'markersize': 6},
    Eo=0,
    az_el=az_el,
    fig_wi_he=fig_wi_he,
    fig_lbrt=(0.1, 0.1, 0.9, 0.9),
    node_supports=True,
    ax=False
)

plt.show()