import os
from datetime import datetime
from werkzeug.utils import secure_filename


def save_uploaded_file(upload, *, subdir, prefix, allowed_exts, error_message):
    if not upload or not upload.filename:
        return None, None
    filename = secure_filename(upload.filename)
    if not filename:
        return None, None
    ext = os.path.splitext(filename)[1].lower()
    if ext not in allowed_exts:
        raise ValueError(error_message)
    uploads_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', subdir)
    os.makedirs(uploads_dir, exist_ok=True)
    saved_name = f"{prefix}_{datetime.now().strftime('%Y%m%d%H%M%S%f')}{ext}"
    upload.save(os.path.join(uploads_dir, saved_name))
    return f"{subdir}/{saved_name}", filename


def save_logo_upload(upload):
    logo_path, _ = save_uploaded_file(
        upload,
        subdir='uploads',
        prefix='logo',
        allowed_exts={'.png', '.jpg', '.jpeg'},
        error_message='El logo debe ser PNG o JPG.',
    )
    return logo_path


def save_cobro_attachment(upload):
    return save_uploaded_file(
        upload,
        subdir='uploads/cobros',
        prefix='cobro',
        allowed_exts={'.pdf', '.png', '.jpg', '.jpeg'},
        error_message='El comprobante del cobro debe ser PDF, PNG o JPG.',
    )


def save_gasto_attachment(upload):
    return save_uploaded_file(
        upload,
        subdir='uploads/gastos',
        prefix='gasto',
        allowed_exts={'.pdf', '.png', '.jpg', '.jpeg'},
        error_message='El adjunto debe ser PDF, PNG o JPG.',
    )


def save_amort_attachment(upload):
    return save_uploaded_file(
        upload,
        subdir='uploads/amortizaciones',
        prefix='amort',
        allowed_exts={'.pdf', '.png', '.jpg', '.jpeg'},
        error_message='El adjunto debe ser PDF, PNG o JPG.',
    )
