"""
Django Cronjob Management Command
===================================
Place this file in: yourapp/management/commands/cronjobs.py

Usage:
    python manage.py cronjobs

Setup with crontab:
    0 2 * * * cd /path/to/project && python manage.py cronjobs >> /var/log/cronjob.log 2>&1
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Count, Sum
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run scheduled cronjobs for various maintenance tasks'

    def add_arguments(self, parser):
        parser.add_argument(
            '--task',
            type=str,
            help='Specific task to run (cleanup, backup, reports, notifications)',
        )

    def handle(self, *args, **options):
        """Main handler that runs all cronjob tasks"""
        task = options.get('task')
        
        if task:
            # Run specific task
            self.run_specific_task(task)
        else:
            # Run all tasks
            self.run_all_tasks()

    def run_all_tasks(self):
        """Run all cronjob tasks"""
        self.stdout.write(self.style.SUCCESS(f'Starting cronjobs at {timezone.now()}'))
        
        try:
            self.cleanup_old_data()
            self.send_daily_reports()
            self.check_expiring_subscriptions()
            self.backup_database()
            
            self.stdout.write(self.style.SUCCESS('All cronjobs completed successfully'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error running cronjobs: {str(e)}'))
            logger.error(f'Cronjob error: {str(e)}')

    def run_specific_task(self, task):
        """Run a specific task"""
        task_map = {
            'cleanup': self.cleanup_old_data,
            'backup': self.backup_database,
            'reports': self.send_daily_reports,
            'notifications': self.check_expiring_subscriptions,
        }
        
        if task in task_map:
            self.stdout.write(self.style.SUCCESS(f'Running task: {task}'))
            task_map[task]()
        else:
            self.stdout.write(self.style.ERROR(f'Unknown task: {task}'))

    def cleanup_old_data(self):
        """Clean up old records from database"""
        self.stdout.write('Running cleanup task...')
        
        # Example: Delete logs older than 30 days
        # from yourapp.models import Log
        # cutoff_date = timezone.now() - timedelta(days=30)
        # deleted_count = Log.objects.filter(created_at__lt=cutoff_date).delete()[0]
        # self.stdout.write(f'Deleted {deleted_count} old log entries')
        
        # Example: Clear expired sessions
        from django.contrib.sessions.models import Session
        Session.objects.filter(expire_date__lt=timezone.now()).delete()
        self.stdout.write('Cleared expired sessions')

    def send_daily_reports(self):
        """Generate and send daily reports"""
        self.stdout.write('Generating daily reports...')
        
        # Example: Send admin summary email
        # from yourapp.models import Order, User
        # 
        # today = timezone.now().date()
        # new_users = User.objects.filter(date_joined__date=today).count()
        # new_orders = Order.objects.filter(created_at__date=today).count()
        # revenue = Order.objects.filter(
        #     created_at__date=today,
        #     status='completed'
        # ).aggregate(total=Sum('amount'))['total'] or 0
        # 
        # message = f"""
        # Daily Report for {today}
        # 
        # New Users: {new_users}
        # New Orders: {new_orders}
        # Revenue: ₹{revenue}
        # """
        # 
        # send_mail(
        #     subject=f'Daily Report - {today}',
        #     message=message,
        #     from_email=settings.DEFAULT_FROM_EMAIL,
        #     recipient_list=[settings.ADMIN_EMAIL],
        #     fail_silently=False,
        # )
        
        self.stdout.write('Daily reports sent')

    def check_expiring_subscriptions(self):
        """Check and notify users about expiring subscriptions"""
        self.stdout.write('Checking expiring subscriptions...')
        
        # Example: Notify users 7 days before expiry
        # from yourapp.models import Subscription
        # 
        # warning_date = timezone.now() + timedelta(days=7)
        # expiring_soon = Subscription.objects.filter(
        #     expires_at__date=warning_date.date(),
        #     is_active=True
        # )
        # 
        # for subscription in expiring_soon:
        #     send_mail(
        #         subject='Your subscription is expiring soon',
        #         message=f'Your subscription expires on {subscription.expires_at.date()}',
        #         from_email=settings.DEFAULT_FROM_EMAIL,
        #         recipient_list=[subscription.user.email],
        #         fail_silently=False,
        #     )
        
        self.stdout.write('Expiration notifications sent')

    def backup_database(self):
        """Create database backup"""
        self.stdout.write('Creating database backup...')
        
        # Example: Create a database dump
        # import subprocess
        # from django.conf import settings
        # 
        # db = settings.DATABASES['default']
        # backup_file = f"/backups/db_backup_{timezone.now().strftime('%Y%m%d_%H%M%S')}.sql"
        # 
        # if db['ENGINE'] == 'django.db.backends.postgresql':
        #     cmd = f"pg_dump -U {db['USER']} -h {db['HOST']} {db['NAME']} > {backup_file}"
        #     subprocess.run(cmd, shell=True, check=True)
        # elif db['ENGINE'] == 'django.db.backends.mysql':
        #     cmd = f"mysqldump -u {db['USER']} -p{db['PASSWORD']} {db['NAME']} > {backup_file}"
        #     subprocess.run(cmd, shell=True, check=True)
        
        self.stdout.write('Database backup completed')


# Alternative: Using Django-Crontab package
"""
If you prefer using django-crontab package:

1. Install: pip install django-crontab

2. Add to settings.py:
   INSTALLED_APPS = [
       ...
       'django_crontab',
   ]

3. Define cronjobs in settings.py:
   CRONJOBS = [
       ('0 2 * * *', 'yourapp.cron.cleanup_old_data'),
       ('0 8 * * *', 'yourapp.cron.send_daily_reports'),
       ('*/30 * * * *', 'yourapp.cron.check_notifications'),  # Every 30 mins
   ]

4. Add cronjobs to crontab:
   python manage.py crontab add

5. List active cronjobs:
   python manage.py crontab show

6. Remove cronjobs:
   python manage.py crontab remove
"""


# Alternative: Using Celery Beat (for complex scheduling)
"""
If you need more advanced scheduling, use Celery Beat:

1. Install: pip install celery redis

2. Create celery.py in your project directory:
   from celery import Celery
   from celery.schedules import crontab
   
   app = Celery('yourproject')
   app.config_from_object('django.conf:settings', namespace='CELERY')
   app.autodiscover_tasks()
   
   app.conf.beat_schedule = {
       'cleanup-every-night': {
           'task': 'yourapp.tasks.cleanup_old_data',
           'schedule': crontab(hour=2, minute=0),
       },
       'reports-every-morning': {
           'task': 'yourapp.tasks.send_daily_reports',
           'schedule': crontab(hour=8, minute=0),
       },
   }

3. Create tasks.py in your app:
   from celery import shared_task
   
   @shared_task
   def cleanup_old_data():
       # Your cleanup logic
       pass

4. Run Celery worker and beat:
   celery -A yourproject worker -l info
   celery -A yourproject beat -l info
"""