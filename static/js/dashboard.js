// Dashboard 页面 JavaScript

let currentPlanId = null;
let map = null;
let amapApiKey = ''; // 高德地图API Key
let isAmapLoaded = false; // 高德地图API是否已加载

// 检查API配置状态
async function checkAPIConfiguration() {
    try {
        const response = await fetch('/api/settings/get');
        const data = await response.json();
        
        if (data.success && data.settings) {
            const hasOpenAIKey = data.settings.openai_api_key && data.settings.openai_api_key.trim() !== '';
            
            // 如果没有配置通义千问API，显示提示
            if (!hasOpenAIKey) {
                showConfigurationBanner();
            }
            
            // 保存高德地图API Key
            if (data.settings.amap_api_key && data.settings.amap_api_key.trim() !== '') {
                amapApiKey = data.settings.amap_api_key.trim();
                // 动态加载高德地图API
                loadAmapScript();
            }
        }
    } catch (error) {
        console.error('检查API配置失败:', error);
    }
}

// 动态加载高德地图API
function loadAmapScript() {
    if (isAmapLoaded || !amapApiKey) {
        return;
    }
    
    // 创建script标签加载高德地图API
    const script = document.createElement('script');
    script.src = `https://webapi.amap.com/maps?v=2.0&key=${amapApiKey}`;
    script.async = true;
    script.onload = () => {
        isAmapLoaded = true;
        console.log('高德地图API加载成功');
    };
    script.onerror = () => {
        console.error('高德地图API加载失败，请检查API Key是否正确');
    };
    document.head.appendChild(script);
}

// 显示配置提示横幅
function showConfigurationBanner() {
    const container = document.querySelector('.dashboard-container .container');
    if (!container) return;
    
    const banner = document.createElement('div');
    banner.className = 'config-banner';
    banner.style.cssText = `
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    `;
    
    banner.innerHTML = `
        <div style="display: flex; align-items: center; justify-content: space-between;">
            <div style="flex: 1;">
                <h3 style="margin: 0 0 10px 0; font-size: 18px;">🎉 欢迎使用 AI 旅行规划师！</h3>
                <p style="margin: 0 0 10px 0; font-size: 14px;">
                    在开始创建旅行计划之前，您需要先配置<strong>通义千问 API</strong>密钥。
                </p>
                <p style="margin: 0; font-size: 13px; opacity: 0.9;">
                    💡 新用户有 100万 tokens 免费额度，足够生成 500+ 次旅行计划！
                </p>
            </div>
            <div style="margin-left: 20px;">
                <a href="/settings" class="btn" style="background: white; color: #667eea; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">
                    立即配置 →
                </a>
            </div>
        </div>
        <button onclick="this.parentElement.remove()" style="position: absolute; top: 10px; right: 10px; background: none; border: none; color: white; font-size: 20px; cursor: pointer; opacity: 0.8;">×</button>
    `;
    
    container.insertBefore(banner, container.firstChild);
}

// 页面加载时获取计划列表
document.addEventListener('DOMContentLoaded', () => {
    checkAPIConfiguration(); // 检查API配置
    loadPlans();
    
    // 监听日期变化，自动计算天数
    const startDateInput = document.getElementById('startDate');
    const endDateInput = document.getElementById('endDate');
    const daysInput = document.getElementById('days');
    
    if (startDateInput && endDateInput && daysInput) {
        // 开始日期变化时
        startDateInput.addEventListener('change', () => {
            calculateDays();
        });
        
        // 结束日期变化时
        endDateInput.addEventListener('change', () => {
            calculateDays();
        });
        
        // 天数变化时，自动设置结束日期（可选）
        daysInput.addEventListener('change', () => {
            const startDate = startDateInput.value;
            const days = parseInt(daysInput.value);
            
            if (startDate && days > 0) {
                const start = new Date(startDate);
                const end = new Date(start);
                end.setDate(end.getDate() + days - 1);
                endDateInput.value = end.toISOString().split('T')[0];
            }
        });
    }
});

