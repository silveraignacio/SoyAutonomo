from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from constants import SUPPORTED_IVA_TYPES


def round2(v):
    return float(Decimal(str(v)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def to_float(value, default=0.0):
    try:
        return float(str(value).replace(',', '.').strip())
    except (AttributeError, TypeError, ValueError):
        return default


def clean_text(value):
    return (value or '').strip()


def parse_iso_date(value):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def trimestre_bounds(year, trimestre):
    q_start = {1: f'{year}-01-01', 2: f'{year}-04-01', 3: f'{year}-07-01', 4: f'{year}-10-01'}[trimestre]
    q_end   = {1: f'{year}-03-31', 2: f'{year}-06-30', 3: f'{year}-09-30', 4: f'{year}-12-31'}[trimestre]
    return q_start, q_end


def supported_iva_bucket(rate):
    rate = round2(rate)
    for supported in SUPPORTED_IVA_TYPES:
        if abs(rate - supported) < 0.1:
            return supported
    return None


def fiscal_issue(level, title, detail, *, blocks_303=False, blocks_130=False,
                 blocks_390=False, blocks_irpf=False):
    return {
        'level': level,
        'title': title,
        'detail': detail,
        'blocks_303': blocks_303,
        'blocks_130': blocks_130,
        'blocks_390': blocks_390,
        'blocks_irpf': blocks_irpf,
    }
