/**
 * RetailPro Authentication System
 * Path: web/js/auth.js
 * * Usage: Include this script in the <head> of your HTML files.
 * It automatically secures the page based on the path (/admin or /cashier).
 */

const Auth = {
    
    // --- 1. CORE UTILITIES ---

    getToken: () => localStorage.getItem('token'),
    
    getUser: () => JSON.parse(localStorage.getItem('user') || '{}'),

    isAuthenticated: () => !!localStorage.getItem('token'),

    // --- 2. SESSION MANAGEMENT ---

    /**
     * Checks if the user is allowed on the current page.
     * Runs automatically when file is loaded.
     */
    checkProtection: function() {
        const path = window.location.pathname;
        const isLoginPage = path === '/' || path.endsWith('index.html');
        
        // 1. If on Login Page, redirect if already logged in
        if (isLoginPage) {
            if (this.isAuthenticated()) {
                const role = this.getUser().role;
                if (role === 'admin') window.location.href = '/admin/dashboard.html';
                if (role === 'cashier') window.location.href = '/cashier/pos.html';
            }
            return; // Stop checking
        }

        // 2. If on Protected Page, check Token
        if (!this.isAuthenticated()) {
            console.warn("Auth: No token found. Redirecting to login.");
            window.location.href = '/';
            return;
        }

        // 3. Role-Based Access Control (RBAC)
        const user = this.getUser();
        
        // Prevent Cashier from accessing Admin
        if (path.includes('/admin/') && user.role !== 'admin') {
            console.warn("Auth: Access Denied. Cashier attempted to access Admin area.");
            alert("Access Denied: Admin privileges required.");
            window.location.href = '/cashier/pos.html';
            return;
        }

        // Prevent Admin from accidentally using POS (Optional, usually allowed but good to warn)
        // if (path.includes('/cashier/') && user.role !== 'cashier') { ... }
    },

    /**
     * Global Logout Function
     */
    logout: function() {
        if (confirm("Are you sure you want to sign out?")) {
            localStorage.removeItem('token');
            localStorage.removeItem('user');
            
            // Optional: Clear cart if exists
            localStorage.removeItem('cart'); 

            window.location.href = '/';
        }
    },

    // --- 3. API WRAPPER (The "Smart" Fetch) ---

    /**
     * A wrapper around window.fetch that adds the JWT token automatically.
     * Also handles 401 Unauthorized errors (session expiry).
     * * Usage: await Auth.fetch('/api/products')
     */
    fetch: async function(url, options = {}) {
        // 1. Set Default Headers
        const headers = options.headers || {};
        
        // 2. Inject Token
        const token = this.getToken();
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }
        
        // 3. Ensure JSON content type if sending body
        if (options.body && !headers['Content-Type']) {
            headers['Content-Type'] = 'application/json';
        }

        options.headers = headers;

        try {
            // 4. Perform Request
            const response = await window.fetch(url, options);

            // 5. Handle Session Expiry (401)
            if (response.status === 401) {
                console.error("Auth: Session expired or invalid token.");
                localStorage.removeItem('token');
                localStorage.removeItem('user');
                window.location.href = '/?error=session_expired';
                return null;
            }

            return response;
        } catch (error) {
            console.error("Auth: Network Error", error);
            throw error;
        }
    }
};

// --- INITIALIZATION ---

// 1. Expose 'logout' globally so onclick="logout()" works in HTML
window.logout = Auth.logout;

// 2. Run Security Check immediately
Auth.checkProtection();