// 计算天数
function calculateDays() {
    const startDateInput = document.getElementById('startDate');
    const endDateInput = document.getElementById('endDate');
    const daysInput = document.getElementById('days');
    
    const startDate = startDateInput.value;
    const endDate = endDateInput.value;
    
    if (startDate && endDate) {
        const start = new Date(startDate);
        const end = new Date(endDate);
        
        // 计算天数差
        const timeDiff = end.getTime() - start.getTime();
        const daysDiff = Math.ceil(timeDiff / (1000 * 3600 * 24)) + 1; // +1 因为包含开始和结束两天
        
        if (daysDiff > 0) {
            daysInput.value = daysDiff;
        } else {
            // 如果结束日期早于开始日期，提示错误
            alert('结束日期不能早于开始日期！');
            endDateInput.value = '';
            daysInput.value = 1;
        }
    }
}

// 加载旅行计划列表
async function loadPlans() {
    const plansList = document.getElementById('plansList');
    showLoading(plansList, '加载旅行计划...');
    
    try {
        const response = await fetch('/api/plan/list');
        const data = await response.json();
        
        if (data.success) {
            if (data.plans.length === 0) {
                plansList.innerHTML = `
                    <div class="empty-state">
                        <p>还没有旅行计划，点击"创建新计划"开始吧！</p>
                    </div>
                `;
            } else {
                plansList.innerHTML = data.plans.map(plan => `
                    <div class="plan-card" onclick="viewPlan(${plan.id})">
                        <h3>${plan.title}</h3>
                        <p><strong>目的地:</strong> ${plan.destination}</p>
                        <p><strong>日期:</strong> ${formatDate(plan.start_date)} - ${formatDate(plan.end_date)}</p>
                        <div class="plan-meta">
                            <span>预算: ${formatCurrency(plan.budget)}</span>
                            <span>${plan.travelers} 人</span>
                        </div>
                        <div class="plan-actions" onclick="event.stopPropagation()">
                            <button class="btn btn-sm btn-secondary" onclick="viewPlan(${plan.id})">查看</button>
                            <button class="btn btn-sm btn-danger" onclick="deletePlan(${plan.id})">删除</button>
                        </div>
                    </div>
                `).join('');
            }
        } else {
            showError(plansList, data.message);
        }
    } catch (error) {
        showError(plansList, '加载失败，请稍后重试');
    }
}

// 显示创建计划模态框
function showCreatePlanModal() {
    const modal = document.getElementById('createPlanModal');
    modal.classList.add('show');
}

// 关闭创建计划模态框
function closeCreatePlanModal() {
    const modal = document.getElementById('createPlanModal');
    modal.classList.remove('show');
    document.getElementById('createPlanForm').reset();
}

// 创建旅行计划
document.getElementById('createPlanForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const submitBtn = document.getElementById('submitPlanBtn');
    const messageDiv = document.getElementById('createMessage');
    const originalText = submitBtn.textContent;
    
    submitBtn.textContent = '生成中...';
    submitBtn.disabled = true;
    
    const formData = {
        destination: document.getElementById('destination').value,
        days: parseInt(document.getElementById('days').value),
        start_date: document.getElementById('startDate').value,
        end_date: document.getElementById('endDate').value,
        budget: parseFloat(document.getElementById('budget').value),
        travelers: parseInt(document.getElementById('travelers').value),
        preferences: document.getElementById('preferences').value
    };
    
    try {
        const response = await fetch('/api/plan/create', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });
        
        const data = await response.json();
        
        if (data.success) {
            messageDiv.className = 'message success';
            messageDiv.textContent = '旅行计划创建成功！';
            
            setTimeout(() => {
                closeCreatePlanModal();
                loadPlans();
                viewPlan(data.plan_id);
            }, 1000);
        } else {
            messageDiv.className = 'message error';
            messageDiv.textContent = data.message;
        }
    } catch (error) {
        messageDiv.className = 'message error';
        messageDiv.textContent = '创建失败，请检查 API 设置';
    } finally {
        submitBtn.textContent = originalText;
        submitBtn.disabled = false;
    }
});

