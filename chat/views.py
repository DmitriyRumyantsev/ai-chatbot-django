from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import ChatForm
from .models import Message
from .services import AIServiceError, ask_ai


@require_http_methods(["GET", "POST"])
def chat_view(request):
    """Показывает форму и историю, обрабатывает вопросы пользователя."""
    form = ChatForm(request.POST if request.method == "POST" else None)
    error = None

    if request.method == "POST" and form.is_valid():
        question = form.cleaned_data["user_text"]

        try:
            answer = ask_ai(question)
        except AIServiceError as exc:
            error = str(exc)
        else:
            Message.objects.create(user_text=question, ai_text=answer)
            # После успешной записи перенаправляем на GET: обновление страницы
            # не вызовет повторную отправку вопроса и не создаст дубликат.
            return redirect("chat")

    # Сначала самые свежие сообщения; при равном времени порядок задаёт id.
    history = list(Message.objects.order_by("-created_at", "-id")[:10])
    last_message = history[0] if history else None

    return render(request, "chat/index.html", {
        "form": form,
        "error": error,
        "history": history,
        "last_message": last_message,
    })
