from django.db import models
from django.contrib.auth.models import User


class Paciente(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Utilizador", null=True, blank=True)
    nome = models.CharField(max_length=100)
    idade = models.IntegerField()
    data_nascimento = models.DateField()
    celular = models.CharField(max_length=15)
    email = models.EmailField(unique=True)
    cpf = models.CharField(max_length=14, unique=True)

    def __str__(self):
        return self.nome

    def pode_visualizar_proprio_perfil(self):
        return True

    def garantir_usuario(self):
        if not self.usuario:
            cpf_limpo = "".join(filter(str.isdigit, self.cpf or ""))
            primeiro_nome = self.nome.split()[0] if self.nome and self.nome.strip() else ""
            user = User.objects.create_user(
                username=self.email,
                email=self.email,
                password=cpf_limpo,
                first_name=primeiro_nome,
                is_staff=False,
                is_superuser=False,
            )
            self.usuario = user
        return self.usuario

    def exames_realizados(self):
        return self.exame_set.order_by("-data_exame")

    def save(self, *args, **kwargs):
        self.garantir_usuario()
        super().save(*args, **kwargs)


class Exame(models.Model):
    medico = models.ForeignKey("Medico", on_delete=models.PROTECT, verbose_name="Médico Responsável", null=True, blank=True)
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE)
    tipo_exame = models.CharField(max_length=100)
    convenio = models.CharField(max_length=100, blank=True, null=True)
    data_exame = models.DateField()
    arquivo = models.FileField(upload_to="exames/", verbose_name="Ficheiro do Exame", blank=True, null=True)

    texto_laudo = models.TextField(verbose_name="Laudo do Exame", blank=True, null=True)
    pdf_laudo = models.FileField(upload_to="laudospdf/", verbose_name="PDF do Laudo", blank=True, null=True)

    assinatura_hash = models.CharField(max_length=64, blank=True, null=True, editable=False)
    assinatura_codigo = models.CharField(max_length=19, blank=True, null=True, db_index=True, editable=False)
    assinado_em = models.DateTimeField(blank=True, null=True, editable=False)

    def __str__(self):
        return f"{self.tipo_exame} - {self.paciente.nome}"

    def possui_laudo(self):
        return bool(self.texto_laudo and self.texto_laudo.strip())

    def precisa_gerar_pdf(self):
        return self.possui_laudo() and not self.pdf_laudo

    def gerar_pdf_laudo(self):
        from clinica.services import ServicoLaudoPDF
        ServicoLaudoPDF().gerar_para_exame(self)

    def verificar_assinatura(self):
        from clinica.assinatura import verificar_exame
        return verificar_exame(self)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if self.precisa_gerar_pdf():
            self.gerar_pdf_laudo()


class Medico(models.Model):
    nome = models.CharField(max_length=100)
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    crm = models.CharField(max_length=20, unique=True)
    especialidade = models.CharField(max_length=100)

    def __str__(self):
        return self.nome

    def pode_listar_pacientes(self):
        return True

    def pode_ver_detalhe_paciente(self):
        return True

    def pode_registrar_exame(self):
        return True

    def exames_atendidos(self, paciente=None):
        qs = self.exame_set.order_by("-data_exame")
        if paciente is not None:
            qs = qs.filter(paciente=paciente)
        return qs


class Secretaria(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Utilizador")
    telefone = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return self.usuario.get_full_name() or self.usuario.username

    def pode_listar_pacientes(self):
        return True

    def pode_ver_detalhe_paciente(self):
        return True

    def pode_cadastrar_paciente(self):
        return True