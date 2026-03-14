from django.core.management.base import BaseCommand
from billing.models import InternetPlan

class Command(BaseCommand):
    help = 'Create WiFi plans for users'

    def handle(self, *args, **options):
        plans_data = [
            {
                'name': '30 Minutes',
                'price': 5,
                'duration_minutes': 30,
                'speed_limit_mbps': 2,
                'description': '30 minutes of high-speed internet access',
                'is_active': True
            },
            {
                'name': '1 Hour',
                'price': 10,
                'duration_minutes': 60,
                'speed_limit_mbps': 3,
                'description': '1 hour of high-speed internet access',
                'is_active': True
            },
            {
                'name': '3 Hours',
                'price': 30,
                'duration_minutes': 180,
                'speed_limit_mbps': 4,
                'description': '3 hours of high-speed internet access',
                'is_active': True
            },
            {
                'name': '6 Hours',
                'price': 50,
                'duration_minutes': 360,
                'speed_limit_mbps': 5,
                'description': '6 hours of high-speed internet access',
                'is_active': True
            },
            {
                'name': '24 Hours',
                'price': 90,
                'duration_minutes': 1440,
                'speed_limit_mbps': 6,
                'description': '24 hours of high-speed internet access',
                'is_active': True
            },
            {
                'name': '1 Week',
                'price': 250,
                'duration_minutes': 10080,
                'speed_limit_mbps': 8,
                'description': '1 week of high-speed internet access',
                'is_active': True
            },
            {
                'name': '1 Month',
                'price': 1000,
                'duration_minutes': 43200,
                'speed_limit_mbps': 10,
                'description': '1 month of high-speed internet access',
                'is_active': True
            }
        ]
        
        self.stdout.write('Creating WiFi plans...')
        
        for plan_data in plans_data:
            plan, created = InternetPlan.objects.get_or_create(
                name=plan_data['name'],
                defaults=plan_data
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'✅ Created: {plan.name} - KSh {plan.price}'))
            else:
                self.stdout.write(self.style.WARNING(f'⚠️  Already exists: {plan.name} - KSh {plan.price}'))
        
        total_plans = InternetPlan.objects.count()
        self.stdout.write(self.style.SUCCESS(f'\n🎉 Total plans in database: {total_plans}'))
        self.stdout.write(self.style.SUCCESS('📱 Users can now see plans on hotspot page!'))
