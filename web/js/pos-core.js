/**
 * RetailPro POS Core Logic
 * Path: web/js/pos-core.js
 * * Responsibilities:
 * 1. Cart Management (Add, Remove, Update, Persist).
 * 2. Barcode Scanner Listener.
 * 3. Calculations (Tax, Discount, Total).
 * 4. Product Search API integration.
 */

const POSCore = {
    
    // --- 1. STATE & CONFIG ---
    cart: [],
    scannerBuffer: '',
    scannerTimeout: null,
    
    // Config: Tax behavior (Inclusive vs Exclusive)
    config: {
        taxInclusive: false // Set to true if prices already include tax
    },

    // --- 2. INITIALIZATION ---
    init: function() {
        console.log("🛒 POS Core Initialized");
        
        // Load persisted cart
        const saved = localStorage.getItem('cart');
        if (saved) {
            this.cart = JSON.parse(saved);
            this.refreshUI();
        }

        // Setup Hardware Listeners
        this.setupBarcodeListener();
    },

    // --- 3. CART ACTIONS ---

    /**
     * Adds a product to the cart or increments quantity if exists.
     * @param {Object} product - The product object from API
     */
    addToCart: function(product) {
        // 1. Check if item exists in cart
        const existingIndex = this.cart.findIndex(item => item.id === product.id);

        if (existingIndex > -1) {
            // Item exists, check stock
            const currentQty = this.cart[existingIndex].qty;
            const maxStock = product.stock_quantity;

            if (currentQty + 1 > maxStock) {
                this.playSound('error');
                alert(`Cannot add more. Only ${maxStock} in stock.`);
                return;
            }

            this.cart[existingIndex].qty += 1;
        } else {
            // New item
            if (product.stock_quantity <= 0) {
                this.playSound('error');
                alert("Item is Out of Stock!");
                return;
            }

            this.cart.push({
                id: product.id,
                name: product.name,
                barcode: product.barcode,
                price: parseFloat(product.selling_price),
                qty: 1,
                gst: parseFloat(product.gst_rate || 0),
                discount_percent: 0,
                stock: product.stock_quantity
            });
        }

        this.playSound('beep');
        this.saveAndRender();
    },

    /**
     * Updates quantity or discount of an item.
     * @param {number} index - Cart index
     * @param {number} qty - New quantity (0 removes item)
     */
    updateItemQty: function(index, qty) {
        if (qty <= 0) {
            this.removeFromCart(index);
            return;
        }

        const item = this.cart[index];
        if (item.stock && qty > item.stock) {
            this.playSound('error');
            alert(`Stock Limit Reached: ${item.stock} available`);
            return; // Reject update
        }

        this.cart[index].qty = qty;
        this.saveAndRender();
    },

    removeFromCart: function(index) {
        if (confirm(`Remove ${this.cart[index].name}?`)) {
            this.cart.splice(index, 1);
            this.saveAndRender();
        }
    },

    clearCart: function() {
        if (this.cart.length === 0) return;
        
        if (confirm("Clear current order?")) {
            this.cart = [];
            this.saveAndRender();
        }
    },

    // --- 4. CALCULATIONS & UI ---

    /**
     * Persists cart to storage and triggers UI refresh.
     * Use this instead of calling renderCart() directly.
     */
    saveAndRender: function() {
        localStorage.setItem('cart', JSON.stringify(this.cart));
        
        // If we are on pos.html, call the global render function
        if (typeof window.renderCart === 'function') {
            window.renderCart(); 
        }
    },

    /**
     * Returns the full calculated totals object.
     * Used by Checkout and Cart pages.
     */
    getTotals: function() {
        let subtotal = 0;
        let taxTotal = 0;
        let discountTotal = 0;
        let count = 0;

        this.cart.forEach(item => {
            const basePrice = item.price * item.qty;
            
            // Discount Logic
            const itemDiscount = basePrice * (item.discount_percent / 100);
            const taxableAmount = basePrice - itemDiscount;

            // Tax Logic
            let itemTax = 0;
            if (this.config.taxInclusive) {
                // If price is 118 and tax is 18%, tax is 18.
                itemTax = taxableAmount - (taxableAmount / (1 + (item.gst / 100)));
            } else {
                // If price is 100 and tax is 18%, tax is 18.
                itemTax = taxableAmount * (item.gst / 100);
            }

            subtotal += basePrice;
            discountTotal += itemDiscount;
            taxTotal += itemTax;
            count += item.qty;
        });

        const grandTotal = subtotal - discountTotal + (this.config.taxInclusive ? 0 : taxTotal);

        return {
            subtotal: subtotal.toFixed(2),
            tax: taxTotal.toFixed(2),
            discount: discountTotal.toFixed(2),
            total: grandTotal.toFixed(2),
            count: count
        };
    },

    refreshUI: function() {
        // Trigger external renderers if available
        if (typeof window.renderCart === 'function') window.renderCart();
        if (typeof window.updateTotals === 'function') window.updateTotals();
    },

    // --- 5. HARDWARE INTEGRATION (BARCODE) ---

    /**
     * Listens for fast keystrokes (standard behavior of USB scanners).
     * If keys arrive < 50ms apart, it's a scanner, not a human.
     */
    setupBarcodeListener: function() {
        document.addEventListener('keydown', (e) => {
            // Ignore if user is typing in a search box or input
            const tag = document.activeElement.tagName.toUpperCase();
            if (tag === 'INPUT' || tag === 'TEXTAREA') return;

            // F9: Force focus to invisible scanner input (optional)
            if (e.key === 'F9') { e.preventDefault(); return; }

            // Handle Barcode Buffer
            if (e.key === 'Enter') {
                if (this.scannerBuffer.length > 2) {
                    console.log("Scanner Input:", this.scannerBuffer);
                    this.handleScan(this.scannerBuffer);
                }
                this.scannerBuffer = '';
            } else if (e.key.length === 1) {
                // Append char
                this.scannerBuffer += e.key;
                
                // Reset buffer if typing is too slow (human typing)
                clearTimeout(this.scannerTimeout);
                this.scannerTimeout = setTimeout(() => {
                    this.scannerBuffer = '';
                }, 100); // 100ms gap resets buffer
            }
        });
    },

    /**
     * Search product by barcode via API
     */
    handleScan: async function(barcode) {
        try {
            // Assuming Auth.fetch exists from auth.js
            const response = await Auth.fetch(`/api/products/barcode/${barcode}`);
            
            if (response && response.ok) {
                const result = await response.json();
                if (result.status === 'success') {
                    this.addToCart(result.data);
                    
                    // Visual Feedback
                    const btn = document.getElementById('scannerBtn');
                    if(btn) {
                        btn.classList.add('scanner-active');
                        setTimeout(() => btn.classList.remove('scanner-active'), 500);
                    }
                } else {
                    this.playSound('error');
                    alert("Product not found");
                }
            } else {
                this.playSound('error');
                // Don't alert on 404 to avoid interrupting flow too much
                console.warn("Scan failed: Product not found");
            }
        } catch (e) {
            console.error("Scan Error:", e);
        }
    },

    // --- 6. API SEARCH HELPER ---

    searchProducts: async function(query) {
        try {
            const response = await Auth.fetch(`/api/products/search?q=${query}`);
            const result = await response.json();
            return result.status === 'success' ? result.data : [];
        } catch (e) {
            console.error(e);
            return [];
        }
    },

    // --- 7. UTILS ---

    playSound: function(type) {
        // You can add real audio files to /static/sounds/
        // For now, we just log.
        // const audio = new Audio(`/static/sounds/${type}.mp3`);
        // audio.play().catch(() => {});
    },

    formatCurrency: function(amount) {
        return "₹ " + parseFloat(amount).toFixed(2);
    }
};

// Initialize on Load
POSCore.init();