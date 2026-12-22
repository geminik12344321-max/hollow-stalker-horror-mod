# Crimson Stalker v2.2 — Хоррор-мод для Minecraft Bedrock (телефон)

![Crimson Stalker v2](docs/assets/icon.jpg)

[![Скачать .mcaddon](https://img.shields.io/badge/Скачать-CrimsonStalker_v2.mcaddon-b8121c?style=for-the-badge)](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2.mcaddon)
[![Страница загрузки](https://img.shields.io/badge/Страница_для_телефона-GitHub_Pages-222222?style=for-the-badge)](https://geminik12344321-max.github.io/hollow-stalker-horror-mod/)

Страшный хоррор-мод **Crimson Stalker v2.2.0** (новые название и UUID — **не конфликтует** со старыми/сломанными сборками и не выдаёт ошибку дубликата!) для **Minecraft Bedrock Edition 1.21.40+** (Android, iOS, Windows).  
Откройте [страницу загрузки](https://geminik12344321-max.github.io/hollow-stalker-horror-mod/) на телефоне и нажмите **«Скачать и добавить в Minecraft»**.

---

## Установка на телефон

- **Android:** скачайте [`CrimsonStalker_v2.mcaddon`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2.mcaddon) → нажмите на файл → выберите **«Открыть в Minecraft»**.
- **iOS:** сохраните `.mcaddon` в приложение «Файлы» → нажмите на файл → **Поделиться → Minecraft**.
- **Настройки мира:** активируйте оба пакета — **Crimson Stalker v2 [Behavior]** и **Crimson Stalker v2 [Resources]**. Если стояла старая версия — отключите её. Экспериментальные переключатели **не требуются** (`@minecraft/server 1.15.0` — стабильное API).
- **Важно:** поднимите громкость **«Музыка»** в настройках игры выше `0%`, чтобы играли эмбиент, треки приближения и событие книги.
- **Читы:** нужны только для тестовых команд `/scriptevent`.

*(Если `.mcaddon` не импортируется одним файлом, скачайте по отдельности [`CrimsonStalker_v2_BP.mcpack`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2_BP.mcpack) и [`CrimsonStalker_v2_RP.mcpack`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2_RP.mcpack).)*

---

## Что внутри (v2.2.0)

- **Округлённый 3D-монстр (~5.4 м, 3 игрока в высоту)** с 512px атласом, более жутким багровым черепом, **скруглёнными вытаращенными глазами**, **двумя рядами острых конических клыков**, скруглёнными 8-гранными конечностями и **34 анимациями** (36 состояний).
- **8 новых страшных анимаций:** `head_twitch_crack`, `ground_drag_crawl`, `spider_crouch_stalk`, `sky_reach_beckon`, `door_frame_slump`, `frenzy_lunge`, `chest_rip_scream`, `jerky_stutter_walk`.
- **Исправленный бег на четвереньках (`quadruped_sprint`):** приземлённый 2-костный IK без прыжков и без проваливания под текстуры, быстрая погоня по поверхности (`~9 бл/с`).
- **Опущенные руки «как у статуи»** в стойке, ходьбе, наблюдении в окно и выглядывании; исправлены позы у дерева с обеих сторон (`tree_peek_wave_left` / `right`) и убраны вывернутые суставы.
- **Прятки в кровати (днём и ночью):** присядь (Shift / присед) и нажми на любую кровать. Если монстр не видел тебя — подойдёт, поищет и исчезнет в дыму; если видел — вытащит и убьёт. Выход — прыжок или повторное нажатие.
- **Прохождение проёмов, лестниц и 2-го этажа:** уменьшенные хитбоксы (`0.50×1.72`), авто-открытие калиток, центрирование в открытых дверях шириной 1 блок, подъём по ступеням и полублокам, поиск окон до 4 блоков вверх и агрессивное карабканье по стенам.
- **Смерть 70/30:** **70% скример** (2D-оверлей + гарантированная 3D-камера прямо перед глазами монстра с тряской!) и **30% расчленение головы** (2 секунды падающей камеры).
- **Умное и непредсказуемое поведение** утром, днём и ночью: выглядывает из-за углов и деревьев, машет издалека, прячется за стволами, исчезает в тишине в дыму.
- **Вода:** быстро бежит по поверхности воды; если нырнуть под него — тянет руку вниз и плывёт следом в 3D.
- **Разрушенный 2-этажный дом (~35 блоков от спавна):** с разбитыми стёклами, кровью, подвалом в паутине и дырах и **одним сундуком на 2 этаже** с книгой **`I SEE YOU`** (одноразовый звук из папки 12 — запускается при появлении надписи и замолкает ровно когда она исчезает).
- **Рука из сундука:** с шансом 8% (25% рядом с домом) из сундука вылезает когтистая рука.
- **Чистое аудио (только твои 8 звуков):** удалены все лишние сгенерированные звуки — остались только папки **9** (5 треков приближения), **10** (зацикленный эмбиент), **11** (удар по двери) и **12** (книга `I SEE YOU`).
- **Атмосфера:** густой туман (`/fog`), старые классические текстуры блоков/предметов и VHS-оверлей.

---

## Отличия от ПК-версии

По техническим ограничениям Minecraft Bedrock на телефонах:
1. **Нет блокировки выхода из игры** — скрипты Bedrock не могут запретить закрытие приложения.
2. **Расчленение без крена (Z-roll)** — камера Bedrock поддерживает только тангаж и рыскание, поэтому падение головы реализовано как переворот с качанием и вращением.
3. **Статичный VHS-оверлей** — без ежекадровых анимированных глитч-полос.
4. **Фиксированная громкость треков приближения** — канал `/music` не позволяет менять громкость каждый тик в зависимости от дистанции.

---

## Тестовые команды (`/scriptevent`, нужны читы)

- `/scriptevent hs:spawn <stalk|peek|wave|chase|crawl|window|beddoor|stare|quadruped|tree|twitch|drag|spider|beckon|slump|frenzy|scream|jerky>`
- `/scriptevent hs:house <info|tp|respawn>`
- `/scriptevent hs:screamer`
- `/scriptevent hs:decapitate`
- `/scriptevent hs:book`
- `/scriptevent hs:chesthand`

---

## English Summary

**Crimson Stalker v2.2.0** horror addon for **Minecraft Bedrock Edition 1.21.40+** (Android, iOS, Windows).  
Download [`CrimsonStalker_v2.mcaddon`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2.mcaddon) or open the [mobile download page](https://geminik12344321-max.github.io/hollow-stalker-horror-mod/) to import directly into Minecraft. Activate both BP & RP packs (no experimental toggles needed) and keep Music volume above 0%.
