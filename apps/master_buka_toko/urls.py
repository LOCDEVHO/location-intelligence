from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import path

app_name = "master_buka_toko"

@login_required
def index(request):
    return render(request, "master_buka_toko/index.html")

urlpatterns = [
    path("", index, name="index"),
]