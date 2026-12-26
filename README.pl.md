[English](README.md) | Polski

# motor-control-labs

![Animowany baner: przekrój obracającego się silnika prądu stałego, wskaźniki prędkości i prądu, oscyloskop](docs/assets/banner.gif)

[![CI](https://github.com/hapole0n/motor-control-labs/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/motor-control-labs/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-000080)](LICENSE)
![C and Python](https://img.shields.io/badge/C%20and%20Python-3.11%2B-008080)

Silnik prądu stałego, mostek H i trzy regulatory w kaskadzie: położenia, prędkości i prądu. Symulacja w C liczy każde przełączenie tranzystorów, a dziesięć sekund pracy napędu z krokiem jednej mikrosekundy zajmuje jej mniej niż sekundę. Nastawy wynikają ze wzorów. Silnik osiąga 100 rad/s w 0,13 s, a prąd zatrzymuje się na ograniczeniu 30 A.

Moje sprawozdanie z grudnia 2024 kończy się tak: „Sprzężenie prędkościowe zostało wykonane. Jednak nie wiem, jak zrealizować sprzężenie zwrotne prądowe i, tym bardziej, kaskadowe". Po dwóch latach wróciłem do tego silnika i zrobiłem jedno i drugie.

![Rozruch silnika z regulatorem ze sprawozdania i z kaskadą, obok siebie](docs/assets/race.gif)

Po lewej pracuje regulator ze sprawozdania. Linie to nowa symulacja, a białe punkty odczytałem z wykresu Simulinka w sprawozdaniu. Po prawej jest kaskada z tym samym silnikiem, zasilaniem i obciążeniem.

| Rozruch do 100 rad/s przy 5 N m | Największa prędkość | Największy prąd | W granicach 2 % po |
|---|---:|---:|---:|
| sprawozdanie, dwa tranzystory | 218,8 rad/s | 82,7 A | 1,49 s |
| sprawozdanie, trzy tranzystory | 218,8 rad/s | 82,7 A | 0,80 s |
| kaskada, taki sam rozruch | 100,5 rad/s | 30,0 A | 0,58 s |
| kaskada, wzbudzenie włączone wcześniej | 100,1 rad/s | 30,0 A | 0,13 s |

Tę tabelę wypisuje `drivelab start`. Wszystkie liczby z tej strony są w pliku [results.json](results.json), który tworzy `drivelab results`.

## Dlaczego stary regulator przekraczał prędkość

Regulator prędkości ustawiał wypełnienie mostka bezpośrednio i nie wiedział, że wypełnienie nie może być większe od 1. Przez cały rozruch jego całka rosła. Silnik minął 100 rad/s przy pełnym napięciu i przyspieszył o kolejne 119 rad/s, zanim całka zmalała. Potem tranzystor się zamknął, a silnik zwolnił z rozpędu do 34 rad/s, bo przy dwóch tranzystorach nic go nie hamuje.

## Jak działa kaskada

```mermaid
flowchart LR
    A[zadany kąt] --> P[położenie, P]
    P -->|zadana prędkość| S[prędkość, PI, 1 kHz]
    S -->|zadany prąd, najwyżej 30 A| C[prąd, PI, 10 kHz]
    C -->|wypełnienie| H[mostek H]
    H --> M[silnik DC]
    M -.->|prąd| C
    M -.->|prędkość| S
    M -.->|kąt| P
```

Regulator prędkości nie ustawia już napięcia. Żąda prądu, a to żądanie ma ograniczenie. Każdy regulator zatrzymuje całkę, gdy jego wyjście jest na ograniczeniu, a uchyb pcha je dalej.

### Nastawy ze wzorów

Nowe wypełnienie zaczyna działać jeden okres mostka po pomiarze, a impuls leży w środku okresu. Razem daje to opóźnienie 1,5 okresu, T = 150 us.

- Pętla prądu, optimum modułu: `kp = L / (2 T Vdc)`, a zero regulatora skraca stałą czasową L/R uzwojenia. Zostaje pętla otwarta `exp(-s T) / (2 T s)`. Przecina 1 przy `1 / (4 pi T)` = 531 Hz, gdzie opóźnienie zabiera pół radiana, więc zapas fazy wynosi 90 - 28,6 = 61,4 stopnia dla każdego silnika.
- Pętla prędkości, optimum symetryczne: `kp = J / (2 k Tw)`, `Ti = 4 Tw`, gdzie Tw = 0,8 ms to suma małych opóźnień, a k to moment na amper.

![Wzmocnienie i faza otwartych pętli prądu i prędkości z zaznaczonymi zapasami](docs/assets/bode.png)

Podręcznik podaje przeregulowanie obu pętli dla małego skoku. Symulacja z prawdziwym przełączaniem daje podobne wartości:

| Mały skok | Symulacja | Podręcznik |
|---|---:|---:|
| prąd | 3,7 % | 4,3 % |
| prędkość | 49,8 % | 43,4 % |
| prędkość z filtrem wartości zadanej | 6,6 % | 8,1 % |

We wszystkich przebiegach powyżej filtr jest włączony. Po skoku obciążenia o 10 N m prędkość spada o 1,2 rad/s i po 9 ms wraca do granicy 0,2 rad/s.

### Dwa czy trzy tranzystory

![Droga prądu w mostku przy obu sposobach sterowania](docs/assets/bridge.gif)

To samo wypełnienie 0,30 i ta sama prędkość, częstotliwość zmniejszona do 200 Hz, żeby było coś widać. Przy dwóch tranzystorach prąd w przerwie płynie przez diodę, zatrzymuje się na zerze i silnik obraca się z rozpędu. Przy trzech w przerwie przewodzi Q2, prąd może zmienić kierunek, a silnik hamuje i oddaje energię do zasilania.

### Położenie

![Dziesięć obrotów wału: kąt, prędkość i prąd](docs/assets/position.png)

Daleko od celu regulator położenia żąda takiej prędkości, z której silnik zdąży się zatrzymać przy 70 % pełnego momentu, a blisko celu prędkości proporcjonalnej do odległości. Dziesięć obrotów trwa 0,550 s bez przeregulowania. Przy 30 A żaden regulator nie zrobi tego szybciej niż w 0,489 s.

### Te same regulatory na liczbach całkowitych

W [core/pi.c](core/pi.c) każdy regulator jest w dwóch wersjach: podwójnej precyzji i na 32-bitowych liczbach całkowitych. W przebiegu z rozruchem, skokiem obciążenia i zmianą kierunku prędkości obu wersji różnią się najwyżej o 0,01 rad/s. Na ATmega328P z zegarem 16 MHz jeden krok regulatora prądu zajmuje 863 takty, czyli 54 us, więc mieści się w okresie mostka 100 us. Zmierzyłem to w symulatorze simavr skryptem [tools/avr_cycles.py](tools/avr_cycles.py), a nie na płytce.

## Czy to ten sam silnik

Odczytałem przebiegi z wykresów w starych sprawozdaniach i nałożyłem na nie nowy model.

- Laboratorium 8, dwa tranzystory: największy prąd 82,7 A w sprawozdaniu i 82,7 A tutaj, największa prędkość 218,1 i 218,8 rad/s. Prędkości różnią się o 0,8 rad/s (średnia kwadratowa). Jeden piksel starego wykresu to 1,4 rad/s.
- Laboratorium 8, trzy tranzystory: prąd hamowania -31,3 A w sprawozdaniu i -30,9 A tutaj. Szczyt prędkości w sprawozdaniu jest niższy o 5 rad/s i nie wiem dlaczego.
- Laboratorium 5: porównanie wykryło błąd.

![Prędkość i prąd z laboratorium 5, punkty ze sprawozdania i linie z nowego modelu](docs/assets/inductance.png)

W tamtym sprawozdaniu zamodelowałem jeden silnik dwa razy: na integratorach i na transmitancjach. Wykresy wyglądały podobnie, więc poszedłem dalej. Nie są takie same: jeden szczyt jest na 412 rad/s, drugi na 407. Nowy model daje drugi przebieg tylko z indukcyjnością 0,0028 H. W zadaniu było 0,028 H.

## Co poszło źle i co zmieniłem

| Gdzie | Błąd | Teraz |
|---|---|---|
| laboratorium 5, 2024 | indukcyjność dziesięć razy za mała w drugim modelu | znaleziony po nałożeniu przebiegów, dowód jest w `tests/test_reports.py` |
| laboratorium 8, 2024 | całka bez ograniczenia, przeregulowanie 119 %, prąd 83 A | ograniczenia i zatrzymywana całka w każdym regulatorze |
| laboratorium 8, 2024 | w sprawozdaniu jest 100 RPM, a sygnał był w rad/s, więc silnik kręcił się z prędkością 955 obr./min | jednostki w nazwach wszystkich kolumn |
| laboratorium 1, 2024 | prąd kondensatora 14 razy za mały i ze złym znakiem fazy | `circuits.py` z impedancją zespoloną |
| to repozytorium | pierwsza pętla położenia, dobrana na dziesięciu obrotach, przy ruchu o 0,7 stopnia mijała cel o 31 %, bo prąd zmienia znak dopiero po 7 ms | wzmocnienie o połowę mniejsze, testy dla siedmiu odległości od 0,7 stopnia do 25 obrotów |
| to repozytorium | pierwszy odczyt starych wykresów gubił prąd 0 A, bo linia jest tam ciemniejsza | niższy próg i jasność jako waga w `tools/read_scope.py` |

## Uruchomienie

Potrzebny jest kompilator C.

```bash
git clone https://github.com/hapole0n/motor-control-labs
cd motor-control-labs
pip install -e ".[test]"
drivelab start
drivelab tune --fpwm 20000 --divide 5
drivelab position --turns 3
pytest
```

W Pythonie:

```python
from drivelab import Config, run, tune

c = Config(mode="speed", fpwm=20_000)
r = run(c.with_(gains=tune(c).dict()), 1.0, ref=100, load=lambda t: 10.0 * (t > 0.5))
print(r.w[-1], r.i.max())
```

Notatnik [notebooks/cascade.ipynb](notebooks/cascade.ipynb) pokazuje cały napęd na wykresach.

## Układ repozytorium

```text
core/        drive.c: silnik, mostek i pętle, pi.c: regulatory w obu wersjach
src/drivelab motor, drive (połączenie z C), tune, experiments, ode, circuits, wiersz poleceń
firmware/    pomiar regulatorów na ATmega328P
coursework/  kod MATLAB ze sprawozdań, bez zmian
data/        przebiegi odczytane ze starych wykresów (docs/simulink)
tests/       47 testów: bilans energii, algebra, zapasy, ograniczenia, liczby całkowite, stare sprawozdania
tools/       odczyt wykresów, takty zegara, rysunki z tej strony
```

## Ograniczenia

- To tylko symulacja. Prawdziwy silnik nie był podłączony.
- Silnik jest gotowym zestawem parametrów z biblioteki Simulinka: stałe parametry, brak nasycenia żelaza, brak nagrzewania.
- Zasilanie jest idealne i przyjmuje energię hamowania. Prawdziwe wymaga rezystora hamowania albo akumulatora.
- Z enkoderem 1000 linii i bez filtru prąd tętni o 3,5 A, z filtrem 2 ms o 0,7 A, ale wtedy skok obciążenia kosztuje 2,8 rad/s zamiast 1,3. Tabele powyżej zakładają idealne czujniki.

## O projekcie

Laboratoria z przedmiotu Modelowanie i symulacja układów czasu rzeczywistego, Politechnika Lubelska, jesień 2024. Symulację w C, kaskadę i testy napisałem w grudniu 2026.

Oleh Kropyva, mail@kropyva.com
