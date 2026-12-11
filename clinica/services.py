import html
import os
from datetime import date
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from clinica.assinatura import assinar_exame
from .models import Exame, Medico, Paciente, Secretaria

PASTA_ATUAL = os.path.dirname(os.path.abspath(__file__))


class ServicoLaudoPDF:
    """Gera o PDF do laudo em A4 com fundo, assinatura digital e anexo ao exame."""

    def __init__(self, pasta_base=None):
        self.pasta_base = pasta_base or PASTA_ATUAL

    @staticmethod
    def _qr_code(url, tamanho=70):
        widget = QrCodeWidget(url)
        x1, y1, x2, y2 = widget.getBounds()
        desenho = Drawing(
            tamanho,
            tamanho,
            transform=[tamanho / (x2 - x1), 0, 0, tamanho / (y2 - y1), 0, 0],
        )
        desenho.add(widget)
        return desenho

    @classmethod
    def _bloco_assinatura(cls, nome_medico, crm, assinado_em, codigo):
        estilo = ParagraphStyle("assinatura_digital", fontName="Helvetica", fontSize=9, leading=13)
        data_local = timezone.localtime(assinado_em).strftime("%d/%m/%Y às %H:%M")

        linhas = [
            "<b>DOCUMENTO ASSINADO ELETRONICAMENTE</b>",
            f"Dr(a). {html.escape(nome_medico)} - CRM: {html.escape(str(crm))}",
            f"Emitido em {data_local}",
            f"Código de autenticação: <b>{html.escape(codigo)}</b>",
        ]

        site = getattr(settings, "SITE_URL", "").rstrip("/")
        celula_qr = ""
        if site:
            url = f"{site}/verificar/{codigo}/"
            linhas.append(f"Verifique em: {html.escape(url)}")
            celula_qr = cls._qr_code(url)

        textos = [Paragraph(linha, estilo) for linha in linhas]
        tabela = Table([[textos, celula_qr]], colWidths=[400, 90])
        tabela.setStyle(
            TableStyle([
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#5aa79e")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4fbfa")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ])
        )
        return KeepTogether([Spacer(1, 30), tabela])

    def _desenhar_pagina_factory(self, nome_medico, crm_texto):
        caminho_fundo = os.path.join(self.pasta_base, "FundoLaudo.png")
        tem_fundo = os.path.exists(caminho_fundo)

        def desenhar_pagina(canvas, doc):
            canvas.saveState()

            if tem_fundo:
                canvas.drawImage(
                    caminho_fundo,
                    0,
                    0,
                    width=A4[0],
                    height=A4[1],
                    preserveAspectRatio=False,
                    mask="auto",
                )

            canvas.setFillColor(colors.HexColor("#1a1a1a"))
            canvas.setFont("Helvetica", 12)
            centro_x = A4[0] / 2 + 8
            canvas.drawCentredString(centro_x, 125, f"Dr. {nome_medico}")
            if crm_texto:
                canvas.drawCentredString(centro_x, 107, crm_texto)

            canvas.restoreState()

        return desenhar_pagina

    def _montar_story(self, exame):
        paciente = exame.paciente
        medico = exame.medico

        convenio_texto = html.escape(exame.convenio) if exame.convenio else "PARTICULAR"
        nome_medico = medico.nome if medico and getattr(medico, "nome", None) else "Não informado"
        crm_texto = f"CRM: {medico.crm}" if medico and getattr(medico, "crm", None) else ""
        idade_exibicao = f"{paciente.idade} anos" if paciente and paciente.idade is not None else "-"
        data_exame_texto = exame.data_exame.strftime("%d/%m/%Y") if getattr(exame, "data_exame", None) else "-"

        nome_paciente_seguro = html.escape(paciente.nome) if paciente and paciente.nome else "-"
        nome_medico_seguro = html.escape(nome_medico)
        tipo_exame_seguro = html.escape((exame.tipo_exame or "LAUDO MÉDICO").upper())

        styles = getSampleStyleSheet()
        estilo_titulo = ParagraphStyle(
            "titulo_laudo",
            parent=styles["Heading2"],
            fontSize=15,
            leading=18,
            alignment=1,
            spaceBefore=25,
            spaceAfter=25,
        )
        estilo_secao = ParagraphStyle(
            "SecaoLaudo",
            parent=styles["Normal"],
            fontSize=12,
            leading=16,
            spaceBefore=18,
            spaceAfter=10,
        )
        estilo_texto = ParagraphStyle(
            "texto_laudo",
            parent=styles["Normal"],
            fontSize=12,
            leading=18,
            spaceAfter=4,
        )
        estilo_cabecalho = ParagraphStyle(
            "cabecalho_laudo",
            parent=styles["Normal"],
            fontSize=11,
            leading=16,
        )

        dados_cabecalho = [
            [
                Paragraph(f"<b>Paciente:</b> {nome_paciente_seguro}", estilo_cabecalho),
                Paragraph(f"<b>Protocolo:</b> {exame.id}", estilo_cabecalho),
            ],
            [
                Paragraph(f"<b>Idade:</b> {idade_exibicao}", estilo_cabecalho),
                Paragraph(f"<b>Realizado em:</b> {data_exame_texto}", estilo_cabecalho),
            ],
            [
                Paragraph(f"<b>Convênio:</b> {convenio_texto}", estilo_cabecalho),
                Paragraph(f"<b>Solicitante:</b> Dr(a). {nome_medico_seguro}", estilo_cabecalho),
            ],
        ]
        tabela_cabecalho = Table(dados_cabecalho, colWidths=[248, 267])
        tabela_cabecalho.setStyle(
            TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (0, -1), 14),
                ("LEFTPADDING", (1, 0), (1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ])
        )

        story = [
            tabela_cabecalho,
            Paragraph(f"<b>{tipo_exame_seguro}</b>", estilo_titulo),
            Paragraph("INDICAÇÃO: Avaliação clínica solicitada.", estilo_texto),
            Spacer(1, 20),
            Paragraph("RELATÓRIO:", estilo_secao),
        ]

        if exame.texto_laudo:
            for linha in exame.texto_laudo.split("\n"):
                if linha.strip():
                    story.append(Paragraph(f"• {html.escape(linha.strip())}", estilo_texto))
        else:
            story.append(Paragraph("Laudo ainda não preenchido.", estilo_texto))

        assinatura = None
        if medico:
            assinado_em = timezone.now().replace(microsecond=0)
            hash_assinatura, codigo = assinar_exame(exame, assinado_em)
            assinatura = (hash_assinatura, codigo, assinado_em)
            story.append(self._bloco_assinatura(nome_medico, medico.crm, assinado_em, codigo))

        return story, nome_medico, crm_texto, assinatura

    def gerar_para_exame(self, exame):
        buffer = BytesIO()
        story, nome_medico, crm_texto, assinatura = self._montar_story(exame)

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=50,
            rightMargin=30,
            topMargin=125,
            bottomMargin=150,
        )

        desenhar_pagina = self._desenhar_pagina_factory(nome_medico, crm_texto)
        doc.build(story, onFirstPage=desenhar_pagina, onLaterPages=desenhar_pagina)
        buffer.seek(0)

        if assinatura:
            exame.assinatura_hash, exame.assinatura_codigo, exame.assinado_em = assinatura

        nome_ficheiro = f"laudo_exame_{exame.id}.pdf"
        exame.pdf_laudo.save(nome_ficheiro, ContentFile(buffer.read()), save=True)
        buffer.close()


