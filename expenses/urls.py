from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import EmailLoginForm

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(
         template_name='login.html',
         authentication_form=EmailLoginForm,
         ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('expenses/add/', views.add_expense, name='add_expense'),
    path('expenses/<int:pk>/edit/', views.edit_expense, name='edit_expense'),
    path('expenses/<int:pk>/delete/', views.delete_expense, name='delete_expense'),
    path('categories/', views.categories, name='categories'),
    path('categories/<int:pk>/delete/',
         views.delete_category, name='delete_category'),
    path('expenses/ai-parse/', views.ai_parse_expense, name='ai_parse_expense'),
]
