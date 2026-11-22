from app import create_app
from Models.base_model import db
from Models.user import *
from Models.product import *
from Models.order import *
from Models.product import *
from Models.book import *
from Models.payment import *
from config import Config
from flask_bcrypt import Bcrypt

app = create_app()
app.config.from_object(Config)
bcrypt = Bcrypt()

def add_tables():
  db.create_all()
  print("Tables Created")

def drop_tables():
  db.drop_all()
  print("Tables Dropped")

def add_admin():
  admin = User(
    name = "Marilyn Kamuru",
    email = "hello@marilynkamuru.com",
    password = bcrypt.generate_password_hash("kamuru@admin#$").decode("utf-8"),
    is_admin = True
  )
  db.session.add(admin)
  db.session.commit()
  print(f"Admin: {admin.name} added")

if __name__ == '__main__':
  with app.app_context():
    # drop_tables()
    add_tables()
    add_admin()