// 查看旅行计划详情
async function viewPlan(planId) {
    currentPlanId = planId;
    const modal = document.getElementById('viewPlanModal');
    const planContent = document.getElementById('planContent');
    
    modal.classList.add('show');
    showLoading(planContent, '加载计划详情...');
    
    try {
        const response = await fetch(`/api/plan/${planId}`);
        const data = await response.json();
        
        if (data.success) {
            const plan = data.plan;
            document.getElementById('planTitle').textContent = plan.title;
            
            // 显示计划详情
            renderPlanDetails(plan);
            
            // 加载费用信息
            loadExpenses(planId);
            
            // 初始化地图
            initMap(plan);
        } else {
            showError(planContent, data.message);
        }
    } catch (error) {
        showError(planContent, '加载失败，请稍后重试');
    }
}

// 渲染计划详情
function renderPlanDetails(plan) {
    const planContent = document.getElementById('planContent');
    const details = plan.plan_details;
    
    let html = `
        <div class="plan-overview">
            <h4>行程概述</h4>
            <p>${details.overview || '暂无概述'}</p>
        </div>
    `;
    
    if (details.daily_plans && details.daily_plans.length > 0) {
        html += '<div class="daily-plans">';
        details.daily_plans.forEach(day => {
            html += `
                <div class="daily-plan">
                    <h4>第 ${day.day} 天: ${day.title || ''}</h4>
            `;
            
            if (day.activities && day.activities.length > 0) {
                day.activities.forEach(activity => {
                    html += `
                        <div class="activity-item">
                            <strong>${activity.time || ''}</strong> - ${activity.activity || ''}
                            <br><small>📍 ${activity.location || ''}</small>
                            <br><small>${activity.description || ''}</small>
                            ${activity.estimated_cost ? `<br><small>💰 约 ${formatCurrency(activity.estimated_cost)}</small>` : ''}
                        </div>
                    `;
                });
            }
            
            if (day.accommodation) {
                html += `
                    <div class="activity-item">
                        <strong>🏨 住宿:</strong> ${day.accommodation.name || ''}
                        ${day.accommodation.estimated_cost ? `<br><small>💰 约 ${formatCurrency(day.accommodation.estimated_cost)}</small>` : ''}
                    </div>
                `;
            }
            
            html += '</div>';
        });
        html += '</div>';
    }
    
    if (details.tips && details.tips.length > 0) {
        html += '<div class="plan-tips"><h4>旅行建议</h4><ul>';
        details.tips.forEach(tip => {
            html += `<li>${tip}</li>`;
        });
        html += '</ul></div>';
    }
    
    planContent.innerHTML = html;
}

// 初始化地图
function initMap(plan) {
    const mapContainer = document.getElementById('map');
    
    // 检查高德地图API是否已加载
    if (typeof AMap !== 'undefined' && isAmapLoaded) {
        try {
            // 初始化地图（先用默认中心点）
            map = new AMap.Map('map', {
                zoom: 11,
                center: [116.397428, 39.90923], // 默认北京坐标
                resizeEnable: true
            });
            
            // 使用地理编码服务获取目的地坐标
            AMap.plugin('AMap.Geocoder', () => {
                const geocoder = new AMap.Geocoder({
                    city: '全国'
                });
                
                geocoder.getLocation(plan.destination, (status, result) => {
                    if (status === 'complete' && result.info === 'OK') {
                        const location = result.geocodes[0].location;
                        
                        // 设置地图中心
                        map.setCenter([location.lng, location.lat]);
                        
                        // 添加标记
                        const marker = new AMap.Marker({
                            position: [location.lng, location.lat],
                            title: plan.destination
                        });
                        map.add(marker);
                        
                        // 添加信息窗口
                        const infoWindow = new AMap.InfoWindow({
                            content: `<div style="padding: 10px;"><strong>${plan.destination}</strong></div>`
                        });
                        
                        marker.on('click', () => {
                            infoWindow.open(map, marker.getPosition());
                        });
                        
                        console.log('地图初始化成功，已定位到:', plan.destination);
                    } else {
                        console.log('地理编码失败，使用默认位置');
                        // 即使定位失败，也添加一个默认标记
                        const marker = new AMap.Marker({
                            position: [116.397428, 39.90923],
                            title: plan.destination
                        });
                        map.add(marker);
                    }
                });
            });
        } catch (error) {
            console.error('地图初始化失败:', error);
            showMapPlaceholder(mapContainer, plan.destination, '地图初始化失败');
        }
    } else if (!amapApiKey) {
        // 没有配置高德地图API Key
        showMapPlaceholder(mapContainer, plan.destination, '地图功能需要配置高德地图 API Key');
    } else {
        // API正在加载中
        showMapPlaceholder(mapContainer, plan.destination, '地图加载中，请稍候...');
        
        // 等待API加载完成后重试
        setTimeout(() => {
            if (typeof AMap !== 'undefined') {
                initMap(plan);
            }
        }, 1000);
    }
}

