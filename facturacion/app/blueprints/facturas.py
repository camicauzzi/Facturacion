from flask import Blueprint, render_template, redirect, url_for, flash, request, Response  # Agrego Response para PDF
from flask_login import login_required
from app.models import Factura, DetalleFactura, Cliente, Producto
from app.forms import FacturaForm
from app import db

#  NUEVO: import para generar PDF
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io

bp = Blueprint("facturas", __name__, template_folder="../templates/facturas")

@bp.route("/")
@login_required
def listar():
    facturas = Factura.query.order_by(Factura.fecha.desc()).all()
    return render_template("facturas/listar.html", facturas=facturas)

@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
def nuevo():
    titulo = "Nueva Factura"
    form = FacturaForm()
    # Cargar clientes
    form.id_cliente.choices = [(c.id, c.nombre) for c in Cliente.query.order_by(Cliente.nombre).all()]
    # Cargar productos en cada detalle
    productos = [(p.id, f"{p.descripcion} - ${p.precio}") for p in Producto.query.order_by(Producto.descripcion).all()]
    for detalle in form.detalles:
        detalle.id_producto.choices = productos

    if form.validate_on_submit():
        if len(form.detalles.entries) == 0:
            flash("Debe agregar al menos un producto", "danger")
            return render_template("facturas/form.html", form=form, titulo=titulo)

        factura = Factura(id_cliente=form.id_cliente.data)
        total = 0
        for detalle_form in form.detalles.entries:
            if detalle_form.id_producto.data:
                producto = Producto.query.get(detalle_form.id_producto.data)
                cantidad = detalle_form.cantidad.data
                # Validar stock
                if cantidad > producto.stock:
                    flash(f"No hay suficiente stock de {producto.descripcion} (Disponible: {producto.stock})", "danger")
                    return render_template("facturas/form.html", form=form, titulo=titulo)

                subtotal = producto.precio * cantidad
                total += subtotal

                detalle = DetalleFactura(
                    id_producto=producto.id,
                    cantidad=cantidad,
                    precio_unitario=producto.precio,
                    subtotal=subtotal
                )
                factura.detalles.append(detalle)

                # Restar stock
                producto.stock -= cantidad

        factura.total = total
        db.session.add(factura)
        db.session.commit()
        flash("Factura creada", "success")
        return redirect(url_for("facturas.listar"))

    return render_template("facturas/form.html", form=form, titulo=titulo)

@bp.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
def editar(id):
    factura = Factura.query.get_or_404(id)
    titulo = "Editar Factura"
    form = FacturaForm(obj=factura)
    form.id_cliente.choices = [(c.id, c.nombre) for c in Cliente.query.order_by(Cliente.nombre).all()]
    productos = [(p.id, f"{p.descripcion} - ${p.precio}") for p in Producto.query.order_by(Producto.descripcion).all()]

    # Poblar FieldList con datos existentes
    for detalle_form, detalle_model in zip(form.detalles, factura.detalles):
        detalle_form.id_producto.choices = productos
        detalle_form.id_producto.data = detalle_model.id_producto
        detalle_form.cantidad.data = detalle_model.cantidad

    if form.validate_on_submit():
        if len(form.detalles.entries) == 0:
            flash("Debe agregar al menos un producto", "danger")
            return render_template("facturas/form.html", form=form, titulo=titulo)

        # Antes de limpiar detalles, devolver stock de los productos actuales
        for detalle_model in factura.detalles:
            producto = Producto.query.get(detalle_model.id_producto)
            producto.stock += detalle_model.cantidad

        factura.id_cliente = form.id_cliente.data
        factura.detalles.clear()
        total = 0
        for detalle_form in form.detalles.entries:
            if detalle_form.id_producto.data:
                producto = Producto.query.get(detalle_form.id_producto.data)
                cantidad = detalle_form.cantidad.data
                # Validar stock
                if cantidad > producto.stock:
                    flash(f"No hay suficiente stock de {producto.descripcion} (Disponible: {producto.stock})", "danger")
                    return render_template("facturas/form.html", form=form, titulo=titulo)

                subtotal = producto.precio * cantidad
                total += subtotal

                detalle = DetalleFactura(
                    id_producto=producto.id,
                    cantidad=cantidad,
                    precio_unitario=producto.precio,
                    subtotal=subtotal
                )
                factura.detalles.append(detalle)

                # Restar stock
                producto.stock -= cantidad

        factura.total = total
        db.session.commit()
        flash("Factura actualizada", "success")
        return redirect(url_for("facturas.listar"))

    return render_template("facturas/form.html", form=form, titulo=titulo)

