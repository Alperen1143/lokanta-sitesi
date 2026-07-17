from django.urls import path

from . import views

app_name = 'restaurant'

urlpatterns = [
    path('', views.home, name='home'),
    path('menu/', views.menu, name='menu'),
    path('tarihce/', views.history, name='history'),
    path('hakkimizda/', views.about, name='about'),
    path('galeri/', views.gallery, name='gallery'),
    path('iletisim/', views.contact, name='contact'),
    path('rezervasyon/', views.reservation, name='reservation'),
]
