from django.urls import path
from . import views
urlpatterns = [
    path('', views.home, name='home'),
    path('registration/', views.register, name='registration'),
    path('login/', views.login_view, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('create-account/', views.create_account, name='create_account'),
    path('balance/', views.balance, name='balance'),
    path('deposit/', views.deposit, name='deposit'),
 path('withdrawal/', views.withdraw, name='withdrawal'),
    path('transfer/', views.transfer_money, name='transfer'),
    path('check_account/', views.check_account, name='check_account'),
    path('add-beneficiary/', views.add_beneficiary, name='add_beneficiary'),
    path('remove-beneficiary/', views.remove_beneficiary, name='remove_beneficiary'),
    path('history/', views.transaction_history, name='transaction_history'),
    path('logout/', views.logout_view, name='logout'),
    path('admin_dashboard/',views.admin_dashboard, name='admin_dashboard'),
    path('admin_customers/', views.admin_customers, name='admin_customers'),
     path('admin_customers/<int:user_id>/', views.admin_customer_detail, name='admin_customer_detail'),
    path('admin_accounts/', views.admin_accounts, name='admin_accounts'),
        path('admin_accounts/<int:account_id>/', views.admin_account_detail, name='admin_account_detail'),
    path('admin_accounts/<int:account_id>/status/', views.admin_account_status, name='admin_account_status'),
    path('admin_transactions/', views.admin_transactions, name='admin_transactions'),
    path('admin_audit_logs/', views.admin_audit_logs, name='admin_audit_logs'),
]
    