import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import math
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# Datos Generales diseño de zapatas

class ZapataConectada:
    def __init__(self):
        print("=" * 45)
        print("   INGRESO DE DATOS - ZAPATA CONECTADA")
        print("=" * 45)
        
        # Columna exterior
        print("\n  COLUMNA EXTERIOR:")
        self.PD1 = float(input("    PD1 (kg) [71200] : ") or "71200")
        self.PL1 = float(input("    PL1 (kg) [34000] : ") or "34000")
        self.b1  = float(input("    b1  (cm) [50]    : ") or "50")
        self.t1  = float(input("    t1  (cm) [60]    : ") or "60")
        
        # Columna interior
        print("\n  COLUMNA INTERIOR:")
        self.PD2 = float(input("    PD2 (kg) [122500]: ") or "122500")
        self.PL2 = float(input("    PL2 (kg) [58400] : ") or "58400")
        self.b2  = float(input("    b2  (cm) [50]    : ") or "50")
        self.t2  = float(input("    t2  (cm) [60]    : ") or "60")
        
        # Materiales y suelo
        print("\n  MATERIALES Y SUELO:")
        self.Gt    = float(input("    Gt    (kg/cm2) [2.40] : ") or "2.40")
        self.L     = float(input("    L     (m)      [6.8]    : ") or "6.8")
        self.Df    = float(input("    Df    (m)      [1.60] : ") or "1.60")
        self.db    = float(input("    db    (cm)     [1.91] : ") or "1.91")
        self.yterr = float(input("    yterr (kg/m3)  [1900] : ") or "1900")
        self.ycon  = float(input("    ycon  (kg/m3)  [2400] : ") or "2400")
        self.Fc    = float(input("    F'c   (kg/cm2) [210]  : ") or "210")
        self.Fy    = float(input("    Fy    (kg/cm2) [4200] : ") or "4200")
        self.SC    = float(input("    S/C   (kg/m2)  [400]  : ") or "400")
        self.piso  = float(input(f"   piso  (Kg/m2)  [300]  : ") or  "300") 
        
        
        #Kg/m2
        
        #Coeficiente de verificacion
        self.phi_corte     = 0.85
        self.phi_deflexion = 0.90

    def calcular_altura_zapata(self):

        """Longitud de dasarrollo y altura de zapata"""

        self.Ld = 0.08 * (self.Fy * self.db) / (self.Fc**0.5)  #cm 
        Hz = self.Ld + 10                                      #cm
        self.Hz = math.ceil(Hz/10) * 10
        
        #cm (redondeado)
        self.d = self.Hz - 10                  #cm
        return self.Hz, self.d, self.Ld

    def calcular_esfuerzo_neto(self):
        """Esfuerzo y Gn"""
        Grell = ((self.Df - self.Hz/100) * self.yterr)/10000        # Kg/cm2
        Gzap = (self.ycon * (self.Hz/100))/10000                    # kg/cm2
        Gsc = self.SC/10000                                         # kg/cm2
        Gpiso = self.piso/10000
        self.Gn = self.Gt - Grell - Gzap - Gsc - Gpiso
        return self.Gn
    
    def calcular_dimension_A(self):
        """Dimencion longitudinal de zapata exterior"""
        P1 = self.PD1 + self.PL1 
        A  = math.sqrt((0.6 * P1)/self.Gn)  #cm
        self.A = math.ceil(A / 10) * 10     #cm
        return self.A
    
    def calcular_viga_conexion(self):
        """Dimencionamiento de la Viga de Conexción"""
        
        #Altu de viga
        P1 = self.PD1 + self.PL1       #kg
        h = self.L/7                   #m    
        self.hv =math.ceil(h * 10)/10  #m
        
        #ancho por poroporcion 
        bv1 = h/2                      #m
        
        #ancho por carga                             
        bv2 = P1 / (31000 * self.L )   #m
        
        #Se elige el mayor
        self.bv = math.ceil(max(bv1 , bv2)*10)/10
        
        return self.hv , self.bv
    
    def calculo_dimencion_B(self):
        """Dimencion transversal B y reaccion Rn"""
        
        # Pesos sobre la viga (Tn/m)
        Wcon     = (self.ycon/1000)  * (self.hv) * (self.bv)        #tn/m
        Wrell    = (self.yterr/1000)*(self.bv)*(self.Df - self.hv - 0.1)     #tn/m
        self.Wv  = Wcon + Wrell
        
        # Carga total en tonelas
        P1 = (self.PD1 + self.PL1)/1000      #Kg ->>> Tn
        
        #Distancias para suma M2 = 0
        L_total = self.L + (self.t1/100)*0.5  
        brazo_Rn = (self.L + ((self.t1/2)/100)) - (self.A/100)/2
        
        # Reacción Rn para M2=0
        self.Rn = (P1*self.L + (self.Wv * L_total**2)/2)/brazo_Rn
        
        
        
       
        #Área y dimensión de B
        Az = (self.Rn * 1000/self.Gn)          #kg
        B_calc = Az/self.A                     #cm
        B_minimo = 2 * self.A                  #recomendado B > 2A
        
        self.B = math.ceil(max(B_calc , B_minimo)/10)*10   #redondeado
        
        # lados m1 y n1 de la columna exterior
        
        self.n1 = (self.A - self.t1)
        self.m1 = (self.B - self.b1)/2
          
        return self.Wv , self.Rn , self.B , self.m1 , self.n1
    
    def calculo_zapata_interior(self):
        """Dimensión de la zapata interior"""
        
        #Área de la zapata (cm2)
        P2 = self.PD2 + self.PL2       #kg
        self.Az2 = P2/self.Gn          #cm2
        
        # m = n resolvemos ax2 +bx +c = 0
        a = 4
        b = 2 * self.b2 + 2 * self.t2
        c = (self.b2 * self.t2) - self.Az2
        
        # numpy resuleve la ecuación y devuelve las dos raices
        raices = np.roots ([a, b , c])
        
        #nos quedamos con la raiz positiva
        m = max (raices)
        self.L1_calculado = 2* m + self.t2
        self.L1 = math.ceil(self.L1_calculado/5) * 5    #cm
        self.m2 = ( self.L1 - self.t1 )  /2             #cm
        self.n2 = self.m2               #cm
        
        # calculo de L1 y L2 
        
        self.L2 = 2 * self.n2 + self.b2      #cm
        
        
        return self.Az2, self.m2, self.n2, self.L1, self.L2
    
    def presión_neta_de_diseño(self):
        
        #Zapata exterior
        self.P1u = 1.4*self.PD1 + 1.7 * self.PL1  #Kg
        self.Wn1 = self.P1u /(self.A * self.B)  #Kg/cm2
        
        #Zapata interior
        self.P2u = 1.4*self.PD2 + 1.7 * self.PL2    #Kg
        self.Wn2 = self.P2u /(self.L1 * self.L2)  #kg/cm2
        
        return  self.P1u, self.P2u  ,self.Wn1, self.Wn2
    
    def verificar_altura_zapata(self):
        
        """Por efecto de cortante"""
        
        #Zapata exterior
        
        dc1 = (self.Wn1*self.m1)/(self.Wn1+0.4505*math.sqrt(self.Fc))
        self.d1 = dc1           #cm
        self.Hz1 = dc1 + 10     #cm
        
        #zapata interior
        
        dc2 = (self.Wn2*self.m2)/(self.Wn2+0.4505*math.sqrt(self.Fc))
        self.d2 = dc2           #cm
        self.Hz2 = dc2 + 10     #cm
        
        #Elegir el mayor entre propuestos de exterior e interior
        d_max= max(self.d, self.d1,self.d2)
        
        #Redondea el mayor 
        self.d_cortante = math.ceil(d_max/5)*5    #cm
        self.Hz_cortante = self.d_cortante + 10   #cm
        
        return self.d1, self.Hz1 , self.d2, self.Hz2, self.d_cortante, self.Hz_cortante
    
    def verificación_por_punzonamiento(self):
        """Verificacion por punzonamiento"""
        
        d1 = self.d_cortante
        
        #Zapata exterior 
        while True :
            
            Vu1 = self.P1u - self.Wn1*(self.t1 + d1/2)*(self.b1 + d1)       #kg
            bo1 = 2*(self.t1 + d1/2) + (self.b1 + d1)                       #cm
            Vc1 = self.phi_corte * 1.06  * np.sqrt(self.Fc) * bo1 * d1     #Kg
            
            if Vu1 <= Vc1 :
                break
            else:
                d1 += 5 
        self.d1_punz = d1
        self.Vu1 = Vu1
        self.bo1 = bo1
        self.Vc1 = Vc1
        
        #Zapata interior
        
        d2 = self.d_cortante

        while True:
           
           Vu2 = self.P2u - self.Wn2 * (self.t2 + d2) *(self.b2 + d2)
           bo2 = 2 * (self.t2 + d2) + 2 * (self.b2 + d2)
           Vc2  = self.phi_corte * 1.06 * np.sqrt(self.Fc) * bo2  * d2
           
           if  Vu2 <= Vc2 :
               break
           else :
               d2 += 5
               
        self.d2_punz = d2
        self.Vu2 = Vu2
        self.bo2 = bo2
        self.Vc2 = Vc2
        
        # en verificar_punzonamiento → d final
        self.d_final  = max(self.d1_punz, self.d2_punz)
        self.Hz_final = self.d_final + 10
        
        return self.Vu1, self.bo1, self.Vc1, self.Vu2, self.bo2, self.Vc2, self.d_final,self.Hz_final
        
    def calcular_acero_de_zapata_exterior(self):
        """Acero zapata exterior"""
        
        # Momentos de diseño
        M1 = self.Wn1 * self.A * (self.m1**2/2 )    #kg.cm - Lado A
        M2 = self.Wn1 * self.B * (self.n1**2/2 )    #kg.cm - Lado B
        
        # Acero longitudinal Lado A
        
        W1 = 0.85 - math.sqrt( 0.7225 - (1.7*M1)/(self.phi_deflexion*self.Fc*self.A*self.d_final**2))
        As1_1 = W1 * self.A * self.d_final * (self.Fc/self.Fy)
        Asmin1_1 = 0.0018 * self.Hz_final * self.A
        self.As1_ext = max(As1_1, Asmin1_1)
        
        # Acero transversal Lado B
        
        W2 = 0.85 - math.sqrt( 0.7225 - (1.7*M2)/(self.phi_deflexion*self.Fc*self.B*self.d_final**2))
        As2_1 = W2 * self.B * self.d_final * (self.Fc/self.Fy)
        Asmin2_1 = 0.0018 * self.Hz_final * self.B
        self.As2_ext = max(As2_1, Asmin2_1)
        
        self.M1_ext = M1
        self.M2_ext = M2
        
        return self.As1_ext, self.As2_ext
    
    def calcular_acero_de_zapata_interior(self):
        """Acero zapata interior"""
        
        # Momentos de diseño
        M1 = self.Wn2 * self.L1 * (self.m2**2/2 )    #kg.cm - Lado L1
        M2 = self.Wn2 * self.L2 * (self.n2**2/2 )    #kg.cm - Lado L2
        
        # Acero longitudinal Lado L1
        
        W1 = 0.85 - math.sqrt( 0.7225 - (1.7*M1)/(self.phi_deflexion*self.Fc*self.L1*self.d_final**2))
        As1_2 = W1 * self.L1 * self.d_final * (self.Fc/self.Fy)
        Asmin1_2 = 0.0018 * self.Hz_final * self.L1
        self.As1_intr = max(As1_2, Asmin1_2)
        
        # Acero transversal Lado L2
        
        W2 = 0.85 - math.sqrt( 0.7225 - (1.7*M2)/(self.phi_deflexion*self.Fc*self.L2*self.d_final**2))
        As2_2 = W2 * self.L2 * self.d_final * (self.Fc/self.Fy)
        Asmin2_2 = 0.0018 * self.Hz_final * self.L2
        self.As2_intr = max(As2_2, Asmin2_2)
        
        self.M1_intr = M1
        self.M2_intr = M2
        
        return self.As1_intr, self.As2_intr  
        
    def reporte_consola(self):
        print("=" * 55)
        print("   ZAPATA CONECTADA - PREDIMENCIONAMIENTO")
        print("=" * 55)
        
        # DATOS GENERALES
        print("\nDATOS GENERALES")
        print(f" Columna exterior : PD1 = {self.PD1} kg, PL1 = {self.PL1} kg")
        print(f" Columna interior : PD2 = {self.PD2} kg, PL2 = {self.PL2} kg")
        print(f" Gt  = {self.Gt} Kg/cm2    L  = {self.L} m   Df = {self.Df} m ")
        print(f" F'c = {self.Fc} kg/cm2    Fy = {self.Fy} kg/cm2")
        
        #a) LONGITUD DE DESAROLLO Y ALTURA
        print("\n A) LONGITUD DE DESARROLLO Y ALTURA")
        print(f" Ld = {self.Ld:.0f} cm")
        print(f" d  = {self.d:.0f}  cm")
        print(f" Hz = {self.Hz:.0f} cm")
        
        #b) ESFUERZO FNETO
        print("\n b) ESFUERZO NETO")
        print(f" Gn = {self.Gn:.4f} kg/cm2")
        
        #c) DIMENCIONAMIENTO LONGITUD A
        print("\n c) DIMENCIONAMIENTO LONGITUD A")
        print(f"  A = {self.A:.2f} cm")
        
        #d) Dimencionamiento de viga
        print("\n d) DIMENCIONAMIENTO DE VIGA")
        print(f" hv = {self.hv:.2f} m")
        print(f" bv = {self.bv:.2f} m")
        
        #e) DIMENSION TRANSVERSAL B
        print("\n e) Dimensión Transversal (B)")
        print(f"  Wv = {self.Wv:.2f} Tn/m")
        print(f"  Rn = {self.Rn:.2f} Tn")
        print(f"  B  = {self.B:.2f} cm")
        print(f"  m1 = {self.m1:.0f} cm  n1 = {self.n1:.0f} cm")
        
        #f) ZAPATA INTERIOR
        print("\n  f) Dimensión Zapata Interior (L1 x L2)")
        print(f"     Az2 = {self.Az2:.2f} cm²")
        print(f"     m2  =  {self.m2:.0f} cm")
        print(f"     n2  =  {self.n2:.0f} cm")
        print(f"     L1  = {self.L1:.0f} cm")
        print(f"     L2  = {self.L2:.0f} cm")
        
        #g) PRESION NETA DE DISEÑO
        print("\n  g) Presión neta de diseño")
        print(" Pu = 1.4 PD + 1.7 PL")
        print(f"     P1u = {self.P1u:.2f} kg  ->  Wn1 = {self.Wn1:.4f} kg/cm²")
        print(f"     P2u = {self.P2u:.2f} kg  ->  Wn2 = {self.Wn2:.4f} kg/cm²")
        
        # h) VERIFICACION POR CORTANTE
        print("\n  h) Verificación de altura por Cortante")
        print(f"     Zapata exterior : d1 = {self.d1:.2f} cm  Hz1 = {self.Hz1:.2f} cm")
        print(f"     Zapata interior : d2 = {self.d2:.2f} cm  Hz2 = {self.Hz2:.2f} cm")
        print("       Despues de la verificación por cortante")
        print(f"     → d  adoptado = {self.d_cortante:.0f} cm")
        print(f"     → Hz adoptado = {self.Hz_cortante:.0f} cm")
        
        # j) VERIFICACION POR PUNZONAMIENTO
        print("\n  j) Verificación por Punzonamiento")
        print(f"     Exterior: Vu={self.Vu1:.2f} kg  <=  Vc={self.Vc1:.2f} kg  ✓")
        print(f"     Interior: Vu={self.Vu2:.2f} kg  <=  Vc={self.Vc2:.2f} kg  ✓")
        print("       Despues de la verificación por punzonamiento")
        print(f"     -> d  final = {self.d_final:.0f} cm")
        print(f"     -> Hz final = {self.Hz_final:.0f} cm")
        
        # k) ACERO ZAPATA EXTERIOR
        print("\n  k) Diseño de Acero - Zapata Exterior")
        print(f"     M1  = {self.M1_ext:.2f} kg·cm" )
        print(f"     As1 = {self.As1_ext:.2f} cm²  (Lado A - Acero longitudinal)")
        print()
        print(f"     M2  = {self.M2_ext:.2f} kg·cm ")
        print(f"     As2 = {self.As2_ext:.2f} cm²  (Lado B - Acero transversal)")

        # l) ACERO ZAPATA INTERIOR
        print("\n  l) Diseño de Acero - Zapata Interior")
        print(f"     M1  = {self.M1_intr:.2f} kg·cm")
        print(f"     As1 = {self.As1_intr:.2f} cm²  (Lado L1 - Acero longitudinal)")
        print()
        print(f"     M2  = {self.M2_intr:.2f} kg·cm ")
        print(f"     As2 = {self.As2_intr:.2f} cm²  (Lado L2 - Acero transversal)")
        
