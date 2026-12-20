from django import forms
from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django.core.mail import send_mail

from .models import Order, OrderItem


SELLER_AVAILABLE_CHANGING_STATUS_LIST = [
    status
    for status in Order.Status.values
    if status != Order.Status.BASKET
]


class SellerAuthenticationForm(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        super(AdminAuthenticationForm, self).confirm_login_allowed(user)

        if not user.shop:
            raise forms.ValidationError(
                "Only for sellers",
                code="no_seller"
            )


class SellerAdminSite(admin.AdminSite):
    site_header = 'Seller cabinet'
    site_title = 'Orders management office'
    login_form = SellerAuthenticationForm

    def has_permission(self, request):
        return request.user.is_active and request.user.shop


seller_admin_site = SellerAdminSite(name='seller_admin')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    min_num = 0
    can_delete = False
    fields = ['product_sku', 'product_name', 'quantity']
    readonly_fields = ['product_sku', 'product_name', 'quantity']

    @admin.display(description='Product SKU')
    def product_sku(self, obj):
        return obj.product.sku

    @admin.display(description='Product Name')
    def product_name(self, obj):
        return obj.product.name

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return (
            queryset.filter(product__shop=request.user.shop)
            .select_related('product')
        )

    def has_module_permission(self, request):
        return hasattr(request.user, 'shop')

    def has_add_permission(self, request, obj):
        return False

    def has_view_permission(self, request, obj=None):
        return hasattr(request.user, 'shop')

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Order, site=seller_admin_site)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'status', 'created_at', 'updated_at', 'address', 'contact']
    list_display_links = ['id', 'status']
    readonly_fields = ['id', 'created_at', 'updated_at', 'user', 'address', 'contact']
    inlines = [OrderItemInline]

    def has_module_permission(self, request):
        return hasattr(request.user, 'shop')

    def has_add_permission(self, request):
        return False

    def has_view_permission(self, request, obj=None):
        return hasattr(request.user, 'shop')

    def has_change_permission(self, request, obj=None):
        return hasattr(request.user, 'shop')

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        shop = getattr(request.user, 'shop', None)
        if not shop:
            return queryset.none()

        return (
            queryset.filter(order_items__product__shop=shop)
            .exclude(status=Order.Status.BASKET)
            .distinct()
        )

    def formfield_for_choice_field(
        self, db_field, request, **kwargs
    ):
        if db_field.name == 'status':
            kwargs['choices'] = [
                choice
                for choice in db_field.get_choices(include_blank=False)
                if choice[0] in SELLER_AVAILABLE_CHANGING_STATUS_LIST
            ]

        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def get_formsets_with_inlines(self, request, obj=None):
        if request.method == 'POST':
            return []
        return super().get_formsets_with_inlines(request, obj)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        if change and 'status' in form.changed_data:
            order_id = obj.id
            new_status = obj.status

            subject = f"Your order № {order_id} has changed status to {new_status!r}"
            message = (f"{obj.user.first_name.capitalize()}, "
                       f"your order № {order_id} has changed status to {new_status!r}")

            send_mail(
                subject=subject,
                message=message,
                from_email=None,
                recipient_list=[obj.user.email],
                fail_silently=False
            )
