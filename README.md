# WiFi Billing System - Frontend

A modern, mobile-friendly frontend for a WiFi billing system with MikroTik integration and M-Pesa payments.

## Features

### Admin Dashboard
- **Dashboard**: Real-time statistics, revenue charts, recent transactions
- **Management**: Users, Internet Plans, Ads, SMS, Loyalty Points, Leads, Support Tickets
- **Finance**: Transactions, Shares, Sales Team management
- **Analytics**: Reports and Advanced Analytics with interactive charts
- **Networking**: Routers, Roaming, RADIUS, IPv4 Networks, FUP, Bandwidth, Hotspot Designs

### Mobile Hotspot Portal
- **Responsive Design**: Optimized for mobile devices
- **Plan Selection**: Interactive plan cards with pricing
- **M-Pesa Integration**: STK Push payment simulation
- **Real-time Updates**: Payment processing countdown and status
- **User-friendly Interface**: Modern, intuitive design

## Technology Stack

- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **UI Framework**: Bootstrap 5
- **Icons**: Font Awesome 6
- **Charts**: Chart.js
- **Design**: Responsive, mobile-first approach

## File Structure

```
wifi billing system 001/
├── index.html                 # Admin Dashboard
├── hotspot-login.html         # Mobile Hotspot Portal
├── css/
│   ├── style.css             # Admin Dashboard Styles
│   └── hotspot.css           # Hotspot Portal Styles
├── js/
│   ├── app.js                # Admin Dashboard JavaScript
│   └── hotspot.js            # Hotspot Portal JavaScript
└── README.md                 # This file
```

## Getting Started

### 1. Open the Admin Dashboard
Open `index.html` in your web browser to access the admin dashboard.

### 2. Open the Hotspot Portal
Open `hotspot-login.html` in your web browser to see the mobile hotspot login portal.

## Pages and Features

### Admin Dashboard Pages

1. **Dashboard**
   - Total users, online users, daily sales
   - Revenue overview chart
   - Recent transactions table

2. **Users Management**
   - User listing with status
   - Add/edit/suspend users
   - Plan assignment

3. **Internet Plans**
   - Plan cards with pricing
   - Add/edit/delete plans
   - Speed and data limits

4. **Transactions**
   - Transaction history
   - Payment method tracking
   - Export functionality

5. **Routers**
   - Router status monitoring
   - MikroTik integration interface
   - Configuration options

6. **Analytics & Reports**
   - Revenue charts
   - Usage statistics
   - Performance metrics

### Hotspot Portal Features

1. **Plan Selection**
   - Interactive plan cards
   - Visual feedback on selection
   - Pricing display

2. **Payment Process**
   - Phone number validation
   - M-Pesa STK Push simulation
   - Real-time payment status

3. **User Experience**
   - Smooth animations
   - Progress indicators
   - Success confirmation

## Design Features

### Responsive Design
- Mobile-first approach
- Tablet and desktop optimization
- Touch-friendly interface

### Modern UI Elements
- Gradient backgrounds
- Card-based layouts
- Smooth transitions
- Interactive hover states

### Accessibility
- Semantic HTML5
- ARIA labels
- Keyboard navigation support
- High contrast colors

## Customization

### Colors and Branding
Edit the CSS variables in `css/style.css` and `css/hotspot.css`:

```css
:root {
    --primary-color: #007bff;
    --secondary-color: #6c757d;
    --success-color: #28a745;
    /* ... other colors */
}
```

### Adding New Pages
1. Add page content method in `js/app.js`
2. Update navigation in `index.html`
3. Add page-specific styling if needed

### Modifying Plans
Edit the plan cards in `hotspot-login.html`:
- Update plan names and prices
- Modify duration and features
- Add new plan options

## Browser Support

- Chrome 60+
- Firefox 55+
- Safari 12+
- Edge 79+

## Integration Notes

### Backend Integration
The frontend is designed to integrate with:
- Django/Python backend
- MikroTik RouterOS API
- M-Pesa Daraja API
- PostgreSQL/MySQL database

### API Endpoints
Key endpoints to implement:
- `/api/users/` - User management
- `/api/plans/` - Plan management
- `/api/payments/` - Payment processing
- `/api/routers/` - Router control

## Security Considerations

- Input validation on forms
- CSRF protection
- XSS prevention
- Secure payment processing

## Performance

- Optimized CSS and JavaScript
- Lazy loading for charts
- Efficient DOM manipulation
- Minimal external dependencies

## Future Enhancements

- Real-time notifications
- Dark mode support
- Multi-language support
- Advanced filtering
- Bulk operations
- Export to PDF/Excel

## Support

For issues or questions:
1. Check the browser console for errors
2. Ensure all files are in the correct directory
3. Verify internet connection for CDN resources

---

**Note**: This is a frontend-only implementation. Backend integration is required for full functionality including:
- User authentication
- Database operations
- M-Pesa payment processing
- MikroTik router control
- Real-time data updates
