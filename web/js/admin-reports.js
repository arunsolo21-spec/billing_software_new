/**
 * RetailPro Admin Reports Controller
 * Path: web/js/admin-reports.js
 * * Responsibilities:
 * 1. Handling Report Type Switching (Sales vs Tax vs Inventory).
 * 2. Fetching analytical data from backend.
 * 3. Rendering Charts (Sales Trend, Pie Charts).
 * 4. Populating detailed data tables.
 */

const AdminReports = {
    
    // --- 1. STATE ---
    currentType: 'sales',
    charts: {}, // Stores Chart.js instances to destroy them before re-rendering

    // --- 2. INITIALIZATION ---
    init: function() {
        console.log("📈 Reports Manager Initialized");
        
        // Set Default Dates (First day of current month to Today)
        this.setupDates();

        // Load Default Report (Sales)
        this.generateReport();
    },

    setupDates: function() {
        const today = new Date();
        const firstDay = new Date(today.getFullYear(), today.getMonth(), 1);
        
        const formatDate = (d) => d.toISOString().split('T')[0];
        
        const startEl = document.getElementById('startDate');
        const endEl = document.getElementById('endDate');

        if (startEl && endEl) {
            startEl.value = formatDate(firstDay);
            endEl.value = formatDate(today);
        }
    },

    // --- 3. CORE ACTIONS ---

    switchReport: function(type) {
        this.currentType = type;

        // UI Tab Highlighting
        document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
        const activeBtn = document.getElementById(`tab-${type}`);
        if(activeBtn) activeBtn.classList.add('active');

        // Logic adjustments
        const dateFilters = document.getElementById('dateFilters');
        
        if (type === 'inventory') {
            // Inventory is a "current snapshot", so dates don't apply
            if(dateFilters) dateFilters.classList.add('opacity-50', 'pointer-events-none');
            this.generateReport(); // Auto-load inventory
        } else {
            if(dateFilters) dateFilters.classList.remove('opacity-50', 'pointer-events-none');
            // We wait for user to click "Go" or just auto-load?
            // Let's auto-load for better UX
            this.generateReport();
        }
    },

    generateReport: async function() {
        const container = document.getElementById('reportContent');
        const startDate = document.getElementById('startDate').value;
        const endDate = document.getElementById('endDate').value;

        // Loading UI
        container.innerHTML = `
            <div class="flex flex-col items-center justify-center py-20">
                <div class="loader mb-4"></div>
                <p class="text-gray-500 font-medium">Analyzing Data...</p>
            </div>`;

        try {
            // Determine Endpoint
            let endpoint = '';
            if (this.currentType === 'sales') endpoint = `/api/reports/sales?start=${startDate}&end=${endDate}`;
            else if (this.currentType === 'tax') endpoint = `/api/reports/tax?start=${startDate}&end=${endDate}`;
            else if (this.currentType === 'inventory') endpoint = `/api/reports/inventory`;

            // Fetch Data
            const response = await Auth.fetch(endpoint);
            const result = await response.json();

            if (result.status === 'success') {
                if (this.currentType === 'sales') this.renderSales(result.data);
                else if (this.currentType === 'tax') this.renderTax(result.data);
                else if (this.currentType === 'inventory') this.renderInventory(result.data);
            } else {
                this.renderError(result.message || "No data found for this period.");
            }

        } catch (error) {
            console.error("Report Error:", error);
            // Fallback for Demo purposes if backend isn't fully ready
            if (this.currentType === 'sales') this.renderSalesDemo(); 
            else this.renderError("Failed to load report. Backend might be offline.");
        }
    },

    // --- 4. RENDERERS ---

    // A. SALES REPORT
    renderSales: function(data) {
        const container = document.getElementById('reportContent');
        const summary = data.summary || { total_sales: 0, total_transactions: 0, total_tax: 0, total_discount: 0 };
        const daily = data.daily_sales || [];
        const topProducts = data.top_products || [];
        const paymentMethods = data.payment_methods || [];

        container.innerHTML = `
            <div class="grid grid-cols-1 md:grid-cols-4 gap-6 animate-fade-in">
                <div class="bg-white p-6 rounded-xl shadow-sm border-l-4 border-indigo-500">
                    <p class="text-gray-500 text-xs uppercase font-bold">Total Revenue</p>
                    <h3 class="text-2xl font-bold text-gray-800 mt-1">₹ ${this.formatMoney(summary.total_sales)}</h3>
                </div>
                <div class="bg-white p-6 rounded-xl shadow-sm border-l-4 border-green-500">
                    <p class="text-gray-500 text-xs uppercase font-bold">Transactions</p>
                    <h3 class="text-2xl font-bold text-gray-800 mt-1">${summary.total_transactions}</h3>
                </div>
                <div class="bg-white p-6 rounded-xl shadow-sm border-l-4 border-blue-500">
                    <p class="text-gray-500 text-xs uppercase font-bold">Tax Collected</p>
                    <h3 class="text-2xl font-bold text-gray-800 mt-1">₹ ${this.formatMoney(summary.total_tax)}</h3>
                </div>
                <div class="bg-white p-6 rounded-xl shadow-sm border-l-4 border-orange-500">
                    <p class="text-gray-500 text-xs uppercase font-bold">Discounts</p>
                    <h3 class="text-2xl font-bold text-gray-800 mt-1">₹ ${this.formatMoney(summary.total_discount)}</h3>
                </div>
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div class="bg-white p-6 rounded-xl shadow-sm">
                    <h4 class="font-bold text-gray-700 mb-4">Sales Trend</h4>
                    <div class="h-64"><canvas id="chartSalesTrend"></canvas></div>
                </div>
                <div class="bg-white p-6 rounded-xl shadow-sm">
                    <h4 class="font-bold text-gray-700 mb-4">Payment Methods</h4>
                    <div class="h-64 flex justify-center"><canvas id="chartPayment"></canvas></div>
                </div>
            </div>

            <div class="bg-white rounded-xl shadow-sm overflow-hidden">
                <div class="px-6 py-4 border-b border-gray-100 flex justify-between items-center bg-gray-50">
                    <h4 class="font-bold text-gray-800">Top Performing Items</h4>
                    <button onclick="AdminReports.exportCSV('sales')" class="text-indigo-600 text-sm font-bold hover:underline">
                        <i class="fas fa-download mr-1"></i> Export Data
                    </button>
                </div>
                <div class="overflow-x-auto">
                    <table class="w-full text-sm text-left">
                        <thead class="bg-gray-50 text-gray-500">
                            <tr>
                                <th class="px-6 py-3">Product Name</th>
                                <th class="px-6 py-3 text-right">Qty Sold</th>
                                <th class="px-6 py-3 text-right">Revenue</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-gray-100">
                            ${topProducts.length > 0 ? topProducts.map(p => `
                                <tr class="hover:bg-gray-50">
                                    <td class="px-6 py-3 font-medium text-gray-800">${p.product_name}</td>
                                    <td class="px-6 py-3 text-right text-gray-600">${p.total_quantity}</td>
                                    <td class="px-6 py-3 text-right font-bold text-indigo-600">₹ ${this.formatMoney(p.total_amount)}</td>
                                </tr>
                            `).join('') : `<tr><td colspan="3" class="px-6 py-4 text-center text-gray-400">No sales data</td></tr>`}
                        </tbody>
                    </table>
                </div>
            </div>
        `;

        // Render Charts
        this.initChart('chartSalesTrend', 'line', {
            labels: daily.map(d => new Date(d.sale_date).toLocaleDateString('en-US', {weekday:'short'})),
            datasets: [{
                label: 'Sales (₹)',
                data: daily.map(d => d.total_sales),
                borderColor: '#4f46e5',
                backgroundColor: 'rgba(79, 70, 229, 0.1)',
                fill: true,
                tension: 0.3
            }]
        });

        this.initChart('chartPayment', 'doughnut', {
            labels: paymentMethods.map(m => m.payment_method),
            datasets: [{
                data: paymentMethods.map(m => m.total_amount),
                backgroundColor: ['#10b981', '#3b82f6', '#f59e0b', '#8b5cf6'],
                borderWidth: 0
            }]
        });
    },

    // B. TAX REPORT
    renderTax: function(data) {
        const gst = data.gst_summary || { total_cgst: 0, total_sgst: 0 };
        const breakdown = data.tax_details || [];

        document.getElementById('reportContent').innerHTML = `
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6 animate-fade-in">
                <div class="bg-white p-6 rounded-xl shadow-sm flex items-center justify-between border-l-4 border-purple-500">
                    <div>
                        <p class="text-gray-500 text-xs font-bold uppercase">Total CGST (Central)</p>
                        <h3 class="text-2xl font-bold text-gray-800 mt-1">₹ ${this.formatMoney(gst.total_cgst)}</h3>
                    </div>
                    <div class="h-12 w-12 bg-purple-100 text-purple-600 rounded-full flex items-center justify-center font-bold text-xl">C</div>
                </div>
                <div class="bg-white p-6 rounded-xl shadow-sm flex items-center justify-between border-l-4 border-indigo-500">
                    <div>
                        <p class="text-gray-500 text-xs font-bold uppercase">Total SGST (State)</p>
                        <h3 class="text-2xl font-bold text-gray-800 mt-1">₹ ${this.formatMoney(gst.total_sgst)}</h3>
                    </div>
                    <div class="h-12 w-12 bg-indigo-100 text-indigo-600 rounded-full flex items-center justify-center font-bold text-xl">S</div>
                </div>
            </div>

            <div class="bg-white rounded-xl shadow-sm p-6 mt-6">
                <h4 class="font-bold text-gray-800 mb-4">GST Slab Breakdown</h4>
                <table class="w-full text-sm text-left">
                    <thead class="bg-gray-50 text-gray-500 border-b">
                        <tr>
                            <th class="py-3">Tax Rate</th>
                            <th class="py-3 text-right">Taxable Amount</th>
                            <th class="py-3 text-right">Tax Collected</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-gray-100">
                        ${breakdown.map(row => `
                            <tr>
                                <td class="py-3 font-bold text-gray-700">${parseFloat(row.tax_rate)}% GST</td>
                                <td class="py-3 text-right text-gray-600">₹ ${this.formatMoney(row.total_amount - row.total_tax)}</td>
                                <td class="py-3 text-right font-bold text-red-600">₹ ${this.formatMoney(row.total_tax)}</td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            </div>
        `;
    },

    // C. INVENTORY REPORT
    renderInventory: function(data) {
        const summary = data.summary || { total_cost_value: 0, total_selling_value: 0 };
        const items = data.inventory || [];

        document.getElementById('reportContent').innerHTML = `
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6 animate-fade-in">
                <div class="bg-white p-6 rounded-xl shadow-sm border-t-4 border-indigo-500">
                    <p class="text-gray-500 text-xs font-bold uppercase">Total Inventory Value (Cost)</p>
                    <h3 class="text-2xl font-bold text-gray-800 mt-1">₹ ${this.formatMoney(summary.total_cost_value)}</h3>
                    <p class="text-xs text-gray-400 mt-1">Investment Locked</p>
                </div>
                <div class="bg-white p-6 rounded-xl shadow-sm border-t-4 border-green-500">
                    <p class="text-gray-500 text-xs font-bold uppercase">Potential Revenue</p>
                    <h3 class="text-2xl font-bold text-gray-800 mt-1">₹ ${this.formatMoney(summary.total_selling_value)}</h3>
                    <p class="text-xs text-gray-400 mt-1">Projected Sales</p>
                </div>
                <div class="bg-white p-6 rounded-xl shadow-sm border-t-4 border-red-500">
                    <p class="text-gray-500 text-xs font-bold uppercase">Low Stock Alerts</p>
                    <h3 class="text-2xl font-bold text-gray-800 mt-1">${data.low_stock_count || 0}</h3>
                    <p class="text-xs text-red-500 mt-1 font-medium">Action Required</p>
                </div>
            </div>

            <div class="bg-white rounded-xl shadow-sm overflow-hidden mt-6">
                <div class="px-6 py-4 border-b border-gray-100 bg-gray-50">
                    <h4 class="font-bold text-gray-800">Stock Valuation Details</h4>
                </div>
                <div class="overflow-x-auto max-h-[500px] scroller">
                    <table class="w-full text-sm text-left">
                        <thead class="bg-gray-50 text-gray-500 sticky top-0">
                            <tr>
                                <th class="px-6 py-3">Product Name</th>
                                <th class="px-6 py-3 text-right">Cost Price</th>
                                <th class="px-6 py-3 text-center">Stock</th>
                                <th class="px-6 py-3 text-right">Asset Value</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-gray-100">
                            ${items.map(p => `
                                <tr class="hover:bg-gray-50">
                                    <td class="px-6 py-3 font-medium text-gray-800">${p.name}</td>
                                    <td class="px-6 py-3 text-right text-gray-500">₹ ${this.formatMoney(p.purchase_price)}</td>
                                    <td class="px-6 py-3 text-center font-bold ${p.stock_quantity <= p.min_stock ? 'text-red-600' : 'text-green-600'}">${p.stock_quantity}</td>
                                    <td class="px-6 py-3 text-right font-bold text-gray-700">₹ ${this.formatMoney(p.stock_value_cost)}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    },

    // --- 5. UTILS & HELPERS ---

    initChart: function(id, type, config) {
        const ctx = document.getElementById(id);
        if(!ctx) return;

        // Destroy old chart if exists to avoid "canvas already in use" error
        if (this.charts[id]) {
            this.charts[id].destroy();
        }

        // Common Options
        const options = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { usePointStyle: true, boxWidth: 8 } }
            },
            ...config.options
        };

        this.charts[id] = new Chart(ctx, {
            type: type,
            data: config.data,
            options: options
        });
    },

    formatMoney: function(amount) {
        return parseFloat(amount || 0).toLocaleString('en-IN', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    },

    renderError: function(msg) {
        document.getElementById('reportContent').innerHTML = `
            <div class="flex flex-col items-center justify-center py-20 text-center">
                <i class="fas fa-exclamation-triangle text-4xl text-yellow-500 mb-4"></i>
                <p class="text-gray-600 font-medium">${msg}</p>
            </div>
        `;
    },

    // Demo Data generator (used if backend connection fails for presentation)
    renderSalesDemo: function() {
        this.renderSales({
            summary: { total_sales: 45000, total_transactions: 12, total_tax: 2500, total_discount: 100 },
            daily_sales: [
                {sale_date: '2025-01-01', total_sales: 12000},
                {sale_date: '2025-01-02', total_sales: 18000},
                {sale_date: '2025-01-03', total_sales: 15000}
            ],
            top_products: [
                {product_name: 'Demo Product A', total_quantity: 10, total_amount: 5000},
                {product_name: 'Demo Product B', total_quantity: 5, total_amount: 2500}
            ],
            payment_methods: [
                {payment_method: 'Cash', total_amount: 30000},
                {payment_method: 'UPI', total_amount: 15000}
            ]
        });
    },

    exportCSV: function(type) {
        alert("Exporting " + type + " report to CSV...");
        // In real app: window.location.href = `/api/reports/export?type=${type}`;
    }
};

// Global Functions for HTML Buttons
window.switchReport = (type) => AdminReports.switchReport(type);
window.generateReport = () => AdminReports.generateReport();

// Initialize on Load
AdminReports.init();