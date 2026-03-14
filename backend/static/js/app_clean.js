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

    async loadRouters() {
        try {
            const routers = await this.fetchAPI('/networking/routers/');
            this.displayRouters(routers.results || routers);
        } catch (error) {
            console.error('Error loading routers:', error);
            this.displayFallbackRouters();
        }
    }

    async loadReports() {
        try {
            const reports = await this.fetchAPI('/management/reports/');
            this.displayReports(reports.results || reports);
        } catch (error) {
            console.error('Error loading reports:', error);
            this.displayFallbackReports();
        }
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
        };

        return pages[page] || '<div class="text-center"><h3>Page not found</h3></div>';
    }

    // Placeholder methods for fallback data
    displayFallbackUsers() {
        console.log('Using fallback users data');
    }

    displayFallbackPlans() {
        console.log('Using fallback plans data');
    }

    displayFallbackTransactions() {
        console.log('Using fallback transactions data');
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

    exportTransactions() {
        alert('Export Transactions - This would export transactions to CSV/Excel');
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
