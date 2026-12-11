from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Exame, Paciente
from .services import ContextoUsuarioClinica, ServicoExame, ServicoPaciente


@login_required
def listar_exames_medico(request):
    ctx = ContextoUsuarioClinica(request.user)
    if not ctx.medico:
        return Exame.objects.none()
    return ctx.medico.exames_atendidos()


@login_required
def listar_exames_paciente(request):
    ctx = ContextoUsuarioClinica(request.user)
    if not ctx.paciente:
        return Exame.objects.none()
    return ctx.paciente.exames_realizados()


@login_required
def redirecionar_pos_login(request):
    ctx = ContextoUsuarioClinica(request.user)
    return redirect(ctx.rota_pos_login())


@login_required
def listar_pacientes(request):
    ctx = ContextoUsuarioClinica(request.user)
    if not ctx.pode_listar_pacientes():
        return redirect("redirecionar")

    busca = request.GET.get("q", "")
    pacientes = ServicoPaciente.buscar_por_nome(busca)

    return render(request, "pacientes/lista.html", {
        "pacientes": pacientes,
        "is_medico": ctx.is_medico,
        "is_secretario": ctx.is_secretario,
        "is_paciente": False,
        "perfil_menu": ctx.chave_menu,
        "usuario_nome": ctx.nome_exibicao,
        "usuario_email": ctx.email_exibicao,
    })


@login_required
def detalhe_paciente(request, paciente_id):
    ctx = ContextoUsuarioClinica(request.user)
    if not ctx.pode_ver_detalhe_paciente():
        return redirect("redirecionar")

    paciente = get_object_or_404(Paciente, id=paciente_id)
    exames = ServicoExame.exames_visiveis_para_usuario(request.user, paciente=paciente)

    return render(request, "pacientes/detalhe.html", {
        "paciente": paciente,
        "exames": exames,
        "is_medico": ctx.is_medico,
        "is_secretario": ctx.is_secretario,
        "is_paciente": False,
        "perfil_menu": ctx.chave_menu,
        "usuario_nome": ctx.nome_exibicao,
        "usuario_email": ctx.email_exibicao,
    })


@login_required
def cadastrar_paciente(request):
    ctx = ContextoUsuarioClinica(request.user)
    if not ctx.pode_cadastrar_paciente():
        return redirect("redirecionar")

    contexto = {
        "is_medico": ctx.is_medico,
        "is_secretario": ctx.is_secretario,
        "perfil_menu": ctx.chave_menu,
        "usuario_nome": ctx.nome_exibicao,
        "usuario_email": ctx.email_exibicao,
    }

    if request.method != "POST":
        return render(request, "pacientes/cadastro.html", contexto)

    dados = {
        "nome": request.POST.get("nome", "").strip(),
        "telefone": request.POST.get("telefone", "").strip(),
        "celular": request.POST.get("celular", "").strip(),
        "cpf": request.POST.get("cpf", "").strip(),
        "nascimento": request.POST.get("nascimento", "").strip(),
        "email": request.POST.get("email", "").strip().lower(),
    }

    try:
        ServicoPaciente.cadastrar(
            nome=dados["nome"],
            celular=dados["celular"] or None,
            telefone=dados["telefone"] or None,
            cpf=dados["cpf"],
            data_nascimento=dados["nascimento"] or None,
            email=dados["email"],
        )
        return redirect("listar_pacientes")
    except Exception as e:
        return render(request, "pacientes/cadastro.html", {
            **contexto,
            "erro": f"Erro ao cadastrar: {e}",
            "dados": dados,
        })


@login_required
def novo_exame(request, paciente_id):
    ctx = ContextoUsuarioClinica(request.user)
    if not ctx.pode_registrar_exame():
        return redirect("redirecionar")

    paciente = get_object_or_404(Paciente, id=paciente_id)

    if request.method == "POST":
        tipo_exame = request.POST.get("tipo_exame", "").strip()
        observacoes = request.POST.get("observacoes", "").strip()
        arquivo = request.FILES.get("arquivos")

        ServicoExame.registrar_exame(
            medico=ctx.medico,
            paciente=paciente,
            tipo_exame=tipo_exame,
            texto_laudo=observacoes or None,
            arquivo=arquivo,
        )
        return redirect("detalhe_paciente", paciente_id=paciente.id)

    return render(request, "medico/novo-exame.html", {
        "medico": ctx.medico,
        "paciente": paciente,
        "is_medico": True,
        "is_secretario": False,
        "is_paciente": False,
        "perfil_menu": ctx.chave_menu,
        "usuario_nome": ctx.nome_exibicao,
        "usuario_email": ctx.email_exibicao,
    })


def verificar_laudo(request, codigo):
    exame = ServicoExame.buscar_por_codigo_assinatura(codigo)
    contexto = {"encontrado": exame is not None}
    if exame:
        iniciais = " ".join(p[0].upper() + "." for p in exame.paciente.nome.split())
        contexto.update({
            "exame": exame,
            "valido": exame.verificar_assinatura(),
            "iniciais": iniciais,
        })
    return render(request, "verificar.html", contexto)


@login_required
def paciente_perfil(request):
    ctx = ContextoUsuarioClinica(request.user)
    if not ctx.paciente or not ctx.paciente.pode_visualizar_proprio_perfil():
        return redirect("redirecionar")

    exames = ServicoExame.exames_visiveis_para_usuario(request.user)

    return render(request, "pacientes/detalhe.html", {
        "paciente": ctx.paciente,
        "exames": exames,
        "is_paciente": True,
        "is_medico": False,
        "is_secretario": False,
        "perfil_menu": ctx.chave_menu,
        "usuario_nome": ctx.nome_exibicao,
        "usuario_email": ctx.email_exibicao,
    })