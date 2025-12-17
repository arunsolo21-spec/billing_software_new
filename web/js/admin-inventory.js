/**
 * RetailPro Admin Inventory Controller
 * Path: web/js/admin-inventory.js
 * * Responsibilities:
 * 1. Fetching and rendering the product list.
 * 2. Handling the "Add Product" modal and form submission.
 * 3. Client-side search filtering.
 * 4. Barcode printing triggers.
 */

const AdminInventory = {
    
    // --- 1. STATE ---
    allProducts: [], // Local cache for fast search

    // --- 2. INITIALIZATION ---
    init: function() {
        console.log("📦 Inventory Manager Initialized");
        
        // Load Data on Start
        this.fetchProducts();

        // Setup Event Listeners
        this.setupSearch();
        this.setupForm();
    },

    // --- 3. DATA FETCHING ---
    fetchProducts: async function() {
        const tableBody = document.getElementById('inventoryTableBody');
        const countLabel = document.getElementById('tableCount');
        
        // Show Loading State
        if (tableBody) {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="9" class="px-6 py-12 text-center text-gray-400">
                        <i class="fas fa-circle-notch fa-spin text-2xl mb-2"></i>
                        <p>Loading inventory...</p>
                    </td>
                </tr>`;
        }

        try {
            // Fetch from API
            const response = await Auth.fetch('/api/products/search?q='); // Empty q = all
            
            if (response && response.ok) {
                const result = await response.json();
                if (result.status === 'success') {
                    this.allProducts = result.data; // Cache it
                    this.renderTable(this.allProducts);
                    
                    if(countLabel) countLabel.textContent = `Showing ${this.allProducts.length} products`;
                } else {
                    this.showError("Failed to load products: " + result.message);
                }
            } else {
                this.showError("Server error while loading inventory.");
            }
        } catch (error) {
            console.error("Inventory Error:", error);
            this.showError("Network connection failed.");
        }
    },

    // --- 4. RENDERING ---
    renderTable: function(products) {
        const tableBody = document.getElementById('inventoryTableBody');
        if (!tableBody) return;

        tableBody.innerHTML = '';

        if (products.length === 0) {
            tableBody.innerHTML = `<tr><td colspan="9" class="px-6 py-8 text-center text-gray-500">No products found.</td></tr>`;
            return;
        }

        products.forEach(p => {
            // Logic for Badges
            const stock = p.stock_quantity || 0;
            const minStock = p.min_stock || 10;
            const isLow = stock <= minStock;
            
            // Format Currency
            const cost = parseFloat(p.purchase_price).toFixed(2);
            const price = parseFloat(p.selling_price).toFixed(2);

            const row = document.createElement('tr');
            row.className = "hover:bg-gray-50 border-b border-gray-100 transition-colors";
            
            row.innerHTML = `
                <td class="px-6 py-4">
                    <div class="font-medium text-gray-900">${p.name}</div>
                </td>
                <td class="px-6 py-4 font-mono text-xs text-gray-500">
                    ${p.barcode || '<span class="italic text-gray-300">None</span>'}
                </td>
                <td class="px-6 py-4 text-gray-600 text-sm">
                    ${p.category_name || 'General'}
                </td>
                <td class="px-6 py-4 text-right text-gray-500 font-mono text-xs">
                    ₹${cost}
                </td>
                <td class="px-6 py-4 text-right font-bold text-gray-800">
                    ₹${price}
                </td>
                <td class="px-6 py-4 text-center text-gray-600 text-xs">
                    ${p.gst_rate}%
                </td>
                <td class="px-6 py-4 text-center">
                    <span class="font-bold ${isLow ? 'text-red-600' : 'text-green-600'}">
                        ${stock}
                    </span>
                </td>
                <td class="px-6 py-4 text-center">
                    ${isLow 
                        ? `<span class="px-2 py-1 bg-red-100 text-red-800 text-[10px] font-bold rounded-full uppercase tracking-wider">Low Stock</span>`
                        : `<span class="px-2 py-1 bg-green-100 text-green-800 text-[10px] font-bold rounded-full uppercase tracking-wider">Active</span>`
                    }
                </td>
                <td class="px-6 py-4 text-center flex justify-center space-x-2">
                    <button onclick="AdminInventory.editProduct(${p.id})" class="text-indigo-600 hover:bg-indigo-50 p-2 rounded transition-colors" title="Edit">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button onclick="AdminInventory.printLabel('${p.barcode}')" class="text-gray-400 hover:text-gray-700 hover:bg-gray-100 p-2 rounded transition-colors" title="Print Barcode">
                        <i class="fas fa-print"></i>
                    </button>
                </td>
            `;
            tableBody.appendChild(row);
        });
    },

    // --- 5. FORM HANDLING ---
    setupForm: function() {
        const btn = document.getElementById('saveBtn');
        const form = document.getElementById('addProductForm'); // Ensure this ID matches your HTML

        // Expose helper functions globally for the HTML onclicks
        window.submitProductForm = () => this.submitForm();
        window.generateRandomBarcode = () => this.generateBarcode();
    },

    submitForm: async function() {
        const form = document.getElementById('addProductForm');
        const errorDiv = document.getElementById('formError');
        const btn = document.getElementById('saveBtn');

        // 1. Validate
        if (!form.name.value || !form.purchase_price.value || !form.selling_price.value) {
            this.showFormError("Please fill in Name, Cost Price, and Selling Price.");
            return;
        }

        // 2. Prepare Payload
        // Note: We use Auth.getUser() to get the ID, or fallback to the form's hidden field
        const user = Auth.getUser();
        
        const payload = {
            name: form.name.value.trim(),
            barcode: form.barcode.value.trim(),
            category_id: form.category_id.value || null,
            purchase_price: parseFloat(form.purchase_price.value),
            selling_price: parseFloat(form.selling_price.value),
            gst_rate: parseFloat(form.gst_rate.value || 0),
            stock_quantity: parseInt(form.stock_quantity.value || 0),
            min_stock: parseInt(form.min_stock.value || 10),
            user_id: user.user_id || 1
        };

        // 3. Send Request
        const originalText = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<i class="fas fa-circle-notch fa-spin"></i> Saving...';
        if(errorDiv) errorDiv.classList.add('hidden');

        try {
            const response = await Auth.fetch('/api/products', {
                method: 'POST',
                body: JSON.stringify(payload)
            });

            const result = await response.json();

            if (result.status === 'success') {
                // Success
                this.toggleModal('addProductModal');
                form.reset();
                this.fetchProducts(); // Refresh list
                alert("Product saved successfully!");
            } else {
                this.showFormError(result.message || "Failed to save product.");
            }
        } catch (e) {
            console.error(e);
            this.showFormError("Network Error. Check console.");
        } finally {
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
    },

    // --- 6. UTILITIES ---
    setupSearch: function() {
        const searchInput = document.getElementById('productSearch');
        if (!searchInput) return;

        searchInput.addEventListener('input', (e) => {
            const term = e.target.value.toLowerCase();
            
            // Filter local cache instead of hitting API every keystroke
            const filtered = this.allProducts.filter(p => 
                p.name.toLowerCase().includes(term) || 
                (p.barcode && p.barcode.includes(term))
            );
            
            this.renderTable(filtered);
        });
    },

    generateBarcode: function() {
        // Simple logic: Timestamp + Random 4 digits
        const timestamp = Date.now().toString().slice(-8); 
        const random = Math.floor(1000 + Math.random() * 9000);
        const code = timestamp + random;
        
        const input = document.getElementById('barcodeInput');
        if(input) input.value = code;
    },

    printLabel: function(barcode) {
        if (!barcode) {
            alert("This product has no barcode to print.");
            return;
        }
        // In a real app, this would hit the Python print driver
        // await Auth.fetch(`/api/printer/barcode?code=${barcode}`);
        alert(`Sending command to Label Printer for: ${barcode}`);
    },

    editProduct: function(id) {
        // Future feature: Populate modal with existing data and switch to "Update" mode
        alert(`Edit Mode for ID ${id} coming in v1.1`);
    },

    toggleModal: function(modalID) {
        // Matches the logic in inventory.html
        const modal = document.getElementById(modalID);
        if(modal) {
            modal.classList.toggle('opacity-0');
            modal.classList.toggle('pointer-events-none');
            document.body.classList.toggle('modal-active');
            
            // Clear errors when opening/closing
            const err = document.getElementById('formError');
            if(err) err.classList.add('hidden');
        }
    },

    showError: function(msg) {
        const body = document.getElementById('inventoryTableBody');
        if(body) body.innerHTML = `<tr><td colspan="9" class="px-6 py-12 text-center text-red-500">${msg}</td></tr>`;
    },

    showFormError: function(msg) {
        const el = document.getElementById('formError');
        if (el) {
            el.textContent = msg;
            el.classList.remove('hidden');
        } else {
            alert(msg);
        }
    }
};

// Initialize
AdminInventory.init();

// Expose toggleModal globally so HTML buttons can use onclick="toggleModal(...)"
window.toggleModal = (id) => AdminInventory.toggleModal(id);