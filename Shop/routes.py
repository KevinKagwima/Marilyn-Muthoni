from flask import Blueprint, render_template, request, flash, redirect, url_for, session, make_response
from Models.base_model import db
from Models.book import Book
from Models.product import Product
from Models.order import Cart, CartItem, Order
from Models.payment import Payment
from .form import CheckoutForm, PaymentForm
from flask_caching import Cache, CachedResponse
from flask_redis import FlaskRedis
from Utils.email import customer_payment_email, new_order_email_admin

shop = Blueprint("shop", __name__)
cache = Cache()
redis_client = FlaskRedis()

@shop.route("/shop")
def catalogue():
  cart_id = session.get("cart_id")
  if cart_id:
    cart = Cart.query.filter_by(id=cart_id, status="active").first()
    
    context = {
      "books": Book.query.all(),
      "merchandise" : Product.query.all(),
      "cart": cart
    }
  else:
    context = {
      "books": Book.query.all(),
      "merchandise" : Product.query.all(),
    }

  return CachedResponse(
    response = make_response(render_template("Shop/shop.html", **context)), 
    timeout=600
  )

@shop.route("/<string:item_slug>/add-to-cart")
def add_to_cart(item_slug):
  cache.clear()
  try:
    item = Book.query.filter_by(slug=item_slug).first() or Product.query.filter_by(slug=item_slug).first()
    
    if not item:
      flash("item not found", category="danger")
      return redirect(url_for('shop.catalogue'))

    existing_cart = Cart.query.filter_by(status="active", id=session.get("cart_id")).first()

    if not existing_cart:
      new_cart = Cart()
      db.session.add(new_cart)
      db.session.commit()
      session["cart_id"] = new_cart.id

      update_cart_items(new_cart.id, item.id, item.category)
    else:
      update_cart_items(existing_cart.id, item.id, item.category)

    flash("Item added to cart", "success")
    return redirect(url_for("shop.catalogue"))
  except:
    flash("An error occurred", "warning")
    return redirect(url_for('shop.catalogue'))

def update_cart_items(cart_id, item_id, item_category):
  cache.clear()
  if item_category == "Book":
    item = Book.query.get(item_id)
    existing_cart_item = CartItem.query.filter_by(product_name=item.title, cart_id=cart_id).first()

  if item_category == "Merch":
    item = Product.query.get(item_id)
    existing_cart_item = CartItem.query.filter_by(product_name=item.name, cart_id=cart_id).first()

  if not existing_cart_item:
    new_cart_item = CartItem(
      cart_id = cart_id,
      quantity = 1,
      unit_price = item.price,
    )
    db.session.add(new_cart_item)

    if item.category == "Merch":
      new_cart_item.product_id = item.id
      new_cart_item.product_name = item.name
      item.stock = item.stock - 1
      db.session.commit()
    elif item.category == "Book":
      new_cart_item.book_id = item.id
      new_cart_item.product_name = item.title
      item.stock = item.stock - 1
      db.session.commit()
    else:
      flash("Could not add item to cart", "warning")

  else:
    existing_cart_item.quantity = existing_cart_item.quantity + 1

    existing_cart_item.unit_price = item.price * existing_cart_item.quantity
    item.stock = item.stock - 1
    db.session.commit()

  update_cart_total(cart_id)

def update_cart_total(cart_id):
  cache.clear()
  cart = Cart.query.get(cart_id)
  if cart:
    cart_items = CartItem.query.filter_by(cart_id=cart.id).all()
    if cart_items:
      cart_items_total = [(cart_item.unit_price) for cart_item in cart_items]
      cart.total = sum(cart_items_total)

    db.session.commit()

@shop.route("/cart")
def cart():
  cart_id = session.get("cart_id")
  cart = Cart.query.filter_by(id=cart_id, status="active").first()
  if not cart:
    flash("Cart not found", "Danger")
    return redirect(url_for('shop.catalogue'))

  context = {
    "items": CartItem.query.filter_by(cart_id=cart.id).all(),
    "cart": cart
  }

  return CachedResponse(
    response = make_response(render_template("Shop/cart.html", **context)),
    timeout=600
  )

@shop.route("/add-quantity/<int:cart_item_id>")
def add_quantity(cart_item_id):
  cache.clear()
  try:
    cart_item = CartItem.query.filter_by(unique_id=cart_item_id).first()

    if not cart_item:
      flash("Could not update quantity. Product not found", category="danger")
      return redirect(url_for('shop.cart'))
    
    cart = Cart.query.filter_by(id=cart_item.cart_id).first()

    item = Product.query.filter_by(id=cart_item.product_id).first() or Book.query.filter_by(id=cart_item.book_id).first()

    if item:
      if cart_item.quantity <= item.stock:
        cart_item.quantity = cart_item.quantity + 1
        cart_item.unit_price = item.price * cart_item.quantity
        db.session.commit()
        update_cart_total(cart.id)
        flash("Cart updated successfully", category="success")

    return redirect(url_for('shop.cart'))

  except Exception as e:
    flash(f"{repr(e)}")
    return redirect(url_for('shop.cart'))

@shop.route("/remove-quantity/<int:cart_item_id>")
def remove_quantity(cart_item_id):
  cache.clear()
  try:
    cart_item = CartItem.query.filter_by(unique_id=cart_item_id).first()

    if not cart_item:
      flash("Could not update quantity. Product not found", category="danger")
      return redirect(url_for('shop.cart'))

    elif cart_item.quantity == 1 or cart_item.quantity < 1 :
      flash("Product at lowest quantity", category="info")
      return redirect(url_for('shop.cart'))
    
    cart = Cart.query.filter_by(id=cart_item.cart_id).first()

    item = Product.query.filter_by(id=cart_item.product_id).first() or Book.query.filter_by(id=cart_item.book_id).first()

    if item:
      if cart_item.quantity <= item.stock:
        cart_item.quantity = cart_item.quantity - 1
        cart_item.unit_price = item.price * cart_item.quantity
        db.session.commit()
        update_cart_total(cart.id)
        flash("Cart updated successfully", category="success")

    return redirect(url_for('shop.cart'))

  except Exception as e:
    flash(f"{repr(e)}")
    return redirect(url_for('shop.cart'))