# Diseño de viga de conexión 
class VigaConexion :
    
    def __init__(self, zapata):
        
        # recibe objetos de zapata completo
        self.z     = zapata
        self.bv    = zapata.bv
        self.hv    = zapata.hv
        self.L     = zapata.L
        self.P1u   = zapata.P1u
        self.A     = zapata.A
        self.t1    = zapata.t1
        self.ycon  = zapata.ycon
        self.yterr = zapata.yterr
        self.Df    = zapata.Df
        self.Fc    = zapata.Fc
        self.Fy    = zapata.Fy
        self.phi_flexion = zapata.phi_deflexion
        self.d_v = self.hv - 0.1     #m
        
        
    def calculo_cargas_viga(self):
        """Carga última de la viga"""
        
        #a) Cargar ultima de la viga
        self.Wvu = self.bv * self.hv * self.ycon * 1.4 + self.bv * (self.Df - self.hv - 0.1) * self.yterr * 1.4
        
        #b) Carga ultima neta (Wnu) de la viga
        self.wnu = (self.P1u * self.L + 0.5 * ((self.L + 0.5 * self.t1/100)**2) * self.Wvu)/((self.A/100) * (self.L + 0.5 * (self.t1/100) - 0.5*(self.A/100)))
        
        #c) sección de momento Máximo de Diseño Xo < A
        self.Xo = self.P1u/(self.wnu - self.Wvu)
        self.cumple_Xo = self.Xo <= (self.A / 100)
        
        #d) Calculo del momento de diseño:
        self.M_v = self.P1u* (self.Xo - 0.5*(self.t1/100)) - 0.5*(self.wnu-self.Wvu)*(self.Xo**2)
        
        #e) Area de acero de la viga de conexcion 
        self.w_v = 0.85 - np.sqrt(0.7225 - ((1.7 * self.M_v * 100 )/(self.phi_flexion*self.Fc*(self.bv*100)*((self.d_v*100)**2))))
        
        self.As_posi = self.w_v *(self.bv*100)*(self.d_v*100)*(self.Fc/self.Fy)
        self.As_min      = (14/self.Fy )*(self.bv*100)*(self.d_v*100)
        self.As_positivo = max (self.As_posi, self.As_min)
        self.As_negativo = 0.5 *  self.As_positivo
        
        return self.Wvu, self.wnu, self.Xo, self.As_positivo,self.As_negativo, self.As_min, self.cumple_Xo
        
    def reporte_consola_v(self):
            
        print("=" * 45)
        print("   DISEÑO VIGA DE CONEXIÓN")
        print("=" * 45)
        print(f"  hv  = {self.hv:.2f} m")
        print(f"  bv   = {self.bv:.2f}  m")
        print(f"  d_v  = {self.d_v:.2f} m")
        print(f"  Wvu  = {self.Wvu:.2f} kg/m")
        print(f"  Wnu  = {self.wnu:.2f} kg/m")
        print(f"  Xo   = {self.Xo:.2f} m")
        if self.cumple_Xo:
            print(f"  Xo < A = {self.A/100:.2f} m  ✓ Se recomienda viga de cimentación")
        else:
            print(f"  Xo > A = {self.A/100:.2f} m  ✗ NO se recomienda viga de cimentación")
        print(f"  M_v  = {self.M_v:.2f} kg·cm")
        print(f"  w_v  = {self.w_v:.6f}")
        print(f"  As(+)= {self.As_positivo:.2f} cm²")
        print(f"  As(-)= {self.As_negativo:.2f} cm²")
        print(f"  Asmin= {self.As_min:.2f} cm²")
        
        print("\n" + "=" * 55)
        print("                FIN DEL REPORTE")
        print("=" * 55)
        
