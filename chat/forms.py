from django import forms


class ChatForm(forms.Form):
    user_text = forms.CharField(
        label="Ваш вопрос",
        max_length=4000,
        strip=True,
        widget=forms.Textarea(attrs={
            "placeholder": "Например: что такое Django ORM?",
            "rows": 4,
        }),
        error_messages={
            "required": "Введите вопрос.",
            "max_length": "Вопрос не должен превышать 4000 символов.",
        },
    )