@shop.route("/clear-cart/<int:cart_id>")
def clear_cart(cart_id):
  cache.clear()
  try:
    cart = Cart.query.filter_by(unique_id=cart_id).first()

    if not cart:
      flash("Cart not found", "danger")
      return redirect(url_for('shop.catalogue'))
    
    order = Order.query.filter_by(cart_id=cart.id).first()

    if order:
      order.status = "Closed"
      db.session.commit()

    cart_items = CartItem.query.filter_by(cart_id=cart.id).all()
    for cart_item in cart_items:
      db.session.delete(cart_item)
    db.session.commit()

    flash("Cart cleared successfully", "danger")
    return redirect(url_for("shop.cart"))
  except:
    flash("An error occurred", "warning")
    return redirect(url_for('shop.catalogue'))

@shop.route("/remove/<int:cart_item_id>/<int:cart_id>")
def remove_cart_item(cart_item_id, cart_id):
  cache.clear()
  try:
    cart_item = CartItem.query.filter_by(unique_id=cart_item_id).first()

    if not cart_item_id:
      flash("Cart item not found", "danger")
      return redirect(url_for("shop.cart"))
    
    db.session.delete(cart_item)
    db.session.commit()
    update_cart_total(cart_id)
    flash("Cart item removed successfully", "success")

    return redirect(url_for("shop.cart"))
  except:
    flash("An error occurred", "warning")
    return redirect(url_for('shop.catalogue'))

@shop.route("/checkout", methods=["POST", "GET"])
def checkout():
  try:
    form = CheckoutForm()
    cart_id = session.get("cart_id")
    cart = Cart.query.get(cart_id)

    if not cart:
      flash("Cart not found", "danger")
      return redirect(url_for("shop.catalogue"))

    if form.validate_on_submit():
      cache.clear()
      existing_order = Order.query.filter_by(status="active", cart_id=cart.id).first()

      if not existing_order:
        new_order = Order(
          customer_name = form.customer_name.data,
          phone = form.phone.data,
          email = form.email.data,
          address = form.address.data,
          city = form.city.data,
          notes = form.notes.data,
          cart_id = cart.id
        )
        db.session.add(new_order)
        db.session.commit()
        flash("Order created successfully", "success")
        return redirect(url_for("shop.payment", order_id=new_order.unique_id))
      
      return redirect(url_for("shop.payment", order_id=existing_order.unique_id))

    if form.errors != {}:
      for err_msg in form.errors.values():
        flash(f"{err_msg}", category="danger")
      return redirect(url_for("shop.checkout"))

    context = {
      "form": form,
      "cart": cart
    }

    return CachedResponse(
      response = make_response(render_template("Shop/checkout.html", **context)),
      timeout = 600
    )
  except:
    flash("An error occurred", "warning")
    return redirect(url_for('shop.catalogue'))

@shop.route("/payment/<int:order_id>")
def payment(order_id):
  try:
    order = Order.query.filter_by(unique_id=order_id).first()
    form = PaymentForm()

    if not order:
      flash("Order not found", "danger")
      return redirect(url_for("shop.checkout"))

    cart = Cart.query.get(order.cart_id)
    if not cart:
      flash("Cart not found", "Danger")
      return redirect(url_for('shop.catalogue'))

    context = {
      "cart": cart,
      "order": order,
      "form": form
    }

    return CachedResponse(
      response = make_response(render_template("Shop/payment.html", **context)),
      timeout=600
    )
  except:
    flash("An error occurred", "warning")
    return redirect(url_for('shop.catalogue'))

@shop.route("/complete-payment/<int:order_id>", methods=["POST"])
def process_payment(order_id):
  try:
    cache.clear()
    order = Order.query.filter_by(unique_id=order_id).first()
    if not order:
      flash("Order not found", "danger")
      return redirect(url_for("shop.checkout"))

    order_payment = Payment.query.filter_by(status="Pending", order_id=order.id).first()
    if order_payment:
      flash("You already have a pending order", "warning")
      return redirect(url_for("shop.payment_confirmation", payment_id=order_payment.unique_id))

    new_payment = Payment(
      mpesa_code = request.form.get("mpesa_code"),
      order_id = order.id
    )
    db.session.add(new_payment)
    db.session.commit()

    email_message = {
      "order_id": f"{order.unique_id}",
      "customer_name": f"{order.customer_name}",
      "customer_email": f"{order.email}",
      "order_note": f"{order.notes}",
    }
    customer_payment_email(**email_message)

    new_order_email_admin(**email_message)
    
    flash("Thank you for your payment.Your payment will be verified soon", "success")

    return redirect(url_for("shop.payment_confirmation", payment_id=new_payment.unique_id))
  except:
    flash("An error occurred", "warning")
    return redirect(url_for('shop.catalogue'))

@shop.route("/payment-confirmation/<int:payment_id>")
def payment_confirmation(payment_id):
  payment = Payment.query.filter_by(status="pending", unique_id=payment_id).first()
  if not payment:
    flash("Payment not found", "danger")
    return redirect(url_for('shop.catalogue'))

  context = {
    "payment": payment,
    "order": payment.payment_order
  }

  return CachedResponse(
    response = make_response(render_template("Shop/confirmation.html", **context)),
    timeout=600
  )
