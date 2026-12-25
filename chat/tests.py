from unittest.mock import Mock, patch

import requests
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import Message
from .services import API_URL, AIServiceError, ask_ai


@override_settings(HF_TOKEN="test-key", HF_MODEL="deepseek-ai/DeepSeek-V4.1-Flash")
class AIServiceTests(TestCase):
    @patch("chat.services.requests.post")
    def test_api_request(self, post):
        post.return_value.json.return_value = {
            "choices": [{"message": {"content": " Ответ ИИ "}}]
        }
        self.assertEqual(ask_ai("Вопрос"), "Ответ ИИ")
        post.assert_called_once_with(
            API_URL,
            headers={"Authorization": "Bearer test-key", "Content-Type": "application/json"},
            json={"model": "deepseek-ai/DeepSeek-V4.1-Flash", "messages": [{"role": "user", "content": "Вопрос"}], "max_tokens": 1024},
            timeout=30,
        )

    @override_settings(HF_TOKEN="")
    @patch("chat.services.requests.post")
    def test_missing_api_key(self, post):
        with self.assertRaisesMessage(AIServiceError, "Токен Hugging Face не настроен"):
            ask_ai("Вопрос")
        post.assert_not_called()

    @override_settings(HF_MODEL="")
    @patch("chat.services.requests.post")
    def test_missing_model(self, post):
        with self.assertRaisesMessage(AIServiceError, "Модель Hugging Face не указана"):
            ask_ai("Вопрос")
        post.assert_not_called()

    @override_settings(HF_MODEL="example/model")
    @patch("chat.services.requests.post")
    def test_alternative_model(self, post):
        post.return_value.json.return_value = {
            "choices": [{"message": {"content": "OK"}}]
        }
        self.assertEqual(ask_ai("Вопрос"), "OK")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "example/model")

    @patch("chat.services.requests.post")
    def test_timeout(self, post):
        post.side_effect = requests.Timeout()
        with self.assertRaisesMessage(AIServiceError, "ИИ не успел ответить"):
            ask_ai("Вопрос")

    @patch("chat.services.requests.post")
    def test_connection_error(self, post):
        post.side_effect = requests.ConnectionError()
        with self.assertRaisesMessage(AIServiceError, "Не удалось подключиться"):
            ask_ai("Вопрос")

    @patch("chat.services.requests.post")
    def test_http_errors(self, post):
        for status, expected in [
            (400, "Hugging Face не принял запрос"),
            (401, "Токен недействителен"),
            (402, "Недостаточно кредитов"),
            (403, "Нет доступа"),
            (404, "Модель недоступна"),
            (429, "Превышен лимит"),
            (500, "Сервис ИИ временно недоступен"),
        ]:
            with self.subTest(status=status):
                response = Mock(status_code=status)
                response.raise_for_status.side_effect = requests.HTTPError(response=response)
                post.return_value = response
                with self.assertRaisesMessage(AIServiceError, expected):
                    ask_ai("Вопрос")

    @patch("chat.services.requests.post")
    def test_bad_json(self, post):
        post.return_value.json.side_effect = ValueError()
        with self.assertRaisesMessage(AIServiceError, "некорректный ответ"):
            ask_ai("Вопрос")

    @patch("chat.services.requests.post")
    def test_missing_content(self, post):
        post.return_value.json.return_value = {"choices": []}
        with self.assertRaisesMessage(AIServiceError, "некорректный ответ"):
            ask_ai("Вопрос")

    @patch("chat.services.requests.post")
    def test_empty_content(self, post):
        post.return_value.json.return_value = {"choices": [{"message": {"content": " "}}]}
        with self.assertRaisesMessage(AIServiceError, "пустой ответ"):
            ask_ai("Вопрос")


class ChatViewTests(TestCase):
    def setUp(self):
        self.url = reverse("chat")

    def test_root_redirects(self):
        self.assertRedirects(self.client.get("/"), self.url)

    def test_empty_page(self):
        response = self.client.get(self.url)
        self.assertContains(response, "История пуста")
        self.assertContains(response, "Отправить")

    @patch("chat.views.ask_ai", return_value="Тестовый ответ")
    def test_success_and_persistence(self, ask):
        response = self.client.post(self.url, {"user_text": "  Вопрос  "}, follow=True)
        self.assertContains(response, "Тестовый ответ")
        self.assertEqual(response.redirect_chain, [(self.url, 302)])
        self.assertEqual(Message.objects.count(), 1)
        message = Message.objects.get()
        self.assertEqual(message.user_text, "Вопрос")
        self.assertEqual(message.ai_text, "Тестовый ответ")
        self.assertIsNotNone(message.created_at)
        ask.assert_called_once_with("Вопрос")
        self.client.get(self.url)
        self.assertEqual(Message.objects.count(), 1)

    @patch("chat.views.ask_ai", side_effect=AIServiceError("Сервис временно недоступен."))
    def test_error_does_not_save_message(self, ask):
        response = self.client.post(self.url, {"user_text": "Вопрос"})
        self.assertContains(response, "Сервис временно недоступен")
        self.assertContains(response, "Вопрос")
        self.assertEqual(Message.objects.count(), 0)

    @patch("chat.views.ask_ai")
    def test_invalid_questions(self, ask):
        for question in ("   ", "a" * 4001):
            with self.subTest(length=len(question)):
                response = self.client.post(self.url, {"user_text": question})
                self.assertTrue(response.context["form"].errors)
        ask.assert_not_called()
        self.assertEqual(Message.objects.count(), 0)

    def test_last_ten(self):
        for number in range(12):
            Message.objects.create(user_text=f"Вопрос {number}", ai_text=f"Ответ {number}")
        response = self.client.get(self.url)
        self.assertEqual(
            [message.user_text for message in response.context["history"]],
            [f"Вопрос {number}" for number in range(11, 1, -1)],
        )
        self.assertEqual(response.context["last_message"].user_text, "Вопрос 11")
        self.assertEqual(Message.objects.count(), 12)

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(self.url, {"user_text": "Без токена"})
        self.assertEqual(response.status_code, 403)

    def test_html_escaped(self):
        Message.objects.create(user_text="<script>alert(1)</script>", ai_text="<b>ответ</b>")
        response = self.client.get(self.url)
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;")
