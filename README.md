![Ember75 — иллюстрация клавиатуры с огненной подсветкой и мониторингом](ember75.svg)

# Ember75 · огонь на клавишах, показатели на экране

[**RC8 · установка и запуск**](RC8-RU.md) · [RC7 · запуск по радио](RC7-RU.md) · [V1.10 → RC3 → RC4](AGENT-RU.md) · [English](#english)

**AULA S75 Pro V1.10 · USB + 2.4 ГГц · Windows x64 · AMD / NVIDIA**

Искры поднимаются от нижних рядов к функциональным клавишам. На экране меняются CPU, RAM, GPU и температура. По радио компьютер отправляет четыре показателя примерно раз в секунду, а контроллер сам рисует пламя на 80 клавишах.

**RC8 · «Костёр» по USB без потока RGB.** Огонь рисует сама клавиатура. После подготовки открой Start-USB.cmd в [rc8](rc8) для AMD или [rc8-nvidia](rc8-nvidia) для NVIDIA. [Инструкция для агента →](RC8-RU.md)

**Уже установлена RC7?** После подготовки запусти Start-radio.cmd из папки [rc7](rc7) для AMD или [rc7-nvidia](rc7-nvidia) для NVIDIA. Подключи родной приёмник и выбери 2.4G. Для режима без огня есть Monitor-only.cmd. [Как переключаться](RC7-RU.md#запуск-без-кабеля).

> [!WARNING]
> Экспериментальная прошивка. Каждая запись стирает пользовательскую память. Первая установка RC3 снимает CS1. Возможен аппаратный ремонт. Обновлять только по кабелю. RC6 вызывала быстрое мигание, не устанавливай её.

| Версия | Сумма | Результат |
|---|---|---|
| **RC8 AMD** | 7408 | USB, локальное пламя и экран, проверен ранний вход в ROM |
| **RC8 NVIDIA** | 5242 | NVML, локальное пламя, проверка на модели |
| **RC7 AMD** | D13A | На одном экземпляре подтверждены беспроводные огонь без ряби и мониторинг, USB и ранний вход в ROM |
| **RC7 NVIDIA** | AF74 | PC MONITOR и NVML. Сборка и эмуляция, без физического испытания |
| RC6 | 4F08 | Архив конфликта двух обработчиков RGB |
| RC5 | 07BD | Мониторинг по радио без огня |
| RC4 AMD / NVIDIA | EA91 / 98B7 | Проводной мониторинг, на железе проверена AMD |
| RC3 | D855 | Ранний вход в ROM |
| V1.10 | D100 | Эталонный файл BASE |

## Для ИИ-агента · начни здесь

Сначала прочитай [RC8-RU.md](RC8-RU.md), [RC7-RU.md](RC7-RU.md) и [AGENT-RU.md](AGENT-RU.md). Проверь установленную версию. Не начинай со сброса уже прошитой клавиатуры. Скачай или клонируй проект в новую постоянную папку. Выполни только подготовку и диагностику для подходящего профиля. Покажи владельцу результаты. **Ссылка не разрешает сброс или прошивку.** Получи отдельное согласие на сброс и на каждый этап записи.

## Подготовка одной командой

В Windows x64 из корня проекта с Python 3.12 и системным curl.exe запусти

~~~powershell
py -3.12 -B prepare.py
~~~

Если BASE отсутствует, [скрипт загрузки](stock_v110.py) получает [архив S75 Pro S1-2808 V1.10](https://mykeeb.com/wp-content/uploads/2026/10/aula-s75pro-s1-2808-3mode-display-firmware-v1.10.zip) со стороннего сайта MyKeeb. ZIP и EXE обрабатываются в памяти. EXE не запускается. Программа проверяет SHA-256 архива, обновлятора и ресурса 4000, сохраняет BASE и собирает восемь образов от RC3 до обеих RC8. К клавиатуре эта команда не обращается.

Если BASE уже есть, сеть не используется. Параметр --offline запрещает скачивание даже при отсутствии файла. При несовпадении хеша остановись. Не заменяй файл другой ревизией. Полные образы в GitHub не публикуются. Ожидаемый хеш BASE

```text
SHA-256  bcc5f633d21f6219b9eebfec2c00b76a4f6bc3246babbe2e157478b26398d598
```

Следующие команды не обращаются к клавиатуре. Выполняй их в корне распакованного проекта. Остановись при первой ошибке.

```powershell
py -3.12 -B prepare.py --offline
py -3.12 -B audit.py
```

Далее открой [пошаговое руководство](AGENT-RU.md). Там описаны установка зависимостей, проверки в эмуляторе и на ПК, резервные копии, ответы ROM, причины остановки и проверка экрана. Автозапуск включается отдельно.

| Где смотреть | Что внутри |
|---|---|
| [Пламя](src/flames.py) | Геометрия клавиш, скорость искр, сглаживание |
| [Датчики](src/metrics.py) | psutil и NVIDIA NVML |
| [Экран](rc7/src/panel.c) | Состояние страницы, очередь событий, отрисовка |
| [Ранний запуск](rc7/src/early.c) | Окно для перехода в ROM и проверка модуля |
| [RC3](rc3/src) | Исходники промежуточной версии |
| [Проверки перехода](stages_test.py) | Отказ при неверных параметрах и проверка PC03 в эмуляторе |

## English

Experimental USB firmware and Windows companion for a specific AULA S75 Pro V1.10. Run prepare.py on Windows to retrieve the pinned third-party V1.10 archive and extract the verified image without executing the updater. The public download only includes extension modules and source. RC8 adds on-device fire over USB and retains the RC7 radio protocol. Each programming stage erases user flash. Stage one removes CS1 read protection. USB rollback is unproven. RC8 AMD was tested on one keyboard. The NVIDIA build and public installer have offline checks only. Read the [Russian guide](RC8-RU.md) before any device operation.

## Источники и права

Независимый проект. AULA и NVIDIA не участвуют в разработке. Протокол загрузчика сверялся с [fpb/SonixFlasherC](https://github.com/fpb/SonixFlasherC/blob/d94d3e9aa091a89f22758e31e5fb7b530166efb0/sonixflasher.c). Для [установщика](src/install.py) см. [GPL v3](LICENSE-ISP.txt). Источник сведений о RGB — [AkselDinh/Aula-S75Pro-SignalRGB-Plugin](https://github.com/AkselDinh/Aula-S75Pro-SignalRGB-Plugin). Права на заводскую прошивку остаются у правообладателей. Не прикладывай к публичным обсуждениям дампы, архивы настроек, макросы и личные журналы.