// 显示地图占位符
function showMapPlaceholder(container, destination, message) {
    container.innerHTML = `
        <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border-radius: 8px;">
            <div style="font-size: 48px; margin-bottom: 10px;">🗺️</div>
            <p style="margin: 0; font-size: 16px; font-weight: bold;">${message}</p>
            <small style="margin-top: 5px; opacity: 0.9;">目的地: ${destination}</small>
            ${!amapApiKey ? '<a href="/settings" style="margin-top: 15px; color: white; text-decoration: underline;">前往配置 →</a>' : ''}
        </div>
    `;
}

// 关闭查看计划模态框
function closeViewPlanModal() {
    const modal = document.getElementById('viewPlanModal');
    modal.classList.remove('show');
    currentPlanId = null;
}

// 删除旅行计划
async function deletePlan(planId) {
    if (!confirm('确定要删除这个旅行计划吗？')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/plan/${planId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            loadPlans();
        } else {
            alert(data.message);
        }
    } catch (error) {
        alert('删除失败，请稍后重试');
    }
}

// 加载费用列表
async function loadExpenses(planId) {
    const expensesList = document.getElementById('expensesList');
    const expenseSummary = document.getElementById('expenseSummary');
    
    try {
        const response = await fetch(`/api/expense/list/${planId}`);
        const data = await response.json();
        
        if (data.success) {
            // 显示汇总
            expenseSummary.innerHTML = `
                <p><strong>总预算:</strong> ${formatCurrency(data.budget)}</p>
                <p><strong>已花费:</strong> ${formatCurrency(data.total)}</p>
                <p><strong>剩余:</strong> <span style="color: ${data.remaining >= 0 ? 'green' : 'red'}">${formatCurrency(data.remaining)}</span></p>
            `;
            
            // 显示费用列表
            if (data.expenses.length === 0) {
                expensesList.innerHTML = '<p>暂无费用记录</p>';
            } else {
                expensesList.innerHTML = data.expenses.map(expense => `
                    <div class="expense-item">
                        <div>
                            <strong>${expense.category}</strong>
                            ${expense.description ? `<br><small>${expense.description}</small>` : ''}
                            <br><small>${expense.date}</small>
                        </div>
                        <div>
                            <strong>${formatCurrency(expense.amount)}</strong>
                        </div>
                    </div>
                `).join('');
            }
        }
    } catch (error) {
        console.error('加载费用失败:', error);
    }
}

// 显示添加费用表单
function showAddExpenseForm() {
    document.getElementById('addExpenseForm').style.display = 'block';
    document.getElementById('expensePlanId').value = currentPlanId;
    // 设置默认日期为今天
    document.getElementById('expenseDate').value = new Date().toISOString().split('T')[0];
}

// 隐藏添加费用表单
function hideAddExpenseForm() {
    document.getElementById('addExpenseForm').style.display = 'none';
    document.getElementById('expenseForm').reset();
}

// 添加费用
document.getElementById('expenseForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = {
        plan_id: currentPlanId,
        category: document.getElementById('expenseCategory').value,
        amount: parseFloat(document.getElementById('expenseAmount').value),
        description: document.getElementById('expenseDescription').value,
        date: document.getElementById('expenseDate').value
    };
    
    try {
        const response = await fetch('/api/expense/add', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });
        
        const data = await response.json();
        
        if (data.success) {
            hideAddExpenseForm();
            loadExpenses(currentPlanId);
        } else {
            alert(data.message);
        }
    } catch (error) {
        alert('添加费用失败，请稍后重试');
    }
});

// 点击模态框外部关闭
window.onclick = function(event) {
    const createModal = document.getElementById('createPlanModal');
    const viewModal = document.getElementById('viewPlanModal');
    
    if (event.target == createModal) {
        closeCreatePlanModal();
    }
    if (event.target == viewModal) {
        closeViewPlanModal();
    }
}

