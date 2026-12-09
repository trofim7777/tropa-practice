from dataclasses import dataclass
from decimal import Decimal
from secrets import token_urlsafe

from .models import Product, StockItem


CART_SESSION_KEY = 'shop_cart'
CHECKOUT_SESSION_KEY = 'shop_checkout_token'


@dataclass(frozen=True)
class CartItem:
    stock_id: int
    product: Product | None
    variant: str
    quantity: int
    available_quantity: int
    unit_price: Decimal

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    @property
    def is_available(self):
        return 0 < self.quantity <= self.available_quantity


def read_cart(request):
    return request.session.get(CART_SESSION_KEY, {}).copy()


def write_cart(request, quantities):
    if quantities:
        request.session[CART_SESSION_KEY] = quantities
        request.session[CHECKOUT_SESSION_KEY] = token_urlsafe()
    else:
        request.session.pop(CART_SESSION_KEY, None)
        request.session.pop(CHECKOUT_SESSION_KEY, None)


def cart_details(quantities):
    stock = StockItem.objects.select_related('product', 'product__manufacturer', 'variant').in_bulk(quantities)
    items = []
    for stock_id, quantity in quantities.items():
        item = stock.get(int(stock_id))
        product = item.product if item else None
        items.append(CartItem(
            stock_id=int(stock_id),
            product=product,
            variant=item.variant.variant_name if item and item.variant_id else '',
            quantity=quantity,
            available_quantity=(item.available_quantity or 0) if product else 0,
            unit_price=product.price if product else Decimal('0.00'),
        ))
    return items, sum((item.subtotal for item in items), start=Decimal('0.00'))
