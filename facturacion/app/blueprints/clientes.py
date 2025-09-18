from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from app.models import Cliente
from app.forms import ClienteForm
from app import db
from flask import Response
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io

bp = Blueprint("clientes", __name__, template_folder="../templates")

@bp.route("/")
@login_required
def listar():
    q = request.args.get("q", "")
    if q:
        lista = Cliente.query.filter(Cliente.nombre.ilike(f"%{q}%")).all()
    else:
        lista = Cliente.query.order_by(Cliente.nombre).all()
    return render_template("clientes/listar.html", clientes=lista, q=q)


@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
def nuevo():
    form = ClienteForm()
    if form.validate_on_submit():
        data = {k: v for k, v in form.data.items() if k not in ['csrf_token', 'submit']}

        # Verificar si existe un cliente con todos los mismos datos
        existe = Cliente.query.filter_by(
            nombre=data["nombre"],
            direccion=data.get("direccion"),
            telefono=data.get("telefono"),
            email=data.get("email")
        ).first()

        if existe:
            flash("El cliente ya existe con los mismos datos.", "danger")
            # Marcar todos los campos como inválidos
            form.nombre.errors.append("Nombre duplicado")
            form.direccion.errors.append("Dirección duplicada")
            form.telefono.errors.append("Teléfono duplicado")
            form.email.errors.append("Email duplicado")
            return render_template("clientes/form.html", form=form, titulo="Nuevo Cliente")

        c = Cliente(**data)
        db.session.add(c)
        db.session.commit()
        flash("Cliente creado", "success")
        return redirect(url_for("clientes.listar"))
    return render_template("clientes/form.html", form=form, titulo="Nuevo Cliente")


@bp.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
def editar(id):
    c = Cliente.query.get_or_404(id)
    form = ClienteForm(obj=c)
    if form.validate_on_submit():
        data = {k: v for k, v in form.data.items() if k not in ['csrf_token', 'submit']}

        # Verificar si existe otro cliente con los mismos datos
        existe = Cliente.query.filter(
            Cliente.id != id,
            Cliente.nombre == data["nombre"],
            Cliente.direccion == data.get("direccion"),
            Cliente.telefono == data.get("telefono"),
            Cliente.email == data.get("email")
        ).first()

        if existe:
            flash("Ya existe otro cliente con los mismos datos.", "danger")
            # Marcar campos duplicados
            form.nombre.errors.append("Nombre duplicado")
            form.direccion.errors.append("Dirección duplicada")
            form.telefono.errors.append("Teléfono duplicado")
            form.email.errors.append("Email duplicado")
            return render_template("clientes/form.html", form=form, titulo="Editar Cliente")

        form.populate_obj(c)
        db.session.commit()
        flash("Cliente actualizado", "success")
        return redirect(url_for("clientes.listar"))
    return render_template("clientes/form.html", form=form, titulo="Editar Cliente")


@bp.route("/<int:id>/eliminar", methods=["POST"])
@login_required
def eliminar(id):
    c = Cliente.query.get_or_404(id)
    db.session.delete(c)
    db.session.commit()
    flash("Cliente eliminado", "success")
    return redirect(url_for("clientes.listar"))

@bp.route("/validar_duplicado", methods=["POST"])
@login_required
def validar_duplicado():
    data = request.get_json()
    cliente = Cliente.query.filter_by(
        nombre=data["nombre"],
        direccion=data["direccion"],
        telefono=data["telefono"],
        email=data["email"]
    ).first()
    return {"existe": bool(cliente)}

@bp.route("/imprimir")
@login_required
def clientes_pdf():
    clientes = Cliente.query.order_by(Cliente.nombre).all()

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    p.setFont("Helvetica-Bold", 16)
    p.drawString(200, 750, "LISTADO DE CLIENTES")

    y = 720
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, "Nombre")
    p.drawString(200, y, "Dirección")
    p.drawString(400, y, "Teléfono")
    p.drawString(500, y, "Email")
    y -= 20
    p.setFont("Helvetica", 10)

    for c in clientes:
        p.drawString(50, y, c.nombre)
        p.drawString(200, y, c.direccion or "-")
        p.drawString(400, y, c.telefono or "-")
        p.drawString(500, y, c.email or "-")
        y -= 15
        if y < 50:  # salto de página si no hay espacio
            p.showPage()
            y = 750
            p.setFont("Helvetica-Bold", 12)
            p.drawString(50, y, "Nombre")
            p.drawString(200, y, "Dirección")
            p.drawString(400, y, "Teléfono")
            p.drawString(500, y, "Email")
            y -= 20
            p.setFont("Helvetica", 10)

    p.showPage()
    p.save()
    buffer.seek(0)

    return Response(buffer, mimetype='application/pdf',
                    headers={"Content-Disposition": "inline; filename=clientes.pdf"})