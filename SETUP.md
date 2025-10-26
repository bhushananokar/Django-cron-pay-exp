# Complete Setup Guide for Django Features
## Cronjobs, CSV Export, and Razorpay Payment Gateway

This guide walks you through setting up all three features step by step.

---

## 📋 Prerequisites

- Python 3.8+ installed
- Django project already created
- Basic understanding of Django apps and models

---

## 🚀 Step 1: Install Required Packages

```bash
# Install all required packages
pip install razorpay django-crontab celery redis

# Or add to requirements.txt:
# razorpay==1.4.1
# django-crontab==0.7.1
# celery==5.3.4
# redis==5.0.1
```

---

## 📁 Step 2: Project Structure

Your Django project should look like this:

```
myproject/
├── manage.py
├── myproject/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── myapp/
    ├── __init__.py
    ├── models.py
    ├── views.py
    ├── urls.py
    ├── payment_gateway.py          # ← Add this file
    ├── csv_export.py               # ← Add this file
    └── management/
        ├── __init__.py
        └── commands/
            ├── __init__.py
            └── cronjobs.py         # ← Add this file
```

---

## 🔧 Step 3: Setup Cronjobs

### Option A: Using Django Management Command (Simplest)

1. **Create the management command directory structure:**

```bash
mkdir -p myapp/management/commands
touch myapp/management/__init__.py
touch myapp/management/commands/__init__.py
```

2. **Copy the cronjobs.py file:**
   - Copy `cronjobs.py` to `myapp/management/commands/cronjobs.py`

3. **Edit the file to match your models:**

```python
# In myapp/management/commands/cronjobs.py
# Find the commented sections and uncomment them, replacing with your actual models

def cleanup_old_data(self):
    from myapp.models import Log  # Replace with your model
    cutoff_date = timezone.now() - timedelta(days=30)
    deleted_count = Log.objects.filter(created_at__lt=cutoff_date).delete()[0]
    self.stdout.write(f'Deleted {deleted_count} old log entries')
```

4. **Test the command:**

```bash
python manage.py cronjobs
```

5. **Setup system crontab:**

```bash
# Open crontab editor
crontab -e

# Add this line (runs every day at 2 AM)
0 2 * * * cd /path/to/your/project && /path/to/your/venv/bin/python manage.py cronjobs >> /var/log/django_cron.log 2>&1

# Example with actual paths:
# 0 2 * * * cd /home/user/myproject && /home/user/myproject/venv/bin/python manage.py cronjobs >> /var/log/django_cron.log 2>&1
```

6. **Crontab time examples:**

```bash
# Every minute
* * * * * command

# Every hour
0 * * * * command

# Every day at 2 AM
0 2 * * * command

# Every Monday at 9 AM
0 9 * * 1 command

# Every 30 minutes
*/30 * * * * command
```

### Option B: Using django-crontab (Easier management)

1. **Add to settings.py:**

```python
INSTALLED_APPS = [
    # ... other apps
    'django_crontab',
]

CRONJOBS = [
    # Format: ('cron_expression', 'function_path', '>> logfile')
    ('0 2 * * *', 'myapp.management.commands.cronjobs.Command.cleanup_old_data'),
    ('0 8 * * *', 'myapp.management.commands.cronjobs.Command.send_daily_reports'),
    ('*/30 * * * *', 'myapp.management.commands.cronjobs.Command.check_expiring_subscriptions'),
]
```

2. **Add cronjobs to system:**

```bash
python manage.py crontab add
```

3. **Manage cronjobs:**

```bash
# Show active cronjobs
python manage.py crontab show

# Remove cronjobs
python manage.py crontab remove
```

---

## 📊 Step 4: Setup CSV Export

### 1. Copy the csv_export.py file

Copy `csv_export.py` to `myapp/csv_export.py`

### 2. Create views in myapp/views.py

```python
from django.views import View
from .csv_export import CSVExporter
from .models import Order  # Replace with your model

class ExportOrdersView(View):
    """Export orders to CSV"""
    
    def get(self, request):
        # Get all orders
        queryset = Order.objects.all()
        
        # Create exporter
        exporter = CSVExporter(
            queryset,
            filename='orders_export.csv',
            fields=['id', 'customer_name', 'total_amount', 'status', 'created_at'],
            headers=['Order ID', 'Customer', 'Amount', 'Status', 'Date']
        )
        
        # Return CSV file
        return exporter.export_to_response()


class ExportUsersView(View):
    """Export users to CSV"""
    
    def get(self, request):
        from django.contrib.auth.models import User
        
        queryset = User.objects.all()
        exporter = CSVExporter(queryset)
        return exporter.export_to_response()
```

