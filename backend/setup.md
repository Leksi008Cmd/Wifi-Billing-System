# WiFi Billing System - Backend Setup Guide

## Prerequisites

1. **Python 3.8+** installed
2. **PostgreSQL** database server
3. **Redis** server (for Celery)
4. **Git** for version control

## Installation Steps

### 1. Create Virtual Environment

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Database Setup

#### PostgreSQL Setup

```sql
-- Create database
CREATE DATABASE wifi_billing;

-- Create user (optional, you can use default postgres user)
CREATE USER wifi_billing_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE wifi_billing TO wifi_billing_user;
```

#### Environment Configuration

```bash
# Copy environment file
cp .env.example .env

# Edit .env file with your settings
notepad .env  # On Windows
nano .env      # On Linux/Mac
```

**Important settings to update:**
- `SECRET_KEY`: Generate a new secret key
- Database credentials (DB_NAME, DB_USER, DB_PASSWORD, etc.)
- M-Pesa credentials (if using M-Pesa)
- Email settings (if using email notifications)

### 4. Database Migrations

```bash
# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create superuser (admin account)
python manage.py createsuperuser
```

### 5. Collect Static Files

```bash
python manage.py collectstatic
```

### 6. Start Development Server

```bash
# Start Django development server
python manage.py runserver

# Server will be available at http://127.0.0.1:8000
```

## API Endpoints

### Authentication
- `POST /api/auth/login/` - User login
- `POST /api/auth/logout/` - User logout
- `GET /api/auth/user/` - Get current user

### Billing Endpoints
- `GET /api/billing/dashboard/` - Dashboard statistics
- `GET /api/billing/users/` - User management
- `GET /api/billing/plans/` - Internet plans
- `GET /api/billing/subscriptions/` - User subscriptions
- `GET /api/billing/transactions/` - Payment transactions
- `GET /api/billing/advertisements/` - Advertisement management
- `GET /api/billing/sms/` - SMS logs
- `GET /api/billing/loyalty-points/` - Loyalty points
- `GET /api/billing/leads/` - Customer leads
- `GET /api/billing/tickets/` - Support tickets

### Finance Endpoints
- `GET /api/payments/dashboard/` - Finance dashboard
- `GET /api/payments/shares/` - Business shares
- `GET /api/payments/sales-agents/` - Sales team
- `GET /api/payments/commissions/` - Commission tracking
- `GET /api/payments/expenses/` - Expense management
- `GET /api/payments/revenue-shares/` - Revenue distribution
- `GET /api/payments/payment-methods/` - Payment methods
- `GET /api/payments/financial-reports/` - Financial reports

### Networking Endpoints
- `GET /api/networking/dashboard/` - Network dashboard
- `GET /api/networking/routers/` - Router management
- `GET /api/networking/ip-pools/` - IP pool management
- `GET /api/networking/hotspot-profiles/` - Hotspot profiles
- `GET /api/networking/bandwidth-profiles/` - Bandwidth profiles
- `GET /api/networking/fup-policies/` - Fair usage policies
- `GET /api/networking/radius-configs/` - RADIUS configuration
- `GET /api/networking/roaming-groups/` - Roaming groups
- `GET /api/networking/hotspot-sessions/` - Active sessions
- `GET /api/networking/network-logs/` - Network logs

### Management Endpoints
- `GET /api/management/dashboard/` - Management dashboard
- `GET /api/management/analytics/` - Analytics data
- `GET /api/management/reports/` - System reports
- `GET /api/management/system-settings/` - System settings
- `GET /api/management/system-logs/` - System logs
- `GET /api/management/backups/` - Backup management
- `GET /api/management/notifications/` - User notifications
- `GET /api/management/dashboard-widgets/` - Dashboard widgets
- `GET /api/management/maintenance-mode/` - Maintenance mode

## M-Pesa Integration

### Setup M-Pesa Daraja API

1. **Get M-Pesa API credentials** from Safaricom Developer Portal:
   - Consumer Key
   - Consumer Secret
   - Passkey
   - Shortcode (Paybill or Till Number)

