from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

from .models import User


USER_SESSION_KEY = 'shop_user_id'


def get_current_user(request):
    if not hasattr(request, 'shop_user'):
        user_id = request.session.get(USER_SESSION_KEY)
        request.shop_user = None
        if user_id is not None:
            request.shop_user = User.objects.select_related('role').filter(pk=user_id).first()
    return request.shop_user


def account_context(request):
    return {'current_user': get_current_user(request)}


def account_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if get_current_user(request) is None:
            messages.warning(request, 'Войдите по логину, чтобы продолжить.')
            return redirect('login')
        return view(request, *args, **kwargs)

    return wrapped
