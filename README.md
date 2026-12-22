# Crimson Stalker v2.3.3 — Хоррор-мод для Minecraft Bedrock (телефон)

![Crimson Stalker v2](docs/assets/icon.jpg)

[![Скачать .mcaddon](https://img.shields.io/badge/Скачать-CrimsonStalker_v2.mcaddon-b8121c?style=for-the-badge)](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2.mcaddon)
[![Страница загрузки](https://img.shields.io/badge/Страница_для_телефона-GitHub_Pages-222222?style=for-the-badge)](https://geminik12344321-max.github.io/hollow-stalker-horror-mod/)

Страшный хоррор-мод **Crimson Stalker v2.3.3** (версия указана прямо в названии и описании внутри Minecraft!) для **Minecraft Bedrock Edition 1.21.40+** (Android, iOS, Windows).  
Откройте [страницу загрузки](https://geminik12344321-max.github.io/hollow-stalker-horror-mod/) на телефоне и нажмите **«Скачать и добавить в Minecraft»**.

---

## Установка на телефон

- **Android:** скачайте [`CrimsonStalker_v2.mcaddon`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2.mcaddon) → нажмите на файл → выберите **«Открыть в Minecraft»**.
- **iOS:** сохраните `.mcaddon` в приложение «Файлы» → нажмите на файл → **Поделиться → Minecraft**.
- **Настройки мира:** активируйте оба пакета — **Crimson Stalker v2.3.3 [Behavior]** и **Crimson Stalker v2.3.3 [Resources]**. Если стояла старая версия — отключите её. Экспериментальные переключатели **не требуются** (`@minecraft/server 1.15.0` — стабильное API).
- **Важно:** поднимите громкость **«Музыка»** в настройках игры выше `0%`, чтобы играли эмбиент, треки приближения и событие книги.
- **Читы:** нужны только для тестовых команд `/scriptevent`.

*(Если `.mcaddon` не импортируется одним файлом, скачайте по отдельности [`CrimsonStalker_v2_BP.mcpack`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2_BP.mcpack) и [`CrimsonStalker_v2_RP.mcpack`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2_RP.mcpack).)*

---

## Что внутри (v2.3.3)

- **Анатомическая 3D-скульптура без «скреплённых палок» (~5.4 м, 3 игрока в высоту):** полные плавные переходы мышц (покатые дельты, бицепсы, предплечья с сужением к запястью, грудные мышцы, впалый живот с сухожилиями, широчайшие спины, лопатки, бёдра, икры, единый округлый череп без висящих обломков), **1024px реалистичный атлас** (вены, влажная плоть, треснутые кости, мокрые налитые кровью глаза с бликом, острые клыки) и **34 анимации** (36 состояний).
- **Нормальное плаванье кролем (`swim_chase`) и выпрямленные руки:** полная пересборка плаванья в воде (ровные гребки вперёд/вниз без вывернутых локтей и запястий, взбивание ногами с вытянутыми стопами) и фикс всех 34 анимаций — ноль вывернутых локтей и коленей (`TOTAL_JOINT_VIOLATIONS: 0`).
- **Гуще туман:** более плотный мрачный туман (`6.5–34` блоков днём, `4.5–24` в непогоду, `1.5–11.5` в воде).
- **8 новых страшных анимаций:** `head_twitch_crack`, `ground_drag_crawl`, `spider_crouch_stalk`, `sky_reach_beckon`, `door_frame_slump`, `frenzy_lunge`, `chest_rip_scream`, `jerky_stutter_walk`.
- **Исправленный бег на четвереньках (`quadruped_sprint`):** приземлённый 2-костный IK без прыжков и без проваливания под текстуры, быстрая погоня по поверхности (`~9 бл/с`).
- **Опущенные руки «как у статуи»** в стойке, ходьбе, наблюдении в окно и выглядывании; исправлены позы у дерева с обеих сторон (`tree_peek_wave_left` / `right`) и убраны вывернутые суставы.
- **Прятки в кровати (днём и ночью):** присядь (Shift / присед) и нажми на любую кровать. Если монстр не видел тебя — подойдёт, поищет и исчезнет в дыму; если видел — вытащит и убьёт. Выход — прыжок или повторное нажатие.
- **Прохождение проёмов, лестниц и 2-го этажа:** уменьшенные хитбоксы (`0.50×1.72`), авто-открытие калиток, центрирование в открытых дверях шириной 1 блок, подъём по ступеням и полублокам, поиск окон до 4 блоков вверх и агрессивное карабканье по стенам.
- **Смерть 70/30:** **70% скример** (2D-оверлей + 3D-камера прямо перед глазами монстра + **звук скримера из папки 13**, картинка гарантированно снимается после смерти/возрождения!) и **30% расчленение головы** (2 секунды падающей камеры).
- **Редкие и неожиданные появления:** снижена частота спавна (больше напряжения, меньше спама), акцент на внезапные выглядывания из-за спины, углов и деревьев.
- **Чистое аудио (только твои 9 звуков):** папки **9** (5 треков приближения), **10** (зацикленный эмбиент), **11** (удар по двери), **12** (книга `I SEE YOU` — **строго 1 раз** вместе с надписью!) и **13** (звук скримера).
- **Вода:** быстро бежит по поверхности воды; если нырнуть под него — тянет руку вниз и плывёт следом в 3D.
- **Разрушенный 2-этажный дом (~35 блоков от спавна):** с разбитыми стёклами, кровью, подвалом в паутине и дырах и **одним сундуком на 2 этаже** с книгой **`I SEE YOU`**.
- **Рука из сундука:** с шансом 8% (25% рядом с домом) из сундука вылезает когтистая рука.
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

**Crimson Stalker v2.3.3** horror addon for **Minecraft Bedrock Edition 1.21.40+** (Android, iOS, Windows).  
Download [`CrimsonStalker_v2.mcaddon`](https://github.com/geminik12344321-max/hollow-stalker-horror-mod/releases/latest/download/CrimsonStalker_v2.mcaddon) or open the [mobile download page](https://geminik12344321-max.github.io/hollow-stalker-horror-mod/) to import directly into Minecraft. Activate both BP & RP packs (no experimental toggles needed) and keep Music volume above 0%.
