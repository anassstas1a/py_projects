from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render


def login_view(request):
    if request.user.is_authenticated:
        return redirect("/")

    error_message = ""
    next_url = request.GET.get("next") or request.POST.get("next") or "/"

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(request, username=username, password=password)

        if user is not None and user.is_active:
            login(request, user)
            return redirect(next_url)
        else:
            error_message = "Неверный логин или пароль."

    return render(
        request,
        "auth/login.html",
        {
            "error_message": error_message,
            "next": next_url,
        },
    )


def logout_view(request):
    logout(request)
    return redirect("/login/")
