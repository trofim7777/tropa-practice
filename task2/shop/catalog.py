from django.db.models import Prefetch

from .models import Product, StockItem


def products_with_stock():
    stock_items = StockItem.objects.select_related('variant').order_by('stock_item_id')
    return Product.objects.select_related('manufacturer', 'subcategory__category').prefetch_related(
        Prefetch('stockitem_set', queryset=stock_items),
    )


def product_with_stock(product_id):
    return products_with_stock().get(pk=product_id)


def catalog_products(q='', category=None, sort='', *, search_description=True):
    products = products_with_stock().order_by('product_id')
    if category is not None:
        products = products.filter(subcategory__category_id=category)

    # SQLite's case-insensitive lookup does not fold Cyrillic characters.
    query = q.strip().casefold()
    if query:
        fields = ('product_name', 'description') if search_description else ('product_name',)
        products = [
            product for product in products
            if any(query in (getattr(product, field) or '').casefold() for field in fields)
        ]

    if sort in ('asc', 'desc'):
        return sorted(products, key=lambda product: product.price, reverse=sort == 'desc')
    return list(products)