class ServicoPaciente:
    """Coordena cadastro e consulta de pacientes."""

    @staticmethod
    def _calcular_idade(data_nascimento):
        if isinstance(data_nascimento, str):
            try:
                data_nascimento = date.fromisoformat(data_nascimento.strip())
            except ValueError:
                return 0
        if not isinstance(data_nascimento, date):
            return 0
        hoje = date.today()
        idade = hoje.year - data_nascimento.year
        if (hoje.month, hoje.day) < (data_nascimento.month, data_nascimento.day):
            idade -= 1
        return max(idade, 0)

    @classmethod
    def cadastrar(cls, *, nome, celular=None, telefone=None, cpf, data_nascimento, email, idade=None):
        contato = (celular if celular is not None else telefone) or ""
        idade_final = idade if idade is not None else cls._calcular_idade(data_nascimento)

        return Paciente.objects.create(
            nome=nome,
            idade=idade_final,
            data_nascimento=data_nascimento,
            celular=contato,
            email=email,
            cpf=cpf,
        )

    @staticmethod
    def buscar_por_nome(busca=""):
        termo = (busca or "").strip()
        return Paciente.objects.filter(nome__icontains=termo).order_by("nome")


class ServicoExame:
    """Coordena registro, consulta e verificação de autenticidade de exames."""

    @staticmethod
    def registrar_exame(*, medico, paciente, tipo_exame, texto_laudo=None, arquivo=None, data_exame=None, convenio=None):
        data_final = data_exame or date.today()
        texto_final = texto_laudo.strip() if isinstance(texto_laudo, str) and texto_laudo.strip() else None

        return Exame.objects.create(
            paciente=paciente,
            medico=medico,
            tipo_exame=tipo_exame,
            convenio=convenio,
            data_exame=data_final,
            texto_laudo=texto_final,
            arquivo=arquivo,
        )

    @staticmethod
    def buscar_por_codigo_assinatura(codigo):
        codigo_limpo = (codigo or "").strip().upper()
        if not codigo_limpo:
            return None
        return (
            Exame.objects.select_related("paciente", "medico")
            .filter(assinatura_codigo=codigo_limpo)
            .first()
        )

    @staticmethod
    def exames_visiveis_para_usuario(user, paciente=None):
        medico = Medico.objects.filter(usuario=user).first()
        if medico:
            return medico.exames_atendidos(paciente=paciente)

        if Secretaria.objects.filter(usuario=user).exists():
            return Exame.objects.none()

        paciente_usuario = Paciente.objects.filter(usuario=user).first()
        if paciente_usuario:
            if paciente is not None and paciente.pk != paciente_usuario.pk:
                return Exame.objects.none()
            return paciente_usuario.exames_realizados()

        return Exame.objects.none()


