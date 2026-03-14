// WiFi Billing System - Admin Dashboard JavaScript

class WiFiBillingSystem {
    constructor() {
        this.currentPage = 'dashboard';
        this.charts = {};
        this.apiBase = '/api';
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadDashboard();
    }

    setupEventListeners() {
        // Sidebar toggle
        const sidebarToggle = document.getElementById('sidebarCollapse');
        if (sidebarToggle) {
            sidebarToggle.addEventListener('click', () => {
                document.getElementById('sidebar').classList.toggle('active');
                document.getElementById('content').classList.toggle('active');
            });
        }

        // Navigation links
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const page = link.dataset.page;
                if (page) {
                    this.loadPage(page);
                }
            });
        });

        // Handle window resize
        window.addEventListener('resize', () => {
            this.handleResize();
        });
    }

    async loadDashboard() {
        try {
            // Load dashboard statistics from public API
            const response = await this.fetchAPI('/billing/public/dashboard-stats/');
            
            if (response.success) {
                const data = response.data;
                this.updateStatCard('total-users', data.users.total_users);
                this.updateStatCard('active-users', data.users.active_users);
                this.updateStatCard('new-users-today', data.users.new_users_today);
                this.updateStatCard('today-revenue', data.revenue.today_revenue, 'KSh');
                this.updateStatCard('month-revenue', data.revenue.month_revenue, 'KSh');
                this.updateStatCard('total-transactions', data.transactions.total_transactions);
                this.updateStatCard('active-sessions', data.subscriptions.active_subscriptions);
                this.updateStatCard('online-routers', data.plans.active_plans);
            }
            
            // Load additional dashboard data
            this.loadRecentTransactions();
            this.initializeCharts();
        } catch (error) {
            console.error('Error loading dashboard:', error);
            this.displayFallbackData();
            this.loadRecentTransactions();
            this.initializeCharts();
        }
    }

    async fetchAPI(endpoint) {
        const response = await fetch(this.apiBase + endpoint);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return await response.json();
    }

    updateStatCard(elementId, value, prefix = '') {
        const element = document.getElementById(elementId);
        if (element) {
            element.textContent = prefix + this.formatNumber(value);
        }
    }

    formatNumber(num) {
        if (num >= 1000000) {
            return (num / 1000000).toFixed(1) + 'M';
        } else if (num >= 1000) {
            return (num / 1000).toFixed(1) + 'K';
        }
        return num.toString();
    }

    displayFallbackData() {
        // Fallback data when API is not available
        this.updateStatCard('total-users', 1248);
        this.updateStatCard('active-users', 856);
        this.updateStatCard('new-users-today', 12);
        this.updateStatCard('today-revenue', 45670, 'KSh');
        this.updateStatCard('month-revenue', 1234567, 'KSh');
        this.updateStatCard('online-routers', 8);
        this.updateStatCard('active-sessions', 234);
        this.updateStatCard('total-transactions', 1456);
        this.updateStatCard('pending-payments', 23);
    }

    loadPage(page) {
        this.currentPage = page;
        
        // Update active state
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
        document.querySelector(`[data-page="${page}"]`).classList.add('active');

        // Load page content
        const pageContent = this.getPageContent(page);
        document.getElementById('page-content').innerHTML = pageContent;
        
        // Initialize page-specific functionality
        this.initializePage(page);
    }

    initializePage(page) {
        switch(page) {
            case 'users':
                this.loadUsers();
                break;
            case 'plans':
                this.loadPlans();
                break;
            case 'transactions':
                this.loadTransactions();
                break;
            case 'routers':
                this.loadRouters();
                break;
            case 'reports':
                this.loadReports();
                break;
            case 'sms':
                this.loadSMS();
                break;
            case 'loyalty':
                this.loadLoyalty();
                break;
            case 'tickets':
                this.loadTickets();
                break;
            case 'ads':
                this.loadAds();
                break;
            case 'leads':
                this.loadLeads();
                break;
            default:
                break;
        }
    }

    async loadUsers() {
        try {
            const users = await this.fetchAPI('/billing/users/');
            this.displayUsers(users.results || users);
        } catch (error) {
            console.error('Error loading users:', error);
            this.displayFallbackUsers();
        }
    }

    async loadPlans() {
        try {
            const plans = await this.fetchAPI('/billing/public/plans/');
            this.displayPlans(plans.data || plans);
        } catch (error) {
            console.error('Error loading plans:', error);
            this.displayFallbackPlans();
        }
    }

    async loadTransactions() {
        try {
            const transactions = await this.fetchAPI('/billing/public/recent-transactions/');
            this.displayTransactions(transactions.data || transactions);
        } catch (error) {
            console.error('Error loading transactions:', error);
            this.displayFallbackTransactions();
        }
    }

    async loadReports() {
        try {
            const reports = await this.fetchAPI('/management/reports/');
            this.displayReports(reports.results || reports);
            this.updateReportStats();
            this.initializeReportCharts();
        } catch (error) {
            console.error('Error loading reports:', error);
            this.displayFallbackReports();
        }
    }

    displayReports(reports) {
        const container = document.getElementById('reports-container');
        if (!container) return;

        if (reports.length === 0) {
            container.innerHTML = '<tr><td colspan="5" class="text-center">No reports found</td></tr>';
            return;
        }

        container.innerHTML = reports.map(report => `
            <tr>
                <td><span class="badge bg-primary">${report.report_type}</span></td>
                <td>${report.period || 'N/A'}</td>
                <td>${new Date(report.created_at).toLocaleString()}</td>
                <td><span class="badge ${this.getStatusClass(report.status)}">${report.status}</span></td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="app.viewReport(${report.id})">View</button>
                    <button class="btn btn-sm btn-success" onclick="app.downloadReport(${report.id})">Download</button>
                </td>
            </tr>
        `).join('');
    }

    updateReportStats() {
        // Update report statistics
        this.updateStatCard('total-revenue', 0, 'KSh');
        this.updateStatCard('active-users', 0);
        this.updateStatCard('avg-revenue-per-user', 0, 'KSh');
        this.updateStatCard('growth-rate', '0%');
    }

    initializeReportCharts() {
        // Revenue trends chart
        const revenueCtx = document.getElementById('revenueTrendsChart');
        if (revenueCtx) {
            this.charts.revenueTrends = new Chart(revenueCtx, {
                type: 'line',
                data: {
                    labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                    datasets: [{
                        label: 'Revenue',
                        data: [0, 0, 0, 0, 0, 0],
                        borderColor: 'rgb(75, 192, 192)',
                        backgroundColor: 'rgba(75, 192, 192, 0.2)',
                        tension: 0.1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            });
        }

        // Popular plans chart
        const plansCtx = document.getElementById('popularPlansChart');
        if (plansCtx) {
            this.charts.popularPlans = new Chart(plansCtx, {
                type: 'doughnut',
                data: {
                    labels: ['No Data'],
                    datasets: [{
                        data: [1],
                        backgroundColor: ['#ccc']
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            });
        }
    }

    async loadSMS() {
        try {
            const smsLogs = await this.fetchAPI('/billing/sms/');
            this.displaySMS(smsLogs.results || smsLogs);
            this.updateSMSStats();
        } catch (error) {
            console.error('Error loading SMS logs:', error);
            this.displayFallbackSMS();
        }
    }

    displaySMS(smsLogs) {
        const container = document.getElementById('sms-container');
        if (!container) return;

        if (smsLogs.length === 0) {
            container.innerHTML = '<tr><td colspan="7" class="text-center">No SMS logs found</td></tr>';
            return;
        }

        container.innerHTML = smsLogs.map(sms => `
            <tr>
                <td>${sms.recipient_phone}</td>
                <td><span title="${sms.message}">${sms.message.substring(0, 50)}${sms.message.length > 50 ? '...' : ''}</span></td>
                <td><span class="badge ${this.getSMSStatusClass(sms.status)}">${sms.status}</span></td>
                <td>${sms.sms_provider || 'N/A'}</td>
                <td>KSh ${sms.cost || 0}</td>
                <td>${new Date(sms.created_at).toLocaleString()}</td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="app.viewSMSDetails(${sms.id})">View</button>
                    <button class="btn btn-sm btn-warning" onclick="app.resendSMS(${sms.id})">Resend</button>
                </td>
            </tr>
        `).join('');
    }

    getSMSStatusClass(status) {
        const statusClasses = {
            'sent': 'bg-success',
            'delivered': 'bg-success',
            'pending': 'bg-warning',
            'failed': 'bg-danger',
            'queued': 'bg-info'
        };
        return statusClasses[status] || 'bg-secondary';
    }

    updateSMSStats() {
        // Update SMS statistics
        this.updateStatCard('total-sms', 0);
        this.updateStatCard('delivered-sms', 0);
        this.updateStatCard('failed-sms', 0);
        this.updateStatCard('sms-cost', 0, 'KSh');
    }

    displayUsers(users) {
        const container = document.getElementById('users-container');
        if (!container) return;

        container.innerHTML = users.map(user => `
            <tr>
                <td>${user.username}</td>
                <td>${user.phone || 'N/A'}</td>
                <td>${user.email || 'N/A'}</td>
                <td><span class="badge ${user.is_active ? 'bg-success' : 'bg-danger'}">${user.is_active ? 'Active' : 'Inactive'}</span></td>
                <td>${user.loyalty_points || 0}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="app.editUser(${user.id})">Edit</button>
                    <button class="btn btn-sm btn-danger" onclick="app.deleteUser(${user.id})">Delete</button>
                </td>
            </tr>
        `).join('');
    }

    displayPlans(plans) {
        const container = document.getElementById('plans-container');
        if (!container) return;

        container.innerHTML = plans.map(plan => `
            <tr>
                <td>${plan.name}</td>
                <td>KSh ${plan.price}</td>
                <td>${plan.duration_display || plan.duration_minutes + ' min'}</td>
                <td>${plan.speed_limit_mbps || 'N/A'} Mbps</td>
                <td><span class="badge ${plan.is_active ? 'bg-success' : 'bg-danger'}">${plan.is_active ? 'Active' : 'Inactive'}</span></td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="app.editPlan(${plan.id})">Edit</button>
                    <button class="btn btn-sm btn-danger" onclick="app.deletePlan(${plan.id})">Delete</button>
                </td>
            </tr>
        `).join('');
    }

    displayTransactions(transactions) {
        const container = document.getElementById('transactions-container');
        if (!container) return;

        if (transactions.length === 0) {
            container.innerHTML = '<tr><td colspan="7" class="text-center">No transactions found</td></tr>';
            return;
        }

        container.innerHTML = transactions.map(transaction => `
            <tr>
                <td>${transaction.id}</td>
                <td>${transaction.user}</td>
                <td>KSh ${transaction.amount}</td>
                <td><span class="badge ${this.getStatusClass(transaction.status)}">${transaction.status}</span></td>
                <td>${transaction.payment_method || 'N/A'}</td>
                <td>${new Date(transaction.created_at).toLocaleString()}</td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="app.viewTransaction(${transaction.id})">View</button>
                </td>
            </tr>
        `).join('');
    }

    displayRouters(routers) {
        const container = document.getElementById('routers-container');
        if (!container) return;

        container.innerHTML = routers.map(router => `
            <tr>
                <td>${router.name}</td>
                <td>${router.ip_address}</td>
                <td><span class="badge ${this.getStatusClass(router.status)}">${router.status}</span></td>
                <td>${router.model || 'N/A'}</td>
                <td>${router.version || 'N/A'}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="app.editRouter(${router.id})">Edit</button>
                    <button class="btn btn-sm btn-info" onclick="app.testConnection(${router.id})">Test</button>
                </td>
            </tr>
        `).join('');
    }

    getStatusClass(status) {
        const statusClasses = {
            'active': 'bg-success',
            'completed': 'bg-success',
            'online': 'bg-success',
            'inactive': 'bg-warning',
            'pending': 'bg-warning',
            'offline': 'bg-danger',
            'failed': 'bg-danger',
            'expired': 'bg-danger'
        };
        return statusClasses[status] || 'bg-secondary';
    }

    async loadRecentTransactions() {
        try {
            const response = await this.fetchAPI('/billing/public/recent-transactions/');
            
            if (response.success) {
                this.displayRecentTransactions(response.data);
            } else {
                throw new Error(response.error || 'Failed to load transactions');
            }
        } catch (error) {
            console.error('Error loading recent transactions:', error);
            const container = document.getElementById('recent-transactions');
            if (container) {
                container.innerHTML = '<p class="text-muted">Unable to load transactions</p>';
            }
        }
    }

    displayRecentTransactions(transactions) {
        const container = document.getElementById('recent-transactions');
        if (!container) return;

        if (transactions.length === 0) {
            container.innerHTML = '<p class="text-muted">No recent transactions</p>';
            return;
        }

        container.innerHTML = transactions.map(transaction => `
            <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                <div>
                    <div class="fw-bold">${transaction.user}</div>
                    <small class="text-muted">${new Date(transaction.created_at).toLocaleString()}</small>
                </div>
                <div class="text-end">
                    <div class="fw-bold">KSh ${transaction.amount}</div>
                    <span class="badge ${this.getStatusClass(transaction.status)}">${transaction.status}</span>
                </div>
            </div>
        `).join('');
    }

    initializeCharts() {
        // Initialize revenue chart
        const ctx = document.getElementById('revenueChart');
        if (ctx) {
            this.charts.revenue = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                    datasets: [{
                        label: 'Revenue (KSh)',
                        data: [12000, 19000, 15000, 25000, 22000, 30000, 28000],
                        borderColor: 'rgb(75, 192, 192)',
                        backgroundColor: 'rgba(75, 192, 192, 0.2)',
                        tension: 0.1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }
    }

    getDashboardContent() {
        return `
            <div class="row mb-4">
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-primary">
                            <i class="fas fa-users"></i>
                        </div>
                        <div class="stat-value" id="total-users">0</div>
                        <div class="stat-label">Total Users</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-success">
                            <i class="fas fa-wifi"></i>
                        </div>
                        <div class="stat-value" id="active-users">0</div>
                        <div class="stat-label">Active Users</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-warning">
                            <i class="fas fa-dollar-sign"></i>
                        </div>
                        <div class="stat-value" id="today-revenue">KSh 0</div>
                        <div class="stat-label">Today's Revenue</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-info">
                            <i class="fas fa-router"></i>
                        </div>
                        <div class="stat-value" id="online-routers">0</div>
                        <div class="stat-label">Online Routers</div>
                    </div>
                </div>
            </div>

            <div class="row mb-4">
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-success">
                            <i class="fas fa-user-plus"></i>
                        </div>
                        <div class="stat-value" id="new-users-today">0</div>
                        <div class="stat-label">New Users Today</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-primary">
                            <i class="fas fa-calendar"></i>
                        </div>
                        <div class="stat-value" id="month-revenue">KSh 0</div>
                        <div class="stat-label">Month Revenue</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-warning">
                            <i class="fas fa-exchange-alt"></i>
                        </div>
                        <div class="stat-value" id="total-transactions">0</div>
                        <div class="stat-label">Total Transactions</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-info">
                            <i class="fas fa-clock"></i>
                        </div>
                        <div class="stat-value" id="active-sessions">0</div>
                        <div class="stat-label">Active Sessions</div>
                    </div>
                </div>
            </div>

            <div class="row">
                <div class="col-md-8">
                    <div class="dashboard-card">
                        <div class="card-header">
                            <h5><i class="fas fa-chart-line"></i> Revenue Overview</h5>
                        </div>
                        <div class="card-body">
                            <canvas id="revenueChart" height="300"></canvas>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="dashboard-card">
                        <div class="card-header">
                            <h5><i class="fas fa-list"></i> Recent Transactions</h5>
                        </div>
                        <div class="card-body">
                            <div id="recent-transactions">
                                <p class="text-muted">Loading recent transactions...</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    getUsersContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Users Management</h4>
                    <button class="btn btn-primary" onclick="app.showCreateUserModal()">
                        <i class="fas fa-plus"></i> Add User
                    </button>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Username</th>
                                <th>Phone</th>
                                <th>Email</th>
                                <th>Status</th>
                                <th>Loyalty Points</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="users-container">
                            <tr>
                                <td colspan="6" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading users...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getPlansContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Internet Plans</h4>
                    <button class="btn btn-primary" onclick="app.showCreatePlanModal()">
                        <i class="fas fa-plus"></i> Add Plan
                    </button>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Plan Name</th>
                                <th>Price</th>
                                <th>Duration</th>
                                <th>Speed Limit</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="plans-container">
                            <tr>
                                <td colspan="6" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading plans...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getTransactionsContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Transactions</h4>
                    <div>
                        <button class="btn btn-secondary" onclick="app.exportTransactions()">
                            <i class="fas fa-download"></i> Export
                        </button>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Transaction ID</th>
                                <th>User</th>
                                <th>Amount</th>
                                <th>Status</th>
                                <th>Payment Method</th>
                                <th>Date</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="transactions-container">
                            <tr>
                                <td colspan="7" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading transactions...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getRoutersContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Network Routers</h4>
                    <button class="btn btn-primary" onclick="app.showCreateRouterModal()">
                        <i class="fas fa-plus"></i> Add Router
                    </button>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Router Name</th>
                                <th>IP Address</th>
                                <th>Status</th>
                                <th>Model</th>
                                <th>Version</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="routers-container">
                            <tr>
                                <td colspan="6" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading routers...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getPageContent(page) {
        const pages = {
            dashboard: this.getDashboardContent(),
            users: this.getUsersContent(),
            plans: this.getPlansContent(),
            transactions: this.getTransactionsContent(),
            routers: this.getRoutersContent(),
            // Additional pages
            ads: this.getAdsContent(),
            sms: this.getSMSContent(),
            loyalty: this.getLoyaltyContent(),
            leads: this.getLeadsContent(),
            tickets: this.getTicketsContent(),
            shares: this.getSharesContent(),
            sales: this.getSalesContent(),
            reports: this.getReportsContent(),
            'advanced-analytics': this.getAdvancedAnalyticsContent(),
            roaming: this.getRoamingContent(),
            radius: this.getRadiusContent(),
            ipv4: this.getIPv4Content(),
            fup: this.getFUPContent(),
            bandwidth: this.getBandwidthContent(),
            'hotspot-designs': this.getHotspotDesignsContent(),
        };

        return pages[page] || '<div class="text-center"><h3>Page not found</h3><p class="text-muted">This page is under construction.</p></div>';
    }

    // Additional page content methods
    getAdsContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Advertisement Management</h4>
                    <button class="btn btn-primary" onclick="app.showCreateAdModal()">
                        <i class="fas fa-plus"></i> Create Ad
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-ads">0</div>
                            <div class="stat-label">Total Ads</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="active-ads">0</div>
                            <div class="stat-label">Active</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-views">0</div>
                            <div class="stat-label">Total Views</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-clicks">0</div>
                            <div class="stat-label">Total Clicks</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Ad Title</th>
                                <th>Display Duration</th>
                                <th>Status</th>
                                <th>Views</th>
                                <th>Clicks</th>
                                <th>CTR</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="ads-container">
                            <tr>
                                <td colspan="7" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading advertisements...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getSMSContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>SMS Management</h4>
                    <button class="btn btn-primary" onclick="app.showSendSMSModal()">
                        <i class="fas fa-paper-plane"></i> Send SMS
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-sms">0</div>
                            <div class="stat-label">Total Sent</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="delivered-sms">0</div>
                            <div class="stat-label">Delivered</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="failed-sms">0</div>
                            <div class="stat-label">Failed</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="sms-cost">KSh 0</div>
                            <div class="stat-label">Total Cost</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Phone Number</th>
                                <th>Message</th>
                                <th>Status</th>
                                <th>Provider</th>
                                <th>Cost</th>
                                <th>Sent At</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="sms-container">
                            <tr>
                                <td colspan="7" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading SMS logs...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getLoyaltyContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Loyalty Points Management</h4>
                    <button class="btn btn-primary" onclick="app.showAddPointsModal()">
                        <i class="fas fa-plus"></i> Add Points
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-points-issued">0</div>
                            <div class="stat-label">Points Issued</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-points-redeemed">0</div>
                            <div class="stat-label">Points Redeemed</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="active-members">0</div>
                            <div class="stat-label">Active Members</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="points-value">KSh 0</div>
                            <div class="stat-label">Points Value</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>User</th>
                                <th>Points</th>
                                <th>Action</th>
                                <th>Description</th>
                                <th>Reference</th>
                                <th>Date</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="loyalty-container">
                            <tr>
                                <td colspan="7" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading loyalty points...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getLeadsContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Lead Management</h4>
                    <button class="btn btn-primary" onclick="app.showCreateLeadModal()">
                        <i class="fas fa-plus"></i> Add Lead
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-leads">0</div>
                            <div class="stat-label">Total Leads</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="new-leads-today">0</div>
                            <div class="stat-label">New Today</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="converted-leads">0</div>
                            <div class="stat-label">Converted</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="conversion-rate">0%</div>
                            <div class="stat-label">Conversion Rate</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Name</th>
                                <th>Phone</th>
                                <th>Email</th>
                                <th>Source</th>
                                <th>Status</th>
                                <th>Created</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="leads-container">
                            <tr>
                                <td colspan="7" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading leads...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getTicketsContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Support Tickets</h4>
                    <button class="btn btn-primary" onclick="app.showCreateTicketModal()">
                        <i class="fas fa-plus"></i> Create Ticket
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-tickets">0</div>
                            <div class="stat-label">Total Tickets</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="open-tickets">0</div>
                            <div class="stat-label">Open</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="resolved-tickets">0</div>
                            <div class="stat-label">Resolved</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="avg-response-time">0h</div>
                            <div class="stat-label">Avg Response</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Ticket ID</th>
                                <th>Customer</th>
                                <th>Subject</th>
                                <th>Priority</th>
                                <th>Status</th>
                                <th>Created</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="tickets-container">
                            <tr>
                                <td colspan="7" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading support tickets...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getSharesContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Revenue Shares</h4>
                    <button class="btn btn-primary" onclick="app.showCreateShareModal()">
                        <i class="fas fa-plus"></i> Add Share
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-revenue-shared">KSh 0</div>
                            <div class="stat-label">Total Shared</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="active-partners">0</div>
                            <div class="stat-label">Active Partners</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="avg-share-percentage">0%</div>
                            <div class="stat-label">Avg Share %</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="pending-payouts">KSh 0</div>
                            <div class="stat-label">Pending Payouts</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Partner</th>
                                <th>Share %</th>
                                <th>Revenue</th>
                                <th>Earnings</th>
                                <th>Period</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="shares-container">
                            <tr>
                                <td colspan="7" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading revenue shares...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getSalesContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Sales Team Management</h4>
                    <button class="btn btn-primary" onclick="app.showCreateSalesModal()">
                        <i class="fas fa-plus"></i> Add Sales Rep
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-sales-reps">0</div>
                            <div class="stat-label">Sales Reps</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="team-sales">KSh 0</div>
                            <div class="stat-label">Team Sales</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="avg-sales-per-rep">KSh 0</div>
                            <div class="stat-label">Avg Sales/Rep</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="top-performer">-</div>
                            <div class="stat-label">Top Performer</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Name</th>
                                <th>Phone</th>
                                <th>Sales</th>
                                <th>Commission</th>
                                <th>Performance</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="sales-container">
                            <tr>
                                <td colspan="7" class="text-center">
                                    <div class="spinner-border" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                    <p class="mt-2">Loading sales team...</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getReportsContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Business Reports</h4>
                    <div>
                        <button class="btn btn-primary" onclick="app.generateReport()">
                            <i class="fas fa-file-export"></i> Generate Report
                        </button>
                        <button class="btn btn-secondary" onclick="app.exportAllReports()">
                            <i class="fas fa-download"></i> Export All
                        </button>
                    </div>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-revenue">KSh 0</div>
                            <div class="stat-label">Total Revenue</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="active-users">0</div>
                            <div class="stat-label">Active Users</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="avg-revenue-per-user">KSh 0</div>
                            <div class="stat-label">Avg Revenue/User</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="growth-rate">0%</div>
                            <div class="stat-label">Growth Rate</div>
                        </div>
                    </div>
                </div>
                
                <div class="row">
                    <div class="col-md-8">
                        <div class="dashboard-card">
                            <h5>Revenue Trends</h5>
                            <canvas id="revenueTrendsChart" height="300"></canvas>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="dashboard-card">
                            <h5>Popular Plans</h5>
                            <canvas id="popularPlansChart" height="300"></canvas>
                        </div>
                    </div>
                </div>
                
                <div class="dashboard-card mt-3">
                    <h5>Recent Reports</h5>
                    <div class="table-responsive">
                        <table class="table table-striped">
                            <thead>
                                <tr>
                                    <th>Report Type</th>
                                    <th>Period</th>
                                    <th>Generated</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody id="reports-container">
                                <tr>
                                    <td colspan="5" class="text-center">
                                        <div class="spinner-border" role="status">
                                            <span class="visually-hidden">Loading...</span>
                                        </div>
                                        <p class="mt-2">Loading reports...</p>
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        `;
    }

    getAdvancedAnalyticsContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Advanced Analytics</h4>
                    <button class="btn btn-primary" onclick="app.generateAdvancedReport()">
                        <i class="fas fa-chart-line"></i> Generate Report
                    </button>
                </div>
                
                <div class="row">
                    <div class="col-md-6">
                        <div class="dashboard-card">
                            <h5>User Behavior Analytics</h5>
                            <canvas id="userBehaviorChart" height="300"></canvas>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="dashboard-card">
                            <h5>Revenue Analytics</h5>
                            <canvas id="revenueAnalyticsChart" height="300"></canvas>
                        </div>
                    </div>
                </div>
                
                <div class="row mt-3">
                    <div class="col-md-12">
                        <div class="dashboard-card">
                            <h5>Key Performance Indicators</h5>
                            <div class="row">
                                <div class="col-md-3">
                                    <div class="stat-card">
                                        <div class="stat-value" id="churn-rate">0%</div>
                                        <div class="stat-label">Churn Rate</div>
                                    </div>
                                </div>
                                <div class="col-md-3">
                                    <div class="stat-card">
                                        <div class="stat-value" id="retention-rate">0%</div>
                                        <div class="stat-label">Retention Rate</div>
                                    </div>
                                </div>
                                <div class="col-md-3">
                                    <div class="stat-card">
                                        <div class="stat-value" id="ltv">KSh 0</div>
                                        <div class="stat-label">Customer LTV</div>
                                    </div>
                                </div>
                                <div class="col-md-3">
                                    <div class="stat-card">
                                        <div class="stat-value" id="arpu">KSh 0</div>
                                        <div class="stat-label">ARPU</div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    getRoamingContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Roaming Management</h4>
                    <button class="btn btn-primary" onclick="app.configureRoaming()">
                        <i class="fas fa-cog"></i> Configure
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-4">
                        <div class="stat-card">
                            <div class="stat-value" id="roaming-users">0</div>
                            <div class="stat-label">Roaming Users</div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="stat-card">
                            <div class="stat-value" id="roaming-partners">0</div>
                            <div class="stat-label">Partners</div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="stat-card">
                            <div class="stat-value" id="roaming-revenue">KSh 0</div>
                            <div class="stat-label">Revenue</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Partner</th>
                                <th>Users</th>
                                <th>Data Usage</th>
                                <th>Revenue</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="roaming-container">
                            <tr>
                                <td colspan="6" class="text-center">
                                    <p class="text-muted">No roaming partners configured</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getRadiusContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>RADIUS Configuration</h4>
                    <button class="btn btn-primary" onclick="app.testRadiusConnection()">
                        <i class="fas fa-plug"></i> Test Connection
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-4">
                        <div class="stat-card">
                            <div class="stat-value" id="radius-servers">0</div>
                            <div class="stat-label">Servers</div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="stat-card">
                            <div class="stat-value" id="radius-sessions">0</div>
                            <div class="stat-label">Active Sessions</div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="stat-card">
                            <div class="stat-value" id="radius-status">Offline</div>
                            <div class="stat-label">Status</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Server Name</th>
                                <th>IP Address</th>
                                <th>Port</th>
                                <th>Secret</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="radius-container">
                            <tr>
                                <td colspan="6" class="text-center">
                                    <p class="text-muted">No RADIUS servers configured</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getIPv4Content() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>IPv4 Network Management</h4>
                    <button class="btn btn-primary" onclick="app.addIPv4Network()">
                        <i class="fas fa-plus"></i> Add Network
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-networks">0</div>
                            <div class="stat-label">Total Networks</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-ips">0</div>
                            <div class="stat-label">Total IPs</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="used-ips">0</div>
                            <div class="stat-label">Used IPs</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="ip-utilization">0%</div>
                            <div class="stat-label">Utilization</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Network Name</th>
                                <th>Subnet</th>
                                <th>Gateway</th>
                                <th>DNS</th>
                                <th>Usage</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="ipv4-container">
                            <tr>
                                <td colspan="6" class="text-center">
                                    <p class="text-muted">No IPv4 networks configured</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getFUPContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Fair Usage Policy Management</h4>
                    <button class="btn btn-primary" onclick="app.createFUPPolicy()">
                        <i class="fas fa-plus"></i> Create Policy
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-policies">0</div>
                            <div class="stat-label">Total Policies</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="active-policies">0</div>
                            <div class="stat-label">Active Policies</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="users-throttled">0</div>
                            <div class="stat-label">Users Throttled</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="avg-data-usage">0GB</div>
                            <div class="stat-label">Avg Data Usage</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Policy Name</th>
                                <th>Data Limit</th>
                                <th>Speed Limit</th>
                                <th>Duration</th>
                                <th>Users</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="fup-container">
                            <tr>
                                <td colspan="6" class="text-center">
                                    <p class="text-muted">No FUP policies configured</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getBandwidthContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Bandwidth Management</h4>
                    <button class="btn btn-primary" onclick="app.createBandwidthProfile()">
                        <i class="fas fa-plus"></i> Create Profile
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-bandwidth">0Mbps</div>
                            <div class="stat-label">Total Bandwidth</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="used-bandwidth">0Mbps</div>
                            <div class="stat-label">Used Bandwidth</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="bandwidth-utilization">0%</div>
                            <div class="stat-label">Utilization</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="active-profiles">0</div>
                            <div class="stat-label">Active Profiles</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Profile Name</th>
                                <th>Download</th>
                                <th>Upload</th>
                                <th>Users</th>
                                <th>Priority</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="bandwidth-container">
                            <tr>
                                <td colspan="6" class="text-center">
                                    <p class="text-muted">No bandwidth profiles configured</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    getHotspotDesignsContent() {
        return `
            <div class="dashboard-card">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <h4>Hotspot Portal Designs</h4>
                    <button class="btn btn-primary" onclick="app.createHotspotDesign()">
                        <i class="fas fa-plus"></i> Create Design
                    </button>
                </div>
                
                <div class="row mb-3">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="total-designs">0</div>
                            <div class="stat-label">Total Designs</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="active-designs">0</div>
                            <div class="stat-label">Active Designs</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="design-views">0</div>
                            <div class="stat-label">Total Views</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <div class="stat-value" id="conversion-rate-designs">0%</div>
                            <div class="stat-label">Conversion Rate</div>
                        </div>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Design Name</th>
                                <th>Theme</th>
                                <th>Views</th>
                                <th>Conversions</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody id="designs-container">
                            <tr>
                                <td colspan="6" class="text-center">
                                    <p class="text-muted">No hotspot designs created</p>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }

    // Placeholder methods for fallback data
    async loadAds() {
        try {
            const ads = await this.fetchAPI('/billing/advertisements/');
            this.displayAds(ads.results || ads);
            this.updateAdStats();
        } catch (error) {
            console.error('Error loading advertisements:', error);
            this.displayFallbackAds();
        }
    }

    displayAds(ads) {
        const container = document.getElementById('ads-container');
        if (!container) return;

        if (ads.length === 0) {
            container.innerHTML = '<tr><td colspan="7" class="text-center">No advertisements found</td></tr>';
            return;
        }

        container.innerHTML = ads.map(ad => {
            const ctr = ad.views_count > 0 ? ((ad.clicks_count / ad.views_count) * 100).toFixed(1) : '0.0';
            return `
            <tr>
                <td>${ad.title}</td>
                <td>${ad.display_duration_seconds || 'N/A'}s</td>
                <td><span class="badge ${ad.is_active ? 'bg-success' : 'bg-danger'}">${ad.is_active ? 'Active' : 'Inactive'}</span></td>
                <td>${ad.views_count || 0}</td>
                <td>${ad.clicks_count || 0}</td>
                <td>${ctr}%</td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="app.viewAd(${ad.id})">View</button>
                    <button class="btn btn-sm btn-warning" onclick="app.editAd(${ad.id})">Edit</button>
                </td>
            </tr>
        `;
        }).join('');
    }

    updateAdStats() {
        // Update advertisement statistics
        this.updateStatCard('total-ads', 0);
        this.updateStatCard('active-ads', 0);
        this.updateStatCard('total-views', 0);
        this.updateStatCard('total-clicks', 0);
    }

    async loadLeads() {
        try {
            const leads = await this.fetchAPI('/billing/leads/');
            this.displayLeads(leads.results || leads);
            this.updateLeadStats();
        } catch (error) {
            console.error('Error loading leads:', error);
            this.displayFallbackLeads();
        }
    }

    displayLeads(leads) {
        const container = document.getElementById('leads-container');
        if (!container) return;

        if (leads.length === 0) {
            container.innerHTML = '<tr><td colspan="7" class="text-center">No leads found</td></tr>';
            return;
        }

        container.innerHTML = leads.map(lead => `
            <tr>
                <td>${lead.name}</td>
                <td>${lead.phone || 'N/A'}</td>
                <td>${lead.email || 'N/A'}</td>
                <td><span class="badge bg-info">${lead.source || 'Unknown'}</span></td>
                <td><span class="badge ${this.getLeadStatusClass(lead.status)}">${lead.status}</span></td>
                <td>${new Date(lead.created_at).toLocaleString()}</td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="app.viewLead(${lead.id})">View</button>
                    <button class="btn btn-sm btn-success" onclick="app.convertLead(${lead.id})">Convert</button>
                </td>
            </tr>
        `).join('');
    }

    getLeadStatusClass(status) {
        const statusClasses = {
            'new': 'bg-primary',
            'contacted': 'bg-warning',
            'interested': 'bg-info',
            'converted': 'bg-success',
            'lost': 'bg-danger'
        };
        return statusClasses[status] || 'bg-secondary';
    }

    updateLeadStats() {
        // Update lead statistics
        this.updateStatCard('total-leads', 0);
        this.updateStatCard('new-leads-today', 0);
        this.updateStatCard('converted-leads', 0);
        this.updateStatCard('conversion-rate', '0%');
    }

    async loadLoyalty() {
        try {
            const loyaltyPoints = await this.fetchAPI('/billing/loyalty-points/');
            this.displayLoyalty(loyaltyPoints.results || loyaltyPoints);
            this.updateLoyaltyStats();
        } catch (error) {
            console.error('Error loading loyalty points:', error);
            this.displayFallbackLoyalty();
        }
    }

    displayLoyalty(loyaltyPoints) {
        const container = document.getElementById('loyalty-container');
        if (!container) return;

        if (loyaltyPoints.length === 0) {
            container.innerHTML = '<tr><td colspan="7" class="text-center">No loyalty points found</td></tr>';
            return;
        }

        container.innerHTML = loyaltyPoints.map(point => `
            <tr>
                <td>${point.user ? point.user.username : 'Unknown'}</td>
                <td><span class="badge bg-primary">${point.points}</span></td>
                <td><span class="badge ${this.getActionClass(point.action_type)}">${point.action_type}</span></td>
                <td>${point.description}</td>
                <td>${point.reference_id || 'N/A'}</td>
                <td>${new Date(point.created_at).toLocaleString()}</td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="app.viewLoyaltyDetails(${point.id})">View</button>
                </td>
            </tr>
        `).join('');
    }

    getActionClass(action) {
        const actionClasses = {
            'earned': 'bg-success',
            'redeemed': 'bg-warning',
            'bonus': 'bg-info',
            'penalty': 'bg-danger'
        };
        return actionClasses[action] || 'bg-secondary';
    }

    updateLoyaltyStats() {
        // Update loyalty statistics
        this.updateStatCard('total-points-issued', 0);
        this.updateStatCard('total-points-redeemed', 0);
        this.updateStatCard('active-members', 0);
        this.updateStatCard('points-value', 0, 'KSh');
    }

    async loadTickets() {
        try {
            const tickets = await this.fetchAPI('/billing/tickets/');
            this.displayTickets(tickets.results || tickets);
            this.updateTicketStats();
        } catch (error) {
            console.error('Error loading support tickets:', error);
            this.displayFallbackTickets();
        }
    }

    displayTickets(tickets) {
        const container = document.getElementById('tickets-container');
        if (!container) return;

        if (tickets.length === 0) {
            container.innerHTML = '<tr><td colspan="7" class="text-center">No support tickets found</td></tr>';
            return;
        }

        container.innerHTML = tickets.map(ticket => `
            <tr>
                <td><span class="badge bg-secondary">#${ticket.id}</span></td>
                <td>${ticket.customer_name || ticket.user?.username || 'Unknown'}</td>
                <td><span title="${ticket.subject}">${ticket.subject.substring(0, 30)}${ticket.subject.length > 30 ? '...' : ''}</span></td>
                <td><span class="badge ${this.getPriorityClass(ticket.priority)}">${ticket.priority}</span></td>
                <td><span class="badge ${this.getStatusClass(ticket.status)}">${ticket.status}</span></td>
                <td>${new Date(ticket.created_at).toLocaleString()}</td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="app.viewTicket(${ticket.id})">View</button>
                    <button class="btn btn-sm btn-success" onclick="app.resolveTicket(${ticket.id})">Resolve</button>
                </td>
            </tr>
        `).join('');
    }

    getPriorityClass(priority) {
        const priorityClasses = {
            'low': 'bg-info',
            'medium': 'bg-warning',
            'high': 'bg-danger',
            'urgent': 'bg-dark'
        };
        return priorityClasses[priority] || 'bg-secondary';
    }

    updateTicketStats() {
        // Update ticket statistics
        this.updateStatCard('total-tickets', 0);
        this.updateStatCard('open-tickets', 0);
        this.updateStatCard('resolved-tickets', 0);
        this.updateStatCard('avg-response-time', '0h');
    }

    displayFallbackRouters() {
        console.log('Using fallback routers data');
    }

    displayFallbackReports() {
        console.log('Using fallback reports data');
    }

    // Placeholder methods for edit/delete operations
    editUser(userId) {
        console.log('Edit user:', userId);
        this.showNotification('User editor not implemented yet', 'info');
    }

    deleteUser(userId) {
        console.log('Delete user:', userId);
        this.showNotification('User deletion not implemented yet', 'info');
    }

    editPlan(planId) {
        console.log('Edit plan:', planId);
        this.showNotification('Plan editor not implemented yet', 'info');
    }

    deletePlan(planId) {
        console.log('Delete plan:', planId);
        this.showNotification('Plan deletion not implemented yet', 'info');
    }

    viewTransaction(transactionId) {
        console.log('View transaction:', transactionId);
        this.showNotification('Transaction viewer not implemented yet', 'info');
    }

    editRouter(routerId) {
        console.log('Edit router:', routerId);
        this.showNotification('Router editor not implemented yet', 'info');
    }

    testConnection(routerId) {
        console.log('Test connection:', routerId);
        this.showNotification('Connection test not implemented yet', 'info');
    }

    handleResize() {
        // Handle window resize if needed
    }

    // Modal methods
    showCreateUserModal() {
        alert('Create User Modal - This would open a modal to create a new user');
    }

    showCreatePlanModal() {
        alert('Create Plan Modal - This would open a modal to create a new plan');
    }

    showCreateRouterModal() {
        alert('Create Router Modal - This would open a modal to create a new router');
    }

    showCreateAdModal() {
        alert('Create Ad Modal - This would open a modal to create a new advertisement');
    }

    viewAd(adId) {
        console.log('View ad:', adId);
        this.showNotification('Ad viewer not implemented yet', 'info');
    }

    editAd(adId) {
        console.log('Edit ad:', adId);
        this.showNotification('Ad editor not implemented yet', 'info');
    }

    showAddPointsModal() {
        alert('Add Points Modal - This would open a modal to add loyalty points');
    }

    showCreateTicketModal() {
        alert('Create Ticket Modal - This would open a modal to create support ticket');
    }

    generateReport() {
        alert('Generate Report - This would generate a new business report');
    }

    exportAllReports() {
        alert('Export All Reports - This would export all reports to CSV/Excel');
    }

    // Action methods for new features
    viewSMSDetails(smsId) {
        console.log('View SMS details:', smsId);
        this.showNotification('SMS viewer not implemented yet', 'info');
    }

    resendSMS(smsId) {
        console.log('Resend SMS:', smsId);
        this.showNotification('SMS resend not implemented yet', 'info');
    }

    viewLoyaltyDetails(pointId) {
        console.log('View loyalty details:', pointId);
        this.showNotification('Loyalty details viewer not implemented yet', 'info');
    }

    viewTicket(ticketId) {
        console.log('View ticket:', ticketId);
        this.showNotification('Ticket viewer not implemented yet', 'info');
    }

    resolveTicket(ticketId) {
        console.log('Resolve ticket:', ticketId);
        this.showNotification('Ticket resolution not implemented yet', 'info');
    }

    viewReport(reportId) {
        console.log('View report:', reportId);
        this.showNotification('Report viewer not implemented yet', 'info');
    }

    downloadReport(reportId) {
        console.log('Download report:', reportId);
        this.showNotification('Report download not implemented yet', 'info');
    }

    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show`;
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        const container = document.getElementById('notifications-container') || document.body;
        container.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Load dashboard content immediately
    const app = new WiFiBillingSystem();
    
    // Make app globally available for onclick handlers
    window.app = app;
});
