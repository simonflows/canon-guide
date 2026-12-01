# Путеводитель по Канону

Обзор и техническая страница предназначены для GitHub Pages по адресам `https://simonflows.github.io/canon-guide/` и `https://simonflows.github.io/canon-guide/technical.html`. Демонстрационные вузы, тренажёр и документы вымышлены. Возможности 1.3.0 описаны как работа в разработке.

Страницы, схемы и раскрывающиеся примеры работают без JavaScript. На обеих страницах есть печатное представление.

## Локальная проверка

```sh
python scripts/check-site.py --output .preview/local/canon-guide
python -m http.server 8765 --bind 127.0.0.1 --directory .preview/local
```

Открыть `http://127.0.0.1:8765/canon-guide/`. Каталог, переданный в `--output`, должен быть пустым или ещё отсутствовать. Обычный сервер Python показывает свою страницу при ошибке. Проверить собственную страницу локально можно по `/canon-guide/404.html`, а фактический HTTP 404 на вложенном адресе нужно повторить на Pages.

## Публикация

В `Settings → Pages → Build and deployment → Source` выбрать `GitHub Actions`. Workflow проверяет ссылки и ресурсы, собирает только файлы из перечня `PUBLIC` и разворачивает проверенный пакет из `main`. PR запускает проверку пакета. После выпуска проверить обе страницы, вложенные адреса со статусом 404 и переход на рабочий «Канон».

Файлы Onest используются по [SIL Open Font License](assets/Onest-OFL.txt).
