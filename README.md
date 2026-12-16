# Чисельне моделювання вірусного захворювання

## Що потрібно
- Python 3.9 або новіший (https://python.org). У Windows під час встановлення позначте "Add Python to PATH".
- Tkinter (у Windows входить до Python; Ubuntu: `sudo apt install python3-tk python3-venv`; macOS Homebrew: `brew install python-tk`).
- Бібліотека matplotlib (встановлюється командою нижче, потрібен інтернет).

## Запуск
Windows (PowerShell):

    py -m venv venv
    .\venv\Scripts\python -m pip install -r requirements.txt
    .\venv\Scripts\python app.py

Linux / macOS:

    python3 -m venv venv
    ./venv/bin/python -m pip install -r requirements.txt
    ./venv/bin/python app.py

Режим у терміналі (matplotlib не потрібен; у Windows замість python3 пишіть py):

    python3 app.py --cli --r0 2.5 --quarantine_eff 50 --output result.csv
    python3 app.py --help

## Структура
- `model.py` — модель SEIRD, методи Ейлера та Рунге-Кутти 4, оцінка похибки.
- `app.py` — вікно, вкладки з графіками, вибір місця, режим термінала, експорт CSV.
- `locations.py` — орієнтовне населення країн, областей, міст і районів (можна редагувати).

## Модель
    dS/dt = -beta*S*I/N - nu*S
    dE/dt =  beta*S*I/N - E/T_inc
    dI/dt =  E/T_inc - I/T_dur
    dR/dt = (1-mu)*I/T_dur
    dD/dt =  mu*I/T_dur
    dV/dt =  nu*S
    beta = R0/T_dur (під час карантину зменшується), N — живе населення.

Модель навчальна і не є прогнозом реальної епідемії.
