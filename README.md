# AI Chat — учебный чат-бот на Django

Одностраничный веб-сервис: вводишь вопрос, Django отправляет его в модель через Hugging Face Inference Providers, выводит ответ и сохраняет пару «вопрос — ответ» в SQLite. На странице показываются последний ответ и 10 последних успешных запросов.

## Технологии

- Python 3.10+ (рекомендуется 3.12), Django 5.2 LTS;
- SQLite и Django ORM;
- requests, python-dotenv, Hugging Face Inference Providers API;
- обычные HTML и CSS, без JavaScript и дополнительных фронтенд-библиотек.

## Запуск (Windows / PowerShell)

1. Откройте терминал в папке проекта (там, где находится `manage.py`).

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

   Если PowerShell не разрешает активацию, можно не менять политику: вместо `python` во всех командах используйте `.\.venv\Scripts\python.exe`. Если установлен Python 3.10 или 3.11, замените `-3.12` на свою версию.

2. Войдите в [Hugging Face](https://huggingface.co/settings/tokens), нажмите Create new token, выберите Fine-grained и предоставьте разрешение Make calls to Inference Providers. Скопируйте токен. Откройте локальный файл `.env` в текстовом редакторе и впишите свой ключ.

   Пример `.env` (в папке проекта есть шаблон `.env.example`):

   ```dotenv
   HF_TOKEN=YOUR_HF_TOKEN
   HF_MODEL=deepseek-ai/DeepSeek-V4.1-Flash
   DJANGO_SECRET_KEY=change-this-local-dev-key
   DJANGO_DEBUG=True
   ```

   Модель по умолчанию — [DeepSeek V4.1 Flash](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash), ID `deepseek-ai/DeepSeek-V4.1-Flash`. Она доступна через Inference Providers; при изменении доступности выберите другую чат-модель в [каталоге](https://huggingface.co/inference/models) и укажите её ID в HF_MODEL. Запрос отправляется на `https://router.huggingface.co/v1/chat/completions`, ответ ограничен 1024 токенами, автоматические повторные запросы не выполняются.

   **Стоимость.** API Hugging Face Inference Providers не гарантированно бесплатен. Согласно [официальной документации о тарифах](https://huggingface.co/docs/inference-providers/main/en/pricing), у бесплатных аккаунтов нет ежемесячных включённых кредитов. Учитывайте доступные кредиты и стоимость модели; проверьте [настройки использования Inference Providers](https://huggingface.co/settings/inference-providers) до реального запроса. При отсутствии доступа или средств приложение покажет понятное сообщение. Токен нужен только для реальных ответов, а страница и тесты работают без него.

3. Создайте таблицы и запустите сервер:

   ```powershell
   python manage.py migrate
   python manage.py runserver
   ```

4. Откройте в браузере [http://127.0.0.1:8000/chat/](http://127.0.0.1:8000/chat/). Введите вопрос и нажмите «Отправить».

### Запуск (Linux / macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Впишите API-ключ в .env
python manage.py migrate
python manage.py runserver
```

## Как устроен проект

| Файл | Назначение |
|---|---|
| `manage.py` | Управление проектом: миграции, запуск, тесты. |
| `config/settings.py` | Настройки Django, SQLite и переменных окружения. |
| `config/urls.py` | Маршрутизация, подключение приложения chat. |
| `chat/models.py` | Модель Message: user_text, ai_text, created_at. |
| `chat/forms.py` | Форма ChatForm и проверка вопроса. |
| `chat/services.py` | Функция ask_ai и обработка ошибок Hugging Face. |
| `chat/views.py` | Представление chat_view, обработка GET и POST, сохранение истории. |
| `chat/urls.py` | URL приложения. |
| `chat/templates/chat/index.html` | HTML-шаблон страницы. |
| `chat/static/chat/style.css` | Адаптивное оформление. |
| `chat/migrations/0001_initial.py` | Создание таблицы при миграции. |
| `chat/tests.py` | Автоматические тесты с имитацией API. |

Маршрут `GET /chat/` показывает страницу, `POST /chat/` проверяет вопрос, обращается к API, сохраняет запись в SQLite и перенаправляет обратно на страницу. При сбое API форма и история остаются доступными, а ошибка отображается понятным сообщением. При успехе сохранение происходит до перенаправления, поэтому F5 не дублирует запись. Все успешные записи остаются в БД, интерфейс выводит 10 последних.

ИИ получает только текущий вопрос: история сохраняется и отображается, но не отправляется повторно в каждом запросе. Проект предназначен для локальной учебной демонстрации одного пользователя: история общая, авторизации и публичного развёртывания нет. Реальные вопросы передаются внешнему провайдеру, поэтому не следует вводить конфиденциальную информацию.

## Тестирование

```bash
python manage.py check
python manage.py test
```

Автотесты имитируют ответы Hugging Face (ключ и интернет не нужны): запрос и разбор ответа, ошибки HTTP, тайм-аут, отсутствие ключа, недоступная модель, проверка ограничений, проверка формы, запись в БД, сортировка последних десяти, CSRF и экранирование HTML. Реальный ответ проверяется вручную после настройки собственного API-ключа.

Полезные источники: [Hugging Face Chat Completion API](https://huggingface.co/docs/inference-providers/en/tasks/chat-completion), [Inference Providers](https://huggingface.co/docs/inference-providers/index), [Django 5.2 — документация](https://docs.djangoproject.com/en/5.2/).
