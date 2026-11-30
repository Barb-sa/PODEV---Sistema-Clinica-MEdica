# Gera o PDF do laudo médico em A4 com imagem de fundo (FundoLaudo.png) e salva no campo pdf_laudo do exame.
import html
import os
from io import BytesIO

from django.core.files.base import ContentFile
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# Pasta onde está este arquivo (clinica/)
PASTA_ATUAL = os.path.dirname(os.path.abspath(__file__))

# Defina True se a assinatura já vier desenhada dentro de FundoLaudo.png
ASSINATURA_NA_IMAGEM = False


def gerar_laudos_pdf(exame):
    # Monta o PDF em memória com ReportLab e anexa ao FileField pdf_laudo do exame
    buffer = BytesIO()
    largura_pagina, altura_pagina = A4

    caminho_fundo = os.path.join(PASTA_ATUAL, 'FundoLaudo.png')
    tem_fundo = os.path.exists(caminho_fundo)

    # Extrai e formata com segurança os dados do exame, paciente e médico
    paciente = exame.paciente
    medico = exame.medico
    convenio_texto = html.escape(exame.convenio) if exame.convenio else "PARTICULAR"
    nome_medico = medico.nome if medico and getattr(medico, 'nome', None) else "Não informado"
    crm_texto = f"CRM: {medico.crm}" if medico and getattr(medico, 'crm', None) else ""
    idade_exibicao = f"{paciente.idade} anos" if paciente and paciente.idade is not None else "-"
    data_exame_texto = exame.data_exame.strftime('%d/%m/%Y') if getattr(exame, 'data_exame', None) else "-"

    nome_paciente_seguro = html.escape(paciente.nome) if paciente and paciente.nome else "-"
    nome_medico_seguro = html.escape(nome_medico)
    crm_seguro = html.escape(crm_texto)
    tipo_exame_seguro = html.escape((exame.tipo_exame or "LAUDO MÉDICO").upper())

    # Desenha o fundo (e a assinatura, se aplicável) em cada página do PDF
    def desenhar_pagina(canvas, doc):
        canvas.saveState()

        if tem_fundo:
            canvas.drawImage(
                caminho_fundo, 0, 0,
                width=largura_pagina, height=altura_pagina,
                preserveAspectRatio=False, mask='auto'
            )

        if not ASSINATURA_NA_IMAGEM:
            canvas.setFillColor(colors.HexColor('#1a1a1a'))
            canvas.setFont('Helvetica', 12)
            centro_x = largura_pagina / 2 + 8
            canvas.drawCentredString(centro_x, 125, f"Dr. {nome_medico}")
            if crm_texto:
                canvas.drawCentredString(centro_x, 107, crm_texto)

        canvas.restoreState()

    # Configura margens para respeitar o cabeçalho e o rodapé/assinatura do fundo
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=50,
        rightMargin=30,
        topMargin=125,
        bottomMargin=150,
    )

    story = []
    styles = getSampleStyleSheet()

    estilo_titulo = ParagraphStyle(
        'titulo_laudo', parent=styles['Heading2'],
        fontSize=15, leading=18, alignment=1,
        spaceBefore=25, spaceAfter=25,
    )
    estilo_secao = ParagraphStyle(
        'SecaoLaudo', parent=styles['Normal'],
        fontSize=12, leading=16, spaceBefore=18, spaceAfter=10,
    )
    estilo_texto = ParagraphStyle(
        'texto_laudo', parent=styles['Normal'],
        fontSize=12, leading=18, spaceAfter=4,
    )
    estilo_cabecalho = ParagraphStyle(
        'cabecalho_laudo', parent=styles['Normal'],
        fontSize=11, leading=16,
    )

    # Cabeçalho em 2 colunas com dados do paciente e do exame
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
    tabela_cabecalho.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (0, -1), 14),
        ('LEFTPADDING', (1, 0), (1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
    ]))
    story.append(tabela_cabecalho)

    # Título do exame
    story.append(Paragraph(f"<b>{tipo_exame_seguro}</b>", estilo_titulo))

    # Indicação clínica
    story.append(Paragraph("INDICAÇÃO: Avaliação clínica solicitada.", estilo_texto))
    story.append(Spacer(1, 20))

    # Corpo do relatório dividido por linhas
    story.append(Paragraph("RELATÓRIO:", estilo_secao))

    if exame.texto_laudo:
        for linha in exame.texto_laudo.split('\n'):
            if linha.strip():
                linha_segura = html.escape(linha.strip())
                story.append(Paragraph(f"• {linha_segura}", estilo_texto))
    else:
        story.append(Paragraph("Laudo ainda não preenchido.", estilo_texto))

    # Gera o PDF aplicando o fundo/assinatura em todas as páginas e salva no exame
    doc.build(story, onFirstPage=desenhar_pagina, onLaterPages=desenhar_pagina)
    buffer.seek(0)

    nome_ficheiro = f"laudo_exame_{exame.id}.pdf"
    exame.pdf_laudo.save(nome_ficheiro, ContentFile(buffer.read()), save=True)
    buffer.close()
    
# Classe base conceitual para autenticação e recuperação de senha
class Usuario: 
    def __init__(self, id_usuario: int, login: str, senha: str, tipo_perfil: str):
        self.id_usuario = id_usuario
        self.login = login
        self.senha = senha
        self.tipo_perfil = tipo_perfil

    def autenticar(self, login_informado: str, senha_informada: str) -> bool:
        return self.login == login_informado and self.senha == senha_informada

    def recuperar_senha (self) -> str:
        return f"Link para recuperação de senha enviado para o e-mail associado ao usuário {self.login}."


