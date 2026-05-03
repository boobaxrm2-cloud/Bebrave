#!/usr/bin/env python3
"""
BeBrave — Certificate Generator
Receives JSON via stdin, writes PDF to stdout (base64) or to a file path.
Usage: python3 gen_certificate.py '<json>'
"""

import sys
import json
import base64
import io
import os
from datetime import datetime

try:
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm, cm
    from reportlab.lib import colors
    from reportlab.lib.colors import HexColor
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
except ImportError:
    sys.stderr.write("reportlab not installed\n")
    sys.exit(1)

# ── Palette ──────────────────────────────────────────────────────────────────
NAVY      = HexColor('#0f1b35')
NAVY2     = HexColor('#1a2d52')
BLUE      = HexColor('#3b6ef5')
BLUE2     = HexColor('#6b96ff')
GOLD      = HexColor('#c9a84c')
GOLD_LT   = HexColor('#e8d5a3')
WHITE     = colors.white
GRAY_L    = HexColor('#f1f5f9')
GRAY      = HexColor('#64748b')

def draw_certificate(data: dict, output_path: str):
    W, H = landscape(A4)   # 841.89 x 595.28 pt

    c = canvas.Canvas(output_path, pagesize=landscape(A4))
    c.setTitle(f"Certificado — {data.get('student_name','')}")

    # ── Background ────────────────────────────────────────────────
    c.setFillColor(WHITE)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    # Navy left bar
    c.setFillColor(NAVY)
    c.rect(0, 0, 38*mm, H, fill=1, stroke=0)

    # Gold top stripe
    c.setFillColor(GOLD)
    c.rect(0, H - 6*mm, W, 6*mm, fill=1, stroke=0)

    # Gold bottom stripe
    c.rect(0, 0, W, 6*mm, fill=1, stroke=0)

    # ── Outer border (double) ─────────────────────────────────────
    c.setStrokeColor(GOLD)
    c.setLineWidth(1.8)
    c.rect(44*mm, 12*mm, W - 50*mm, H - 24*mm, fill=0, stroke=1)
    c.setLineWidth(0.5)
    c.rect(46*mm, 14*mm, W - 54*mm, H - 28*mm, fill=0, stroke=1)

    # ── Brand on left bar ─────────────────────────────────────────
    c.saveState()
    c.translate(19*mm, H/2)
    c.rotate(90)
    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(0, -4, "BeBrave")
    c.setFont("Helvetica", 8)
    c.setFillColor(GOLD_LT)
    c.drawCentredString(0, -16, "English Learning Platform")
    c.restoreState()

    # ── Decorative circles (background) ──────────────────────────
    c.setFillColor(HexColor('#e8eeff'))
    c.circle(W - 30*mm, H - 30*mm, 55*mm, fill=1, stroke=0)
    c.setFillColor(HexColor('#eef2ff'))
    c.circle(W - 20*mm, H + 10*mm, 40*mm, fill=1, stroke=0)

    # ── Header ───────────────────────────────────────────────────
    cx = (W + 38*mm) / 2   # center of content area

    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(cx, H - 28*mm, "CERTIFICADO DE CONCLUSÃO")

    # Divider line with diamonds
    lx1, lx2 = 55*mm, W - 20*mm
    ly = H - 33*mm
    c.setStrokeColor(GOLD)
    c.setLineWidth(1)
    c.line(lx1, ly, lx2, ly)
    # diamond
    for dx in [cx - 60, cx, cx + 60]:
        _diamond(c, dx, ly, 3, GOLD)

    # ── Main title ────────────────────────────────────────────────
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 32)
    module = data.get('module', 'Módulo de Inglês')
    c.drawCentredString(cx, H - 52*mm, module)

    # ── Subtitle / body text ──────────────────────────────────────
    c.setFont("Helvetica", 10)
    c.setFillColor(GRAY)
    c.drawCentredString(cx, H - 62*mm, "Certificamos que")

    # Student name
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 26)
    student = data.get('student_name', '')
    c.drawCentredString(cx, H - 78*mm, student)

    # Underline for name
    name_w = c.stringWidth(student, "Helvetica-Bold", 26)
    c.setStrokeColor(GOLD)
    c.setLineWidth(1)
    c.line(cx - name_w/2, H - 80*mm, cx + name_w/2, H - 80*mm)

    # Description
    c.setFont("Helvetica", 10)
    c.setFillColor(GRAY)
    level = data.get('level', '')
    hours = data.get('hours', '')
    period = data.get('period', '')
    teacher = data.get('teacher_name', '')

    line1 = f"concluiu com êxito o módulo {module},"
    line2 = f"atingindo o nível {level} de proficiência em língua inglesa"
    line3 = f"com carga horária de {hours} horas, no período de {period}."
    line4 = f"Sob orientação do(a) professor(a): {teacher}"

    for i, line in enumerate([line1, line2, line3, line4]):
        c.drawCentredString(cx, H - 91*mm - i*7*mm, line)

    # ── Signatures area ───────────────────────────────────────────
    sig_y_base = 30*mm
    sig_y_line = sig_y_base + 12*mm

    sig_teacher_cx = cx - 60*mm
    sig_student_cx = cx + 60*mm

    for scx, label, sig_key in [
        (sig_teacher_cx, f"Prof(a). {teacher}", 'teacher_signature'),
        (sig_student_cx, student,                'student_signature'),
    ]:
        # Draw signature image if provided
        sig_b64 = data.get(sig_key, '')
        if sig_b64 and len(sig_b64) > 50:
            try:
                sig_bytes = base64.b64decode(sig_b64.split(',')[-1])
                sig_buf = io.BytesIO(sig_bytes)
                sig_img = ImageReader(sig_buf)
                iw, ih = 70*mm, 18*mm
                c.drawImage(sig_img, scx - iw/2, sig_y_line - ih/2 + 3*mm,
                            width=iw, height=ih, mask='auto')
            except Exception as e:
                sys.stderr.write(f"Sig error: {e}\n")

        # Signature line
        c.setStrokeColor(NAVY2)
        c.setLineWidth(0.8)
        c.line(scx - 45*mm, sig_y_line, scx + 45*mm, sig_y_line)

        # Label below line
        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(NAVY)
        c.drawCentredString(scx, sig_y_line - 5*mm, label)
        c.setFont("Helvetica", 8)
        c.setFillColor(GRAY)
        role = "Professor(a)" if sig_key == 'teacher_signature' else "Aluno(a)"
        c.drawCentredString(scx, sig_y_line - 10*mm, role)

    # ── Date & location ───────────────────────────────────────────
    issued = data.get('issued_date', datetime.now().strftime('%d/%m/%Y'))
    location = data.get('location', 'Brasil')
    c.setFont("Helvetica", 8)
    c.setFillColor(GRAY)
    c.drawCentredString(cx, sig_y_base - 2*mm, f"{location}, {issued}")

    # ── Cert ID watermark ─────────────────────────────────────────
    cert_id = data.get('cert_id', '')
    if cert_id:
        c.saveState()
        c.setFont("Helvetica", 6)
        c.setFillColor(HexColor('#94a3b8'))
        c.drawRightString(W - 16*mm, 9*mm, f"ID: {cert_id}")
        c.restoreState()

    c.save()


def _diamond(c, x, y, size, color):
    p = c.beginPath()
    p.moveTo(x, y + size)
    p.lineTo(x + size, y)
    p.lineTo(x, y - size)
    p.lineTo(x - size, y)
    p.close()
    c.setFillColor(color)
    c.drawPath(p, fill=1, stroke=0)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.stderr.write("Usage: python3 gen_certificate.py '<json>' [output.pdf]\n")
        sys.exit(1)

    try:
        data = json.loads(sys.argv[1])
    except json.JSONDecodeError as e:
        sys.stderr.write(f"JSON error: {e}\n")
        sys.exit(1)

    if len(sys.argv) >= 3:
        out_path = sys.argv[2]
        draw_certificate(data, out_path)
        print(out_path)
    else:
        # Write to temp buffer and output base64
        buf = io.BytesIO()
        draw_certificate(data, buf)
        buf.seek(0)
        print(base64.b64encode(buf.read()).decode())
