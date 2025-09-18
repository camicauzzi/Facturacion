from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    __tablename__ = "usuarios"
    id = db.Column("id_usuario", db.Integer, primary_key=True)
    name = db.Column("nombre", db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column("rol", db.String(50), default="user")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Cliente(db.Model):
    __tablename__ = "clientes"
    id = db.Column("id_cliente", db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    direccion = db.Column(db.String(200))
    telefono = db.Column(db.String(50))
    email = db.Column(db.String(120))

    facturas = db.relationship("Factura", backref="cliente", lazy=True)


class Producto(db.Model):
    __tablename__ = "productos"
    id = db.Column("id_producto", db.Integer, primary_key=True)
    descripcion = db.Column(db.String(200), nullable=False)
    precio = db.Column(db.Float, nullable=False, default=0.0)
    stock = db.Column(db.Integer, nullable=False, default=0)


class Factura(db.Model):
    __tablename__ = "facturas"
    id = db.Column("id_factura", db.Integer, primary_key=True)
    id_cliente = db.Column(db.Integer, db.ForeignKey("clientes.id_cliente"), nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    total = db.Column(db.Float, default=0.0)

    # Relación con detalles
    detalles = db.relationship(
        "DetalleFactura",
        backref="factura",
        cascade="all, delete-orphan",
        lazy=True
    )


class DetalleFactura(db.Model):
    __tablename__ = "detalle_factura"
    id = db.Column("id_detalle", db.Integer, primary_key=True)
    id_factura = db.Column(db.Integer, db.ForeignKey("facturas.id_factura"), nullable=False)
    id_producto = db.Column(db.Integer, db.ForeignKey("productos.id_producto"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False, default=1)
    precio_unitario = db.Column(db.Float, nullable=False, default=0.0)
    subtotal = db.Column(db.Float, nullable=False, default=0.0)

    # RELACIÓN AGREGADA para poder usar d.producto.descripcion en las vistas y en el PDF
    producto = db.relationship("Producto", backref="detalles")

class Gasto(db.Model):
    __tablename__ = "gastos"
    id = db.Column("id_gasto", db.Integer, primary_key=True)
    descripcion = db.Column(db.String(200), nullable=False)
    monto = db.Column(db.Float, nullable=False, default=0.0)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
