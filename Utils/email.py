import os, resend

resend.api_key = os.environ.get("RESEND_API_KEY")

def customer_payment_email(**message):
  try:
    params = {
      "from": "Marilyn M. Kamuru  <info@marilynkamuru.com>",
      "to": message["customer_email"],
      "subject": f"Order #{message["order_id"]} Received",
      "html": f"<h2>Dear, {message["customer_name"]}</h2><p>Thank you for your order. We are reviewing your order and we will update you as soon as it is confirmed.</p>",
    }
    email = resend.Emails.send(params)
    print(email)
  except Exception as e:
    print(repr(e))

def new_order_email_admin(**message):
  try:
    params = {
      "from": "Marilyn M. Kamuru  <info@marilynkamuru.com>",
      "to": "info@marilynkamuru.com",
      "subject": f"You have a new order",
      "html": f"<h1>New order, #{message["order_id"]} from {message["customer_name"]}</h1><p>Order Link: <a href='https://marilynkamuru.com/admin/order/{message["order_id"]}'>View Order Details</a></p>",
    }
    email = resend.Emails.send(params)
    print(email)
  except Exception as e:
    print(repr(e))

def payment_confirmation_email(**message):
  try:
    params = {
      "from": "Marilyn M. Kamuru  <info@marilynkamuru.com>",
      "to": message["customer_email"],
      "subject": f"Order #{message["order_id"]} Confirmed Successfully",
      "html": f"<h1>Your order #{message["order_id"]} has been confirmed</h1>",
    }
    email = resend.Emails.send(params)
    print(email)
  except Exception as e:
    print(repr(e))