2. **Configure callback URL**:
   - Set your callback URL in M-Pesa portal
   - Example: `https://yourdomain.com/api/payments/mpesa-callback/`

3. **Update environment variables**:
   ```env
   MPESA_CONSUMER_KEY=your_consumer_key
   MPESA_CONSUMER_SECRET=your_consumer_secret
   MPESA_PASSKEY=your_passkey
   MPESA_SHORTCODE=174379
   MPESA_CALLBACK_URL=https://yourdomain.com/api/payments/mpesa-callback/
   ```

### Test M-Pesa Integration

```python
# Test STK Push
from payments.mpesa import MpesaService

mpesa = MpesaService()
result = mpesa.initiate_stk_push(
    phone_number="0712345678",
    amount=10,
    account_reference="WiFi Test",
    transaction_desc="WiFi Plan Payment"
)
```

## MikroTik Integration

### Router Configuration

1. **Enable API access** on MikroTik router:
   - Go to IP -> Services
   - Enable API service on port 8728 (or 8729 for SSL)
   - Set allowed IP addresses

2. **Add router in admin panel**:
   - Navigate to Admin -> Networking -> Routers
   - Add router details (IP, username, password)
   - Test connection

### Router Features

- **Hotspot Management**: Create and manage hotspot users
- **Bandwidth Control**: Apply speed limits and queues
- **Session Monitoring**: Track active user sessions
- **IP Pool Management**: Manage DHCP IP ranges
- **System Monitoring**: Get router statistics and logs

## Production Deployment

### 1. Web Server (Gunicorn)

```bash
# Install Gunicorn
pip install gunicorn

# Start application
gunicorn wifi_billing.wsgi:application --bind 0.0.0.0:8000
```

### 2. Reverse Proxy (Nginx)

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location /static/ {
        alias /path/to/project/staticfiles/;
    }

    location /media/ {
        alias /path/to/project/media/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 3. Process Manager (Systemd)

```ini
# /etc/systemd/system/wifi-billing.service
[Unit]
Description=WiFi Billing System
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/project/backend
Environment="PATH=/path/to/project/backend/venv/bin"
ExecStart=/path/to/project/backend/venv/bin/gunicorn wifi_billing.wsgi:application --workers 3 --bind unix:/run/wifi-billing.sock

[Install]
WantedBy=multi-user.target
```

### 4. Background Tasks (Celery)

```bash
# Start Celery worker
celery -A wifi_billing worker -l info

# Start Celery beat (scheduler)
celery -A wifi_billing beat -l info
```

## Security Considerations

1. **Environment Variables**: Never commit `.env` file to version control
2. **Database Security**: Use strong passwords and restrict access
3. **API Security**: Use HTTPS in production
4. **Firewall**: Configure firewall to allow only necessary ports
5. **Regular Updates**: Keep Django and dependencies updated

## Monitoring and Logging

### Logs Location
- Django logs: `logs/wifi_billing.log`
- Error logs: Check Django admin for system logs
- Network logs: Available in admin panel

### Monitoring
- Use Django Debug Toolbar in development
- Monitor database performance
- Track API response times
- Set up alerts for errors

## Troubleshooting

### Common Issues

1. **Database Connection Error**:
   - Check PostgreSQL is running
   - Verify database credentials in `.env`

2. **M-Pesa API Error**:
   - Verify API credentials
   - Check callback URL is accessible
   - Ensure phone number format is correct

3. **MikroTik Connection Error**:
   - Check router IP and credentials
   - Verify API service is enabled
   - Check firewall settings

4. **Static Files Not Loading**:
   - Run `python manage.py collectstatic`
   - Check static files configuration

### Debug Mode

```bash
# Enable debug mode in .env
DEBUG=True

# Check Django settings
python manage.py check

# Test database connection
python manage.py dbshell
```

## Support

For issues and questions:
1. Check Django admin error logs
2. Review system logs
3. Test API endpoints with tools like Postman
4. Check MikroTik router logs
5. Verify M-Pesa callback responses

---

**Next Steps**:
1. Set up development environment
2. Configure database and environment
3. Test basic functionality
4. Integrate with MikroTik router
5. Set up M-Pesa payments
6. Deploy to production
