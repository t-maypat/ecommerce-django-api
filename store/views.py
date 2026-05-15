import json
from decimal import Decimal

from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Cart, CartItem, Order, Payment, Product


def _parse_json(request):
	try:
		body = request.body.decode("utf-8")
		return json.loads(body) if body else {}
	except json.JSONDecodeError:
		return None


def _cart_total(cart):
	total = Decimal("0.00")
	for item in cart.items.select_related("product").all():
		total += item.product.price * item.quantity
	return total


def _serialize_cart(cart):
	items = []
	for item in cart.items.select_related("product").all():
		line_total = item.product.price * item.quantity
		items.append(
			{
				"product_id": item.product_id,
				"name": item.product.name,
				"price": str(item.product.price),
				"quantity": item.quantity,
				"line_total": str(line_total),
			}
		)
	return {"cart_id": cart.id, "items": items, "total": str(_cart_total(cart))}


def products(request):
	if request.method != "GET":
		return JsonResponse({"error": "Method not allowed"}, status=405)

	items = []
	for product in Product.objects.all():
		items.append(
			{
				"id": product.id,
				"name": product.name,
				"price": str(product.price),
				"stock": product.stock,
			}
		)

	return JsonResponse({"items": items})


@csrf_exempt
def add_to_cart(request):
	if request.method != "POST":
		return JsonResponse({"error": "Method not allowed"}, status=405)

	data = _parse_json(request)
	if data is None:
		return JsonResponse({"error": "Invalid JSON"}, status=400)

	product_id = data.get("product_id")
	quantity = data.get("quantity", 1)
	cart_id = data.get("cart_id")

	if not product_id:
		return JsonResponse({"error": "product_id is required"}, status=400)

	try:
		quantity = int(quantity)
	except (TypeError, ValueError):
		return JsonResponse({"error": "quantity must be a number"}, status=400)

	if quantity <= 0:
		return JsonResponse({"error": "quantity must be greater than 0"}, status=400)

	try:
		product = Product.objects.get(id=product_id)
	except Product.DoesNotExist:
		return JsonResponse({"error": "product not found"}, status=404)

	if cart_id:
		try:
			cart = Cart.objects.get(id=cart_id)
		except Cart.DoesNotExist:
			return JsonResponse({"error": "cart not found"}, status=404)
	else:
		cart = Cart.objects.create()

	with transaction.atomic():
		item, created = (
			CartItem.objects.select_for_update()
			.get_or_create(cart=cart, product=product)
		)
		if created:
			item.quantity = quantity
			item.save()
		else:
			CartItem.objects.filter(id=item.id).update(quantity=F("quantity") + quantity)

	return JsonResponse(_serialize_cart(cart))


@csrf_exempt
def remove_from_cart(request):
	if request.method != "DELETE":
		return JsonResponse({"error": "Method not allowed"}, status=405)

	data = _parse_json(request)
	if data is None:
		return JsonResponse({"error": "Invalid JSON"}, status=400)

	cart_id = data.get("cart_id")
	product_id = data.get("product_id")

	if not cart_id or not product_id:
		return JsonResponse({"error": "cart_id and product_id are required"}, status=400)

	try:
		cart = Cart.objects.get(id=cart_id)
	except Cart.DoesNotExist:
		return JsonResponse({"error": "cart not found"}, status=404)

	try:
		with transaction.atomic():
			item = (
				CartItem.objects.select_for_update()
				.get(cart=cart, product_id=product_id)
			)
			item.delete()
	except CartItem.DoesNotExist:
		return JsonResponse({"error": "item not found"}, status=404)

	return JsonResponse(_serialize_cart(cart))


def cart_details(request):
	if request.method != "GET":
		return JsonResponse({"error": "Method not allowed"}, status=405)

	cart_id = request.GET.get("cart_id")
	if not cart_id:
		return JsonResponse({"error": "cart_id is required"}, status=400)

	try:
		cart = Cart.objects.get(id=cart_id)
	except Cart.DoesNotExist:
		return JsonResponse({"error": "cart not found"}, status=404)

	return JsonResponse(_serialize_cart(cart))


@csrf_exempt
def checkout(request):
	if request.method != "POST":
		return JsonResponse({"error": "Method not allowed"}, status=405)

	data = _parse_json(request)
	if data is None:
		return JsonResponse({"error": "Invalid JSON"}, status=400)

	cart_id = data.get("cart_id")
	if not cart_id:
		return JsonResponse({"error": "cart_id is required"}, status=400)

	try:
		cart = Cart.objects.get(id=cart_id)
	except Cart.DoesNotExist:
		return JsonResponse({"error": "cart not found"}, status=404)

	with transaction.atomic():
		cart.items.select_for_update().all()
		total = _cart_total(cart)
		order = Order.objects.create(cart=cart, total=total, status="pending")

	return JsonResponse(
		{
			"order_id": order.id,
			"cart_id": cart.id,
			"total": str(total),
			"message": "checkout created",
		}
	)


@csrf_exempt
def payments(request):
	if request.method != "POST":
		return JsonResponse({"error": "Method not allowed"}, status=405)

	data = _parse_json(request)
	if data is None:
		return JsonResponse({"error": "Invalid JSON"}, status=400)

	order_id = data.get("order_id")
	if not order_id:
		return JsonResponse({"error": "order_id is required"}, status=400)

	try:
		with transaction.atomic():
			order = Order.objects.select_for_update().get(id=order_id)
			if order.status == "paid":
				return JsonResponse({"error": "order already paid"}, status=409)

			amount = data.get("amount")
			total = order.total
			if amount is not None and Decimal(str(amount)) != total:
				return JsonResponse({"error": "amount does not match order total"}, status=400)

			payment = Payment.objects.create(
				order=order,
				amount=total,
				status="paid",
			)
			order.status = "paid"
			order.save()
	except Order.DoesNotExist:
		return JsonResponse({"error": "order not found"}, status=404)

	return JsonResponse(
		{
			"payment_id": payment.id,
			"order_id": payment.order_id,
			"cart_id": payment.order.cart_id,
			"amount": str(payment.amount),
			"status": payment.status,
		}
	)
