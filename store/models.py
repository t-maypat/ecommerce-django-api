from django.db import models


class Product(models.Model):
	name = models.CharField(max_length=120)
	price = models.DecimalField(max_digits=10, decimal_places=2)
	stock = models.IntegerField(default=0)

	def __str__(self) -> str:
		return f"{self.name}"


class Cart(models.Model):
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self) -> str:
		return f"Cart {self.id}"


class CartItem(models.Model):
	cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
	product = models.ForeignKey(Product, on_delete=models.CASCADE)
	quantity = models.IntegerField(default=1)

	class Meta:
		unique_together = ("cart", "product")

	def __str__(self) -> str:
		return f"{self.product_id} x {self.quantity}"


class Order(models.Model):
	cart = models.ForeignKey(Cart, on_delete=models.CASCADE)
	total = models.DecimalField(max_digits=10, decimal_places=2)
	status = models.CharField(max_length=20, default="pending")
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self) -> str:
		return f"Order {self.id} ({self.status})"


class Payment(models.Model):
	order = models.ForeignKey(Order, on_delete=models.CASCADE)
	amount = models.DecimalField(max_digits=10, decimal_places=2)
	status = models.CharField(max_length=20, default="pending")
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self) -> str:
		return f"Payment {self.id} ({self.status})"