@bp.route("/<int:id>/eliminar", methods=["POST"])
@login_required
def eliminar(id):
    factura = Factura.query.get_or_404(id)
    # Devolver stock antes de eliminar
    for detalle_model in factura.detalles:
        producto = Producto.query.get(detalle_model.id_producto)
        producto.stock += detalle_model.cantidad

    db.session.delete(factura)
    db.session.commit()
    flash("Factura eliminada", "success")
    return redirect(url_for("facturas.listar"))

@bp.route("/<int:id>/pdf")
@login_required
def factura_pdf(id):
    factura = Factura.query.get_or_404(id)
    cliente = factura.cliente
    detalles = factura.detalles

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # --- ENCABEZADO ---
    p.setFont("Helvetica-Bold", 26)
    p.drawString(50, height - 50, "FACTURA")

    p.setFont("Helvetica", 10)
    p.setFillColorRGB(0.3, 0.3, 0.3)
    p.drawRightString(width - 50, height - 40, "Erausquina S.A.")
    p.drawRightString(width - 50, height - 55, "1234 AVENIDA 56")
    p.drawRightString(width - 50, height - 70, "FL, USA, 92003")
    p.drawRightString(width - 50, height - 85, "(850)-333-3333")
    p.setFillColorRGB(0, 0, 0)

    # --- INFO FACTURA ---
    p.setFont("Helvetica", 12)
    p.drawString(50, height - 110, f"FECHA: {factura.fecha.strftime('%d/%m/%Y')}")
    p.drawRightString(width - 50, height - 110, f"N° ORDEN: {factura.id}")

    # --- DATOS DEL CLIENTE ---
    y_cliente = height - 140
    p.setFont("Helvetica-Bold", 10)
    p.drawString(50, y_cliente, "NOMBRE")
    p.drawString(50, y_cliente - 15, "DIRECCIÓN")
    p.drawString(50, y_cliente - 30, "TELÉFONO")
    p.drawString(50, y_cliente - 45, "Email")

    p.setFont("Helvetica", 10)
    p.drawString(150, y_cliente, cliente.nombre)
    p.drawString(150, y_cliente - 15, cliente.direccion or "-")
    p.drawString(150, y_cliente - 30, cliente.telefono or "-")
    p.drawString(150, y_cliente - 45, cliente.email or "-")

    # --- TABLA DE PRODUCTOS ---
    y_tabla = y_cliente - 80
    p.setFont("Helvetica-Bold", 12)
    p.setFillColorRGB(0.95, 0.85, 0.6)  # Color de fondo del header
    p.rect(50, y_tabla, width - 100, 20, fill=True, stroke=False)
    p.setFillColorRGB(0, 0, 0)
    p.drawString(60, y_tabla + 5, "DESCRIPCIÓN")
    p.drawString(300, y_tabla + 5, "CANTIDAD")
    p.drawString(400, y_tabla + 5, "PRECIO")
    y_tabla -= 20

    p.setFont("Helvetica", 10)
    for d in detalles:
        p.drawString(60, y_tabla, d.producto.descripcion)
        p.drawString(300, y_tabla, str(d.cantidad))
        p.drawString(400, y_tabla, f"${d.subtotal:.2f}")
        y_tabla -= 20

    # --- TOTAL ---
    p.setFont("Helvetica-Bold", 12)
    p.setFillColorRGB(0.95, 0.85, 0.6)
    p.rect(width - 200, y_tabla - 20, 150, 20, fill=True, stroke=False)
    p.setFillColorRGB(0, 0, 0)
    p.drawRightString(width - 60, y_tabla - 5, f"TOTAL: ${factura.total:.2f}")

    # --- NOTAS ---
    p.setFont("Helvetica", 9)
    p.setFillColorRGB(0.95, 0.85, 0.6)
    p.rect(50, 80, width - 100, 40, fill=True, stroke=False)
    p.setFillColorRGB(0, 0, 0)
    p.drawString(55, 100, "NOTAS: Gracias por su compra.")

    # --- PIE DE PÁGINA ---
    p.setFont("Helvetica-Oblique", 9)
    p.drawCentredString(width / 2, 50, "¡GRACIAS POR ELEGIRNOS!")

    p.showPage()
    p.save()
    buffer.seek(0)

    return Response(buffer, mimetype='application/pdf',
                    headers={"Content-Disposition": f"inline; filename=factura_{factura.id}.pdf"})

@bp.route("/<int:id>/imprimir")
@login_required
def imprimir_factura(id):
    """Página que abre el PDF en un iframe y ejecuta la impresión automática"""
    return render_template("facturas/imprimir.html", id=id)


