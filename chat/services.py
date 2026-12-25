"""Запрос к Hugging Face. Сетевой код отделён от представления Django."""
import requests
from django.conf import settings

API_URL = "https://router.huggingface.co/v1/chat/completions"


class AIServiceError(Exception):
    """Ошибка API с сообщением, которое безопасно показать пользователю."""


def ask_ai(user_text):
    """Отправляет вопрос модели Hugging Face и возвращает строку ответа."""
    if not settings.HF_TOKEN or settings.HF_TOKEN == "YOUR_HF_TOKEN":
        raise AIServiceError("Токен Hugging Face не настроен. Добавьте HF_TOKEN в файл .env.")

    model = settings.HF_MODEL
    if not model:
        raise AIServiceError("Модель Hugging Face не указана. Заполните HF_MODEL в файле .env.")

    headers = {
        "Authorization": f"Bearer {settings.HF_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": user_text}],
        "max_tokens": 1024,  # Ограничиваем длину генерации и расход токенов.
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
    except requests.Timeout as exc:
        raise AIServiceError("ИИ не успел ответить. Попробуйте отправить вопрос ещё раз.") from exc
    except requests.HTTPError as exc:
        status = exc.response.status_code
        errors = {
            400: "Hugging Face не принял запрос. Проверьте HF_MODEL и доступность модели.",
            401: "Токен недействителен. Проверьте HF_TOKEN.",
            402: "Недостаточно кредитов или не настроена оплата Hugging Face. Проверьте баланс аккаунта.",
            403: "Нет доступа. Проверьте разрешение Make calls to Inference Providers у токена.",
            404: "Модель недоступна. Укажите другую чат-модель в HF_MODEL.",
            429: "Превышен лимит запросов Hugging Face. Попробуйте позже.",
        }
        raise AIServiceError(errors.get(status, "Сервис ИИ временно недоступен. Попробуйте позже.")) from exc
    except requests.RequestException as exc:
        raise AIServiceError("Не удалось подключиться к сервису ИИ. Проверьте интернет.") from exc

    try:
        answer = response.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise AIServiceError("Сервис ИИ вернул некорректный ответ. Попробуйте позже.") from exc

    if not isinstance(answer, str) or not answer.strip():
        raise AIServiceError("ИИ вернул пустой ответ. Попробуйте задать вопрос короче или сменить модель.")

    return answer.strip()
