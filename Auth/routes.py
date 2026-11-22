from flask import Blueprint, render_template, flash, redirect, url_for, request, make_response
from flask_login import login_user, login_required, fresh_login_required, logout_user
from flask_caching import CachedResponse
from Shop.routes import cache
from .form import LoginForm
from Models.user import User

auth = Blueprint("auth", __name__, url_prefix="/auth")

@auth.route("/login", methods=["POST", "GET"])
def login():
  form = LoginForm()

  if form.validate_on_submit():
    cache.clear()
    try:
      admin = User.query.filter_by(email=form.email.data).first()
      if not admin:
        flash("No admin with that email address", "danger")
        return redirect(url_for("auth.login"))
      if admin and admin.is_admin != True:
        flash("User not an admin", "danger")
        return redirect(url_for("auth.login"))
      elif admin and admin.check_password(password=form.password.data):
        login_user(admin, remember=True)
        flash("Login successfull", "success")
        return redirect(url_for("admin.dashboard"))
      else:
        flash("Invalid credentials", "danger")
        return redirect(url_for("auth.login"))

    except Exception as e:
      flash(f"{str(e)}", "danger")
      print(f"{str(e)}")
      return redirect(url_for("auth.login"))

  if form.errors != {}:
    for err_msg in form.errors.values():
      flash(f"{err_msg}", "danger")
      return redirect(url_for("auth.login"))

  return CachedResponse(
    response = make_response(render_template("Auth/login.html", form=form)), 
    timeout=600  
  )

@auth.route("/logout")
@login_required
@fresh_login_required
def logout():
  try:
    cache.clear()
    logout_user()
    flash("Logout successful", "success")
    return redirect(url_for("auth.login"))
  except Exception as e:
    flash(f"{str(e)}", "danger")
    return redirect(request.referrer)
