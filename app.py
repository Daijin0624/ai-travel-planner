"""
AI Travel Planner - Main Application
"""
from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import os
import json
from datetime import datetime, timedelta
import configparser

from models import db, User, TravelPlan, Expense
from services.ai_planner import AIPlanner
from services.voice_service import VoiceService
from services.budget_service import BudgetService

app = Flask(__name__)
CORS(app)

# 配置
config = configparser.ConfigParser()
config_file = 'config.ini'

if not os.path.exists(config_file):
    # 如果配置文件不存在，使用默认配置
    app.config['SECRET_KEY'] = os.urandom(24).hex()
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///travel_planner.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
else:
    config.read(config_file, encoding='utf-8')
    app.config['SECRET_KEY'] = config.get('APP_SETTINGS', 'secret_key', fallback=os.urandom(24).hex())
    app.config['SQLALCHEMY_DATABASE_URI'] = config.get('APP_SETTINGS', 'database_uri', fallback='sqlite:///travel_planner.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 初始化数据库
db.init_app(app)

# 初始化 Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# 创建数据库表和迁移
with app.app_context():
    db.create_all()
    
    # 迁移：为已存在的用户表添加 api_settings 字段
    try:
        from sqlalchemy import inspect, text
        inspector = inspect(db.engine)
        
        # 检查 users 表是否存在 api_settings 字段
        columns = [col['name'] for col in inspector.get_columns('users')]
        if 'api_settings' not in columns:
            # 添加 api_settings 字段
            with db.engine.connect() as conn:
                conn.execute(text('ALTER TABLE users ADD COLUMN api_settings TEXT'))
                conn.commit()
            print("数据库迁移成功：已添加 api_settings 字段")
    except Exception as e:
        print(f"数据库迁移检查: {str(e)}")

# ==================== 路由定义 ====================

@app.route('/')
def index():
    """首页"""
    return render_template('index.html')

@app.route('/login')
def login_page():
    """登录页面"""
    return render_template('login.html')

@app.route('/register')
def register_page():
    """注册页面"""
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    """用户控制台"""
    return render_template('dashboard.html')

@app.route('/settings')
@login_required
def settings():
    """设置页面"""
    return render_template('settings.html')

# ==================== API 端点 ====================

@app.route('/api/register', methods=['POST'])
def api_register():
    """用户注册"""
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    if not username or not email or not password:
        return jsonify({'success': False, 'message': '请填写完整信息'}), 400
    
    # 检查用户是否已存在
    if User.query.filter_by(username=username).first():
        return jsonify({'success': False, 'message': '用户名已存在'}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'message': '邮箱已被注册'}), 400
    
    # 创建新用户
    user = User(username=username, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    
    return jsonify({'success': True, 'message': '注册成功'})

@app.route('/api/login', methods=['POST'])
def api_login():
    """用户登录"""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    user = User.query.filter_by(username=username).first()
    
    if user and user.check_password(password):
        login_user(user)
        
        # 自动加载用户的API设置到session
        if user.api_settings:
            try:
                api_settings = json.loads(user.api_settings)
                session['api_keys'] = api_settings
            except:
                pass
        
        return jsonify({'success': True, 'message': '登录成功'})
    
    return jsonify({'success': False, 'message': '用户名或密码错误'}), 401

@app.route('/api/logout', methods=['POST'])
@login_required
def api_logout():
    """用户登出"""
    logout_user()
    return jsonify({'success': True, 'message': '已登出'})

@app.route('/api/user/info', methods=['GET'])
@login_required
def api_user_info():
    """获取用户信息"""
    return jsonify({
        'success': True,
        'user': {
            'id': current_user.id,
            'username': current_user.username,
            'email': current_user.email
        }
    })

@app.route('/api/voice/recognize', methods=['POST'])
@login_required
def api_voice_recognize():
    """语音识别"""
    try:
        if 'audio' not in request.files:
            return jsonify({'success': False, 'message': '未上传音频文件'}), 400
        
        audio_file = request.files['audio']
        voice_service = VoiceService()
        text = voice_service.recognize(audio_file)
        
        return jsonify({'success': True, 'text': text})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/plan/create', methods=['POST'])
@login_required
def api_create_plan():
    """创建旅行计划"""
    try:
        data = request.json
        
        # 确保session中有API设置
        if 'api_keys' not in session or not session.get('api_keys', {}).get('openai_api_key'):
            # 从数据库加载API设置到session
            if current_user.api_settings:
                api_settings = json.loads(current_user.api_settings)
                session['api_keys'] = api_settings
            else:
                return jsonify({'success': False, 'message': '请先在设置中配置通义千问 API 密钥'}), 400
        
        # 使用 AI 生成旅行计划
        ai_planner = AIPlanner()
        plan_details = ai_planner.generate_plan(
            destination=data.get('destination'),
            days=data.get('days'),
            budget=data.get('budget'),
            travelers=data.get('travelers'),
            preferences=data.get('preferences', '')
        )
        
        # 保存到数据库
        travel_plan = TravelPlan(
            user_id=current_user.id,
            title=f"{data.get('destination')} {data.get('days')}日游",
            destination=data.get('destination'),
            start_date=datetime.strptime(data.get('start_date'), '%Y-%m-%d') if data.get('start_date') else None,
            end_date=datetime.strptime(data.get('end_date'), '%Y-%m-%d') if data.get('end_date') else None,
            budget=float(data.get('budget', 0)),
            travelers=int(data.get('travelers', 1)),
            preferences=data.get('preferences', ''),
            plan_details=json.dumps(plan_details, ensure_ascii=False)
        )
        
        db.session.add(travel_plan)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '旅行计划创建成功',
            'plan_id': travel_plan.id,
            'plan_details': plan_details
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/plan/list', methods=['GET'])
@login_required
def api_list_plans():
    """获取用户的旅行计划列表"""
    plans = TravelPlan.query.filter_by(user_id=current_user.id).order_by(TravelPlan.created_at.desc()).all()
    
    return jsonify({
        'success': True,
        'plans': [{
            'id': plan.id,
            'title': plan.title,
            'destination': plan.destination,
            'start_date': plan.start_date.strftime('%Y-%m-%d') if plan.start_date else None,
            'end_date': plan.end_date.strftime('%Y-%m-%d') if plan.end_date else None,
            'budget': plan.budget,
            'travelers': plan.travelers,
            'created_at': plan.created_at.strftime('%Y-%m-%d %H:%M:%S')
        } for plan in plans]
    })

@app.route('/api/plan/<int:plan_id>', methods=['GET'])
@login_required
def api_get_plan(plan_id):
    """获取旅行计划详情"""
    plan = TravelPlan.query.filter_by(id=plan_id, user_id=current_user.id).first()
    
    if not plan:
        return jsonify({'success': False, 'message': '计划不存在'}), 404
    
    plan_details = json.loads(plan.plan_details) if plan.plan_details else {}
    
    return jsonify({
        'success': True,
        'plan': {
            'id': plan.id,
            'title': plan.title,
            'destination': plan.destination,
            'start_date': plan.start_date.strftime('%Y-%m-%d') if plan.start_date else None,
            'end_date': plan.end_date.strftime('%Y-%m-%d') if plan.end_date else None,
            'budget': plan.budget,
            'travelers': plan.travelers,
            'preferences': plan.preferences,
            'plan_details': plan_details,
            'created_at': plan.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
    })

@app.route('/api/plan/<int:plan_id>', methods=['DELETE'])
@login_required
def api_delete_plan(plan_id):
    """删除旅行计划"""
    plan = TravelPlan.query.filter_by(id=plan_id, user_id=current_user.id).first()
    
    if not plan:
        return jsonify({'success': False, 'message': '计划不存在'}), 404
    
    # 删除相关的费用记录
    Expense.query.filter_by(plan_id=plan_id).delete()
    
    db.session.delete(plan)
    db.session.commit()
    
    return jsonify({'success': True, 'message': '计划已删除'})

@app.route('/api/expense/add', methods=['POST'])
@login_required
def api_add_expense():
    """添加费用记录"""
    data = request.json
    plan_id = data.get('plan_id')
    
    # 验证计划是否存在且属于当前用户
    plan = TravelPlan.query.filter_by(id=plan_id, user_id=current_user.id).first()
    if not plan:
        return jsonify({'success': False, 'message': '计划不存在'}), 404
    
    expense = Expense(
        plan_id=plan_id,
        category=data.get('category'),
        amount=float(data.get('amount')),
        description=data.get('description', ''),
        expense_date=datetime.strptime(data.get('date'), '%Y-%m-%d') if data.get('date') else datetime.now()
    )
    
    db.session.add(expense)
    db.session.commit()
    
    return jsonify({'success': True, 'message': '费用记录已添加', 'expense_id': expense.id})

@app.route('/api/expense/list/<int:plan_id>', methods=['GET'])
@login_required
def api_list_expenses(plan_id):
    """获取费用列表"""
    # 验证计划是否存在且属于当前用户
    plan = TravelPlan.query.filter_by(id=plan_id, user_id=current_user.id).first()
    if not plan:
        return jsonify({'success': False, 'message': '计划不存在'}), 404
    
    expenses = Expense.query.filter_by(plan_id=plan_id).order_by(Expense.expense_date.desc()).all()
    
    total = sum(expense.amount for expense in expenses)
    
    return jsonify({
        'success': True,
        'expenses': [{
            'id': expense.id,
            'category': expense.category,
            'amount': expense.amount,
            'description': expense.description,
            'date': expense.expense_date.strftime('%Y-%m-%d'),
            'created_at': expense.created_at.strftime('%Y-%m-%d %H:%M:%S')
        } for expense in expenses],
        'total': total,
        'budget': plan.budget,
        'remaining': plan.budget - total
    })

@app.route('/api/budget/analyze', methods=['POST'])
@login_required
def api_analyze_budget():
    """AI 预算分析"""
    try:
        data = request.json
        plan_id = data.get('plan_id')
        
        plan = TravelPlan.query.filter_by(id=plan_id, user_id=current_user.id).first()
        if not plan:
            return jsonify({'success': False, 'message': '计划不存在'}), 404
        
        # 确保session中有API设置
        if 'api_keys' not in session or not session.get('api_keys', {}).get('openai_api_key'):
            # 从数据库加载API设置到session
            if current_user.api_settings:
                api_settings = json.loads(current_user.api_settings)
                session['api_keys'] = api_settings
            else:
                return jsonify({'success': False, 'message': '请先在设置中配置通义千问 API 密钥'}), 400
        
        budget_service = BudgetService()
        analysis = budget_service.analyze_budget(plan)
        
        return jsonify({
            'success': True,
            'analysis': analysis
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/settings/save', methods=['POST'])
@login_required
def api_save_settings():
    """保存 API 设置到数据库"""
    try:
        data = request.json
        
        # 获取API Base URL，如果是旧的OpenAI地址或为空，强制使用阿里云地址
        api_base = data.get('openai_api_base', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
        if not api_base or 'api.openai.com' in api_base:
            api_base = 'https://dashscope.aliyuncs.com/compatible-mode/v1'
        
        # 构建API设置字典
        api_settings = {
            'openai_api_key': data.get('openai_api_key', ''),
            'openai_api_base': api_base,
            'xfyun_app_id': data.get('xfyun_app_id', ''),
            'xfyun_api_key': data.get('xfyun_api_key', ''),
            'xfyun_api_secret': data.get('xfyun_api_secret', ''),
            'amap_api_key': data.get('amap_api_key', '')
        }
        
        # 保存到数据库
        current_user.api_settings = json.dumps(api_settings, ensure_ascii=False)
        db.session.commit()
        
        # 同时保存到session以便即时使用
        session['api_keys'] = api_settings
        
        return jsonify({'success': True, 'message': 'API 设置已保存'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/settings/get', methods=['GET'])
@login_required
def api_get_settings():
    """获取 API 设置"""
    try:
        # 优先从数据库获取
        api_settings = {}
        if current_user.api_settings:
            api_settings = json.loads(current_user.api_settings)
        
        # 获取API Base URL，如果是旧的OpenAI地址，自动更正为阿里云地址
        api_base = api_settings.get('openai_api_base', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
        if not api_base or 'api.openai.com' in api_base:
            api_base = 'https://dashscope.aliyuncs.com/compatible-mode/v1'
            # 更新数据库中的值
            api_settings['openai_api_base'] = api_base
            current_user.api_settings = json.dumps(api_settings, ensure_ascii=False)
            db.session.commit()
        
        # 同时更新到session
        if api_settings:
            session['api_keys'] = api_settings
        
        # 返回实际的API设置值
        return jsonify({
            'success': True,
            'settings': {
                'openai_api_key': api_settings.get('openai_api_key', ''),
                'openai_api_base': api_base,
                'xfyun_app_id': api_settings.get('xfyun_app_id', ''),
                'xfyun_api_key': api_settings.get('xfyun_api_key', ''),
                'xfyun_api_secret': api_settings.get('xfyun_api_secret', ''),
                'amap_api_key': api_settings.get('amap_api_key', '')
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/settings/test', methods=['POST'])
@login_required
def api_test_settings():
    """测试 API 配置是否有效"""
    try:
        data = request.json
        test_type = data.get('type')  # 'openai' 或 'xfyun'
        
        if test_type == 'openai':
            # 测试通义千问 API
            from openai import OpenAI
            
            api_key = data.get('api_key')
            api_base = data.get('api_base', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
            
            if not api_key:
                return jsonify({'success': False, 'message': '请输入通义千问 API Key'}), 400
            
            try:
                client = OpenAI(api_key=api_key, base_url=api_base)
                # 发送一个简单的测试请求
                response = client.chat.completions.create(
                    model="qwen-turbo",
                    messages=[{"role": "user", "content": "你好"}],
                    max_tokens=10,
                    timeout=15
                )
                
                return jsonify({
                    'success': True,
                    'message': '✓ 通义千问 API 配置有效！'
                })
            except Exception as e:
                error_msg = str(e).lower()
                if 'invalid' in error_msg or 'api-key' in error_msg or 'unauthorized' in error_msg:
                    return jsonify({'success': False, 'message': 'API Key 无效，请检查密钥是否正确'}), 400
                elif 'timeout' in error_msg:
                    return jsonify({'success': False, 'message': '请求超时，请检查网络连接'}), 400
                else:
                    return jsonify({'success': False, 'message': f'测试失败: {str(e)}'}), 400
                    
        elif test_type == 'xfyun':
            # 测试科大讯飞 API
            app_id = data.get('app_id')
            api_key = data.get('api_key')
            api_secret = data.get('api_secret')
            
            if not app_id or not api_key or not api_secret:
                return jsonify({'success': False, 'message': '请输入完整的科大讯飞 API 配置（App ID、API Key、API Secret）'}), 400
            
            # 简单验证格式
            if not app_id.strip() or not api_key.strip() or not api_secret.strip():
                return jsonify({'success': False, 'message': '科大讯飞 API 配置不能为空'}), 400
            
            return jsonify({
                'success': True,
                'message': '✓ 科大讯飞 API 配置格式正确！（实际有效性将在使用时验证）'
            })
        else:
            return jsonify({'success': False, 'message': '未知的测试类型'}), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'测试失败: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