### 3. Add URLs in myapp/urls.py

```python
from django.urls import path
from .views import ExportOrdersView, ExportUsersView

urlpatterns = [
    path('export/orders/', ExportOrdersView.as_view(), name='export_orders'),
    path('export/users/', ExportUsersView.as_view(), name='export_users'),
]
```

### 4. Include app URLs in main urls.py

```python
# In myproject/urls.py
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('myapp.urls')),  # Add this line
]
```

### 5. Test CSV export

Start server and visit:
```
http://localhost:8000/export/orders/
http://localhost:8000/export/users/
```

---

## 💳 Step 5: Setup Razorpay Payment Gateway

### 1. Get Razorpay Credentials

1. Go to https://dashboard.razorpay.com/signup
2. Sign up and verify your account
3. Go to Settings → API Keys
4. Generate test keys (starts with `rzp_test_`)
5. Copy Key ID and Key Secret

### 2. Add to settings.py

```python
# Add at the end of settings.py

# Razorpay Configuration
RAZORPAY_KEY_ID = 'rzp_test_xxxxxxxxxx'  # Replace with your key
RAZORPAY_KEY_SECRET = 'xxxxxxxxxx'        # Replace with your secret

# For production, use live keys (rzp_live_)
```

### 3. Copy payment_gateway.py

Copy `payment_gateway.py` to `myapp/payment_gateway.py`

### 4. Create Payment models

Add to `myapp/models.py`:

```python
from django.db import models
from django.contrib.auth.models import User

class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payment {self.razorpay_order_id} - {self.status}"
```

### 5. Run migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Update payment views

Edit `myapp/payment_gateway.py` and uncomment the database operations:

```python
# In CreateOrderView.post() method, uncomment:
from .models import Payment

order = Payment.objects.create(
    user=request.user if request.user.is_authenticated else None,
    amount=amount,
    razorpay_order_id=razorpay_order['id'],
    status='pending'
)

# In PaymentCallbackView.post() method, uncomment:
payment_obj = Payment.objects.get(razorpay_order_id=razorpay_order_id)
payment_obj.status = 'completed'
payment_obj.razorpay_payment_id = razorpay_payment_id
payment_obj.payment_method = payment.get('method')
payment_obj.save()
```

### 7. Add payment URLs

Add to `myapp/urls.py`:

```python
from django.urls import path
from .payment_gateway import (
    CreateOrderView, 
    PaymentCallbackView, 
    WebhookView, 
    RefundPaymentView
)

urlpatterns = [
    # ... existing urls
    path('api/payment/create-order/', CreateOrderView.as_view(), name='create_order'),
    path('api/payment/callback/', PaymentCallbackView.as_view(), name='payment_callback'),
    path('api/payment/webhook/', WebhookView.as_view(), name='payment_webhook'),
    path('api/payment/refund/', RefundPaymentView.as_view(), name='refund_payment'),
]
```

### 8. Setup Razorpay webhook (Optional but recommended)

1. Go to https://dashboard.razorpay.com/app/webhooks
2. Click "Add New Webhook"
3. Enter webhook URL: `https://yourdomain.com/api/payment/webhook/`
4. Select events:
   - payment.authorized
   - payment.captured
   - payment.failed
   - refund.created
5. Copy the webhook secret and add to settings.py

---

## 🧪 Step 6: Testing

### Test Cronjobs

```bash
# Test manually
python manage.py cronjobs

# Test specific task
python manage.py cronjobs --task cleanup

# Check logs
tail -f /var/log/django_cron.log
```

### Test CSV Export

```bash
# Start server
python manage.py runserver

# Visit in browser or use curl
curl http://localhost:8000/export/orders/ -o orders.csv
```

### Test Razorpay Payment

