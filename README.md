# Hollow Stalker — Хоррор-мод для Minecraft Bedrock (телефон)

![Hollow Stalker](docs/assets/icon.jpg)

[![Скачать .mcaddon](https://img.shields.io/badge/Скачать-HollowStalker.mcaddon-b8121c?style=for-the-badge)](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/HollowStalker.mcaddon)
[![Страница загрузки](https://img.shields.io/badge/Страница_для_телефона-GitHub_Pages-222222?style=for-the-badge)](https://geminik12344321-max.github.io/hollow-stalker-horror-mod/)

Страшный хоррор-мод **Hollow Stalker** для **Minecraft Bedrock Edition 1.21.40+** (Android, iOS, Windows).  
Откройте [страницу загрузки](https://geminik12344321-max.github.io/hollow-stalker-horror-mod/) на телефоне и нажмите **«Скачать и добавить в Minecraft»**.

---

## Установка на телефон

- **Android:** скачайте [`HollowStalker.mcaddon`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/HollowStalker.mcaddon) → нажмите на файл → выберите **«Открыть в Minecraft»**.
- **iOS:** сохраните `.mcaddon` в приложение «Файлы» → нажмите на файл → **Поделиться → Minecraft**.
- **Настройки мира:** активируйте оба пакета — **Hollow Stalker Horror Mod (BP)** и **Hollow Stalker Horror Mod (RP)**. Экспериментальные переключатели **не требуются** (`@minecraft/server 1.15.0` — стабильное API).
- **Важно:** поднимите громкость **«Музыка»** в настройках игры выше `0%`, чтобы играли эмбиент, треки приближения и событие книги.
- **Читы:** нужны только для тестовых команд `/scriptevent`.

*(Если `.mcaddon` не импортируется одним файлом, скачайте по отдельности [`HollowStalker_BP.mcpack`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/HollowStalker_BP.mcpack) и [`HollowStalker_RP.mcpack`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/HollowStalker_RP.mcpack).)*

---

## Что внутри

- **3D-монстр (~5.4 м, 3 игрока в высоту)** с рельефным красным лицом, глубокими глазницами, большими чёрными зрачками, вытянутой челюстью и **26 анимациями**.
- **Умное и непредсказуемое поведение** утром, днём и ночью: выглядывает из-за углов и деревьев, машет издалека, прячется за стволами от взгляда игрока, исчезает в тишине в дыму.
- **Событие 5-секундного взгляда:** если смотреть на монстра 5 секунд, он падает на четвереньки и несётся как зверь (`quadruped_sprint`).
- **Вода:** быстро бежит по поверхности воды; если нырнуть под него — тянет руку вниз и стремительно плывёт следом в 3D.
- **Двери, люки, окна, узкие щели, стены:** выламывает закрытые деревянные двери со звуком стука, открывает люки, разбивает окна и залезает внутрь с опорой на стену, протискивается и ползёт в проходы высотой 1 блок, карабкается и ходит по стенам, обходит кактусы/костры/магму.
- **Сон в кровати:** с шансом 50/50 либо смотрит через окно, либо открывает дверь комнаты и исчезает при пробуждении.
- **Разрушенный 2-этажный дом (~35 блоков от спавна):** с разбитыми стёклами, кровью, подвалом в паутине и дырах и **одним сундуком на 2 этаже** с книгой **`I SEE YOU`** (одноразовое событие: 15 секунд странной музыки и пустоты вокруг).
- **Рука из сундука:** с шансом 8% (25% рядом с домом) из сундука вылезает когтистая рука.
- **Смерть 50/50:** полноэкранный скример или 2-секундное расчленение с падающей и катящейся камерой.
- **Атмосфера:** густой туман (`/fog`), старые классические текстуры блоков/предметов, статичный VHS-оверлей, 5 треков приближения (перемешиваемая колода без повторов) и зацикленный жуткий эмбиент.

---

## Отличия от ПК-версии

По техническим ограничениям Minecraft Bedrock на телефонах:
1. **Нет блокировки выхода из игры** — скрипты Bedrock не могут запретить закрытие приложения.
2. **Расчленение без крена (Z-roll)** — камера Bedrock поддерживает только тангаж и рыскание, поэтому падение головы реализовано как переворот с качанием и вращением.
3. **Статичный VHS-оверлей** — без ежекадровых анимированных глитч-полос.
4. **Фиксированная громкость треков приближения** — канал `/music` не позволяет менять громкость каждый тик в зависимости от дистанции.

---

## Тестовые команды (`/scriptevent`, нужны читы)

- `/scriptevent hs:spawn <stalk|peek|wave|chase|crawl|window|beddoor|stare|quadruped|tree>`
- `/scriptevent hs:house <info|tp|respawn>`
- `/scriptevent hs:screamer`
- `/scriptevent hs:decapitate`
- `/scriptevent hs:book`
- `/scriptevent hs:chesthand`

---

## English Summary

**Hollow Stalker** horror addon for **Minecraft Bedrock Edition 1.21.40+** (Android, iOS, Windows).  
Download [`HollowStalker.mcaddon`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/HollowStalker.mcaddon) or open the [mobile download page](https://geminik12344321-max.github.io/hollow-stalker-horror-mod/) to import directly into Minecraft. Activate both BP & RP packs (no experimental toggles needed) and keep Music volume above 0%.
