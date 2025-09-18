from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, SubmitField, FloatField,
    IntegerField, TextAreaField, SelectField, FieldList, FormField
)
from wtforms.validators import DataRequired, Email, Length, NumberRange, ValidationError
from .models import Producto

# -----------------------------
# Formulario de login
# -----------------------------
class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Contraseña", validators=[DataRequired()])
    submit = SubmitField("Ingresar")

# -----------------------------
# Formulario de clientes
# -----------------------------
class ClienteForm(FlaskForm):
    nombre = StringField("Nombre", validators=[DataRequired(), Length(max=120)])
    direccion = TextAreaField("Dirección")
    telefono = StringField("Teléfono")
    email = StringField("Email")
    submit = SubmitField("Guardar")

    # Validar teléfono: solo números
    def validate_telefono(self, field):
        if field.data and not field.data.isdigit():
            raise ValidationError("El teléfono solo puede contener números")

    # Validar email: debe contener '@'
    def validate_email(self, field):
        if field.data and "@" not in field.data:
            raise ValidationError("Email inválido, debe contener '@'")

# -----------------------------
# Formulario de productos
# -----------------------------
class ProductoForm(FlaskForm):
    descripcion = StringField("Descripción", validators=[DataRequired(), Length(max=200)])
    precio = FloatField("Precio", validators=[DataRequired(), NumberRange(min=0)])
    stock = IntegerField("Stock", validators=[DataRequired(), NumberRange(min=0)])
    submit = SubmitField("Guardar")

# -----------------------------
# Formulario de detalle de factura
# -----------------------------
class DetalleFacturaForm(FlaskForm):
    id_producto = SelectField("Producto", coerce=int, validators=[DataRequired()])
    cantidad = IntegerField("Cantidad", validators=[DataRequired(), NumberRange(min=1)])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        productos = Producto.query.order_by(Producto.descripcion).all()
        self.id_producto.choices = [(p.id, f"{p.descripcion} (${p.precio})") for p in productos]

# -----------------------------
# Formulario de factura con múltiples detalles
# -----------------------------
class FacturaForm(FlaskForm):
    id_cliente = SelectField("Cliente", coerce=int, validators=[DataRequired()])
    detalles = FieldList(FormField(DetalleFacturaForm), min_entries=1)
    submit = SubmitField("Guardar")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .models import Cliente
        clientes = Cliente.query.order_by(Cliente.nombre).all()
        self.id_cliente.choices = [(c.id, c.nombre) for c in clientes]