```bash
# 1. Create an order
curl -X POST http://localhost:8000/api/payment/create-order/ \
  -H "Content-Type: application/json" \
  -d '{"amount": 100}'

# Response will contain:
# {
#   "success": true,
#   "order_id": "order_xxxxx",
#   "amount": 10000,
#   "currency": "INR",
#   "key_id": "rzp_test_xxxxx"
# }

# 2. Test with Razorpay test cards:
# Card Number: 4111 1111 1111 1111 (Success)
# Card Number: 4000 0000 0000 0002 (Failure)
# CVV: Any 3 digits
# Expiry: Any future date

# 3. After payment, verify callback
curl -X POST http://localhost:8000/api/payment/callback/ \
  -H "Content-Type: application/json" \
  -d '{
    "razorpay_order_id": "order_xxxxx",
    "razorpay_payment_id": "pay_xxxxx",
    "razorpay_signature": "signature_xxxxx"
  }'
```

---

## 🔒 Step 7: Security & Production Setup

### For Production:

1. **Use environment variables:**

```python
# Install python-decouple
pip install python-decouple

# Create .env file
RAZORPAY_KEY_ID=rzp_live_xxxxxxxxxx
RAZORPAY_KEY_SECRET=xxxxxxxxxx
SECRET_KEY=your-django-secret-key

# In settings.py
from decouple import config

SECRET_KEY = config('SECRET_KEY')
RAZORPAY_KEY_ID = config('RAZORPAY_KEY_ID')
RAZORPAY_KEY_SECRET = config('RAZORPAY_KEY_SECRET')
```

2. **Enable HTTPS:**
   - Payment callbacks require HTTPS in production
   - Use Let's Encrypt or your hosting provider's SSL

3. **Switch to live Razorpay keys:**
   - Replace `rzp_test_` keys with `rzp_live_` keys

4. **Setup proper logging:**

```python
# In settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': '/var/log/django/app.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
```

---

## 📚 Common Use Cases

### Cronjob: Daily backup and cleanup

```python
# In myapp/management/commands/cronjobs.py
def cleanup_old_data(self):
    from myapp.models import TempFile
    
    # Delete temp files older than 7 days
    cutoff = timezone.now() - timedelta(days=7)
    TempFile.objects.filter(created_at__lt=cutoff).delete()
```

### CSV Export: With filters

```python
class ExportFilteredOrdersView(View):
    def get(self, request):
        # Get date range from query params
        start_date = request.GET.get('start')
        end_date = request.GET.get('end')
        
        queryset = Order.objects.all()
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__lte=end_date)
        
        exporter = CSVExporter(queryset)
        return exporter.export_to_response()
```

### Payment: With order creation

```python
# Create order and initiate payment
from .models import Order, Payment

order = Order.objects.create(
    customer_name="John Doe",
    total_amount=1500.00
)

razorpay_client = RazorpayClient()
razorpay_order = razorpay_client.create_order(
    amount=order.total_amount,
    receipt=f"order_{order.id}",
    notes={'order_id': order.id}
)

Payment.objects.create(
    razorpay_order_id=razorpay_order['id'],
    amount=order.total_amount,
    status='pending'
)
```

---

## 🐛 Troubleshooting

### Cronjobs not running?

```bash
# Check if crontab is set
crontab -l

# Check cron logs
grep CRON /var/log/syslog

# Verify python path
which python
```

### CSV export returns empty file?

```python
# Make sure queryset has data
queryset = Order.objects.all()
print(queryset.count())  # Should be > 0
```

### Razorpay payment fails?

```bash
# Check API credentials
python manage.py shell
>>> from django.conf import settings
>>> print(settings.RAZORPAY_KEY_ID)
>>> print(settings.RAZORPAY_KEY_SECRET)

# Verify in Razorpay dashboard
# Check payment logs in dashboard
```

---

## 📖 Additional Resources

- **Razorpay Docs:** https://razorpay.com/docs/api/
- **Django Cron:** https://pypi.org/project/django-crontab/
- **Crontab Generator:** https://crontab.guru/

---

## ✅ Quick Checklist

- [ ] Installed all required packages
- [ ] Created management/commands directory structure
- [ ] Added cronjobs.py to commands folder
- [ ] Tested cronjob command manually
- [ ] Set up system crontab
- [ ] Added csv_export.py to app
- [ ] Created CSV export views
- [ ] Added export URLs
- [ ] Tested CSV download
- [ ] Got Razorpay test credentials
- [ ] Added credentials to settings.py
- [ ] Created Payment model
- [ ] Ran migrations
- [ ] Added payment_gateway.py
- [ ] Added payment URLs
- [ ] Tested payment creation
- [ ] Set up webhook (optional)

---
