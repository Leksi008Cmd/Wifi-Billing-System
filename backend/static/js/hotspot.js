// WiFi Hotspot Login Portal JavaScript

class HotspotPortal {
    constructor() {
        this.selectedPlan = null;
        this.paymentTimer = null;
        this.countdownTimer = null;
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadPlans();
    }

    setupEventListeners() {
        // Plan selection
        document.querySelectorAll('.btn-select-plan').forEach(button => {
            button.addEventListener('click', (e) => {
                e.preventDefault();
                const planCard = button.closest('.plan-card');
                this.selectPlan(planCard);
            });
        });

        // Payment form submission
        const paymentForm = document.getElementById('paymentForm');
        if (paymentForm) {
            paymentForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.processPayment();
            });
        }

        // Connect button
        const connectButton = document.getElementById('connectButton');
        if (connectButton) {
            connectButton.addEventListener('click', () => {
                this.connectToInternet();
            });
        }

        // Phone number formatting
        const phoneInput = document.getElementById('phoneNumber');
        if (phoneInput) {
            phoneInput.addEventListener('input', (e) => {
                this.formatPhoneNumber(e.target);
            });
        }
    }

    loadPlans() {
        // Load plans from API
        fetch('/api/payments/hotspot/plans/')
            .then(response => response.json())
            .then(data => {
                this.displayPlans(data.results || data);
            })
            .catch(error => {
                console.error('Error loading plans:', error);
                // Fallback to hardcoded plans
                this.displayFallbackPlans();
            });
    }

    selectPlan(planCard) {
        // Remove previous selection
        document.querySelectorAll('.plan-card').forEach(card => {
            card.classList.remove('selected');
        });

        // Add selection to clicked plan
        planCard.classList.add('selected');
        
        // Store selected plan data
        this.selectedPlan = {
            name: planCard.dataset.plan,
            price: planCard.dataset.price,
            displayName: planCard.querySelector('h4').textContent
        };

        // Show payment section
        this.showPaymentSection();
        
        // Scroll to payment section
        setTimeout(() => {
            document.getElementById('paymentSection').scrollIntoView({ 
                behavior: 'smooth' 
            });
        }, 100);
    }

    showPaymentSection() {
        // Hide other sections
        document.getElementById('processingSection').style.display = 'none';
        document.getElementById('successSection').style.display = 'none';
        
        // Show payment section
        const paymentSection = document.getElementById('paymentSection');
        paymentSection.style.display = 'block';
        paymentSection.classList.add('fade-in');
        
        // Update selected plan info
        document.getElementById('selectedPlanName').textContent = this.selectedPlan.displayName;
        document.getElementById('selectedPlanPrice').textContent = `KSh ${this.selectedPlan.price}`;
        
        // Focus on phone input
        setTimeout(() => {
            document.getElementById('phoneNumber').focus();
        }, 300);
    }

    formatPhoneNumber(input) {
        // Remove all non-digit characters
        let value = input.value.replace(/\D/g, '');
        
        // Format for Kenyan numbers
        if (value.length > 0) {
            if (value.startsWith('0') && value.length >= 10) {
                value = '0' + value.slice(1, 10);
            } else if (value.startsWith('7') && value.length >= 9) {
                value = '0' + value.slice(0, 9);
            } else if (value.startsWith('254') && value.length >= 12) {
                value = '0' + value.slice(3, 12);
            }
        }
        
        input.value = value;
    }

    async processPayment() {
        const phoneNumber = document.getElementById('phoneNumber').value;
        const email = document.getElementById('email').value;
        
        // Validation
        if (!phoneNumber || phoneNumber.length !== 10) {
            this.showError('Please enter a valid phone number');
            return;
        }

        if (!phoneNumber.startsWith('07') && !phoneNumber.startsWith('01')) {
            this.showError('Please enter a valid Kenyan phone number');
            return;
        }

        // Show processing
        this.showProcessingSection();
        
        try {
            // Call backend API for M-Pesa payment
            const paymentData = {
                phone_number: phoneNumber,
                amount: this.selectedPlan.price,
                plan_id: this.selectedPlan.id || 1, // Default to first plan if no ID
                email: email
            };

            const response = await fetch('/api/payments/hotspot/initiate-payment/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCookie('csrftoken')
                },
                body: JSON.stringify(paymentData)
            });
            
            const result = await response.json();
            
            if (response.ok && result.success) {
                // Start countdown
                this.startCountdown(30);
                
                // Check payment status
                this.checkPaymentStatus(result.transaction_id);
            } else {
                this.showError(result.message || 'Payment failed. Please try again.');
                this.showPaymentSection();
            }
        } catch (error) {
            console.error('Payment error:', error);
            this.showError('Payment processing error. Please try again.');
            this.showPaymentSection();
        }
    }

    getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    displayPlans(plans) {
        const plansContainer = document.getElementById('plansContainer');
        if (!plansContainer) return;
        
        plansContainer.innerHTML = '';
        
        plans.forEach(plan => {
            const planCard = document.createElement('div');
            planCard.className = 'plan-card';
            planCard.dataset.plan = plan.name;
            planCard.dataset.price = plan.price;
            planCard.dataset.id = plan.id;
            
            // Create description from available data
            const description = `${plan.duration_display} - ${plan.speed_limit_mbps ? plan.speed_limit_mbps + ' Mbps' : 'High Speed'}`;
            
            planCard.innerHTML = `
                <div class="plan-header">
                    <h4>${plan.name}</h4>
                    <div class="plan-price">KSh ${plan.price}</div>
                </div>
                <div class="plan-details">
                    <p>${description}</p>
                    <ul class="features-list">
                        ${plan.features ? plan.features.map(feature => `<li>${feature}</li>`).join('') : '<li>High Speed Internet</li>'}
                    </ul>
                </div>
                <button class="btn btn-primary btn-select-plan">Select Plan</button>
            `;
            
            plansContainer.appendChild(planCard);
        });
        
        // Re-attach event listeners
        this.setupEventListeners();
    }

    displayFallbackPlans() {
        // Fallback plans if API fails
        const fallbackPlans = [
            { 
                id: 1, 
                name: '1 Hour Basic', 
                price: 10, 
                duration_display: '1 hour',
                speed_limit_mbps: 2,
                features: ['High Speed (2 Mbps)', 'Unlimited Data']
            },
            { 
                id: 2, 
                name: '2 Hours Standard', 
                price: 20, 
                duration_display: '2 hours',
                speed_limit_mbps: 5,
                features: ['High Speed (5 Mbps)', 'Unlimited Data']
            },
            { 
                id: 3, 
                name: '24 Hours Unlimited', 
                price: 100, 
                duration_display: '1 day',
                speed_limit_mbps: 20,
                features: ['High Speed (20 Mbps)', 'Unlimited Data']
            },
        ];
        
        this.displayPlans(fallbackPlans);
    }

    showProcessingSection() {
        // Hide other sections
        document.getElementById('paymentSection').style.display = 'none';
        document.getElementById('successSection').style.display = 'none';
        
        // Show processing section
        const processingSection = document.getElementById('processingSection');
        processingSection.style.display = 'block';
        processingSection.classList.add('fade-in');
    }

    startCountdown(seconds) {
        let remaining = seconds;
        const countdownElement = document.getElementById('countdown');
        
        this.countdownTimer = setInterval(() => {
            remaining--;
            countdownElement.textContent = remaining;
            
            if (remaining <= 0) {
                clearInterval(this.countdownTimer);
                this.handlePaymentTimeout();
            }
        }, 1000);
    }

    async checkPaymentStatus(transactionId) {
        // Check payment status every 3 seconds
        this.paymentTimer = setInterval(async () => {
            try {
                const response = await fetch(`/api/payments/hotspot/check-payment/?transaction_id=${transactionId}`);
                const result = await response.json();
                
                if (response.ok && result.status === 'completed') {
                    clearInterval(this.paymentTimer);
                    clearInterval(this.countdownTimer);
                    this.showSuccessSection();
                } else if (response.ok && result.status === 'failed') {
                    clearInterval(this.paymentTimer);
                    clearInterval(this.countdownTimer);
                    this.showError('Payment failed. Please try again.');
                    this.showPaymentSection();
                }
            } catch (error) {
                console.error('Error checking payment status:', error);
            }
        }, 3000);
    }

    async simulatePaymentStatusCheck(transactionId) {
        // Simulate payment confirmation after 10 seconds
        await new Promise(resolve => setTimeout(resolve, 10000));
        return 'success';
    }

    handlePaymentTimeout() {
        clearInterval(this.paymentTimer);
        this.showError('Payment timeout. Please check your phone and try again.');
        this.showPaymentSection();
    }

    showSuccessSection() {
        // Hide other sections
        document.getElementById('paymentSection').style.display = 'none';
        document.getElementById('processingSection').style.display = 'none';
        
        // Show success section
        const successSection = document.getElementById('successSection');
        successSection.style.display = 'block';
        successSection.classList.add('fade-in');
        
        // Update success info
        document.getElementById('activePlan').textContent = this.selectedPlan.displayName;
        document.getElementById('expiryTime').textContent = this.calculateExpiryTime();
    }

    calculateExpiryTime() {
        const now = new Date();
        let expiry = new Date();
        
        switch(this.selectedPlan.name) {
            case '30min':
                expiry.setMinutes(now.getMinutes() + 30);
                break;
            case '1hr':
                expiry.setHours(now.getHours() + 1);
                break;
            case '3hr':
                expiry.setHours(now.getHours() + 3);
                break;
            case '6hr':
                expiry.setHours(now.getHours() + 6);
                break;
            case '24hr':
                expiry.setDate(now.getDate() + 1);
                break;
            case '1week':
                expiry.setDate(now.getDate() + 7);
                break;
            case '1month':
                expiry.setMonth(now.getMonth() + 1);
                break;
            default:
                expiry.setHours(now.getHours() + 1);
        }
        
        return expiry.toLocaleString();
    }

    connectToInternet() {
        // Show connecting message
        const button = document.getElementById('connectButton');
        const originalText = button.innerHTML;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Connecting...';
        button.disabled = true;
        
        // Simulate connection process
        setTimeout(() => {
            // In a real implementation, this would redirect to the internet
            // or notify the MikroTik router to allow access
            alert('Connection successful! You can now browse the internet.');
            
            // Reset button
            button.innerHTML = originalText;
            button.disabled = false;
            
            // Optionally redirect to a success page or the internet
            // window.location.href = 'http://example.com';
        }, 2000);
    }

    showError(message) {
        // Create error message element
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-message';
        errorDiv.innerHTML = `
            <i class="fas fa-exclamation-triangle"></i> ${message}
        `;
        
        // Insert at the top of the current visible section
        const visibleSection = document.querySelector('.payment-section:visible, .processing-section:visible, .success-section:visible') || 
                              document.querySelector('.payment-section, .processing-section, .success-section');
        
        if (visibleSection) {
            visibleSection.insertBefore(errorDiv, visibleSection.firstChild);
            
            // Auto-remove after 5 seconds
            setTimeout(() => {
                errorDiv.remove();
            }, 5000);
        }
    }

    showSuccess(message) {
        // Create success message element
        const successDiv = document.createElement('div');
        successDiv.className = 'success-message';
        successDiv.innerHTML = `
            <i class="fas fa-check-circle"></i> ${message}
        `;
        
        // Insert at the top of the current visible section
        const visibleSection = document.querySelector('.payment-section:visible, .processing-section:visible, .success-section:visible') || 
                              document.querySelector('.payment-section, .processing-section, .success-section');
        
        if (visibleSection) {
            visibleSection.insertBefore(successDiv, visibleSection.firstChild);
            
            // Auto-remove after 5 seconds
            setTimeout(() => {
                successDiv.remove();
            }, 5000);
        }
    }

    // Utility methods
    validateEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    }

    formatCurrency(amount) {
        return new Intl.NumberFormat('en-KE', {
            style: 'currency',
            currency: 'KES'
        }).format(amount);
    }

    // Cleanup method
    destroy() {
        if (this.paymentTimer) {
            clearInterval(this.paymentTimer);
        }
        if (this.countdownTimer) {
            clearInterval(this.countdownTimer);
        }
    }
}

// Initialize the hotspot portal when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.hotspotPortal = new HotspotPortal();
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (window.hotspotPortal) {
        window.hotspotPortal.destroy();
    }
});
