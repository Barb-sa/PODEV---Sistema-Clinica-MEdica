from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.contrib.auth import views as auth_views
from clinica import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', lambda request: redirect('login/', permanent=False)),
    path('login/', auth_views.LoginView.as_view(template_name='login/index.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),

    # Redirecionamento central por perfil após o login
    path('redirecionar/', views.redirecionar_pos_login, name='redirecionar'),

    # Alteração de Senha pelo Paciente
    path(
        'alterar-senha/',
        auth_views.PasswordChangeView.as_view(
            template_name='alterar_senha.html',
            success_url='/meu-perfil/'
        ),
        name='alterar_senha'
    ),

    # Perfil do Paciente
    path('meu-perfil/', views.paciente_perfil, name='paciente_perfil'),

    # Rotas de Médico e Secretário (usadas pelo views.py)
    path('pacientes/', views.listar_pacientes, name='listar_pacientes'),
    path('pacientes/novo/', views.cadastrar_paciente, name='cadastrar_paciente'),
    path('pacientes/<int:paciente_id>/', views.detalhe_paciente, name='detalhe_paciente'),
    path('pacientes/<int:paciente_id>/novo-exame/', views.novo_exame, name='novo_exame'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)