class ContextoUsuarioClinica:
    """Encapsula o perfil autenticado e as permissões/rotas da clínica."""

    def __init__(self, user):
        self.user = user
        self.medico = Medico.objects.filter(usuario=user).select_related("usuario").first()
        self.secretaria = Secretaria.objects.filter(usuario=user).select_related("usuario").first()
        self.paciente = Paciente.objects.filter(usuario=user).select_related("usuario").first()

    @property
    def is_medico(self):
        return self.medico is not None

    @property
    def is_secretario(self):
        return self.secretaria is not None

    @property
    def is_paciente(self):
        return self.paciente is not None

    @property
    def chave_menu(self):
        if self.is_medico:
            return "medico"
        if self.is_secretario:
            return "secretario"
        if self.is_paciente:
            return "paciente"
        return "admin"

    @property
    def nome_exibicao(self):
        if self.medico and self.medico.nome:
            return self.medico.nome
        if self.secretaria:
            return str(self.secretaria)
        if self.paciente and self.paciente.nome:
            return self.paciente.nome
        return self.user.get_full_name() or self.user.username

    @property
    def email_exibicao(self):
        if self.paciente and self.paciente.email:
            return self.paciente.email
        return self.user.email or self.user.username

    def pode_listar_pacientes(self):
        if self.medico:
            return self.medico.pode_listar_pacientes()
        if self.secretaria:
            return self.secretaria.pode_listar_pacientes()
        return False

    def pode_ver_detalhe_paciente(self):
        if self.medico:
            return self.medico.pode_ver_detalhe_paciente()
        if self.secretaria:
            return self.secretaria.pode_ver_detalhe_paciente()
        return False

    def pode_cadastrar_paciente(self):
        if self.medico and hasattr(self.medico, "pode_cadastrar_paciente"):
            return self.medico.pode_cadastrar_paciente()
        if self.secretaria:
            return self.secretaria.pode_cadastrar_paciente()
        return False

    def pode_registrar_exame(self):
        if self.medico:
            return self.medico.pode_registrar_exame()
        return False

    def rota_pos_login(self):
        if self.pode_listar_pacientes():
            return "listar_pacientes"
        if self.paciente and self.paciente.pode_visualizar_proprio_perfil():
            return "paciente_perfil"
        return "/admin/"