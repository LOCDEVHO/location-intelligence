from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import path

app_name = "master_toko"

@login_required
def index(request):
    return render(request, "master_toko/index.html")

urlpatterns = [
    path("", index, name="index"),
]