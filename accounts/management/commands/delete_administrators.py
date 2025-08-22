from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = 'Delete all administrator users from the database'

    def handle(self, *args, **options):
        # Find all administrator users (superusers)
        admin_users = User.objects.filter(is_superuser=True)
        
        if not admin_users.exists():
            self.stdout.write(
                self.style.WARNING('No administrator users found in the database.')
            )
            return
        
        # Display users that will be deleted
        self.stdout.write('The following administrator users will be deleted:')
        for user in admin_users:
            self.stdout.write(f'- ID: {user.id}, Username: {user.username}, Email: {user.email}')
        
        # Count total users
        total_count = admin_users.count()
        
        # Delete all administrator users
        deleted_count, _ = admin_users.delete()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully deleted {deleted_count} administrator users from the database.'
            )
        )