class ReportePDF:
    def __init__(self, zapata, viga):
        self.z = zapata
        self.v = viga
        self.nombre = "Reporte_Zapata_Conectada.pdf"
        
        # estilos
        self.styles = getSampleStyleSheet()
        self.estilo_titulo = ParagraphStyle('titulo',
            fontSize=14, alignment=TA_CENTER, fontName='Helvetica-Bold')
        self.estilo_seccion = ParagraphStyle('seccion',
            fontSize=11, fontName='Helvetica-Bold', textColor=colors.darkblue)
        self.estilo_normal = ParagraphStyle('normal',
            fontSize=9, fontName='Helvetica', leading=14)
    
    def generar(self):
        doc = SimpleDocTemplate(self.nombre, pagesize=A4)
        story = []
        
        # título
        story.append(Paragraph("ZAPATA CONECTADA - PREDIMENSIONAMIENTO", self.estilo_titulo))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.darkblue))
        story.append(Spacer(1, 0.3*cm))
        
        # llamar secciones
        self._datos_generales(story)
        #self._resultados(story)
        #self._viga(story)
        
        doc.build(story)
        print(f"PDF generado: {self.nombre}")
    
    def _datos_generales(self, story):
        story.append(Paragraph("DATOS GENERALES", self.estilo_seccion))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
        story.append(Spacer(1, 0.2*cm))
        
        datos = [
            f"Columna exterior: PD1 = {self.z.PD1} kg,  PL1 = {self.z.PL1} kg",
            f"Columna interior: PD2 = {self.z.PD2} kg,  PL2 = {self.z.PL2} kg",
            f"Gt = {self.z.Gt} kg/cm2    L = {self.z.L} m    Df = {self.z.Df} m",
            f"F'c = {self.z.Fc} kg/cm2    Fy = {self.z.Fy} kg/cm2",
        ]
        for d in datos:
            story.append(Paragraph(d, self.estilo_normal))
        story.append(Spacer(1, 0.3*cm))
    
if __name__== "__main__":
    z = ZapataConectada()
    z.calcular_altura_zapata()
    z.calcular_esfuerzo_neto()
    z.calcular_dimension_A()
    z.calcular_viga_conexion()
    z.calculo_dimencion_B()
    z.calculo_zapata_interior()
    z.presión_neta_de_diseño()
    z.verificar_altura_zapata()
    z.verificación_por_punzonamiento()
    z.calcular_acero_de_zapata_exterior()
    z.calcular_acero_de_zapata_interior()
    z.reporte_consola()
    
    v = VigaConexion(z)
    v.calculo_cargas_viga()
    v.reporte_consola_v()
    
    # preguntar si quiere PDF
    respuesta = input("\n¿Desea generar el reporte PDF? (s/n): ")
    if respuesta.lower() == "s":
        pdf = ReportePDF(z, v)
        pdf.generar()
    else:
        print("PDF no generado.")
        
    
    
    
    