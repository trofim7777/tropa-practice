from django import forms


class LoginForm(forms.Form):
    login = forms.CharField(
        label='Логин',
        max_length=150,
        widget=forms.TextInput(attrs={'autocomplete': 'username', 'autofocus': True}),
        error_messages={'required': 'Введите логин из списка пользователей.'},
    )


class QuantityForm(forms.Form):
    quantity = forms.IntegerField(
        label='Количество',
        min_value=1,
        initial=1,
        error_messages={
            'required': 'Укажите количество.',
            'invalid': 'Укажите целое количество.',
            'min_value': 'Количество должно быть не меньше одной штуки.',
        },
    )


class AddToCartForm(QuantityForm):
    field_order = ['stock_id', 'quantity']

    stock_id = forms.TypedChoiceField(
        label='Исполнение',
        coerce=int,
        error_messages={
            'required': 'Выберите исполнение.',
            'invalid_choice': 'Выберите доступное исполнение из списка.',
        },
    )

    def __init__(self, *args, stock_items, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['stock_id'].choices = [('', 'Выберите исполнение')] + [
            (item.pk, f'{item.variant.variant_name} · {item.available_quantity} шт.')
            for item in stock_items if item.variant_id and (item.available_quantity or 0) > 0
        ]
