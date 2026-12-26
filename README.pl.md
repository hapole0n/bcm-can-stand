[English](README.md) | **Polski**

![Zamykam przełączniki 3 i 4, a dwa tylne kierunkowskazy znów migają, obok model panelu w takt filmu. Potem oscyloskop z ramkami obu magistral](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/bcm-can-stand/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/bcm-can-stand/actions/workflows/ci.yml)
[![Kod: MIT](https://img.shields.io/badge/kod-MIT-000080)](LICENSE)
[![Dokumenty: CC BY 4.0](https://img.shields.io/badge/dokumenty-CC%20BY%204.0-008080)](LICENSE-docs)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-d02020)](pyproject.toml)

O tym, kiedy w samochodzie zapalają się światła, decyduje moduł BCM (Body Control Module). Wziąłem taki moduł z Opla Astry J,
przykręciłem do płyty i uruchomiłem bez samochodu: steruje dwunastoma lampkami, a obie jego magistrale CAN, 500 i 33,3 kbit/s,
widać na żywo na ekranie dotykowym i na dwóch gniazdach do oscyloskopu. Osiem przełączników przerywa obwody lampek, żeby studenci
mieli usterki do znalezienia.

To moja praca inżynierska z Politechniki Lubelskiej z 2025 roku. Stanowisko stoi w katedrze i uczą się na nim studenci.
**Program stanowiska nie jest opublikowany.** W tym repozytorium są opis budowy, rysunki, filmy i mały pakiet w Pythonie, który czyta ramki CAN
ze zdjęć oscyloskopu.

## Usterka i jej objaw

![Cztery przełączniki otwierane po kolei, krzywe po prawej pokazują, jak każdy kierunkowskaz gaśnie i wraca](docs/assets/faults.webp)

Migają wszystkie cztery kierunkowskazy. Otwieram po kolei przełączniki od 1 do 4 i za każdym razem gaśnie jedna lampka, a moduł
dalej miga pozostałymi. Potem zamykam je z powrotem. Krzywe pokazują jasność lampek w tym filmie: 1,54 Hz, czyli 92 błyski na
minutę, światło przez 47 % czasu.

## Co jest na płycie

![Płyta z czternastoma ponumerowanymi częściami](docs/assets/panel_map.webp)

| | |
|---|---|
| Moduł sterujący | BCM z Opla Astry J, z odsłoniętą płytką |
| Lampki | 4 kierunkowskazy, 4 gabarytowe, 2 mijania, 2 stopu |
| Usterki | 8 przełączników: kierunkowskazy, mijania i stop, każda lampka ma swój |
| Magistrale | HS GMLAN 500 kbit/s, identyfikatory 11-bitowe; LS GMLAN 33,3 kbit/s, jednoprzewodowa, identyfikatory 29-bitowe |
| Komputer | Raspberry Pi 5, dwa interfejsy CAN, ekran dotykowy |
| Pomiary | 2 gniazda BNC, po jednym na magistralę |
| Zasilanie | wyłącznik główny 230 V, 12 V 16,5 A z wyłącznikiem DC, 5 V 7 A |
| Koszt części | od 1000 do 2000 zł |

Lista części, bilans mocy i uwagi o bezpieczeństwie: [`hardware/`](hardware/README.md) (po angielsku).

```mermaid
flowchart LR
  mains[230 V, wyłącznik główny] --> g12[zasilacz 12 V] --> dc[wyłącznik DC] --> bcm[BCM, Opel Astra J]
  mains --> g5[zasilacz 5 V] --> pi[Raspberry Pi 5]
  bcm --> sw[8 przełączników] --> lamps[8 lampek]
  bcm --> pos[4 lampki gabarytowe]
  bcm <-- magistrala wolna --> low[interfejs CAN LOW] <--> pi
  bcm <-- magistrala szybka --> high[interfejs CAN HIGH] <--> pi
  pi --> screen[ekran dotykowy]
  low --- bnc1[BNC LOW]
  high --- bnc2[BNC HIGH]
```

## Co student może na nim zrobić

1. Oglądać ramki obu magistral na żywo na ekranie, każda magistrala ma swoją zakładkę.
2. Otworzyć przełącznik tak, żeby inni nie wiedzieli który, i dać im szukać usterki miernikiem.
3. Podłączyć oscyloskop do obu gniazd, porównać 500 z 33,3 kbit/s i zmierzyć czas trwania jednego bitu.
4. Odczytać identyfikator z oscyloskopu bit po bicie i porównać go z listą na ekranie.
5. Rozłożyć identyfikator 29-bitowy na priorytet, parametr i nadawcę.

![Oscyloskop i ekran z obiema zakładkami, po prawej ramki odczytane z pojedynczych klatek filmu](docs/assets/monitor.webp)

Film przechodzi od oscyloskopu do ekranu: najpierw zakładka magistrali wolnej, potem szybkiej. Niebieskie wiersze po prawej
odczytał opisany niżej program z pięciu klatek tego filmu.

## Z tyłu płyty

![Po lewej przewody z tyłu płyty, potem mój uśmiech. Po prawej objaśniam stanowisko z mikrofonem w ręku](docs/assets/behind.webp)

![Sześć zdjęć z budowy z datami](docs/assets/diary.webp)

Od pierwszych części na płycie do działających lampek minęło 28 dni, od 28 października do 25 listopada 2025. Wszystkie zdjęcia z
datami są w [dzienniku budowy](docs/diary/README.md), a połączenia na rysunku [`hardware/wiring.svg`](hardware/wiring.svg).

<img src="docs/assets/night.webp" width="266" alt="Leżę na dywanie obok działającego stanowiska, na piersi mam multimetr">

Ta sama noc, końcówka filmu.

## Szczegółowo: ramka CAN ze zdjęcia

Do tej strony miałem zdjęcia oscyloskopu, ale żadnego zapisu z magistrali. Na jednym ze zdjęć widać całą ramkę magistrali
wolnej i program potrafi ją odczytać.

![Zdjęcie zostaje wyprostowane, bity pojawiają się po kolei, potem identyfikator, dane i suma kontrolna](docs/assets/decode.webp)

1. Cztery narożniki siatki na ekranie pozwalają wyprostować zdjęcie zrobione pod kątem. Odległość w pikselach oznacza wtedy czas.
2. Bit trwa 30 us, a na zdjęciu ma mniej niż 2 piksele szerokości. To za mało, żeby rozstrzygać o każdym bicie osobno, więc program
   oblicza, jak jasny byłby obraz całego ciągu bitów, i szuka ciągu, który pasuje najlepiej (algorytm Viterbiego).
3. Po usunięciu bitów dopełniających zostają pola: identyfikator `10264040`, pięć bajtów zerowych, suma kontrolna `0734`.
4. Suma obliczona z pozostałych bitów to także `0734`. Czas bitu na zdjęciu wynosi 30,02 us, a przy 33 333 bit/s powinno być 30,00.

| Wynik | |
|---|---|
| Identyfikatory magistrali wolnej ze zdjęć i filmów | 9: jedna cała ramka, 3 potwierdzone sumą kontrolną z końca ramki, 5 widocznych tylko od początku |
| Identyfikatory magistrali szybkiej z ekranu | 5, odczytane wzrokiem |
| Narysowane ekrany z losowymi ramkami, „sfotografowane” pod kątem przez komputer | 199 z 200 odczytanych poprawnie |
| Błędne ramki, które przeszły sumę kontrolną, we wszystkich testach | 0 |

![Zdjęcie ramki celowo pogarszane: złe narożniki, mniejsze zdjęcie, szum, JPEG](docs/assets/spoiled.png)

Zapas jest mały: przy narożnikach przesuniętych o 2 piksele udaje się 65 % prób, a przy zdjęciu zmniejszonym do 60 % żadna.
W pliku [`docs/frames.md`](docs/frames.md) (po angielsku) jest każda ramka ze sposobem jej sprawdzenia i zaznaczone, co jest domysłem.
[Notatnik](notebooks/a_frame_from_a_photo.ipynb) pokazuje odczyt jednego zdjęcia krok po kroku.

## Co poszło nie tak i co zmieniłem

| Problem | Co zrobiłem |
|---|---|
| Plan z marca 2025 wymagał sterownika silnika, zegarów, immobilizera i klucza z jednego samochodu | Zamiast nich jest jeden moduł BCM, który ma widoczne wyjścia i dwie magistrale. [Plan i wynik](docs/plan.md) w jednej tabeli |
| Moduł bez samochodu pozostaje uśpiony. Wybudzenie go na stole było jedną z trzech najtrudniejszych rzeczy | Od 25 listopada 2025, godz. 01:29, zapala lampki na płycie, [zdjęcie](docs/diary/2025-11-25_01-29_lamps-lit.webp). Sposób wybudzania należy do programu |
| Ramki trudno było zrozumieć, nigdzie na module nie jest napisane, co znaczą | Obie magistrale widać na żywo na ekranie. Do tej strony porównałem ramki z publicznymi listami innych aut GM: jedenaście z czternastu identyfikatorów ma tam nazwę, trzy długości są inne |
| Okablowanie z dwoma zasilaczami: dużo przewodów za jedną płytą | Złączki dźwigniowe w październiku, 30 listopada wiązki i taśma, zobacz [dziennik](docs/diary/README.md) |
| Dekoder wbudowany w oscyloskop pokazał na moim zdjęciu tylko `00` i `0000` | Opisany wyżej program czyta to samo zdjęcie |
| Przy 2 pikselach na bit rozmyte zbocza zachodzą na sąsiedni bit | Program szuka całego ciągu bitów, a rozstrzyga suma kontrolna |

## Uruchomienie kodu

```bash
git clone https://github.com/hapole0n/bcm-can-stand.git
cd bcm-can-stand
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest

gmlan photo whole-frame          # odczyt ramki ze zdjęcia
gmlan id 10264040                # priorytet, parametr, nadawca
gmlan frame 0F1#99000040         # ramka bit po bicie, tak jak idzie po przewodzie
gmlan blink                      # lampki z filmów
gmlan sim --script "0 on hazard; 2 break 1; 5 close 1" --seconds 8 --out virtual.log
gmlan log virtual.log            # zliczanie ramek w zapisie candump
```

![Symulacja panelu: lampki, przełączniki, ramki obu magistral](docs/assets/panel.gif)

`gmlan sim` to symulacja przygotowana na tę stronę, a nie program stanowiska. Lampki i przełączniki działają w niej jak prawdziwe, miganie ma
zmierzoną częstotliwość. Identyfikatory pochodzą ze zdjęć. To, jak często ramki są wysyłane, ustaliłem sam, a bajty pięciu ramek, z których
widać było tylko początek, mają wartość zero. Licznik w ramce `1F3` widziałem w jednym położeniu, pozostałe są domysłem.

```
hardware/    części, połączenia, bilans mocy, bezpieczeństwo
docs/        dziennik, zdjęcia, ramki, plan
src/gmlan/   identyfikatory, ramki, odczyt zdjęć, model panelu
data/        narożniki zdjęć, jasność lampek
tools/       skrypty, które mierzą liczby i rysują obrazy
```

`python tools/measure.py` zapisuje podane liczby w `results.json`, zajmuje to dziesięć minut czasu procesora. Obrazy z filmami wymagają
[filmów z wydania](https://github.com/hapole0n/bcm-can-stand/releases/tag/v1.0.0) w folderze `footage/`.

## Ograniczenia

- Programu stanowiska tu nie ma, więc samo repozytorium nie wystarczy do uruchomienia modułu.
- To opis, a nie instrukcja budowy. Części 230 V nie wolno na jego podstawie powtarzać: potrzebne są do niej osoba z uprawnieniami,
  przewód ochronny, osłony i wyłącznik różnicowoprądowy. [Uwagi o bezpieczeństwie](hardware/README.md#safety) mówią, czego nie widać na
  zdjęciach.
- Ramki magistrali szybkiej odczytałem wzrokiem, bo jej bity są za krótkie na te zdjęcia.
- Pięciu identyfikatorów magistrali wolnej nie potwierdza suma kontrolna, na ekranie było tylko ich pierwsze 25 do 29 bitów.
- Znaczenie ramek pochodzi z list dla innych samochodów i nie zostało sprawdzone na Astrze J.
- Na filmach nie widać działania świateł stopu ani przycisków, a prądu pobieranego przez stanowisko nie zmierzyłem.
- Kod w Pythonie nigdy nie łączył się ze stanowiskiem. Sprawdzony na Linuksie z Pythonem 3.11 i 3.13.

## O projekcie

Praca inżynierska, Politechnika Lubelska, 2025. Autor: Oleh Kropyva.
Filmy w całości: [przełączniki](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/switches.mp4),
[usterki po kolei](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/fault_drill.mp4),
[oscyloskop](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/oscilloscope.mp4),
[objaśnienie](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/explains.mp4),
[przewody](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/wires.mp4),
[noc](https://github.com/hapole0n/bcm-can-stand/releases/download/v1.0.0/night.mp4).

Zdjęcia z `docs/diary/` trafiły do gita w grudniu 2026, a każdy commit ma datę swojego zdjęcia. Na zdjęciu z
30 października ekran telefonu został wtedy rozmyty. Cała reszta ma datę dnia, w którym powstała.

Kod: [MIT](LICENSE). Zdjęcia, filmy, rysunki i dokumenty: [CC BY 4.0](LICENSE-docs). Nazwy ramek: opendbc, MIT. Czcionki na
obrazach: Liberation i VT323, SIL Open Font License. Kontakt: [mail@kropyva.com](mailto:mail@kropyva.com)
