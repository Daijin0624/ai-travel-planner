"""
预算分析服务
使用阿里云通义千问分析旅行预算和费用
"""
import json
import configparser
import os
from flask import session
from openai import OpenAI

class BudgetService:
    """预算分析服务"""
    
    def __init__(self):
        self.client = None
        self._init_client()
    
    def _init_client(self):
        """初始化 OpenAI 客户端"""
        # 优先从 session 获取 API 密钥
        api_keys = session.get('api_keys', {})
        api_key = api_keys.get('openai_api_key', '')
        api_base = api_keys.get('openai_api_base', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
        
        # 如果 session 中没有，尝试从配置文件读取
        if not api_key:
            config = configparser.ConfigParser()
            if os.path.exists('config.ini'):
                config.read('config.ini', encoding='utf-8')
                api_key = config.get('API_KEYS', 'openai_api_key', fallback='')
                api_base = config.get('API_KEYS', 'openai_api_base', fallback='https://dashscope.aliyuncs.com/compatible-mode/v1')
        
        if api_key:
            try:
                # 初始化OpenAI客户端
                # 使用最简洁的方式，避免不支持的参数
                if api_base and api_base != 'https://api.openai.com/v1':
                    # 如果有自定义base_url
                    self.client = OpenAI(
                        api_key=api_key,
                        base_url=api_base
                    )
                else:
                    # 使用默认配置
                    self.client = OpenAI(api_key=api_key)
            except Exception as e:
                # 如果还是出错，使用最基本的初始化
                print(f"OpenAI初始化警告: {str(e)}")
                try:
                    self.client = OpenAI(api_key=api_key)
                except Exception as e2:
                    print(f"OpenAI初始化失败: {str(e2)}")
                    self.client = None
    
    def analyze_budget(self, travel_plan):
        """
        分析旅行预算
        
        Args:
            travel_plan: TravelPlan 对象
        
        Returns:
            dict: 预算分析结果
        """
        if not self.client:
            raise Exception('请先在设置中配置通义千问 API 密钥')
        
        # 获取费用记录
        expenses = travel_plan.expenses
        total_spent = sum(expense.amount for expense in expenses)
        remaining = travel_plan.budget - total_spent
        
        # 按类别统计
        category_totals = {}
        for expense in expenses:
            category = expense.category
            if category not in category_totals:
                category_totals[category] = 0
            category_totals[category] += expense.amount
        
        # 构建提示词
        prompt = f"""
作为旅行预算分析师，请分析以下旅行预算情况：

目的地：{travel_plan.destination}
总预算：{travel_plan.budget}元
已花费：{total_spent}元
剩余预算：{remaining}元

各类别花费：
{json.dumps(category_totals, ensure_ascii=False, indent=2)}

请提供以下分析：
1. 预算使用情况评估
2. 各类别花费是否合理
3. 剩余预算建议
4. 节省开支的建议（如果超支）
5. 优化建议

请以 JSON 格式返回分析结果：
{{
  "status": "正常/预警/超支",
  "summary": "总体评估",
  "category_analysis": {{
    "交通": "分析",
    "住宿": "分析",
    ...
  }},
  "recommendations": ["建议1", "建议2", ...],
  "saving_tips": ["节省建议1", "节省建议2", ...]
}}
"""
        
        try:
            response = self.client.chat.completions.create(
                model="qwen-turbo",  # 使用通义千问模型
                messages=[
                    {"role": "system", "content": "你是一个专业的旅行预算分析师。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            content = response.choices[0].message.content
            
            # 尝试解析 JSON
            try:
                analysis = json.loads(content)
            except json.JSONDecodeError:
                # 如果不是纯 JSON，尝试提取 JSON 部分
                import re
                json_match = re.search(r'\{[\s\S]*\}', content)
                if json_match:
                    analysis = json.loads(json_match.group())
                else:
                    analysis = {
                        'status': '正常' if remaining >= 0 else '超支',
                        'summary': content,
                        'recommendations': []
                    }
            
            # 添加基础数据
            analysis['budget'] = travel_plan.budget
            analysis['spent'] = total_spent
            analysis['remaining'] = remaining
            analysis['category_totals'] = category_totals
            
            return analysis
            
        except Exception as e:
            raise Exception(f'预算分析失败: {str(e)}')
    
    def estimate_expense(self, description):
        """
        根据描述估算费用（使用语音输入时）
        
        Args:
            description: 费用描述
        
        Returns:
            dict: 包含类别和金额的估算
        """
        if not self.client:
            return {'category': '其他', 'amount': 0}
        
        prompt = f"""
请分析以下费用描述，并估算合理的金额：

描述：{description}

请以 JSON 格式返回：
{{
  "category": "交通/住宿/餐饮/景点/购物/其他",
  "amount": 估算金额（元）,
  "confidence": "高/中/低"
}}
"""
        
        try:
            response = self.client.chat.completions.create(
                model="qwen-turbo",  # 使用通义千问模型
                messages=[
                    {"role": "system", "content": "你是一个旅行费用估算专家。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=200
            )
            
            content = response.choices[0].message.content
            result = json.loads(content)
            return result
            
        except Exception as e:
            return {'category': '其他', 'amount': 0, 'error': str(e)}

