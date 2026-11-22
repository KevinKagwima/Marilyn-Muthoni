from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, Length

class LoginForm(FlaskForm):
  email = EmailField("Email", validators=[DataRequired(message="Email is required"), Email()])
  password = PasswordField("Password", validators=[DataRequired( message="Password is required"), Length(max=120)])
  remember_me = BooleanField("Keep me signed in", default=True)
  submit = SubmitField("Sign In")
