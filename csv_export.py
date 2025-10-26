"""
Django CSV Export Functionality
================================
Place this file in: yourapp/csv_export.py

This module provides CSV export functionality for Django models.
"""

import csv
from django.http import HttpResponse, StreamingHttpResponse
from django.core.management.base import BaseCommand
from django.db.models import QuerySet
from django.utils import timezone
from io import StringIO
import os


class CSVExporter:
    """Utility class for exporting Django models to CSV"""
    
    def __init__(self, queryset, filename=None, fields=None, headers=None):
        """
        Initialize CSV exporter
        
        Args:
            queryset: Django QuerySet to export
            filename: Name of the CSV file (default: model_name_export.csv)
            fields: List of field names to include (default: all fields)
            headers: Custom header names (default: field names)
        """
        self.queryset = queryset
        self.model = queryset.model
        self.filename = filename or f"{self.model._meta.model_name}_export_{timezone.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        # Get all field names if not specified
        if fields is None:
            self.fields = [field.name for field in self.model._meta.fields]
        else:
            self.fields = fields
        
        # Use field names as headers if not specified
        self.headers = headers or self.fields

    def get_row_data(self, obj):
        """Extract data from object for CSV row"""
        row = []
        for field in self.fields:
            value = getattr(obj, field, '')
            
            # Handle None values
            if value is None:
                row.append('')
            # Handle datetime objects
            elif hasattr(value, 'strftime'):
                row.append(value.strftime('%Y-%m-%d %H:%M:%S'))
            # Handle foreign keys
            elif hasattr(value, 'pk'):
                row.append(str(value))
            else:
                row.append(str(value))
        
        return row

    def export_to_response(self):
        """
        Export to HTTP response (for views)
        Returns an HttpResponse with CSV file
        """
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{self.filename}"'
        
        writer = csv.writer(response)
        
        # Write headers
        writer.writerow(self.headers)
        
        # Write data rows
        for obj in self.queryset:
            writer.writerow(self.get_row_data(obj))
        
        return response

    def export_to_file(self, filepath=None):
        """
        Export to file on disk
        
        Args:
            filepath: Full path where to save the file
        """
        if filepath is None:
            filepath = os.path.join('/tmp', self.filename)
        
        with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write headers
            writer.writerow(self.headers)
            
            # Write data rows
            for obj in self.queryset:
                writer.writerow(self.get_row_data(obj))
        
        return filepath

    def export_streaming(self):
        """
        Export as streaming response (for large datasets)
        Returns a StreamingHttpResponse
        """
        def generate_rows():
            # Create a pseudo-buffer for CSV writer
            pseudo_buffer = StringIO()
            writer = csv.writer(pseudo_buffer)
            
            # Yield headers
            writer.writerow(self.headers)
            yield pseudo_buffer.getvalue()
            pseudo_buffer.seek(0)
            pseudo_buffer.truncate(0)
            
            # Yield data rows
            for obj in self.queryset.iterator():  # Use iterator for memory efficiency
                writer.writerow(self.get_row_data(obj))
                yield pseudo_buffer.getvalue()
                pseudo_buffer.seek(0)
                pseudo_buffer.truncate(0)
        
        response = StreamingHttpResponse(generate_rows(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{self.filename}"'
        
        return response


# ============================================================================
# VIEW EXAMPLES - Add these to your views.py
# ============================================================================

"""
# Example 1: Basic CSV export view
from django.views import View
from .models import YourModel

class ExportCSVView(View):
    def get(self, request):
        queryset = YourModel.objects.all()
        exporter = CSVExporter(queryset)
        return exporter.export_to_response()


# Example 2: Export with custom fields and filters
from django.views import View
from .models import Order

class ExportOrdersView(View):
    def get(self, request):
        # Get query parameters
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        status = request.GET.get('status')
        
        # Filter queryset
        queryset = Order.objects.all()
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__lte=end_date)
        if status:
            queryset = queryset.filter(status=status)
        
        # Export with specific fields
        exporter = CSVExporter(
            queryset,
            filename='orders_export.csv',
            fields=['id', 'order_number', 'customer_name', 'total_amount', 'status', 'created_at'],
            headers=['Order ID', 'Order Number', 'Customer', 'Amount', 'Status', 'Date']
        )
        
        return exporter.export_to_response()


# Example 3: Streaming export for large datasets
from django.views import View
from .models import Transaction

class ExportLargeDatasetView(View):
    def get(self, request):
        queryset = Transaction.objects.all().order_by('-created_at')
        exporter = CSVExporter(queryset)
        return exporter.export_streaming()


# Example 4: API endpoint with Django REST Framework
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

class ExportAPIView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        model_name = request.query_params.get('model')
        
        if model_name == 'users':
            from .models import User
            queryset = User.objects.all()
        elif model_name == 'orders':
            from .models import Order
            queryset = Order.objects.all()
        else:
            return Response({'error': 'Invalid model'}, status=400)
        
        exporter = CSVExporter(queryset)
        return exporter.export_to_response()
"""


# ============================================================================
# URL CONFIGURATION - Add these to your urls.py
# ============================================================================

"""
from django.urls import path
from .views import ExportCSVView, ExportOrdersView, ExportLargeDatasetView

urlpatterns = [
    path('export/csv/', ExportCSVView.as_view(), name='export_csv'),
    path('export/orders/', ExportOrdersView.as_view(), name='export_orders'),
    path('export/large/', ExportLargeDatasetView.as_view(), name='export_large'),
]
"""


# ============================================================================
# MANAGEMENT COMMAND - For scheduled CSV exports via cronjob
# ============================================================================

class Command(BaseCommand):
    """
    Management command for exporting data to CSV
    Place this in: yourapp/management/commands/export_csv.py
    
    Usage:
        python manage.py export_csv --model Order --output /path/to/file.csv
    """
    help = 'Export model data to CSV file'

    def add_arguments(self, parser):
        parser.add_argument('--model', type=str, help='Model name to export')
        parser.add_argument('--output', type=str, help='Output file path')
        parser.add_argument('--fields', type=str, help='Comma-separated field names')

    def handle(self, *args, **options):
        model_name = options.get('model')
        output_path = options.get('output')
        fields = options.get('fields')
        
        if not model_name:
            self.stdout.write(self.style.ERROR('Model name is required'))
            return
        
        # Import the model dynamically
        from django.apps import apps
        try:
            model = apps.get_model('yourapp', model_name)
        except LookupError:
            self.stdout.write(self.style.ERROR(f'Model {model_name} not found'))
            return
        
        # Get queryset
        queryset = model.objects.all()
        
        # Parse fields if provided
        field_list = fields.split(',') if fields else None
        
        # Create exporter
        exporter = CSVExporter(
            queryset,
            filename=f"{model_name.lower()}_export.csv",
            fields=field_list
        )
        
        # Export to file
        filepath = exporter.export_to_file(output_path)
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully exported {queryset.count()} records to {filepath}')
        )


# ============================================================================
# ADVANCED: CSV Export with Related Data
# ============================================================================

class AdvancedCSVExporter(CSVExporter):
    """Extended CSV exporter with support for related fields"""
    
    def get_row_data(self, obj):
        """Extract data including related fields"""
        row = []
        for field in self.fields:
            # Handle nested fields (e.g., 'user__email', 'order__customer__name')
            if '__' in field:
                parts = field.split('__')
                value = obj
                for part in parts:
                    value = getattr(value, part, None)
                    if value is None:
                        break
            else:
                value = getattr(obj, field, '')
            
            # Handle None values
            if value is None:
                row.append('')
            # Handle datetime objects
            elif hasattr(value, 'strftime'):
                row.append(value.strftime('%Y-%m-%d %H:%M:%S'))
            # Handle many-to-many fields
            elif hasattr(value, 'all'):
                row.append(', '.join(str(item) for item in value.all()))
            # Handle foreign keys
            elif hasattr(value, 'pk'):
                row.append(str(value))
            else:
                row.append(str(value))
        
        return row


"""
# Example usage with related fields:
from .models import Order

queryset = Order.objects.select_related('customer', 'shipping_address').all()

exporter = AdvancedCSVExporter(
    queryset,
    fields=[
        'id',
        'order_number',
        'customer__email',
        'customer__first_name',
        'customer__last_name',
        'shipping_address__city',
        'total_amount',
        'status'
    ],
    headers=[
        'Order ID',
        'Order Number',
        'Customer Email',
        'First Name',
        'Last Name',
        'City',
        'Total',
        'Status'
    ]
)

return exporter.export_to_response()
"""