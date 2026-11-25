from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import path

app_name = "dashboard"

@login_required
def index(request):
    return render(request, "dashboard/index.html")

urlpatterns = [
    path("", index, name="index"),
]