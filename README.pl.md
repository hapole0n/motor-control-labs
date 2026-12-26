[English](README.md) | Polski

# motor-control-labs

![Przekrój silnika prądu stałego: rozruch, obciążenie, zmiana kierunku i zatrzymanie. Obok wskaźniki, mostek H z drogą prądu i oscyloskop](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/motor-control-labs/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/motor-control-labs/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-000080)](LICENSE)
![C and Python](https://img.shields.io/badge/C%20and%20Python-3.11%2B-008080)

Moje sprawozdanie z grudnia 2024 kończy się tak: „Sprzężenie prędkościowe zostało wykonane. Jednak nie wiem, jak zrealizować sprzężenie zwrotne prądowe i, tym bardziej, kaskadowe”. Po dwóch latach wróciłem do tego silnika i teraz jest tu jedno i drugie.

To symulacja silnika prądu stałego, mostka H i trzech regulatorów w kaskadzie: położenia, prędkości i prądu. Silnik osiąga 100 rad/s w 0,13 s, a prąd zatrzymuje się na ograniczeniu 30 A. Rdzeń napisany w C liczy każde przełączenie tranzystorów z krokiem jednej mikrosekundy. Dziesięć sekund pracy napędu zajmuje mu mniej niż sekundę.

![Ten sam rozruch z regulatorem ze sprawozdania i z kaskadą: silniki, wskaźniki, prędkość i prąd](docs/assets/race.webp)

Po lewej pracuje regulator ze sprawozdania. Linie to nowa symulacja, a białe punkty odczytałem z wykresu Simulinka w sprawozdaniu. Po prawej jest kaskada z tym samym silnikiem, zasilaniem i obciążeniem.

| Rozruch do 100 rad/s przy 5 N m | Największa prędkość | Największy prąd | W granicach 2 % po |
|---|---:|---:|---:|
| sprawozdanie, dwa tranzystory | 218,8 rad/s | 82,7 A | 1,49 s |
| sprawozdanie, trzy tranzystory | 218,8 rad/s | 82,7 A | 0,80 s |
| kaskada, taki sam rozruch | 100,5 rad/s | 30,0 A | 0,58 s |
| kaskada, wzbudzenie włączone wcześniej | 100,1 rad/s | 30,0 A | 0,13 s |

Tę tabelę wypisuje `drivelab start`. Wyniki symulacji są w pliku [results.json](results.json), który tworzy `drivelab results`.

Stary regulator ustawiał wypełnienie mostka bezpośrednio i nie wiedział, że wypełnienie nie może być większe od 1. Przez cały rozruch jego całka rosła. Silnik minął 100 rad/s przy pełnym napięciu i przyspieszył o kolejne 119 rad/s, zanim całka zmalała. Potem zwolnił z rozpędu do 34 rad/s, bo przy dwóch tranzystorach nic go nie hamuje.

Na początku filmu wał obraca się do tyłu. Wzbudzenie jest włączane razem z mostkiem, a jego prąd rośnie powoli, więc przez chwilę obciążenie jest silniejsze od silnika: -3,7 rad/s ze starym regulatorem (-4,3 na wykresie ze sprawozdania) i -10,7 z kaskadą, która ogranicza prąd. Dlatego w ostatnim wierszu tabeli wzbudzenie jest włączone wcześniej.

## W środku mostka

![Dwie milisekundy pracy mostka: tranzystory się przełączają, podświetlona droga prądu się zmienia, prąd idzie za wartością zadaną](docs/assets/slow_motion.webp)

Film pokazuje 1,8 ms pracy pętli prądu, zwolnione 5000 razy. Regulator chce, żeby prąd zmienił się z -1 A na 1 A i z powrotem. Na początku silnik hamuje, a każdy impuls odsyła energię do zasilania. Po skoku regulator zostawia napięcie włączone przez kilka okresów, potem wraca do krótkich impulsów, które utrzymują 1 A. W drodze w dół odwraca napięcie.

## Hamowanie

![Wypełnienie maleje: przy dwóch tranzystorach silnik zwalnia z rozpędu, przy trzech hamuje i oddaje energię](docs/assets/braking.webp)

Wypełnienie spada z 0,70 do 0,30, nie ma obciążenia ani regulatora. Przy dwóch tranzystorach prąd w przerwie płynie przez diodę i nie może zmienić kierunku, więc silnik schodzi poniżej 100 rad/s dopiero po 2,46 s. Przy trzech tranzystorach wystarcza 0,19 s. Prąd dochodzi wtedy do -27 A, a z 374 J, które traci wał, 200 J wraca do zasilania.

Kaskada używa trzech tranzystorów. Zatrzymuje silnik ze 100 rad/s w 0,09 s.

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

Nastawy wynikają ze wzorów: dla prądu z optimum modułu, dla prędkości z optimum symetrycznego. W [docs/details.pl.md](docs/details.pl.md) jest wyprowadzenie, zapasy stabilności i pętla położenia, która obraca wał dziesięć razy w 0,550 s bez przeregulowania. Przy 30 A żaden regulator nie zrobi tego szybciej niż w 0,489 s.

W [core/pi.c](core/pi.c) każdy regulator jest w dwóch wersjach: podwójnej precyzji i na 32-bitowych liczbach całkowitych. W przebiegu z rozruchem, skokiem obciążenia i zmianą kierunku prędkości obu wersji różnią się najwyżej o 0,01 rad/s. Na ATmega328P z zegarem 16 MHz jeden krok regulatora prądu zajmuje 863 takty, czyli 54 us, więc mieści się w okresie mostka 100 us. Zmierzyłem to w symulatorze simavr skryptem [tools/avr_cycles.py](tools/avr_cycles.py), a nie na płytce.

## Gdy jedna nastawa jest zła

![Trzy silniki obok siebie: nastawy regulatora prędkości za małe, ze wzoru i za duże](docs/assets/gain_speed.webp)

Wszystkie trzy silniki ruszają do 100 rad/s, a po 0,4 s dostają obciążenie 15 N m. Przy nastawach 20 razy za małych prędkość długo się waha i pod obciążeniem spada do 94 rad/s. Przy nastawach ze wzoru spada do 98 i wraca. Przy 5 razy za dużych prąd pod obciążeniem waha się między 2 a 30 A (odchylenie standardowe 7,2 A).

Z zapasu wzmocnienia wynika, że pętla zacznie drgać przy nastawach 2,73 raza większych. W symulacji z prawdziwym przełączaniem dzieje się to przy 2,47. Te liczby wypisuje `drivelab gains`. Filmy o całce i o regulatorze położenia są w [docs/details.pl.md](docs/details.pl.md#trzy-złe-nastawy).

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
| to repozytorium | pierwsza pętla położenia, dobrana na dziesięciu obrotach, przy ruchu o 0,7 stopnia mijała cel o 31 %, bo prąd potrzebuje 7 ms, żeby przejść z 22 A na -26 A | wzmocnienie o połowę mniejsze, testy dla siedmiu odległości od 0,7 stopnia do 25 obrotów |
| to repozytorium | `margins` zawsze liczyło zapasy dla nastaw ze wzoru, także gdy napęd miał inne | bierze nastawy napędu, `tests/test_wrong_gains.py` |
| to repozytorium | pierwszy odczyt starych wykresów gubił prąd 0 A, bo linia jest tam ciemniejsza | niższy próg i jasność jako waga w `tools/read_scope.py` |

## Uruchomienie

Potrzebny jest kompilator C.

```bash
git clone https://github.com/hapole0n/motor-control-labs
cd motor-control-labs
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[test]"
drivelab start
drivelab tune --fpwm 20000 --divide 5
drivelab position --turns 3
drivelab brake
drivelab gains
pytest
```

W Pythonie:

```python
from drivelab import Config, run, tune

c = Config(mode="speed", fpwm=20_000)
r = run(c.with_(gains=tune(c).dict()), 1.0, ref=100, load=lambda t: 10.0 * (t > 0.5))
print(r.w[-1], r.i.max())
```

Notatnik [notebooks/cascade.ipynb](notebooks/cascade.ipynb) pokazuje cały napęd na wykresach. Potrzebuje `pip install -e ".[plots]" jupyter`.

## Układ repozytorium

```text
core/        drive.c: silnik, mostek i pętle, pi.c: regulatory w obu wersjach
src/drivelab motor, drive (połączenie z C), tune, experiments, ode, circuits, wiersz poleceń
firmware/    pomiar regulatorów na ATmega328P
coursework/  kod MATLAB ze sprawozdań, bez zmian
data/        przebiegi odczytane ze starych wykresów (docs/simulink)
tests/       60 testów: bilans energii, algebra, mostek, zapasy, ograniczenia, liczby całkowite, hamowanie, stare sprawozdania
tools/       odczyt wykresów, takty zegara, filmy (films.py) i wykresy (make_assets.py)
docs/        szczegóły nastaw, rysunki, filmy
```

## Ograniczenia

- To tylko symulacja. Prawdziwy silnik nie był podłączony.
- Silnik jest gotowym zestawem parametrów z biblioteki Simulinka: stałe parametry, brak nasycenia żelaza, brak nagrzewania.
- Zasilanie jest idealne i przyjmuje energię hamowania. Prawdziwe wymaga rezystora hamowania albo akumulatora.
- Z enkoderem 1000 linii i bez filtru prąd waha się między -5 a 20 A (odchylenie standardowe 3,5 A). Z filtrem 2 ms mieści się między 6 a 9 A (odchylenie standardowe 0,7 A), ale wtedy skok obciążenia kosztuje 2,8 rad/s zamiast 1,3. Tabele powyżej zakładają idealne czujniki.

## O projekcie

Laboratoria z przedmiotu Modelowanie i symulacja układów czasu rzeczywistego, Politechnika Lubelska, jesień 2024. Symulacja w C, kaskada i testy powstały w grudniu 2026.

Sprawozdania pochodzą z okresu od października do grudnia 2024, ich daty są w [coursework/README.md](coursework/README.md). Pliki trafiły do gita w grudniu 2026, a każdy commit ma datę dnia, w którym powstał.

Oleh Kropyva, mail@kropyva.com
