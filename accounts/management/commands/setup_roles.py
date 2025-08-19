from django.core.management.base import BaseCommand
from accounts.models import Role

class Command(BaseCommand):
    help = 'Create default user roles'

    def handle(self, *args, **options):
        # Create default roles
        roles_data = [
            {
                'name': 'Administrator',
                'description': 'Full system access with all permissions',
                'can_view_users': True,
                'can_add_users': True,
                'can_edit_users': True,
                'can_delete_users': True,
                'can_manage_roles': True,
            },
            {
                'name': 'Manager',
                'description': 'Can manage users but not system settings',
                'can_view_users': True,
                'can_add_users': True,
                'can_edit_users': True,
                'can_delete_users': False,
                'can_manage_roles': False,
            },
            {
                'name': 'Editor',
                'description': 'Can view and edit users',
                'can_view_users': True,
                'can_add_users': False,
                'can_edit_users': True,
                'can_delete_users': False,
                'can_manage_roles': False,
            },
            {
                'name': 'Viewer',
                'description': 'Read-only access to user information',
                'can_view_users': True,
                'can_add_users': False,
                'can_edit_users': False,
                'can_delete_users': False,
                'can_manage_roles': False,
            },
            {
                'name': 'User',
                'description': 'Basic user with no administrative privileges',
                'can_view_users': False,
                'can_add_users': False,
                'can_edit_users': False,
                'can_delete_users': False,
                'can_manage_roles': False,
            },
        ]

        for role_data in roles_data:
            role, created = Role.objects.get_or_create(
                name=role_data['name'],
                defaults=role_data
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Successfully created role: {role.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Role already exists: {role.name}')
                )

        self.stdout.write(
            self.style.SUCCESS('Default roles setup completed!')
        )
