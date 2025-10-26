"""
Django Razorpay Payment Gateway Integration
===========================================
Place this file in: yourapp/payment_gateway.py

Setup:
1. Install Razorpay: pip install razorpay
2. Add to settings.py:
   RAZORPAY_KEY_ID = 'your_key_id'
   RAZORPAY_KEY_SECRET = 'your_key_secret'
3. Get credentials from: https://dashboard.razorpay.com/app/keys

Documentation: https://razorpay.com/docs/api/
"""

import razorpay
import hmac
import hashlib
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views import View
from django.utils.decorators import method_decorator
from decimal import Decimal
import json
import logging

logger = logging.getLogger(__name__)


class RazorpayClient:
    """Wrapper class for Razorpay API client"""
    
    def __init__(self):
        self.client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
        self.client.set_app_details({
            "title": "YourApp",
            "version": "1.0"
        })
    
    def create_order(self, amount, currency='INR', receipt=None, notes=None):
        """
        Create a Razorpay order
        
        Args:
            amount: Amount in smallest currency unit (paise for INR)
            currency: Currency code (default: INR)
            receipt: Receipt ID for reference
            notes: Dictionary of additional data
        
        Returns:
            dict: Order details
        """
        try:
            # Convert rupees to paise (Razorpay uses smallest unit)
            amount_paise = int(amount * 100)
            
            order_data = {
                'amount': amount_paise,
                'currency': currency,
                'receipt': receipt or f'order_{timezone.now().timestamp()}',
                'notes': notes or {}
            }
            
            order = self.client.order.create(data=order_data)
            logger.info(f"Razorpay order created: {order['id']}")
            return order
            
        except Exception as e:
            logger.error(f"Error creating Razorpay order: {str(e)}")
            raise
    
    def verify_payment_signature(self, razorpay_order_id, razorpay_payment_id, razorpay_signature):
        """
        Verify payment signature for security
        
        Args:
            razorpay_order_id: Order ID from Razorpay
            razorpay_payment_id: Payment ID from Razorpay
            razorpay_signature: Signature from Razorpay
        
        Returns:
            bool: True if signature is valid
        """
        try:
            params_dict = {
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
                'razorpay_signature': razorpay_signature
            }
            
            # Verify signature
            self.client.utility.verify_payment_signature(params_dict)
            return True
            
        except razorpay.errors.SignatureVerificationError:
            logger.warning(f"Invalid payment signature for order {razorpay_order_id}")
            return False
    
    def fetch_payment(self, payment_id):
        """
        Fetch payment details
        
        Args:
            payment_id: Razorpay payment ID
        
        Returns:
            dict: Payment details
        """
        try:
            payment = self.client.payment.fetch(payment_id)
            return payment
        except Exception as e:
            logger.error(f"Error fetching payment {payment_id}: {str(e)}")
            raise
    
    def capture_payment(self, payment_id, amount):
        """
        Capture a payment (for authorized payments)
        
        Args:
            payment_id: Payment ID to capture
            amount: Amount to capture in paise
        
        Returns:
            dict: Captured payment details
        """
        try:
            amount_paise = int(amount * 100)
            payment = self.client.payment.capture(payment_id, amount_paise)
            logger.info(f"Payment captured: {payment_id}")
            return payment
        except Exception as e:
            logger.error(f"Error capturing payment {payment_id}: {str(e)}")
            raise
    
    def refund_payment(self, payment_id, amount=None, notes=None):
        """
        Refund a payment
        
        Args:
            payment_id: Payment ID to refund
            amount: Amount to refund (None for full refund)
            notes: Additional notes
        
        Returns:
            dict: Refund details
        """
        try:
            refund_data = {}
            if amount:
                refund_data['amount'] = int(amount * 100)
            if notes:
                refund_data['notes'] = notes
            
            refund = self.client.payment.refund(payment_id, refund_data)
            logger.info(f"Payment refunded: {payment_id}")
            return refund
        except Exception as e:
            logger.error(f"Error refunding payment {payment_id}: {str(e)}")
            raise


# ============================================================================
# VIEWS
# ============================================================================

