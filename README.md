# Crypto Ksix · Слайд-студія

Програма для Windows і Mac, яка робить TikTok слайд-відео (MP4 9:16) і PNG-слайди за шаблонами. Працює без інтернету.

## Як це влаштовано
- `launcher.py` — «двигун», збирається в `.exe` / `.app` (GitHub Actions, `.github/workflows/build.yml`).
- `payload/app/` — сама програма (вікно, оновлення). Оновлюється кнопкою «Оновити».
- `payload/templates/<id>/` — шаблони: `template.json` (назва, налаштування, приклад) + `template.py` (`render_slide`, `render_video`) + `assets/`.

## Випуск оновлення
1. Змінити код / шаблон, підняти версію в `payload/app/version.json`.
2. Оновити `RELEASE_NOTES.md`.
3. Запушити в `main` — GitHub сам збере Windows/Mac, `update.zip` і створить реліз `vX.Y.Z`.
4. Якщо змінився `launcher.py` (нові бібліотеки), підняти `ENGINE_VERSION` і `min_engine` — тоді користувач завантажить нову програму.

Шрифт Inter — SIL Open Font License.
