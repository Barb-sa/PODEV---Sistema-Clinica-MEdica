"""
Assinatura digital (selo de autenticidade) dos laudos.

Gera um HMAC-SHA256 com o conteúdo principal do laudo. Qualquer alteração
no texto, no exame, no paciente ou no médico muda o hash, e só quem tem a
chave do servidor consegue gerar um hash válido.

Este arquivo NÃO importa models.py (evita import circular com services.py).
"""
import hashlib
import hmac
import json
from datetime import timezone as dt_timezone

from django.conf import settings


def _chave():
    # Ideal: definir ASSINATURA_SECRET no settings (vinda de variável de ambiente).
    # Se não existir, usa a SECRET_KEY do Django.
    return getattr(settings, 'ASSINATURA_SECRET', settings.SECRET_KEY).encode('utf-8')


def _normalizar_data(assinado_em):
    """UTC e sem microssegundos, para o hash ser igual na geração e na verificação."""
    return assinado_em.astimezone(dt_timezone.utc).replace(microsecond=0)


def montar_payload(exame, assinado_em):
    medico = exame.medico
    return {
        'exame_id': exame.id,
        'paciente_id': exame.paciente_id,
        'tipo_exame': exame.tipo_exame,
        'data_exame': exame.data_exame.isoformat(),
        'texto_laudo': (exame.texto_laudo or '').strip(),
        'medico_id': medico.id,
        'medico_nome': medico.nome,
        'medico_crm': medico.crm,
        'assinado_em': _normalizar_data(assinado_em).isoformat(),
    }


def calcular_hash(payload):
    texto = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hmac.new(_chave(), texto.encode('utf-8'), hashlib.sha256).hexdigest()


def codigo_curto(hash_hex):
    """Código legível para imprimir no PDF: XXXX-XXXX-XXXX-XXXX."""
    h = hash_hex[:16].upper()
    return '-'.join(h[i:i + 4] for i in range(0, 16, 4))


def assinar_exame(exame, assinado_em):
    """Retorna (hash_completo, codigo_curto)."""
    h = calcular_hash(montar_payload(exame, assinado_em))
    return h, codigo_curto(h)


def verificar_exame(exame):
    """True se os dados ATUAIS do exame ainda batem com a assinatura guardada."""
    if not (exame.assinatura_hash and exame.assinado_em and exame.medico_id):
        return False
    esperado = calcular_hash(montar_payload(exame, exame.assinado_em))
    return hmac.compare_digest(esperado, exame.assinatura_hash)