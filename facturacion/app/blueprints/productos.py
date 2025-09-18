from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from app.models import Producto
from app.forms import ProductoForm
from sqlalchemy.exc import IntegrityError
from app import db

bp = Blueprint("productos", __name__, template_folder="../templates")

@bp.route("/")
@login_required
def listar():
    q = request.args.get("q", "")
    if q:
        productos = Producto.query.filter(Producto.descripcion.ilike(f"%{q}%")).all()
    else:
        productos = Producto.query.order_by(Producto.descripcion).all()
    return render_template("productos/listar.html", productos=productos, q=q)

@bp.route("/nuevo", methods=["GET", "POST"])
@login_required
def nuevo():
    form = ProductoForm()
    if form.validate_on_submit():
        p = Producto(
            descripcion=form.descripcion.data,
            precio=float(form.precio.data),
            stock=form.stock.data
        )
        db.session.add(p)
        db.session.commit()
        flash("Producto creado", "success")
        return redirect(url_for("productos.listar"))
    return render_template("productos/form.html", form=form, titulo="Nuevo Producto")

@bp.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
def editar(id):
    p = Producto.query.get_or_404(id)
    form = ProductoForm(obj=p)
    if form.validate_on_submit():
        p.descripcion = form.descripcion.data
        p.precio = float(form.precio.data)
        p.stock = form.stock.data
        db.session.commit()
        flash("Producto actualizado", "success")
        return redirect(url_for("productos.listar"))
    return render_template("productos/form.html", form=form, titulo="Editar Producto")

@bp.route("/<int:id>/eliminar", methods=["POST"])
@login_required
def eliminar(id):
    p = Producto.query.get_or_404(id)
    try:
        db.session.delete(p)
        db.session.commit()
        flash("Producto eliminado", "success")
    except IntegrityError:
        db.session.rollback()
        flash("No se puede eliminar el producto porque está usado en alguna factura", "danger")
    return redirect(url_for("productos.listar"))
