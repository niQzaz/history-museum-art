# Живопись второй половины XX — начала XXI века
Виртуальный музей для 11 класса, автор проекта Багавеев Амир. MVP 0.1.0.

## Запуск на Windows / Arch Linux
Требуется Node.js 20+ (на Arch: `sudo pacman -S --needed nodejs npm`). Blender для обычного запуска не требуется. Из корня распакованной папки:

```sh
npm ci
npm test
npm run dev
```
Открыть http://localhost:5173/. Сервер слушает все интерфейсы; для проверки на телефоне подключить его к той же локальной сети и открыть `http://IP_КОМПЬЮТЕРА:5173/` (при необходимости разрешить порт 5173 в локальном брандмауэре). Не открывать сервер в интернет. `npm run build` и `npm run build:local` создают одну и ту же полную выставку с оригинальными репродукциями и информационными табло. `npm run preview` запускает последнюю сборку. Владелец проекта подтвердил наличие прав на публикацию. Все ресурсы для публикации находятся в `public/`; папка `local-assets/` больше не требуется для сборки.

Управление: WASD, стрелки, перетаскивание мышью/захват указателя, E, M; на телефоне левый джойстик, свайпы справа и кнопка экспоната. Переход к залу и произведению с карты или каталога. Прямые ссылки: `#art/art-02-0` и т.д. При отсутствии WebGL открывается каталог.

## Исходная сцена и экспорт
Исходный `.blend` не приложен. `source/build_museum_final.py` и `source/layout.json` — копии оригинального финального скрипта и конфигурации. Веб-геометрия непосредственно вычислена из его конструктивных параметров; пять скамеек добавлены отдельно, так как в финальном скрипте они отсутствуют. Текстуры исходной сцены пересжаты локально; фасад на главной странице — CPU-проекция фактической GLB-геометрии, не рендер Cycles.

Для повторного создания компактного GLB (требуется Python + numpy):
```sh
python scripts/generate_geometry.py
python scripts/preview_facade.py
```
Для повторного импорта контента нужны `Pillow`, `python-pptx`, `numpy`, исходная презентация и два оригинальных архива:
```sh
python scripts/import_content.py /path/to/presentation.pptx /path/to/museum_v7 /path/to/originals.zip
```
Скрипт импорта перегенерирует базовые данные из презентации; дополнительные проверенные ссылки описаны в `docs/AUDIT.md`.

Для восстановления `.blend` из оригинального архива:
```sh
unzip /path/to/museum_final_arch.zip -d /path/to/work
blender -b --factory-startup --python-exit-code 1 --python /path/to/work/museum_v7/build_museum_final.py -- --output /path/to/work/Museum_final_educational.blend
blender -b /path/to/work/Museum_final_educational.blend --python-exit-code 1 --python scripts/export_blender.py -- --out /path/to/work/blender-export
```
Последняя команда создаёт отдельный стандартный GLB и отчёт, не меняя исходный blend. Скрипт Blender не запускался в среде разработки. Этот GLB предназначен для сравнения с оригиналом, не для прямой подмены компактного формата рантайма.

## Публикация
Репозиторий на момент аудита пуст. Из распакованного корня, если он по-прежнему пуст:
```sh
git init -b feat/interactive-web-museum
git remote add origin https://github.com/niQzaz/history-museum-art.git
git add .
git diff --cached --stat
git commit -m "feat: initial interactive web museum MVP"
git push -u origin feat/interactive-web-museum
```
`local-assets/` и `dist/` исключены из Git. Все необходимые репродукции и панели находятся в `public/artworks/` и `public/textures/` и должны быть закоммичены. Если в репозитории появились коммиты, сначала клонируйте его и интегрируйте проект без перезаписи. Для публичной публикации после проверки и отдельного разрешения пользователя потребуется создать/обновить `main`, выбрать GitHub Actions в Settings → Pages и запустить workflow. Не сливать автоматически. Предполагаемый адрес `https://niqzaz.github.io/history-museum-art/` не подтверждён; QR-код пока не создаётся. Права на публикацию предоставленных репродукций подтверждены владельцем проекта; отдельный публичный режим с заглушками отключён.

## Тесты
`npm test` — автоматические проверки геометрии и контента. Дополнительно `python tests/dom_smoke.py` (Playwright + Chromium, тест с подменой fetch и намеренно недоступным WebGL). `python tests/browser.py` — сценарий полной проверки в браузере, пока заблокированный средой. Реальные мобильные устройства и FPS не проверены. Подробнее `docs/AUDIT.md`.

## Обновление сборки для GitHub Pages
Выполните `npm ci`, `npm test`, `npm run build`, затем закоммитьте обновлённые файлы в `main` и отправьте их на GitHub. Существующий workflow Pages автоматически публикует полную выставку.
