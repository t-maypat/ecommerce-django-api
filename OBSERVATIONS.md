# Bruno API Test Observations

## GET /products/
- fetch the product list.
![alt text](docs/images/image-4.png)

## POST /cart/add/
- add a product to a cart (creates the cart if missing).
![alt text](docs/images/image-5.png)

## GET /cart/
- view cart items and total by cart_id.
![alt text](docs/images/image-6.png)

## DELETE /cart/remove/
- remove a product from a cart.
![alt text](docs/images/image-7.png)

## POST /checkout/
- create an order snapshot and return order_id with total.
![alt text](docs/images/image-8.png)

## POST /payments/
- pay the order by order_id and record the payment.
![alt text](docs/images/image-9.png)

