import logging
from sqlite3 import DatabaseError

from django.contrib import messages
from django.http import Http404, HttpResponseForbidden
from django.middleware.csrf import rotate_token
from django.shortcuts import redirect, render
from django.utils.crypto import constant_time_compare
from django.utils.dateparse import parse_date
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .accounts import USER_SESSION_KEY, account_required, get_current_user
from .cart import CHECKOUT_SESSION_KEY, cart_details, read_cart, write_cart
from .catalog import catalog_products, product_with_stock
from .database import create_order
from .forms import AddToCartForm, LoginForm, QuantityForm
from .models import Category, Order, Product, StockItem, User


LAST_ORDER_SESSION_KEY = 'shop_last_order'
logger = logging.getLogger(__name__)


def _catalog_context(request):
    user = get_current_user(request)
    categories = []
    category = None
    q = ''
    sort = ''
    if user is not None:
        categories = list(Category.objects.order_by('category_name', 'category_id'))
        q = request.GET.get('q', '').strip()
        sort = request.GET.get('sort', '')
        if sort not in ('asc', 'desc'):
            sort = ''

        try:
            selected = int(request.GET.get('category', ''))
        except ValueError:
            selected = None
        if any(item.pk == selected for item in categories):
            category = selected

    return {
        'current_user': user,
        'categories': categories,
        'category': category,
        'q': q,
        'sort': sort,
        'products': catalog_products(q, category, sort),
    }


@never_cache
@require_GET
def main_view(request):
    return render(request, 'main.html', _catalog_context(request))


@never_cache
@require_GET
def catalog_results_view(request):
    if get_current_user(request) is None:
        return HttpResponseForbidden('Войдите по логину, чтобы использовать поиск и фильтры.')
    return render(request, '_catalog.html', _catalog_context(request))


@never_cache
@require_http_methods(['GET', 'POST'])
def login_view(request):
    if get_current_user(request) is not None:
        return redirect('main')

    form = LoginForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        user = User.objects.filter(login=form.cleaned_data['login']).first()
        if user is None:
            form.add_error('login', 'Логин не найден. Проверьте его по списку пользователей.')
        else:
            request.session.flush()
            request.session[USER_SESSION_KEY] = user.pk
            rotate_token(request)
            return redirect('main')

    return render(request, 'login.html', {'form': form})


@never_cache
@require_POST
def logout_view(request):
    request.session.flush()
    return redirect('main')


@never_cache
@require_http_methods(['GET', 'POST'])
@account_required
def product_detail_view(request, product_id):
    try:
        product = product_with_stock(product_id)
    except Product.DoesNotExist as error:
        raise Http404('Товар не найден.') from error

    stock_items = list(product.stockitem_set.all())
    available_stock = {
        item.pk: item for item in stock_items if item.variant_id and (item.available_quantity or 0) > 0
    }
    form = AddToCartForm(
        request.POST if request.method == 'POST' else None,
        stock_items=available_stock.values(),
    )
    if request.method == 'POST' and form.is_valid():
        stock = available_stock[form.cleaned_data['stock_id']]
        cart = read_cart(request)
        stock_key = str(stock.pk)
        quantity = cart.get(stock_key, 0) + form.cleaned_data['quantity']
        if quantity > stock.available_quantity:
            form.add_error(
                'quantity',
                f'На складе доступно {stock.available_quantity} шт. Проверьте количество с учётом корзины.',
            )
        else:
            cart[stock_key] = quantity
            write_cart(request, cart)
            messages.success(request, 'Исполнение добавлено в корзину.')
            return redirect('cart')

    return render(request, 'product_detail.html', {
        'product': product,
        'stock_items': stock_items,
        'has_available_stock': bool(available_stock),
        'form': form,
    })


@never_cache
@require_GET
@account_required
def cart_view(request):
    items, total = cart_details(read_cart(request))
    return render(request, 'cart.html', {
        'cart_items': items,
        'cart_total': total,
        'cart_can_confirm': bool(items) and all(item.is_available for item in items),
        'checkout_token': request.session.get(CHECKOUT_SESSION_KEY, ''),
    })


@never_cache
@require_POST
@account_required
def cart_update_view(request, stock_id):
    cart = read_cart(request)
    key = str(stock_id)
    form = QuantityForm(request.POST)
    if key not in cart:
        messages.error(request, 'Позиция уже отсутствует в корзине.')
    elif not form.is_valid():
        messages.error(request, form.errors['quantity'][0])
    else:
        quantity = form.cleaned_data['quantity']
        available = StockItem.objects.filter(pk=stock_id).values_list('available_quantity', flat=True).first()
        available = available or 0
        if quantity > available:
            messages.error(request, f'На складе доступно {available} шт. Уменьшите количество или удалите позицию.')
        else:
            cart[key] = quantity
            write_cart(request, cart)
            messages.success(request, 'Количество изменено.')
    return redirect('cart')


@never_cache
@require_POST
@account_required
def cart_remove_view(request, stock_id):
    cart = read_cart(request)
    if cart.pop(str(stock_id), None) is None:
        messages.error(request, 'Позиция уже отсутствует в корзине.')
    else:
        write_cart(request, cart)
        messages.success(request, 'Позиция удалена из корзины.')
    return redirect('cart')


@never_cache
@require_POST
@account_required
def cart_clear_view(request):
    write_cart(request, {})
    messages.info(request, 'Корзина очищена.')
    return redirect('cart')


@never_cache
@require_POST
@account_required
def cart_confirm_view(request):
    user = get_current_user(request)
    token = request.POST.get('checkout_token', '')
    last_order = request.session.get(LAST_ORDER_SESSION_KEY, {})
    if token and last_order.get('user_id') == user.pk and constant_time_compare(last_order['token'], token):
        return redirect('order_success')

    cart = read_cart(request)
    if not cart:
        messages.error(request, 'Корзина пуста. Добавьте товар из каталога.')
        return redirect('cart')
    if not token or not constant_time_compare(request.session.get(CHECKOUT_SESSION_KEY, ''), token):
        messages.warning(request, 'Корзина изменилась. Проверьте её и подтвердите заказ ещё раз.')
        return redirect('cart')

    try:
        items = [(int(stock_id), quantity) for stock_id, quantity in cart.items()]
        order_id = create_order(user.pk, items, checkout_token=token)
    except ValueError as error:
        messages.error(request, f'{error} Проверьте актуальные остатки и позиции в корзине.')
        return redirect('cart')
    except DatabaseError:
        logger.exception('Could not confirm order')
        messages.error(request, 'Не удалось сохранить заказ. Проверьте корзину и попробуйте ещё раз.')
        return redirect('cart')

    write_cart(request, {})
    request.session[LAST_ORDER_SESSION_KEY] = {'user_id': user.pk, 'order_id': order_id, 'token': token}
    return redirect('order_success')


@never_cache
@require_GET
@account_required
def order_success_view(request):
    user = get_current_user(request)
    receipt = request.session.get(LAST_ORDER_SESSION_KEY, {})
    if receipt.get('user_id') != user.pk:
        return redirect('main')
    order = Order.objects.filter(pk=receipt['order_id'], user=user).first()
    if order is None:
        return redirect('main')
    return render(request, 'order_success.html', {
        'order_id': order.pk,
        'order_date': parse_date(order.order_date),
    })
