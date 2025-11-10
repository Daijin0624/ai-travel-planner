"""
AI 旅行规划服务
使用阿里云通义千问大模型生成个性化旅行计划
"""
import json
import configparser
import os
from flask import session
from openai import OpenAI

class AIPlanner:
    """AI 旅行规划器"""
    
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
    
    def generate_plan(self, destination, days, budget, travelers, preferences=''):
        """
        生成旅行计划
        
        Args:
            destination: 目的地
            days: 天数
            budget: 预算
            travelers: 同行人数
            preferences: 旅行偏好
        
        Returns:
            dict: 包含详细旅行计划的字典
        """
        if not self.client:
            raise Exception('请先在设置中配置通义千问 API 密钥')
        
        # 构建提示词
        prompt = self._build_prompt(destination, days, budget, travelers, preferences)
        
        try:
            # 使用更长的超时时间，并添加重试机制
            import time
            max_retries = 2
            retry_count = 0
            last_error = None
            
            while retry_count < max_retries:
                try:
                    response = self.client.chat.completions.create(
                        model="qwen-turbo",  # 使用通义千问模型
                        messages=[
                            {"role": "system", "content": "你是一个专业的旅行规划师，擅长根据用户需求制定详细的旅行计划。请以 JSON 格式返回旅行计划。"},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.7,
                        max_tokens=2000,
                        timeout=60  # 60秒超时
                    )
                    
                    content = response.choices[0].message.content
                    
                    # 尝试解析 JSON
                    try:
                        plan_data = json.loads(content)
                    except json.JSONDecodeError:
                        # 如果不是纯 JSON，尝试提取 JSON 部分
                        import re
                        json_match = re.search(r'\{[\s\S]*\}', content)
                        if json_match:
                            plan_data = json.loads(json_match.group())
                        else:
                            # 如果无法解析为 JSON，返回文本格式
                            plan_data = {
                                'overview': content,
                                'daily_plans': [],
                                'recommendations': content
                            }
                    
                    return plan_data
                    
                except Exception as e:
                    last_error = e
                    error_msg = str(e).lower()
                    
                    # 如果是认证错误或配置错误，不重试
                    if 'auth' in error_msg or 'api' in error_msg or 'key' in error_msg or 'invalid' in error_msg:
                        if 'invalid api-key' in error_msg or 'incorrect api key' in error_msg:
                            raise Exception('API密钥无效，请检查通义千问 API Key 是否正确配置')
                        elif 'insufficient' in error_msg or 'quota' in error_msg:
                            raise Exception('API配额不足，请检查通义千问账户余额或配额')
                        else:
                            raise Exception(f'API认证失败: {str(e)}')
                    
                    # 如果是超时或网络错误，重试
                    retry_count += 1
                    if retry_count < max_retries:
                        print(f"API调用失败，{2-retry_count}秒后重试... (尝试 {retry_count}/{max_retries})")
                        time.sleep(2)
                    else:
                        break
            
            # 所有重试都失败了
            error_msg = str(last_error).lower()
            if 'timeout' in error_msg or 'timed out' in error_msg:
                raise Exception('请求超时，请检查网络连接或稍后重试')
            elif 'connection' in error_msg or 'network' in error_msg:
                raise Exception('网络连接失败，请检查网络设置')
            else:
                raise Exception(f'生成旅行计划失败: {str(last_error)}')
            
        except Exception as e:
            # 如果错误信息已经是我们自定义的，直接抛出
            error_msg = str(e)
            if error_msg.startswith('请先在设置') or error_msg.startswith('API') or error_msg.startswith('请求') or error_msg.startswith('网络'):
                raise
            else:
                raise Exception(f'生成旅行计划失败: {error_msg}')
    
    def _build_prompt(self, destination, days, budget, travelers, preferences):
        """构建提示词"""
        prompt = f"""
请为以下旅行需求制定详细的旅行计划：

目的地：{destination}
天数：{days}天
预算：{budget}元（人民币）
同行人数：{travelers}人
旅行偏好：{preferences}

请以 JSON 格式返回旅行计划，包含以下字段：
{{
  "overview": "行程概述",
  "daily_plans": [
    {{
      "day": 1,
      "title": "第一天标题",
      "activities": [
        {{
          "time": "09:00",
          "activity": "活动名称",
          "location": "地点",
          "description": "详细描述",
          "estimated_cost": 费用（元）
        }}
      ],
      "accommodation": {{
        "name": "酒店名称",
        "type": "酒店类型",
        "estimated_cost": 费用（元）
      }},
      "transportation": "交通方式说明",
      "meals": [
        {{
          "type": "早餐/午餐/晚餐",
          "recommendation": "推荐餐厅",
          "estimated_cost": 费用（元）
        }}
      ]
    }}
  ],
  "budget_breakdown": {{
    "transportation": 交通费用,
    "accommodation": 住宿费用,
    "meals": 餐饮费用,
    "attractions": 景点门票,
    "shopping": 购物预算,
    "other": 其他费用
  }},
  "tips": ["旅行建议1", "旅行建议2"],
  "packing_list": ["必备物品1", "必备物品2"]
}}

请确保计划详细、实用，并且费用总和不超过预算。
"""
        return prompt

    def optimize_plan(self, plan_id, feedback):
        """
        根据用户反馈优化旅行计划
        
        Args:
            plan_id: 计划 ID
            feedback: 用户反馈
        
        Returns:
            dict: 优化后的旅行计划
        """
        # TODO: 实现计划优化功能
        pass

