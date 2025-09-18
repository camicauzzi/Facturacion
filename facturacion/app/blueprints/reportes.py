from datetime import datetime
from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import func  # 👈 IMPORTANTE para hacer SUM en SQL
from app.models import Cliente, Factura, DetalleFactura, Producto
from app import db

bp = Blueprint("reportes", __name__, template_folder="../templates")

@bp.route("/por-cliente")
@login_required
def por_cliente():
    cliente_id = request.args.get("cliente_id", type=int)
    clientes = Cliente.query.order_by(Cliente.nombre).all()
    facturas = []
    total = 0.0
    if cliente_id:
        facturas = Factura.query.filter_by(id_cliente=cliente_id).order_by(Factura.fecha.desc()).all()
        total = sum(f.total for f in facturas)
    return render_template("reportes/por_cliente.html", clientes=clientes, facturas=facturas, cliente_id=cliente_id, total=total)

@bp.route("/ventas")
@login_required
def ventas():
    desde = request.args.get("desde")
    hasta = request.args.get("hasta")
    facturas = []
    total = 0.0
    if desde and hasta:
        d1 = datetime.fromisoformat(desde)
        d2 = datetime.fromisoformat(hasta + " 23:59:59")
        facturas = Factura.query.filter(Factura.fecha.between(d1, d2)).order_by(Factura.fecha.desc()).all()
        total = sum(f.total for f in facturas)
    return render_template("reportes/ventas.html", facturas=facturas, desde=desde, hasta=hasta, total=total)

# 🔥 NUEVO: Gráfico de ventas por producto (tipo torta)
@bp.route("/ventas-por-producto")
@login_required
def ventas_por_producto():
    from app.models import DetalleFactura, Producto
    detalles = db.session.query(
        Producto.descripcion,
        db.func.sum(DetalleFactura.subtotal)
    ).join(Producto, Producto.id == DetalleFactura.id_producto) \
    .group_by(Producto.descripcion).all()

    # Separo en listas para el gráfico
    labels = [d[0] for d in detalles]
    values = [float(d[1]) for d in detalles]

    #  Zipeo en Python y mando al template
    datos = list(zip(labels, values))

    return render_template("reportes/ventas_productos.html", datos=datos, labels=labels, values=values)

