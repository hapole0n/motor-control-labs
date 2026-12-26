[English](details.md) | Polski

# Nastawy, zapasy i pętla położenia

Powrót do [pierwszej strony](../README.pl.md). Wyniki symulacji są w pliku [results.json](../results.json).

## Nastawy ze wzorów

Nowe wypełnienie zaczyna działać jeden okres mostka po pomiarze, a impuls leży w środku okresu. Razem daje to opóźnienie 1,5 okresu, T = 150 us.

- Pętla prądu, optimum modułu: `kp = L / (2 T Vdc)`, a zero regulatora skraca stałą czasową L/R uzwojenia. Zostaje pętla otwarta `exp(-s T) / (2 T s)`. Przecina 1 przy `1 / (4 pi T)` = 531 Hz, gdzie opóźnienie zabiera pół radiana, więc zapas fazy wynosi 90 - 28,6 = 61,4 stopnia dla każdego silnika.
- Pętla prędkości, optimum symetryczne: `kp = J / (2 k Tw)`, `Ti = 4 Tw`, gdzie Tw = 0,8 ms to suma małych opóźnień, a k to moment na amper.

![Wzmocnienie i faza otwartych pętli prądu i prędkości z zaznaczonymi zapasami](assets/bode.png)

Podręcznik podaje przeregulowanie obu pętli dla małego skoku. Symulacja z prawdziwym przełączaniem daje podobne wartości:

| Mały skok | Symulacja | Podręcznik |
|---|---:|---:|
| prąd | 3,7 % | 4,3 % |
| prędkość | 49,8 % | 43,4 % |
| prędkość z filtrem wartości zadanej | 6,6 % | 8,1 % |

We wszystkich przebiegach kaskady na pierwszej stronie filtr jest włączony. Po skoku obciążenia o 10 N m prędkość spada o 1,2 rad/s i po 9 ms wraca do granicy 0,2 rad/s.

## Trzy złe nastawy

### Regulator prędkości, obie nastawy

![Nastawy 20 razy za małe, ze wzoru, 5 razy za duże](assets/gain_speed.webp)

Regulator z małym wzmocnieniem reaguje późno i słabo. Z dużym reaguje tak mocno, że opóźnienie pętli prądu wystarcza, żeby zaczął drgać.

![Wzmocnienie i faza pętli prędkości dla trzech nastaw, z zaznaczonym zapasem](assets/wrong_gains.png)

Górny wykres pokazuje, jak mocno pętla odpowiada na uchyb, który waha się z daną częstotliwością. Najważniejsze jest miejsce, w którym krzywa przecina 0 dB. Dolny wykres mówi, o ile odpowiedź jest tam spóźniona. Przy -180 stopniach korekta przychodzi, gdy uchyb zdążył już zmienić znak, więc go powiększa. Wzór ustawia przecięcie blisko najwyższego punktu dolnej krzywej, gdzie zostają 34 stopnie zapasu. Przy nastawach 20 razy za małych zostaje 13 stopni. Przy 5 razy za dużych odpowiedź przychodzi o 59 stopni za późno.

### Regulator prędkości, tylko całka

![Bez całki, całka ze wzoru, całka 10 razy za duża](assets/gain_integral.webp)

Bez całki regulator żąda prądu tylko wtedy, gdy jest uchyb. Przy 15 N m prędkość zostaje o 1,1 rad/s za niska. Całka usuwa ten błąd. Gdy jest 10 razy za duża, prędkość pod obciążeniem waha się i spada do 92 rad/s, a prąd skacze między hamowaniem a ograniczeniem 30 A.

### Regulator położenia

![Wzmocnienie położenia 10 razy za małe, ze wzoru, 10 razy za duże](assets/gain_position.webp)

Ruch ma 10 stopni, wskazówka pokazuje go pięć razy szerzej. Małe wzmocnienie potrzebuje 0,50 s, a wzmocnienie ze wzoru 0,05 s. Przy dużym wał mija cel o 2,7 stopnia i nigdy się nie zatrzymuje, bo prąd potrzebuje czasu na zmianę znaku.

## Dwa czy trzy tranzystory

![Droga prądu w mostku przy obu sposobach sterowania](assets/bridge.gif)

To samo wypełnienie 0,30 i ta sama prędkość, częstotliwość zmniejszona do 200 Hz, żeby było coś widać. Przy dwóch tranzystorach prąd w przerwie płynie przez diodę, zatrzymuje się na zerze i silnik obraca się z rozpędu. Przy trzech w przerwie przewodzi Q2, prąd może zmienić kierunek, a silnik hamuje i oddaje energię do zasilania.

## Położenie

![Dziesięć obrotów wału: kąt, prędkość i prąd](assets/position.png)

Daleko od celu regulator położenia żąda takiej prędkości, z której silnik zdąży się zatrzymać przy 70 % pełnego momentu, a blisko celu prędkości proporcjonalnej do odległości. Dziesięć obrotów trwa 0,550 s bez przeregulowania. Przy 30 A żaden regulator nie zrobi tego szybciej niż w 0,489 s.
