# Define as tabelas do banco via ORM do Django e regras automáticas ao salvar registros (criação de usuário do paciente e geração do PDF do laudo).
from django.db import models
from django.contrib.auth.models import User
from clinica.services import gerar_laudos_pdf


class Paciente(models.Model):
    # Guarda os dados do paciente e liga opcionalmente a um User de autenticação
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Utilizador", null=True, blank=True)
    nome = models.CharField(max_length=100)
    idade = models.IntegerField()
    data_nascimento = models.DateField()
    celular = models.CharField(max_length=15)
    email = models.EmailField(unique=True)
    cpf = models.CharField(max_length=14, unique=True)

    def __str__(self):
        # Mostra o nome do paciente como representação textual do objeto
        return self.nome

    def save(self, *args, **kwargs):
        # Cria automaticamente uma conta User com senha inicial numérica do CPF quando o paciente ainda não tem usuário
        if not self.usuario:
            cpf_limpo = ''.join(filter(str.isdigit, self.cpf))
            user = User.objects.create_user(
                username=self.email,
                email=self.email,
                password=cpf_limpo,
                first_name=self.nome.split()[0],
                is_staff=False,
                is_superuser=False
            )
            self.usuario = user
        super().save(*args, **kwargs)


class Exame(models.Model):
    # Representa o exame do paciente, ligando médico, arquivos anexados, laudo e PDF gerado
    medico = models.ForeignKey('Medico', on_delete=models.PROTECT, verbose_name="Médico Responsável", null=True, blank=True)
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE)
    tipo_exame = models.CharField(max_length=100)
    convenio = models.CharField(max_length=100, blank=True, null=True)
    data_exame = models.DateField()
    arquivo = models.FileField(upload_to='exames/', verbose_name="Ficheiro do Exame", blank=True, null=True)

    texto_laudo = models.TextField(verbose_name="Laudo do Exame", blank=True, null=True)
    pdf_laudo = models.FileField(upload_to='laudospdf/', verbose_name="PDF do Laudo", blank=True, null=True)

    def __str__(self):
        # Identifica o exame combinando o tipo e o nome do paciente
        return f"{self.tipo_exame} - {self.paciente.nome}"

    def save(self, *args, **kwargs):
        # Salva o registro primeiro para ter ID e, se houver texto de laudo sem PDF, dispara a geração do PDF
        is_new = self.pk is None
        super().save(*args, **kwargs)

        if self.texto_laudo and not self.pdf_laudo:
            gerar_laudos_pdf(self)


class Medico(models.Model):
    # Representa o perfil clínico do médico vinculado ao usuário do Django
    nome = models.CharField(max_length=100)
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    crm = models.CharField(max_length=20, unique=True)
    especialidade = models.CharField(max_length=100)

    def __str__(self):
        # Exibe o nome do médico nas telas e relações
        return self.nome


class Secretaria(models.Model):
    # Representa o perfil da secretária vinculado ao usuário autenticado
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Utilizador")
    telefone = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        # Prioriza o nome completo do usuário e, se não houver, usa o username
        return self.usuario.get_full_name() or self.usuario.username