// WiFi Billing System - Admin Dashboard JavaScript

class WiFiBillingSystem {
    constructor() {
        this.currentPage = 'dashboard';
        this.charts = {};
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadDashboard();
        this.initializeCharts();
    }

    setupEventListeners() {
        // Sidebar toggle
        document.getElementById('sidebarCollapse').addEventListener('click', () => {
            document.getElementById('sidebar').classList.toggle('active');
            document.getElementById('content').classList.toggle('active');
        });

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

    getPageContent(page) {
        const pages = {
            dashboard: this.getDashboardContent(),
            users: this.getUsersContent(),
            plans: this.getPlansContent(),
            ads: this.getAdsContent(),
            sms: this.getSMSContent(),
            loyalty: this.getLoyaltyContent(),
            leads: this.getLeadsContent(),
            tickets: this.getTicketsContent(),
            transactions: this.getTransactionsContent(),
            shares: this.getSharesContent(),
            sales: this.getSalesContent(),
            reports: this.getReportsContent(),
            'advanced-analytics': this.getAdvancedAnalyticsContent(),
            routers: this.getRoutersContent(),
            roaming: this.getRoamingContent(),
            radius: this.getRadiusContent(),
            ipv4: this.getIPv4Content(),
            fup: this.getFUPContent(),
            bandwidth: this.getBandwidthContent(),
            'hotspot-designs': this.getHotspotDesignsContent()
        };

        return pages[page] || '<div class="text-center"><h3>Page not found</h3></div>';
    }

    getDashboardContent() {
        return `
            <div class="row mb-4">
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-primary">
                            <i class="fas fa-users"></i>
                        </div>
                        <div class="stat-value">1,234</div>
                        <div class="stat-label">Total Users</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-success">
                            <i class="fas fa-wifi"></i>
                        </div>
                        <div class="stat-value">89</div>
                        <div class="stat-label">Online Users</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-warning">
                            <i class="fas fa-dollar-sign"></i>
                        </div>
                        <div class="stat-value">KSh 12,450</div>
                        <div class="stat-label">Today's Sales</div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card stat-card">
                        <div class="stat-icon text-info">
                            <i class="fas fa-router"></i>
                        </div>
                        <div class="stat-value">5</div>
                        <div class="stat-label">Active Routers</div>
                    </div>
                </div>
            </div>
            
            <div class="row">
                <div class="col-md-8">
                    <div class="dashboard-card">
                        <h5 class="mb-3">Revenue Overview</h5>
                        <div class="chart-container">
                            <canvas id="revenueChart"></canvas>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="dashboard-card">
                        <h5 class="mb-3">Recent Transactions</h5>
                        <div class="table-responsive">
                            <table class="table table-sm">
                                <thead>
                                    <tr>
                                        <th>User</th>
                                        <th>Amount</th>
                                        <th>Time</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr>
                                        <td>John Doe</td>
                                        <td>KSh 90</td>
                                        <td>2 min ago</td>
                                    </tr>
                                    <tr>
                                        <td>Jane Smith</td>
                                        <td>KSh 250</td>
                                        <td>5 min ago</td>
                                    </tr>
                                    <tr>
                                        <td>Mike Johnson</td>
                                        <td>KSh 1000</td>
                                        <td>10 min ago</td>
                                    </tr>
                                </tbody>
                            </table>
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
                    <button class="btn btn-primary" onclick="wifiSystem.showAddUserModal()">
                        <i class="fas fa-plus"></i> Add User
                    </button>
                </div>
                
                <div class="table-responsive">
                    <table class="table">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Name</th>
                                <th>Phone</th>
                                <th>Email</th>
                                <th>Plan</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td>#001</td>
                                <td>John Doe</td>
                                <td>0712345678</td>
                                <td>john@email.com</td>
                                <td>1 Month</td>
                                <td><span class="badge bg-success">Active</span></td>
                                <td>
                                    <button class="btn btn-sm btn-outline-primary">Edit</button>
                                    <button class="btn btn-sm btn-outline-danger">Suspend</button>
                                </td>
                            </tr>
                            <tr>
                                <td>#002</td>
                                <td>Jane Smith</td>
                                <td>0723456789</td>
                                <td>jane@email.com</td>
                                <td>1 Week</td>
                                <td><span class="badge bg-warning">Expiring Soon</span></td>
                                <td>
                                    <button class="btn btn-sm btn-outline-primary">Edit</button>
                                    <button class="btn btn-sm btn-outline-success">Renew</button>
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
                    <button class="btn btn-primary" onclick="wifiSystem.showAddPlanModal()">
                        <i class="fas fa-plus"></i> Add Plan
                    </button>
                </div>
                
                <div class="row">
                    <div class="col-md-4 mb-3">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="card-title">30 Minutes</h5>
                                <p class="card-text">
                                    <strong>Price:</strong> KSh 5<br>
                                    <strong>Speed:</strong> 2 Mbps<br>
                                    <strong>Data:</strong> Unlimited
                                </p>
                                <div class="btn-group w-100">
                                    <button class="btn btn-sm btn-outline-primary">Edit</button>
                                    <button class="btn btn-sm btn-outline-danger">Delete</button>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-4 mb-3">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="card-title">1 Hour</h5>
                                <p class="card-text">
                                    <strong>Price:</strong> KSh 10<br>
                                    <strong>Speed:</strong> 3 Mbps<br>
                                    <strong>Data:</strong> Unlimited
                                </p>
                                <div class="btn-group w-100">
                                    <button class="btn btn-sm btn-outline-primary">Edit</button>
                                    <button class="btn btn-sm btn-outline-danger">Delete</button>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-4 mb-3">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="card-title">1 Month</h5>
                                <p class="card-text">
                                    <strong>Price:</strong> KSh 1000<br>
                                    <strong>Speed:</strong> 10 Mbps<br>
                                    <strong>Data:</strong> Unlimited
                                </p>
                                <div class="btn-group w-100">
                                    <button class="btn btn-sm btn-outline-primary">Edit</button>
                                    <button class="btn btn-sm btn-outline-danger">Delete</button>
                                </div>
                            </div>
                        </div>
                    </div>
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
                        <button class="btn btn-outline-secondary">
                            <i class="fas fa-download"></i> Export
                        </button>
                    </div>
                </div>
                
                <div class="table-responsive">
                    <table class="table">
                        <thead>
                            <tr>
                                <th>Transaction ID</th>
                                <th>User</th>
                                <th>Plan</th>
                                <th>Amount</th>
                                <th>Method</th>
                                <th>Status</th>
                                <th>Date</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td>TX001</td>
                                <td>John Doe</td>
                                <td>1 Month</td>
                                <td>KSh 1000</td>
                                <td>M-Pesa</td>
                                <td><span class="badge bg-success">Success</span></td>
                                <td>2024-01-15 10:30</td>
                            </tr>
                            <tr>
                                <td>TX002</td>
                                <td>Jane Smith</td>
                                <td>1 Week</td>
                                <td>KSh 250</td>
                                <td>M-Pesa</td>
                                <td><span class="badge bg-success">Success</span></td>
                                <td>2024-01-15 09:45</td>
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
                    <h4>Routers</h4>
                    <button class="btn btn-primary" onclick="wifiSystem.showAddRouterModal()">
                        <i class="fas fa-plus"></i> Add Router
                    </button>
                </div>
                
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <div class="card">
                            <div class="card-body">
                                <div class="d-flex justify-content-between align-items-start">
                                    <div>
                                        <h5 class="card-title">Main Router</h5>
                                        <p class="card-text">
                                            <strong>IP:</strong> 192.168.1.1<br>
                                            <strong>Model:</strong> MikroTik RB750Gr3<br>
                                            <strong>Location:</strong> Office Building
                                        </p>
                                    </div>
                                    <div class="text-end">
                                        <span class="badge bg-success">Online</span>
                                    </div>
                                </div>
                                <div class="btn-group w-100">
                                    <button class="btn btn-sm btn-outline-primary">Configure</button>
                                    <button class="btn btn-sm btn-outline-info">Monitor</button>
                                    <button class="btn btn-sm btn-outline-danger">Disconnect</button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    // Placeholder methods for other pages
    getAdsContent() { return '<div class="dashboard-card"><h4>Advertisement Management</h4><p>Manage hotspot advertisements</p></div>'; }
    getSMSContent() { return '<div class="dashboard-card"><h4>SMS Management</h4><p>Send and manage SMS notifications</p></div>'; }
    getLoyaltyContent() { return '<div class="dashboard-card"><h4>Loyalty Points</h4><p>Manage customer loyalty program</p></div>'; }
    getLeadsContent() { return '<div class="dashboard-card"><h4>Leads Management</h4><p>Manage potential customers</p></div>'; }
    getTicketsContent() { return '<div class="dashboard-card"><h4>Support Tickets</h4><p>Customer support management</p></div>'; }
    getSharesContent() { return '<div class="dashboard-card"><h4>Shares Management</h4><p>Manage business shares and partners</p></div>'; }
    getSalesContent() { return '<div class="dashboard-card"><h4>Sales Team</h4><p>Manage sales agents and commissions</p></div>'; }
    getReportsContent() { return '<div class="dashboard-card"><h4>Reports</h4><p>Generate and view reports</p></div>'; }
    getAdvancedAnalyticsContent() { return '<div class="dashboard-card"><h4>Advanced Analytics</h4><p>Detailed analytics and insights</p></div>'; }
    getRoamingContent() { return '<div class="dashboard-card"><h4>Roaming</h4><p>Manage user roaming settings</p></div>'; }
    getRadiusContent() { return '<div class="dashboard-card"><h4>RADIUS Server</h4><p>Configure RADIUS authentication</p></div>'; }
    getIPv4Content() { return '<div class="dashboard-card"><h4>IPv4 Networks</h4><p>Manage IP address pools</p></div>'; }
    getFUPContent() { return '<div class="dashboard-card"><h4>Fair Usage Policy</h4><p>Configure bandwidth limits</p></div>'; }
    getBandwidthContent() { return '<div class="dashboard-card"><h4>Bandwidth Management</h4><p>Control internet speeds</p></div>'; }
    getHotspotDesignsContent() { return '<div class="dashboard-card"><h4>Hotspot Designs</h4><p>Customize login portal appearance</p></div>'; }

    initializePage(page) {
        // Initialize page-specific functionality
        switch(page) {
            case 'dashboard':
                this.initializeDashboardCharts();
                break;
            case 'reports':
            case 'advanced-analytics':
                this.initializeAnalyticsCharts();
                break;
        }
    }

    initializeCharts() {
        // Initialize chart defaults
        Chart.defaults.font.family = "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif";
        Chart.defaults.color = '#666';
    }

    initializeDashboardCharts() {
        // Revenue Chart
        const revenueCtx = document.getElementById('revenueChart');
        if (revenueCtx) {
            if (this.charts.revenue) {
                this.charts.revenue.destroy();
            }
            
            this.charts.revenue = new Chart(revenueCtx, {
                type: 'line',
                data: {
                    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                    datasets: [{
                        label: 'Revenue (KSh)',
                        data: [8500, 9200, 7800, 10500, 12000, 14500, 12450],
                        borderColor: '#007bff',
                        backgroundColor: 'rgba(0, 123, 255, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: false
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                callback: function(value) {
                                    return 'KSh ' + value.toLocaleString();
                                }
                            }
                        }
                    }
                }
            });
        }
    }

    initializeAnalyticsCharts() {
        // Additional analytics charts can be initialized here
    }

    loadDashboard() {
        this.loadPage('dashboard');
    }

    handleResize() {
        // Handle responsive behavior
        if (window.innerWidth < 768) {
            document.getElementById('sidebar').classList.add('active');
        }
    }

    // Modal methods
    showAddUserModal() {
        alert('Add User Modal - This would open a modal to add a new user');
    }

    showAddPlanModal() {
        alert('Add Plan Modal - This would open a modal to add a new internet plan');
    }

    showAddRouterModal() {
        alert('Add Router Modal - This would open a modal to add a new router');
    }
}

// Initialize the system
const wifiSystem = new WiFiBillingSystem();