# Perfil conceitual de secretário para cadastro e alteração de dados de pacientes
class Secretario(Usuario):
    def __init__(self, id_usuario: int, login: str, senha: str, tipo_perfil: str, nome: str):
        super().__init__(id_usuario, login, senha, tipo_perfil)
        self.nome = nome

    def cadastrar_paciente(self, nome_paciente: str, idade: int, data_nascimento: str, celular: str, email: str):
        senha_temporaria = "senha123"  # Geração de senha temporária, ainda falta desenvolver a lógica.
        print(f"Secretário(a) {self.nome} cadastrou o paciente {nome_paciente} com sucesso."    )
        return {
            "nome": nome_paciente,
            "login": email, 
            "senha": senha_temporaria
        }

    def alterar_dados_paciente(self, paciente, novo_celular: str, novo_email: str):
        paciente.celular = novo_celular
        paciente.email = novo_email
        return f"Dados do paciente {paciente.nome} atualizados pelo secretário(a) {self.nome}."
    

# Perfil conceitual de paciente para consulta e gestão de dados pessoais/exames
class Paciente(Usuario): 
    def __init__(self, id_usuario: int, login: str, senha: str, tipo_perfil: str, nome: str, idade: int, data_nascimento: str, celular: str, email: str, cpf: str):
        super().__init__(id_usuario, login, senha, tipo_perfil)
        self.nome = nome
        self.idade = idade
        self.data_nascimento = data_nascimento
        self.celular = celular
        self.email = email
        self.cpf = cpf
    def alterar_dados(self, novo_celular: str, novo_email: str) -> str:
        self.celular = novo_celular
        self.email = novo_email
        return f"Dados do paciente {self.nome} atualizados com sucesso."

    def visualizar_exames(self) -> list:
        print(f"Procurando exames do paciente {self.nome}")
        #falta implementar a lógica que vai vir do banco de dados.
        return []

    def baixar_documentos(self, exame_id: int) -> str:
        #falta desenvolver a lógica do download do documento do exame.
        return []


# Perfil conceitual de administrador para gestão de usuários e perfis
class Administrador(Usuario):
    def __init__(self, id_usuario: int, login: str, senha: str, tipo_perfil: str, nome: str):
        super().__init__(id_usuario, login, senha, tipo_perfil)
        self.nome = nome

    def cadastrar_secretario(self, nome_secretario: str, login: str, senha: str) -> dict:
        #falta desenvolver a lógica de cadastro do secretário no banco de dados.
        print(f"Administrador(a) {self.nome} cadastrou o secretário(a) {nome_secretario} com sucesso.")
        return {
            "nome": nome_secretario,
            "login": login,
            "senha": senha, 
            "tipo_perfil": "secretario"
        }
    def cadastrar_medico(self, nome: str, crm: str, email: str, senha_inicial: str) -> dict:
        """
        Requisito: O administrador cadastra novos médicos no sistema.
        """
        print(f"Administrador com credencial {self.credencial_ti} cadastrou o Dr(a). {nome if 'name' in locals() else nome} (CRM: {crm}).")
        return {
            "nome": nome,
            "crm": crm,
            "email": email,
            "tipo_perfil": "Medico"
        }
    def inativar_usuario(self, usuario_alvo) -> str:
        return[]


# Perfil conceitual de médico para histórico, envio de exame e emissão de laudo
class Medico(Usuario):
    def __init__(self, id_usuario: int, login: str, senha: str, tipo_perfil: str, nome: str, crm: str):
        super().__init__(id_usuario, login, senha, tipo_perfil)
        self.nome = nome
        self.crm = crm

    def visualizar_historico(self, paciente) -> list:
        print(f"Procurando histórico do paciente {paciente.nome}")
        #falta implementar a lógica.
        return []
    
    def subir_exame(self, paciente, arquivo_exame) -> str:
        return []

    def emitir_laudo(self, exame, conteudo_texto: str) -> dict:
        laudo_gerado = {
            "conteudo": conteudo_texto,
            "medico_responsavel": self.nome,
            "crm": self.crm,
            "assinatura_digital": f"SHA256-ASSINADO-POR-DR-{self.crm}" # Requisito de segurança/integridade
        }
        
        return laudo_gerado


# Entidade conceitual de exame e manipulação de arquivo de imagem
class Exame():
    def __init__(self, ID_EXAME: int, Arquivo_Imagem, paciente, medico):
        self.ID_EXAME = ID_EXAME
        self.Arquivo_Imagem = Arquivo_Imagem
        self.paciente = paciente
        self.medico = medico

    def Salvar_Arquivo(self) -> str:
        print(f"A guardar o ficheiro do exame ID {self.id_exame} associado ao paciente {self.paciente.nome}")
        # Futuramente, integrará com o sistema de storage do Django
        return f"Exame {self.id_exame} guardado com sucesso."

    def Recuperar_Arquivo(self) ->str:
        print(f"A recuperar o ficheiro do exame ID {self.id_exame} enviado pelo Dr(a). {self.medico.nome}")
        return self.arquivo_imagem


# Entidade conceitual de laudo com assinatura, integridade e geração de PDF
class Laudo():
    def __init__(self, ID_Laudo: int, Conteudo_Laudo: str, exame):
        self.ID_Laudo = ID_Laudo
        self.Conteudo_Laudo = Conteudo_Laudo
        self.exame = exame
        self.Assinatura_Digital = None

    def assinar_digitalmente(self, chave_privada: str) -> str:
        # Implementar a lógica de criptografia e hash 
        self.assinatura_digital = "Assinatura_Pendente"
        return self.assinatura_digital

    def validar_integridade(self) -> bool:
        # Implementar a verificação de integridade 
        return True
    
    def gerar_pdf(self) -> str:
        return f"laudo_{self.id_laudo}.pdf"