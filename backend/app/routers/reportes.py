import io
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import openpyxl
from openpyxl.styles import Font

from app.core.config import get_db
from app.core.security import get_current_user
from app.models.models import Analisis, Usuario

router = APIRouter(prefix="/reportes", tags=["Reportes"])


def _get_analisis_or_404(db: Session, analisis_id: int) -> Analisis:
    analisis = db.query(Analisis).filter(Analisis.id == analisis_id).first()
    if not analisis:
        raise HTTPException(status_code=404, detail="Análisis no encontrado")
    return analisis


@router.get("/{analisis_id}/pdf")
def reporte_pdf(analisis_id: int, db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    analisis = _get_analisis_or_404(db, analisis_id)
    r = analisis.resultado

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Informe Técnico - Análisis PTAR", styles["Title"]))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"ID Análisis: {analisis.id}", styles["Normal"]))
    elements.append(Paragraph(f"Fecha: {analisis.fecha_hora}", styles["Normal"]))
    elements.append(Paragraph(f"Usuario: {analisis.usuario.nombre}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Valores y Clasificación", styles["Heading2"]))
    data = [["Variable", "Valor", "Nivel", "Peso"]]
    for v in analisis.valores:
        data.append([v.variable.codigo, str(v.valor_ingresado), v.rango.nivel, str(v.peso)])
    t = Table(data, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Resultado del Tratamiento", styles["Heading2"]))
    resultado_data = [
        ["Coagulante", r.coagulante.nombre if r.coagulante else "—"],
        ["Floculante", r.floculante.nombre if r.floculante else "—"],
        ["Oxidante", r.oxidante.nombre if r.oxidante else "—"],
        ["Requiere ajuste pH", "Sí" if r.requiere_ajuste_ph else "No"],
        ["Producto ajuste pH", r.regulador_ph.nombre if r.regulador_ph else "—"],
        ["Nivel de confianza", r.nivel_confianza],
        ["pH dominante", "Sí" if r.ph_dominante else "No"],
    ]
    t2 = Table(resultado_data, hAlign="LEFT")
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e5e7eb")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(t2)
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Justificación Técnica", styles["Heading2"]))
    elements.append(Paragraph(r.justificacion, styles["Normal"]))

    doc.build(elements)
    buffer.seek(0)
    return StreamingResponse(
        buffer, media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=analisis_{analisis_id}.pdf"}
    )


@router.get("/{analisis_id}/excel")
def reporte_excel(analisis_id: int, db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    analisis = _get_analisis_or_404(db, analisis_id)
    r = analisis.resultado

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Análisis"

    bold = Font(bold=True)
    ws.append(["Informe Técnico - Análisis PTAR"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append(["ID Análisis", analisis.id])
    ws.append(["Fecha", str(analisis.fecha_hora)])
    ws.append(["Usuario", analisis.usuario.nombre])
    ws.append([])

    ws.append(["Variable", "Valor", "Nivel", "Peso"])
    for cell in ws[ws.max_row]:
        cell.font = bold
    for v in analisis.valores:
        ws.append([v.variable.codigo, float(v.valor_ingresado), v.rango.nivel, v.peso])

    ws.append([])
    ws.append(["Resultado", ""])
    ws["A" + str(ws.max_row)].font = bold
    ws.append(["Coagulante", r.coagulante.nombre if r.coagulante else "—"])
    ws.append(["Floculante", r.floculante.nombre if r.floculante else "—"])
    ws.append(["Oxidante", r.oxidante.nombre if r.oxidante else "—"])
    ws.append(["Requiere ajuste pH", "Sí" if r.requiere_ajuste_ph else "No"])
    ws.append(["Producto ajuste pH", r.regulador_ph.nombre if r.regulador_ph else "—"])
    ws.append(["Nivel de confianza", r.nivel_confianza])
    ws.append([])
    ws.append(["Justificación", r.justificacion])

    for col in ws.columns:
        max_len = max((len(str(c.value)) for c in col if c.value is not None), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 80)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return StreamingResponse(
        buffer, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=analisis_{analisis_id}.xlsx"}
    )
