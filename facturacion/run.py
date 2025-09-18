from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    # Crear usuario admin por defecto si no existe
    if not User.query.filter_by(email="admin@example.com").first():
        u = User(name="Administrador", email="admin@example.com",
                password_hash=generate_password_hash("admin123"), role="admin")
        db.session.add(u)
        db.session.commit()
        print("Usuario admin creado: admin@example.com / admin123")

if __name__ == "__main__":
    app.run(debug=True)
