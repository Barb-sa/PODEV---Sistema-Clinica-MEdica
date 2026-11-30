from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Medico, Secretaria, Paciente, Exame
from django.utils import timezone


@login_required
def listar_exames_medico(request):
    try:
        # 1. Encontra o Médico associado à conta de User que fez login
        medico_logado = Medico.objects.get(usuario=request.user)

        # 2. Busca TODOS os exames dos pacientes associados a este médico
        exames = Exame.objects.filter(medico=medico_logado)

    except Medico.DoesNotExist:
        # Se o utilizador logado não for um médico registado
        exames = Exame.objects.none()

    return exames


@login_required
def listar_exames_paciente(request):
    try:
        # 1. Encontra o Paciente que está associado à conta de User que fez login
        paciente_logado = Paciente.objects.get(usuario=request.user)

        # 2. Busca APENAS os exames pertencentes a este paciente (Isolamento total)
        exames = Exame.objects.filter(paciente=paciente_logado)

    except Paciente.DoesNotExist:
        # Se por acaso o utilizador logado não tiver um perfil de paciente associado
        exames = Exame.objects.none()

    return exames


@login_required
def redirecionar_pos_login(request):
    if Medico.objects.filter(usuario=request.user).exists():
        return redirect('listar_pacientes')
    elif Secretaria.objects.filter(usuario=request.user).exists():
        return redirect('listar_pacientes')
    elif Paciente.objects.filter(usuario=request.user).exists():
        return redirect('paciente_perfil')
    return redirect('/admin/')


@login_required
def listar_pacientes(request):
    is_medico = Medico.objects.filter(usuario=request.user).exists()
    is_secretario = Secretaria.objects.filter(usuario=request.user).exists()

    if not (is_medico or is_secretario):
        return redirect('redirecionar')

    busca = request.GET.get('q', '')
    pacientes = Paciente.objects.filter(nome__icontains=busca).order_by('nome')

    return render(request, 'pacientes/lista.html', {
        'pacientes': pacientes,
        'is_medico': is_medico,
        'is_secretario': is_secretario,
        'is_paciente': False,
    })


@login_required
def detalhe_paciente(request, paciente_id):
    is_medico = Medico.objects.filter(usuario=request.user).exists()
    is_secretario = Secretaria.objects.filter(usuario=request.user).exists()

    if not (is_medico or is_secretario):
        return redirect('redirecionar')

    paciente = get_object_or_404(Paciente, id=paciente_id)

    if is_medico:
        medico = get_object_or_404(Medico, usuario=request.user)
        exames = Exame.objects.filter(paciente=paciente, medico=medico).order_by('-data_exame')
    else:
        # Secretária não deve visualizar exames nem arquivos do paciente
        exames = Exame.objects.none()

    return render(request, 'pacientes/detalhe.html', {
        'paciente': paciente,
        'exames': exames,
        'is_medico': is_medico,
        'is_secretario': is_secretario,
        'is_paciente': False,
    })

@login_required
def cadastrar_paciente(request):
    if not Secretaria.objects.filter(usuario=request.user).exists():
        return redirect('redirecionar')

    if request.method == 'POST':
        nome = request.POST.get('nome', '').strip()
        telefone = request.POST.get('telefone', '').strip()
        cpf = request.POST.get('cpf', '').strip()
        nascimento = request.POST.get('nascimento') or None
        email = request.POST.get('email', '').strip()

        try:
            Paciente.objects.create(
                nome=nome,
                telefone=telefone,
                cpf=cpf,
                data_nascimento=nascimento,
                email=email,
            )
            return redirect('listar_pacientes')
        except Exception as e:
            return render(request, 'pacientes/cadastro.html', {'erro': f'Erro ao cadastrar: {e}'})

    return render(request, 'pacientes/cadastro.html')


@login_required
def novo_exame(request, paciente_id):
    medico = get_object_or_404(Medico, usuario=request.user)
    paciente = get_object_or_404(Paciente, id=paciente_id)

    if request.method == 'POST':
        tipo_exame = request.POST.get('tipo_exame', '').strip()
        observacoes = request.POST.get('observacoes', '').strip()
        arquivo = request.FILES.get('arquivos')

        Exame.objects.create(
            paciente=paciente,
            medico=medico,
            tipo_exame=tipo_exame,
            data_exame=timezone.localdate(),
            texto_laudo=observacoes or None,
            arquivo=arquivo,
        )
        return redirect('detalhe_paciente', paciente_id=paciente.id)

    return render(request, 'medico/novo-exame.html', {
        'medico': medico,
        'paciente': paciente,
        'is_medico': True,
        'is_secretario': False,
        'is_paciente': False,
    })


@login_required
def paciente_perfil(request):
    paciente = get_object_or_404(Paciente, usuario=request.user)
    exames = Exame.objects.filter(paciente=paciente).order_by('-data_exame')

    return render(request, 'pacientes/detalhe.html', {
        'paciente': paciente,
        'exames': exames,
        'is_paciente': True,
        'is_medico': False,
        'is_secretario': False,
    })