from django.db import models


class Message(models.Model):
    """Одна сохранённая пара вопроса пользователя и ответа ИИ."""
    user_text = models.TextField()
    ai_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user_text[:60]
