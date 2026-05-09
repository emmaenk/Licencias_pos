let API_KEY = sessionStorage.getItem('admin_key') || null;
const BASE_URL = '/api/admin';
let validationChart = null;

// Toast System
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icon = type === 'success' ? 'fa-check-circle' : (type === 'error' ? 'fa-exclamation-circle' : 'fa-info-circle');
    
    toast.innerHTML = `<i class="fas ${icon}"></i> <span>${message}</span>`;
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'fadeOut 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// DOM Elements
const loginContainer = document.getElementById('login-container');
const appContainer = document.getElementById('app-container');
const loginInput = document.getElementById('login-api-key');
const btnLogin = document.getElementById('btn-login');
const btnLogout = document.getElementById('btn-logout');

const navDashboard = document.getElementById('nav-dashboard');
const navLicenses = document.getElementById('nav-licenses');
const navTenants = document.getElementById('nav-tenants');
const navLogs = document.getElementById('nav-logs');
const navHardware = document.getElementById('nav-hardware');

const dashboardView = document.getElementById('dashboard-view');
const licensesView = document.getElementById('licenses-view');
const tenantsView = document.getElementById('tenants-view');
const logsView = document.getElementById('logs-view');
const hardwareView = document.getElementById('hardware-view');

// Check authentication status on load
async function checkAuth() {
    if (!API_KEY) {
        showLogin();
        return;
    }
    
    // Test the key by fetching tenants (or a specific auth endpoint)
    try {
        const res = await fetch(`${BASE_URL}/tenants`, {
            headers: { 'x-api-key': API_KEY }
        });
        
        if (res.ok) {
            showApp();
            // Load initial view
            switchView(dashboardView, navDashboard);
            loadDashboardStats();
        } else {
            // Invalid key
            logout();
        }
    } catch (e) {
        console.error("Connection error");
        showLogin();
    }
}

function showLogin() {
    loginContainer.style.display = 'flex';
    appContainer.style.display = 'none';
    loginInput.value = '';
}

function showApp() {
    loginContainer.style.display = 'none';
    appContainer.style.display = 'flex';
}

function logout() {
    API_KEY = null;
    sessionStorage.removeItem('admin_key');
    showLogin();
}

// Event Listeners for Login/Logout
btnLogin.addEventListener('click', async () => {
    const key = loginInput.value.trim();
    if (!key) return;
    
    API_KEY = key;
    sessionStorage.setItem('admin_key', key);
    
    btnLogin.innerText = 'Verificando...';
    btnLogin.style.opacity = '0.7';
    
    await checkAuth();
    
    btnLogin.innerText = 'Ingresar al Panel';
    btnLogin.style.opacity = '1';
});

loginInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') btnLogin.click();
});

btnLogout.addEventListener('click', logout);


// --- Rest of Dashboard Logic ---

// Navigation Logic
function switchView(view, navItem) {
    [dashboardView, licensesView, tenantsView, logsView, hardwareView].forEach(v => v.style.display = 'none');
    [navDashboard, navLicenses, navTenants, navLogs, navHardware].forEach(n => n.classList.remove('active'));
    
    view.style.display = 'block';
    navItem.classList.add('active');
}

navDashboard.addEventListener('click', () => { switchView(dashboardView, navDashboard); loadDashboardStats(); });
navLicenses.addEventListener('click', () => { switchView(licensesView, navLicenses); loadLicenses(); });
navTenants.addEventListener('click', () => { switchView(tenantsView, navTenants); loadTenants(); });
navLogs.addEventListener('click', () => { switchView(logsView, navLogs); loadLogs(); });
navHardware.addEventListener('click', (e) => {
    e.preventDefault();
    switchView(hardwareView, navHardware);
    loadGlobalHardware();
});

// Search Logic
document.getElementById('license-search')?.addEventListener('input', (e) => {
    const term = e.target.value.toLowerCase();
    const rows = document.querySelectorAll('#licenses-table tbody tr');
    rows.forEach(row => {
        const text = row.innerText.toLowerCase();
        row.style.display = text.includes(term) ? '' : 'none';
    });
});

// Modal Logic
const generateModal = document.getElementById('generate-modal');
const tenantModal = document.getElementById('tenant-modal');
const historyModal = document.getElementById('history-modal');

document.getElementById('btn-generate').addEventListener('click', () => {
    generateModal.style.display = 'flex';
});

document.getElementById('btn-new-tenant').addEventListener('click', () => {
    tenantModal.style.display = 'flex';
});

document.querySelectorAll('.modal-close-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.modal-overlay').forEach(m => m.style.display = 'none');
    });
});