class CreateOrderView(View):
    """
    API endpoint to create a Razorpay order
    POST /api/payment/create-order/
    """
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            amount = Decimal(data.get('amount'))  # Amount in rupees
            
            # Validate amount
            if amount <= 0:
                return JsonResponse({'error': 'Invalid amount'}, status=400)
            
            # Create order in your database first
            # order = Order.objects.create(
            #     user=request.user,
            #     amount=amount,
            #     status='pending'
            # )
            
            # Create Razorpay order
            razorpay_client = RazorpayClient()
            razorpay_order = razorpay_client.create_order(
                amount=amount,
                receipt=f"order_123",  # Use your order ID
                notes={
                    'order_id': "123",
                    'customer_name': "John Doe"
                }
            )
            
            # Return order details to frontend
            return JsonResponse({
                'success': True,
                'order_id': razorpay_order['id'],
                'amount': razorpay_order['amount'],
                'currency': razorpay_order['currency'],
                'key_id': settings.RAZORPAY_KEY_ID
            })
            
        except Exception as e:
            logger.error(f"Error creating order: {str(e)}")
            return JsonResponse({'error': str(e)}, status=500)


@method_decorator(csrf_exempt, name='dispatch')
class PaymentCallbackView(View):
    """
    Callback endpoint to verify payment
    POST /api/payment/callback/
    """
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            
            razorpay_order_id = data.get('razorpay_order_id')
            razorpay_payment_id = data.get('razorpay_payment_id')
            razorpay_signature = data.get('razorpay_signature')
            
            # Verify signature
            razorpay_client = RazorpayClient()
            is_valid = razorpay_client.verify_payment_signature(
                razorpay_order_id,
                razorpay_payment_id,
                razorpay_signature
            )
            
            if is_valid:
                # Fetch payment details
                payment = razorpay_client.fetch_payment(razorpay_payment_id)
                
                # Update order in database
                # order = Order.objects.get(razorpay_order_id=razorpay_order_id)
                # order.status = 'completed'
                # order.razorpay_payment_id = razorpay_payment_id
                # order.payment_method = payment.get('method')
                # order.save()
                
                logger.info(f"Payment successful: {razorpay_payment_id}")
                
                return JsonResponse({
                    'success': True,
                    'message': 'Payment verified successfully',
                    'payment_id': razorpay_payment_id
                })
            else:
                logger.warning(f"Invalid signature for order: {razorpay_order_id}")
                return JsonResponse({
                    'success': False,
                    'message': 'Payment verification failed'
                }, status=400)
                
        except Exception as e:
            logger.error(f"Error in payment callback: {str(e)}")
            return JsonResponse({'error': str(e)}, status=500)


