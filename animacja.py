import sys
import math
from PyQt5.QtWidgets import QApplication, QWidget
from PyQt5.QtCore import Qt, QTimer, QPointF
from PyQt5.QtGui import QPainter, QColor, QPen, QPainterPath



class Rura:
    def __init__(self, punkty, grubosc=12, kolor=Qt.gray):
        # Konwersja listy krotek na obiekty QPointF
        self.punkty = [QPointF(float(p[0]), float(p[1])) for p in punkty]
        self.grubosc = grubosc
        self.kolor_rury = kolor
        self.kolor_cieczy = QColor(0, 180, 255)
        self.czy_plynie = False

    def draw(self, painter):
        if len(self.punkty) < 2:
            return

        path = QPainterPath()
        path.moveTo(self.punkty[0])
        for p in self.punkty[1:]:
            path.lineTo(p)

        # Rysowanie obudowy rury
        pen_rura = QPen(self.kolor_rury, self.grubosc, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen_rura)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)

        # Rysowanie cieczy w srodku (jesli plynie)
        if self.czy_plynie:
            pen_ciecz = QPen(self.kolor_cieczy, self.grubosc - 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            painter.setPen(pen_ciecz)
            painter.drawPath(path)

    def ustaw_przeplyw(self, plynie):
        self.czy_plynie = plynie



class Zbiornik:
    def __init__(self, x, y, width=100, height=140, nazwa=""):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.nazwa = nazwa

        self.pojemnosc = 100.0
        self.aktualna_ilosc = 0.0
        self.poziom = 0.0

    def dodaj_ciecz(self, ilosc):
        wolne = self.pojemnosc - self.aktualna_ilosc
        dodano = min(ilosc, wolne)
        self.aktualna_ilosc += dodano
        self.aktualizuj_poziom()
        return dodano

    def usun_ciecz(self, ilosc):
        usunieto = min(ilosc, self.aktualna_ilosc)
        self.aktualna_ilosc -= usunieto
        self.aktualizuj_poziom()
        return usunieto

    def aktualizuj_poziom(self):
        self.poziom = self.aktualna_ilosc / self.pojemnosc

    def czy_pusty(self):
        return self.aktualna_ilosc <= 0.1

    def czy_pelny(self):
        return self.aktualna_ilosc >= self.pojemnosc - 0.1

    # Punkty zaczepienia dla rur
    def punkt_gora_srodek(self):
        return (self.x + self.width / 2, self.y + 2)

    def punkt_dol_srodek(self):
        return (self.x + self.width / 2, self.y + self.height - 2)



    def draw(self, painter):
        # Rysowanie cieczy
        if self.poziom > 0:
            h_cieczy = self.height * self.poziom
            y_start = self.y + self.height - h_cieczy

            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 120, 255, 200))
            painter.drawRect(int(self.x + 3), int(y_start), int(self.width - 6), int(h_cieczy - 2))

            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 0, 0, 80))
            painter.drawRect(int(self.x + 3), int(self.y + 3),
                 int(self.width - 6), int(self.height - 6))


        # Rysowanie obrysu
        pen = QPen(Qt.white, 4)
        pen.setJoinStyle(Qt.MiterJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(int(self.x), int(self.y), int(self.width), int(self.height))

        # Podpis
        painter.setPen(Qt.white)
        painter.drawText(int(self.x), int(self.y - 10), self.nazwa)

class Pompa:
    def __init__(self, x, y, promien=18):
        self.x = x
        self.y = y
        self.promien = promien
        self.wlaczona = False
        self.faza = 0.0  # do animacji

    def draw(self, painter):
        # Obudowa
        painter.setPen(QPen(Qt.white, 3))
        painter.setBrush(QColor(60, 60, 60))
        painter.drawEllipse(self.x - self.promien,
                            self.y - self.promien,
                            self.promien * 2,
                            self.promien * 2)

        # Wirnik (animowany)
        if self.wlaczona:
            self.faza += 0.3
            kolor = QColor(0, 200, 255)
        else:
            kolor = QColor(120, 120, 120)

        painter.setPen(QPen(kolor, 3))

        for i in range(4):
            angle = self.faza + i * 1.57
            dx = self.promien * 0.7 * math.cos(angle)
            dy = self.promien * 0.7 * math.sin(angle)

            painter.drawLine(
                int(self.x),
                int(self.y),
                int(self.x + dx),
                int(self.y + dy)
                )


class SymulacjaKaskady(QWidget):
    def __init__(self):
        super().__init__()
        
        self.start_z1 = 100.0
        self.start_z2 = 70.0
        self.start_z3 = 40.0
        self.start_z4 = 0.0

        self.flow_speed = 0.6
        self.pompa_start = True
        
        self.setWindowTitle("Kaskada: Gora -> Dol")
        self.setFixedSize(900, 800)  
        self.setStyleSheet("background-color: #222;")

        # Konfiguracja zbiornikow (schodkowo)
        self.z1 = Zbiornik(50, 50, nazwa="Zbiornik 1")
        self.z2 = Zbiornik(350, 200, nazwa="Zbiornik 2")
        self.z3 = Zbiornik(650, 350, nazwa="Zbiornik 3")
        self.z4 = Zbiornik(350, 500, nazwa="Zbiornik 4")

        self.zbiorniki = [self.z1, self.z2, self.z3, self.z4]

        # Ustawienie poczatkowych ilosci
        self.z1.aktualna_ilosc = self.start_z1
        self.z2.aktualna_ilosc = self.start_z2
        self.z3.aktualna_ilosc = self.start_z3
        self.z4.aktualna_ilosc = self.start_z4

        for z in self.zbiorniki:
            z.aktualizuj_poziom()


        # Konfiguracja rur
        
        # Rura 1: Z1 (Dol)-> Z2 (Gora)
        p_start = self.z1.punkt_dol_srodek()
        p_koniec = self.z2.punkt_gora_srodek()
        mid_y = (p_start[1] + p_koniec[1]) / 2

        self.rura1 = Rura([
            p_start,
            (p_start[0], mid_y),
            (p_koniec[0], mid_y),
            p_koniec
        ])

        # Rura 2: Z2 (Dol)-> Z3 (Gora)
        p_start2 = self.z2.punkt_dol_srodek()
        p_koniec2 = self.z3.punkt_gora_srodek()
        mid_y2 = (p_start2[1] + p_koniec2[1]) / 2

        self.rura2 = Rura([
            p_start2,
            (p_start2[0], mid_y2),
            (p_koniec2[0], mid_y2),
            p_koniec2
        ])
        
        # Rura 3: Z3 (Dol)-> Z4 (Gora)
        p_start3 = self.z3.punkt_dol_srodek()
        p_koniec3 = self.z4.punkt_gora_srodek()
        mid_y3 = (p_start3[1] + p_koniec3[1]) / 2

        self.rura3 = Rura([
            p_start3,
            (p_start3[0], mid_y3),
            (p_koniec3[0], mid_y3),
            p_koniec3
        ])


        self.rury = [self.rura1, self.rura2, self.rura3]
        
        # Pompa (między Z1 a Z2)
        self.pompa = Pompa(200, 170)
        self.pompa.wlaczona = self.pompa_start


        # Timer i Sterowanie
        self.timer = QTimer()
        self.timer.timeout.connect(self.logika_przeplywu)
        self.timer.start(20)


    def logika_przeplywu(self):
        # Przeplyw Z1 -> Z2
        plynie_1 = False
        ilosc = self.flow_speed * (2.5 if self.pompa.wlaczona else 1.0)
        ilosc = self.z1.usun_ciecz(ilosc)
        if ilosc > 0:
            self.z2.dodaj_ciecz(ilosc)
            plynie_1 = True
        else:
            plynie_1 = False
        self.rura1.ustaw_przeplyw(plynie_1)


        # Przeplyw Z2-> Z3 (startuje dopiero gdy Z2 ma troche wody)
        plynie_2 = False
        if self.z2.aktualna_ilosc > 5.0 and not self.z3.czy_pelny():
            ilosc = self.z2.usun_ciecz(self.flow_speed)
            self.z3.dodaj_ciecz(ilosc)
            plynie_2 = True
        self.rura2.ustaw_przeplyw(plynie_2)
        
        # Przeplyw Z3 -> Z4
        plynie_3 = False
        if self.z3.aktualna_ilosc > 5.0 and not self.z4.czy_pelny():
            ilosc = self.z3.usun_ciecz(self.flow_speed)
            self.z4.dodaj_ciecz(ilosc)
            plynie_3 = True
        self.rura3.ustaw_przeplyw(plynie_3)


        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # Zbiorniki (najnizej)
        for z in self.zbiorniki:
            z.draw(p)

        # Rury (nad zbiornikami)
        for r in self.rury:
            r.draw(p)

        # Pompa (na wierzchu)
        self.pompa.draw(p)



if __name__ == '__main__':
    app = QApplication(sys.argv)
    okno = SymulacjaKaskady()
    okno.show()
    sys.exit(app.exec())