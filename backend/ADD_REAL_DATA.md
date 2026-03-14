# Adding Real Data to WiFi Billing System

## 🎯 System Status: READY FOR YOUR DATA

The database has been completely reset and is now ready for your real data. All sample data has been removed.

---

## 📱 Access Points

**Admin Interface:** http://127.0.0.1:8000/admin/
- **Username:** admin
- **Password:** [your password]
- **Use this to add all your real data**

**Hotspot Portal:** http://127.0.0.1:8000/hotspot/
- **This will show "No plans found" until you add plans**

**Main Dashboard:** http://127.0.0.1:8000/
- **Will show all zeros until you add data**

---

## 📊 Step-by-Step Data Entry

### 1. Add Internet Plans (Most Important)
1. Go to: http://127.0.0.1:8000/admin/
2. Login with admin credentials
3. Click **"Internet Plans"** under **BILLING**
4. Click **"ADD INTERNET PLAN"**
5. Fill in your real plan details:
   - **Name:** "1 Hour Basic", "Daily Pass", etc.
   - **Price:** Your actual prices (e.g., 50, 100, 200)
   - **Duration Minutes:** 60, 1440, etc.
   - **Speed Limit Mbps:** 5, 10, 20, etc.
   - **Data Limit MB:** Leave blank for unlimited
   - **Description:** Plan description
   - **Is Active:** ✅ Check this box
6. Click **"SAVE"**

### 2. Add Payment Methods
1. Go to **"Payment methods"** under **PAYMENTS**
2. Click **"ADD PAYMENT METHOD"**
3. Add your payment options:
   - **Name:** "M-Pesa", "Cash", "Card"
   - **Method Type:** Choose appropriate type
   - **Is Active:** ✅ Check this box
4. Click **"SAVE"**

### 3. Add Network Routers (If using MikroTik)
1. Go to **"Routers"** under **NETWORKING**
2. Click **"ADD ROUTER"**
3. Enter your router details:
   - **Name:** "Main Router", "Office Router"
   - **IP Address:** Your router IP (e.g., 192.168.88.1)
   - **Username:** Router admin username
   - **Password:** Router admin password
   - **Port:** 8728 (default MikroTik API port)
4. Click **"SAVE"**

### 4. Add Users (Optional - Users created automatically)
1. Go to **"Users"** under **BILLING**
2. Click **"ADD USER"**
3. Enter user details:
   - **Username:** Phone number or username
   - **Phone:** Phone number
   - **Email:** User email
   - **Is Active:** ✅ Check this box
4. Click **"SAVE"**

---

## 🚀 After Adding Data

### Test Your Hotspot Portal:
1. Go to: http://127.0.0.1:8000/hotspot/
2. You should see your real plans displayed
3. Select a plan to test the payment flow

### Check Your Dashboard:
1. Go to: http://127.0.0.1:8000/
2. You should see real statistics updating as users connect

---

## 💡 Pro Tips

**Plan Pricing Strategy:**
- Start with affordable plans (KSh 50-100)
- Offer time-based plans (1 hour, 1 day, 1 week)
- Consider data-based plans for heavy users

**Router Setup:**
- Test router connection before going live
- Ensure API port is accessible
- Set up bandwidth profiles per plan

**Payment Methods:**
- Enable M-Pesa for Kenyan customers
- Add cash payment option for walk-in customers
- Consider mobile money alternatives

---

## 🔧 API Testing

After adding plans, test the API:
```bash
# Check plans API
curl http://127.0.0.1:8000/api/payments/hotspot/plans/

# Check dashboard stats
curl http://127.0.0.1:8000/api/billing/public/dashboard-stats/
```

---

## 📞 Need Help?

The system is now ready for your real data. Add your plans first, then test the hotspot portal to ensure everything works as expected!

**Current Status:** ✅ Fresh database ready for your data