// Generate License
document.getElementById('btn-submit').addEventListener('click', async () => {
    const tenantId = document.getElementById('tenant-id').value;
    const type = document.getElementById('license-type').value;

    try {
        const res = await fetch(`${BASE_URL}/generate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'x-api-key': API_KEY
            },
            body: JSON.stringify({
                tenant_id: parseInt(tenantId),
                type: type,
                expiration_date: null
            })
        });

        if (res.ok) {
            showToast('Licencia generada con éxito', 'success');
            generateModal.style.display = 'none';
            loadLicenses();
            loadDashboardStats();
        } else {
            const data = await res.json();
            showToast('Error: ' + data.detail, 'error');
            if (res.status === 401) logout();
        }
    } catch (e) {
        showToast('Error de conexión', 'error');
    }
});

// Create Tenant
document.getElementById('btn-submit-tenant').addEventListener('click', async () => {
    const name = document.getElementById('t-name').value;
    const rfc = document.getElementById('t-rfc').value;
    const contact = document.getElementById('t-contact').value;
    const plan = document.getElementById('t-plan').value;

    if(!name || !rfc || !contact) {
        showToast('Por favor llena todos los campos', 'error');
        return;
    }

    try {
        const res = await fetch(`${BASE_URL}/tenants`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'x-api-key': API_KEY
            },
            body: JSON.stringify({
                name,
                rfc_taxid: rfc,
                contact,
                plan_id: parseInt(plan)
            })
        });

        if (res.ok) {
            showToast('Cliente registrado correctamente', 'success');
            tenantModal.style.display = 'none';
            loadTenants();
            loadDashboardStats();
            // Clear inputs
            document.querySelectorAll('#tenant-modal input').forEach(i => i.value = '');
        } else {
            const data = await res.json();
            showToast('Error: ' + data.detail, 'error');
        }
    } catch (e) {
        showToast('Error de conexión', 'error');
    }
});

// Data Fetching Functions
async function fetchData(endpoint) {
    try {
        const res = await fetch(`${BASE_URL}/${endpoint}`, {
            headers: { 'x-api-key': API_KEY }
        });
        if (res.status === 401) {
            logout();
            throw new Error("No autorizado");
        }
        return await res.json();
    } catch (e) {
        console.error(`Error loading ${endpoint}:`, e);
        return [];
    }
}

async function loadLicenses() {
    const data = await fetchData('licenses');
    const tbody = document.querySelector('#licenses-table tbody');
    tbody.innerHTML = '';
    
    data.forEach(lic => {
        let statusBadge = '';
        if (lic.status === 'Activa') {
            statusBadge = '<span class="badge badge-success"><i class="fas fa-check-circle"></i> Activa</span>';
        } else if (lic.status === 'Inactiva') {
            statusBadge = '<span class="badge badge-danger"><i class="fas fa-times-circle"></i> Inactiva</span>';
        } else {
            statusBadge = '<span class="badge badge-banned"><i class="fas fa-user-slash"></i> Baneada</span>';
        }
            
        const hwidDisplay = lic.hwid_locked 
            ? `<div style="display:flex; align-items:center; gap:8px;">
                 <span class="text-mono">${lic.hwid_locked}</span>
                 <button class="btn btn-secondary" style="padding:2px 6px; font-size:10px;" onclick="resetHwid('${lic.license_key}')" title="Reset HWID">
                   <i class="fas fa-undo"></i>
                 </button>
               </div>`
            : '<span style="color:var(--warning)">Esperando Activación...</span>';

        tbody.innerHTML += `
            <tr>
                <td class="text-mono">
                    ${lic.license_key}
                    <button class="btn btn-secondary" style="display:inline; padding:2px 6px; font-size:10px; margin-left:5px;" onclick="navigator.clipboard.writeText('${lic.license_key}'); showToast('Llave copiada', 'info');">
                        <i class="fas fa-copy"></i>
                    </button>
                </td>
                <td>Client ID: ${lic.tenant_id}</td>
                <td><i class="fas fa-certificate" style="margin-right: 5px; color: var(--text-muted);"></i> ${lic.type}</td>
                <td>
                    <div style="display:flex; align-items:center; gap:8px;">
                        <div style="cursor:pointer" onclick="toggleStatus('${lic.license_key}', '${lic.status}')">${statusBadge}</div>
                        ${lic.status !== 'Baneada' ? `
                        <button class="btn btn-secondary" style="padding:2px 6px; font-size:10px; color:var(--danger);" onclick="banLicense('${lic.license_key}')" title="Banear Licencia">
                            <i class="fas fa-ban"></i>
                        </button>` : ''}
                        <button class="btn btn-secondary" style="padding:2px 6px; font-size:10px;" onclick="loadHistory('${lic.license_key}')" title="Ver Historial de Equipos">
                            <i class="fas fa-history"></i>
                        </button>
                    </div>
                </td>
                <td>${lic.expiration_date ? new Date(lic.expiration_date).toLocaleDateString() : '<span style="opacity:0.5">Sin Límite</span>'}</td>
                <td>${hwidDisplay}</td>
            </tr>
        `;
    });
}

async function loadDashboardStats() {
    const stats = await fetchData('stats');
    document.getElementById('stat-total-licenses').innerText = stats.total_licenses || 0;
    document.getElementById('stat-active-licenses').innerText = stats.active_licenses || 0;
    document.getElementById('stat-total-tenants').innerText = stats.total_tenants || 0;
    document.getElementById('stat-recent-validations').innerText = stats.failed_validations || 0;

    if (stats.history) {
        updateChart(stats.history);
    }
}

function updateChart(history) {
    const ctx = document.getElementById('validation-chart').getContext('2d');
    const labels = history.map(h => h.date);
    const data = history.map(h => h.count);

    if (validationChart) {
        validationChart.data.labels = labels;
        validationChart.data.datasets[0].data = data;
        validationChart.update();
    } else {
        validationChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Validaciones',
                    data: data,
                    borderColor: '#18181b',
                    backgroundColor: 'rgba(24, 24, 27, 0.05)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 2,
                    pointRadius: 4,
                    pointBackgroundColor: '#18181b'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: { 
                        beginAtZero: true, 
                        grid: { display: false },
                        ticks: { stepSize: 1 }
                    },
                    x: { grid: { display: false } }
                }
            }
        });
    }
}

async function resetHwid(key) {
    if(!confirm('¿Estás seguro de que deseas liberar el Hardware Lock de esta licencia?')) return;
    try {
        const res = await fetch(`${BASE_URL}/licenses/${key}/reset-hwid`, {
            method: 'POST',
            headers: { 'x-api-key': API_KEY }
        });
        if(res.ok) {
            showToast('HWID Reseteado con éxito', 'success');
            loadLicenses();
        }
    } catch(e) { showToast('Error al resetear HWID', 'error'); }
}

async function toggleStatus(key, currentStatus) {
    if (currentStatus === 'Baneada') {
        if (!confirm('Esta licencia está BANEADA. ¿Deseas reactivarla?')) return;
    }
    const newStatus = currentStatus === 'Activa' ? 'Inactiva' : 'Activa';
    try {
        const res = await fetch(`${BASE_URL}/licenses/${key}/status?status=${newStatus}`, {
            method: 'PATCH',
            headers: { 'x-api-key': API_KEY }
        });
        if(res.ok) {
            loadLicenses();
            loadDashboardStats();
        }
    } catch(e) { showToast('Error', 'error'); }
}

async function banLicense(key) {
    if (!confirm('¿ESTÁS SEGURO? Banear una licencia es una medida drástica para casos de fraude o uso indebido.')) return;
    try {
        const res = await fetch(`${BASE_URL}/licenses/${key}/status?status=Baneada`, {
            method: 'PATCH',
            headers: { 'x-api-key': API_KEY }
        });
        if(res.ok) {
            showToast('Licencia BANEADA permanentemente', 'error');
            loadLicenses();
            loadDashboardStats();
        }
    } catch(e) { showToast('Error al banear', 'error'); }
}

async function loadHistory(key) {
    const data = await fetchData(`licenses/${key}/history`);
    const tbody = document.querySelector('#history-table tbody');
    tbody.innerHTML = '';
    
    data.forEach(h => {
        const statusBadge = h.status === 'Allowed' 
            ? '<span class="badge badge-success"><i class="fas fa-check"></i> Autorizado</span>' 
            : '<span class="badge badge-danger"><i class="fas fa-ban"></i> Bloqueado</span>';
            
        const actionBtn = h.status === 'Allowed'
            ? `<button class="btn btn-secondary" style="padding:4px 8px; font-size:12px; color:var(--danger);" onclick="toggleHwidStatus(${h.id}, 'Banned', '${key}')">Bloquear</button>`
            : `<button class="btn btn-secondary" style="padding:4px 8px; font-size:12px; color:var(--success);" onclick="toggleHwidStatus(${h.id}, 'Allowed', '${key}')">Desbloquear</button>`;

        tbody.innerHTML += `
            <tr>
                <td class="text-mono" style="font-size:0.7rem;">${h.hwid}</td>
                <td>${new Date(h.first_seen).toLocaleString()}</td>
                <td>${new Date(h.last_seen).toLocaleString()}</td>
                <td>${statusBadge}</td>
                <td>${actionBtn}</td>
            </tr>
        `;
    });
    
    historyModal.style.display = 'flex';
}

async function toggleHwidStatus(id, newStatus, licenseKey) {
    try {
        const res = await fetch(`${BASE_URL}/history/${id}/status?status=${newStatus}`, {
            method: 'PATCH',
            headers: { 'x-api-key': API_KEY }
        });
        if(res.ok) {
            showToast(`Equipo ${newStatus === 'Allowed' ? 'desbloqueado' : 'bloqueado'}`, 'info');
            loadHistory(licenseKey);
        }
    } catch(e) { showToast('Error', 'error'); }
}

async function loadTenants() {
    const data = await fetchData('tenants');
    const tbody = document.querySelector('#tenants-table tbody');
    tbody.innerHTML = '';
    
    data.forEach(t => {
        tbody.innerHTML += `
            <tr>
                <td>${t.id}</td>
                <td><strong>${t.name}</strong></td>
                <td>${t.rfc_taxid}</td>
                <td>${t.contact}</td>
                <td>Plan #${t.plan_id}</td>
            </tr>
        `;
    });
}

async function loadGlobalHardware() {
    const data = await fetchData('history/all');
    renderHardware(data);
}

function renderHardware(data) {
    const tbody = document.querySelector('#global-hardware-table tbody');
    tbody.innerHTML = '';
    
    data.forEach(h => {
        const statusBadge = h.status === 'Allowed' 
            ? '<span class="badge badge-success"><i class="fas fa-check"></i> Autorizado</span>' 
            : '<span class="badge badge-danger"><i class="fas fa-ban"></i> Bloqueado</span>';
            
        const actionBtn = h.status === 'Allowed'
            ? `<button class="btn btn-secondary" style="padding:4px 8px; font-size:12px; color:var(--danger);" onclick="toggleGlobalHwidStatus(${h.id}, 'Banned')">Bloquear</button>`
            : `<button class="btn btn-secondary" style="padding:4px 8px; font-size:12px; color:var(--success);" onclick="toggleGlobalHwidStatus(${h.id}, 'Allowed')">Autorizar</button>`;

        tbody.innerHTML += `
            <tr>
                <td class="text-mono" style="font-size:0.7rem;">${h.hwid}</td>
                <td class="text-mono" style="font-size:0.7rem;">${h.license_key}</td>
                <td>${new Date(h.last_seen).toLocaleString()}</td>
                <td>${statusBadge}</td>
                <td>${actionBtn}</td>
            </tr>
        `;
    });
}

async function toggleGlobalHwidStatus(id, newStatus) {
    try {
        const res = await fetch(`${BASE_URL}/history/${id}/status?status=${newStatus}`, {
            method: 'PATCH',
            headers: { 'x-api-key': API_KEY }
        });
        if(res.ok) {
            showToast(`Equipo ${newStatus === 'Allowed' ? 'autorizado' : 'bloqueado'}`, 'info');
            loadGlobalHardware();
        }
    } catch(e) { showToast('Error', 'error'); }
}

document.getElementById('search-hardware').addEventListener('input', (e) => {
    const term = e.target.value.toLowerCase();
    const rows = document.querySelectorAll('#global-hardware-table tbody tr');
    rows.forEach(row => {
        const text = row.innerText.toLowerCase();
        row.style.display = text.includes(term) ? '' : 'none';
    });
});

async function loadLogs() {
    const data = await fetchData('logs');
    const tbody = document.querySelector('#logs-table tbody');
    tbody.innerHTML = '';
    
    data.forEach(log => {
        const resultBadge = log.result === 'Éxito' 
            ? '<span class="badge badge-success"><i class="fas fa-check"></i> Éxito</span>' 
            : '<span class="badge badge-danger"><i class="fas fa-times"></i> Fallo</span>';
            
        tbody.innerHTML += `
            <tr>
                <td>${new Date(log.timestamp).toLocaleString()}</td>
                <td class="text-mono" style="font-size: 0.75rem;">${log.license_key || 'N/A'}</td>
                <td class="text-mono">${log.ip_address}</td>
                <td class="text-mono">${log.hwid_sent}</td>
                <td>${resultBadge}</td>
            </tr>
        `;
    });
}

// Initial Kickoff
checkAuth();