@method_decorator(csrf_exempt, name='dispatch')
class WebhookView(View):
    """
    Webhook endpoint for Razorpay events
    POST /api/payment/webhook/
    
    Setup webhook at: https://dashboard.razorpay.com/app/webhooks
    Events to subscribe: payment.authorized, payment.captured, payment.failed, refund.created
    """
    
    def post(self, request):
        try:
            # Get webhook signature
            webhook_signature = request.META.get('HTTP_X_RAZORPAY_SIGNATURE', '')
            webhook_body = request.body.decode('utf-8')
            
            # Verify webhook signature
            expected_signature = hmac.new(
                settings.RAZORPAY_KEY_SECRET.encode('utf-8'),
                webhook_body.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            if webhook_signature != expected_signature:
                logger.warning("Invalid webhook signature")
                return HttpResponse(status=400)
            
            # Parse webhook data
            data = json.loads(webhook_body)
            event = data.get('event')
            payload = data.get('payload', {}).get('payment', {}).get('entity', {})
            
            # Handle different events
            if event == 'payment.captured':
                self._handle_payment_captured(payload)
            elif event == 'payment.failed':
                self._handle_payment_failed(payload)
            elif event == 'refund.created':
                self._handle_refund_created(payload)
            
            return HttpResponse(status=200)
            
        except Exception as e:
            logger.error(f"Webhook error: {str(e)}")
            return HttpResponse(status=500)
    
    def _handle_payment_captured(self, payment_data):
        """Handle payment captured event"""
        payment_id = payment_data.get('id')
        order_id = payment_data.get('order_id')
        amount = payment_data.get('amount') / 100  # Convert paise to rupees
        
        logger.info(f"Payment captured webhook: {payment_id}")
        
        # Update your database
        # order = Order.objects.get(razorpay_order_id=order_id)
        # order.status = 'completed'
        # order.save()
    
    def _handle_payment_failed(self, payment_data):
        """Handle payment failed event"""
        payment_id = payment_data.get('id')
        order_id = payment_data.get('order_id')
        
        logger.warning(f"Payment failed webhook: {payment_id}")
        
        # Update your database
        # order = Order.objects.get(razorpay_order_id=order_id)
        # order.status = 'failed'
        # order.save()
    
    def _handle_refund_created(self, refund_data):
        """Handle refund created event"""
        refund_id = refund_data.get('id')
        payment_id = refund_data.get('payment_id')
        
        logger.info(f"Refund created webhook: {refund_id}")
        
        # Update your database
        # Refund.objects.create(
        #     payment_id=payment_id,
        #     refund_id=refund_id,
        #     amount=refund_data.get('amount') / 100
        # )


class RefundPaymentView(View):
    """
    API endpoint to refund a payment
    POST /api/payment/refund/
    """
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            payment_id = data.get('payment_id')
            amount = data.get('amount')  # Optional, full refund if not provided
            
            razorpay_client = RazorpayClient()
            
            if amount:
                refund = razorpay_client.refund_payment(
                    payment_id,
                    amount=Decimal(amount)
                )
            else:
                refund = razorpay_client.refund_payment(payment_id)
            
            return JsonResponse({
                'success': True,
                'refund_id': refund['id'],
                'status': refund['status']
            })
            
        except Exception as e:
            logger.error(f"Error processing refund: {str(e)}")
            return JsonResponse({'error': str(e)}, status=500)


# ============================================================================
# URL CONFIGURATION - Add to urls.py
# ============================================================================

"""
from django.urls import path
from .payment_gateway import (
    CreateOrderView, PaymentCallbackView, WebhookView, RefundPaymentView
)

urlpatterns = [
    path('api/payment/create-order/', CreateOrderView.as_view(), name='create_order'),
    path('api/payment/callback/', PaymentCallbackView.as_view(), name='payment_callback'),
    path('api/payment/webhook/', WebhookView.as_view(), name='payment_webhook'),
    path('api/payment/refund/', RefundPaymentView.as_view(), name='refund_payment'),
]
"""


# ============================================================================
# MODELS - Example Payment models
# ============================================================================

"""
from django.db import models
from django.contrib.auth.models import User

class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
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


class Refund(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='refunds')
    razorpay_refund_id = models.CharField(max_length=100, unique=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Refund {self.razorpay_refund_id}"
"""


# ============================================================================
# SETTINGS.PY Configuration
# ============================================================================

"""
# Add to settings.py:

# Razorpay Configuration
RAZORPAY_KEY_ID = env('RAZORPAY_KEY_ID', default='rzp_test_xxxxxx')
RAZORPAY_KEY_SECRET = env('RAZORPAY_KEY_SECRET', default='xxxxxx')

# For testing, use test mode keys (rzp_test_)
# For production, use live keys (rzp_live_)
"""


# ============================================================================
# TESTING
# ============================================================================

"""
# Test payment flow:

1. Create order:
   curl -X POST http://localhost:8000/api/payment/create-order/ \
   -H "Content-Type: application/json" \
   -d '{"amount": 100}'

2. Use test cards from Razorpay:
   - Success: 4111 1111 1111 1111
   - Failure: 4000 0000 0000 0002
   - CVV: Any 3 digits
   - Expiry: Any future date

3. After payment, verify callback:
   curl -X POST http://localhost:8000/api/payment/callback/ \
   -H "Content-Type: application/json" \
   -d '{
     "razorpay_order_id": "order_xxx",
     "razorpay_payment_id": "pay_xxx",
     "razorpay_signature": "signature_xxx"
   }'
"""