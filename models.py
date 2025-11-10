"""
数据库模型定义
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    """用户模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    api_settings = db.Column(db.Text, nullable=True)  # JSON格式存储API设置
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关联
    travel_plans = db.relationship('TravelPlan', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """设置密码"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class TravelPlan(db.Model):
    """旅行计划模型"""
    __tablename__ = 'travel_plans'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    destination = db.Column(db.String(200), nullable=False)
    start_date = db.Column(db.DateTime, nullable=True)
    end_date = db.Column(db.DateTime, nullable=True)
    budget = db.Column(db.Float, default=0.0)
    travelers = db.Column(db.Integer, default=1)
    preferences = db.Column(db.Text, nullable=True)
    plan_details = db.Column(db.Text, nullable=True)  # JSON 格式存储详细计划
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联
    expenses = db.relationship('Expense', backref='plan', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<TravelPlan {self.title}>'

class Expense(db.Model):
    """费用记录模型"""
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.Integer, db.ForeignKey('travel_plans.id'), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # 交通、住宿、餐饮、景点、购物、其他
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(500), nullable=True)
    expense_date = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Expense {self.category}: {self.amount}>'

