/**
 * RetailPro Admin Dashboard Controller
 * Path: web/js/admin-dashboard.js
 * * Responsibilities:
 * 1. Fetch real-time stats from /api/dashboard/stats.
 * 2. Render Sales Trend & Top Products charts.
 * 3. Update KPI cards (Sales, Stock, Growth).
 * 4. Populate Recent Transactions & Low Stock tables.
 */

const AdminDashboard = {
    
    // --- 1. STATE ---
    charts: {
        sales: null,
        products: null
    },
    refreshInterval: 60000, // 60 seconds
    timer: null,

    // --- 2. INITIALIZATION ---
    init: function() {
        console.log("📊 Dashboard Initialized");
        
        // Initial Fetch
        this.fetchData();

        // Auto-Refresh Loop
        this.startAutoRefresh();

        // Listen for window resize to resize charts
        window.addEventListener('resize', () => {
            if(this.charts.sales) this.charts.sales.resize();
            if(this.charts.products) this.charts.products.resize();
        });
    },

    startAutoRefresh: function() {
        if (this.timer) clearInterval(this.timer);
        this.timer = setInterval(() => this.fetchData(), this.refreshInterval);
    },

    // --- 3. DATA FETCHING ---
    fetchData: async function() {
        try {
            // Using our Auth wrapper to handle tokens automatically
            const response = await Auth.fetch('/api/dashboard/stats');
            
            if (response && response.ok) {
                const result = await response.json();
                if (result.status === 'success') {
                    this.updateUI(result.data);
                }
            } else {
                console.warn("Dashboard sync failed");
            }
        } catch (error) {
            console.error("Dashboard Network Error:", error);
        }
    },

    // --- 4. UI UPDATES ---
    updateUI: function(data) {
        // A. Update KPI Cards
        this.animateValue("kpiSales", data.today_sales.total_sales, true);
        this.animateValue("kpiTransactions", data.today_sales.transactions, false);
        document.getElementById("kpiLowStock").textContent = data.low_stock_count;
        this.animateValue("kpiInvValue", data.inventory_summary.total_investment, true);
        
        // Update Inventory Subtext
        document.getElementById("kpiTotalItems").textContent = `${data.inventory_summary.total_products} Items total`;

        // Update Growth Indicator
        const growthEl = document.getElementById("kpiGrowth");
        const rate = parseFloat(data.growth_rate || 0);
        if (rate >= 0) {
            growthEl.innerHTML = `<i class="fas fa-arrow-up"></i> ${rate.toFixed(1)}%`;
            growthEl.className = "text-green-500 font-bold";
        } else {
            growthEl.innerHTML = `<i class="fas fa-arrow-down"></i> ${Math.abs(rate).toFixed(1)}%`;
            growthEl.className = "text-red-500 font-bold";
        }

        // B. Render Charts
        this.renderSalesChart(data.sales_trend);
        this.renderProductsChart(data.top_products);

        // C. Populate Tables
        this.renderRecentTransactions(data.recent_transactions);
        this.renderLowStock(data.low_stock_products);
    },

    // --- 5. CHART LOGIC ---
    
    renderSalesChart: function(trendData) {
        const ctx = document.getElementById('salesTrendChart');
        if (!ctx) return;

        // Prepare Data
        // Reversing if backend sends newest first, usually charts want oldest -> newest left to right
        // Assuming backend sends correct chronological order or we sort it here
        const labels = trendData.map(d => {
            const date = new Date(d.date);
            return date.toLocaleDateString('en-US', { weekday: 'short' });
        });
        const values = trendData.map(d => d.total_sales);

        // Destroy previous instance to prevent memory leaks/glitches
        if (this.charts.sales) this.charts.sales.destroy();

        this.charts.sales = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Revenue',
                    data: values,
                    borderColor: '#4f46e5', // Indigo 600
                    backgroundColor: 'rgba(79, 70, 229, 0.1)',
                    borderWidth: 3,
                    pointBackgroundColor: '#ffffff',
                    pointBorderColor: '#4f46e5',
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    fill: true,
                    tension: 0.3 // Smooth curves
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => ` ₹ ${ctx.raw.toLocaleString()}`
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: { borderDash: [2, 4], color: '#e5e7eb' },
                        ticks: { callback: (val) => '₹' + val } // Compact numbers
                    },
                    x: {
                        grid: { display: false }
                    }
                }
            }
        });
    },

    renderProductsChart: function(products) {
        const ctx = document.getElementById('topProductsChart');
        if (!ctx) return;

        const labels = products.map(p => p.name);
        const data = products.map(p => p.total_revenue);

        if (this.charts.products) this.charts.products.destroy();

        this.charts.products = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: labels,
                datasets: [{
                    data: data,
                    backgroundColor: [
                        '#6366f1', // Indigo
                        '#10b981', // Emerald
                        '#f59e0b', // Amber
                        '#ef4444', // Red
                        '#8b5cf6'  // Violet
                    ],
                    borderWidth: 0,
                    hoverOffset: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '75%', // Thinner ring
                plugins: {
                    legend: {
                        position: 'right',
                        labels: { boxWidth: 10, usePointStyle: true, font: { size: 11 } }
                    }
                }
            }
        });
    },

    // --- 6. TABLE RENDERERS ---

    renderRecentTransactions: function(txns) {
        const tbody = document.getElementById('recentTxnTable');
        if (!tbody) return;

        tbody.innerHTML = ''; // Clear

        if (txns.length === 0) {
            tbody.innerHTML = `<tr><td colspan="4" class="text-center py-4 text-gray-400 text-sm">No transactions today</td></tr>`;
            return;
        }

        txns.forEach(txn => {
            const time = new Date(txn.invoice_date).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
            const methodClass = txn.payment_method === 'cash' 
                ? 'bg-green-100 text-green-700' 
                : 'bg-blue-100 text-blue-700';

            const row = `
                <tr class="hover:bg-gray-50 transition-colors border-b border-gray-50 last:border-0">
                    <td class="px-6 py-3 font-mono text-xs text-gray-500">${txn.invoice_number}</td>
                    <td class="px-6 py-3 font-bold text-gray-800">₹ ${parseFloat(txn.grand_total).toFixed(2)}</td>
                    <td class="px-6 py-3">
                        <span class="px-2 py-0.5 text-[10px] uppercase font-bold rounded-full ${methodClass}">
                            ${txn.payment_method}
                        </span>
                    </td>
                    <td class="px-6 py-3 text-xs text-gray-400">${time}</td>
                </tr>
            `;
            tbody.insertAdjacentHTML('beforeend', row);
        });
    },

    renderLowStock: function(items) {
        const tbody = document.getElementById('lowStockTable');
        if (!tbody) return;

        tbody.innerHTML = '';

        if (items.length === 0) {
            tbody.innerHTML = `<tr><td colspan="4" class="text-center py-4 text-green-500 text-sm"><i class="fas fa-check-circle mr-1"></i> Stock levels healthy</td></tr>`;
            return;
        }

        items.forEach(item => {
            const row = `
                <tr class="hover:bg-red-50 transition-colors border-b border-gray-50 last:border-0 group">
                    <td class="px-6 py-3 text-sm font-medium text-gray-700">${item.name}</td>
                    <td class="px-6 py-3 text-sm font-bold text-red-600">${item.stock_quantity}</td>
                    <td class="px-6 py-3 text-xs text-gray-400">Min: ${item.min_stock}</td>
                    <td class="px-6 py-3 text-right">
                        <a href="inventory.html" class="text-xs bg-white border border-gray-200 text-gray-600 px-2 py-1 rounded hover:bg-indigo-50 hover:text-indigo-600 hover:border-indigo-200 transition-colors">
                            Restock
                        </a>
                    </td>
                </tr>
            `;
            tbody.insertAdjacentHTML('beforeend', row);
        });
    },

    // --- 7. UTILITIES ---

    /**
     * Smoothly counts numbers up for visual appeal
     */
    animateValue: function(elementId, endValue, isCurrency) {
        const obj = document.getElementById(elementId);
        if (!obj) return;
        
        // Simply set value if user prefers no animation or for simplicity in v1
        // To keep it robust, we just format and set.
        const val = parseFloat(endValue || 0);
        
        if (isCurrency) {
            obj.textContent = "₹ " + val.toLocaleString('en-IN', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
        } else {
            obj.textContent = val;
        }
    }
};

// Start the Dashboard Logic
AdminDashboard.init();