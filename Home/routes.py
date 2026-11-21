from flask import Blueprint, render_template, request, flash, redirect, url_for, session, make_response
from flask_caching import CachedResponse

home = Blueprint("home", __name__)

@home.route("/")
@home.route("/home")
def index():
  return CachedResponse(
    response = make_response(render_template("Home/index.html")),
    timeout=600
  )

@home.route("/unconstitutional")
def unconstitutional():
  return CachedResponse(
    response = make_response(render_template("Home/book.html")),
    timeout=600
  )
