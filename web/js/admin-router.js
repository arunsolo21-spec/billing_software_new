/**
 * RetailPro Admin Router & UI Manager
 * Path: web/js/admin-router.js
 * * Responsibilities:
 * 1. Managing Sidebar Active States based on URL.
 * 2. Handling Mobile Sidebar Toggles.
 * 3. Global Page Transitions.
 * 4. Admin-specific global logic.
 */

const AdminRouter = {
    
    // --- 1. INITIALIZATION ---
    init: function() {
        console.log("🚀 Admin Router Initialized");
        
        // Wait for DOM to be ready
        document.addEventListener('DOMContentLoaded', () => {
            this.highlightSidebar();
            this.setupMobileMenu();
            this.applyPageTransition();
            this.setupGlobalShortcuts();
        });
    },

    // --- 2. SIDEBAR LOGIC ---
    /**
     * Scans the current URL and adds the 'active' class 
     * to the matching link in the sidebar.
     */
    highlightSidebar: function() {
        const currentPath = window.location.pathname;
        const filename = currentPath.split('/').pop(); // e.g., 'inventory.html'

        // Select all sidebar links
        const links = document.querySelectorAll('.sidebar-link');
        
        links.forEach(link => {
            const href = link.getAttribute('href');
            
            // Remove previous active states
            link.classList.remove('bg-indigo-600', 'text-white', 'shadow-md');
            link.classList.add('text-gray-400', 'hover:bg-gray-800', 'hover:text-white');
            
            // Reset Icon color
            const icon = link.querySelector('i');
            if(icon) icon.classList.remove('text-white');

            // Check match (e.g., if href="inventory.html" is in current path)
            if (href.includes(filename) || (filename === '' && href.includes('dashboard.html'))) {
                // Apply Active State
                link.classList.remove('text-gray-400', 'hover:bg-gray-800', 'hover:text-white');
                link.classList.add('bg-indigo-600', 'text-white', 'shadow-md');
                
                if(icon) icon.classList.add('text-white');
            }
        });
    },

    /**
     * Logic for the Mobile Hamburger Menu
     */
    setupMobileMenu: function() {
        const toggleBtn = document.getElementById('mobileMenuBtn');
        const sidebar = document.querySelector('aside');
        const overlay = document.getElementById('mobileOverlay');

        // If elements exist (they might not on all layouts)
        if (toggleBtn && sidebar) {
            toggleBtn.addEventListener('click', () => {
                sidebar.classList.toggle('hidden');
                sidebar.classList.toggle('fixed');
                sidebar.classList.toggle('inset-0');
                sidebar.classList.toggle('z-50');
                sidebar.classList.toggle('w-64');
            });
        }
    },

    // --- 3. PAGE TRANSITIONS ---
    /**
     * Adds a subtle fade-in effect to the <main> content
     */
    applyPageTransition: function() {
        const mainContent = document.querySelector('main');
        if (mainContent) {
            mainContent.style.opacity = '0';
            mainContent.style.transform = 'translateY(10px)';
            mainContent.style.transition = 'opacity 0.3s ease-out, transform 0.3s ease-out';
            
            setTimeout(() => {
                mainContent.style.opacity = '1';
                mainContent.style.transform = 'translateY(0)';
            }, 50);
        }
    },

    // --- 4. NAVIGATION HELPERS ---
    
    /**
     * Programmatic navigation (wrapper for window.location)
     */
    go: function(page) {
        window.location.href = page;
    },

    /**
     * Global Keyboard Shortcuts
     */
    setupGlobalShortcuts: function() {
        document.addEventListener('keydown', (e) => {
            // Alt + L = Logout
            if (e.altKey && e.key === 'l') {
                e.preventDefault();
                if(window.logout) window.logout(); // Uses auth.js logout
            }
        });
    }
};

// Start the Router
AdminRouter.init();