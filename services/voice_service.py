"""
语音识别服务
使用科大讯飞语音识别 API
"""
import base64
import hashlib
import hmac
import json
import time
from datetime import datetime
from time import mktime
from urllib.parse import urlencode
from wsgiref.handlers import format_date_time
import requests
import configparser
import os
from flask import session

class VoiceService:
    """语音识别服务"""
    
    def __init__(self):
        self.app_id = None
        self.api_key = None
        self.api_secret = None
        self._load_config()
    
    def _load_config(self):
        """加载配置"""
        # 优先从 session 获取
        api_keys = session.get('api_keys', {})
        self.app_id = api_keys.get('xfyun_app_id', '')
        self.api_key = api_keys.get('xfyun_api_key', '')
        self.api_secret = api_keys.get('xfyun_api_secret', '')
        
        # 如果 session 中没有，尝试从配置文件读取
        if not self.app_id:
            config = configparser.ConfigParser()
            if os.path.exists('config.ini'):
                config.read('config.ini', encoding='utf-8')
                self.app_id = config.get('API_KEYS', 'xfyun_app_id', fallback='')
                self.api_key = config.get('API_KEYS', 'xfyun_api_key', fallback='')
                self.api_secret = config.get('API_KEYS', 'xfyun_api_secret', fallback='')
    
    def recognize(self, audio_file):
        """
        识别音频文件
        
        Args:
            audio_file: 音频文件对象
        
        Returns:
            str: 识别的文本
        """
        # 检查API配置
        if not self.app_id or not self.api_key or not self.api_secret:
            raise Exception('请先在设置中配置科大讯飞语音识别 API（需要 App ID、API Key 和 API Secret）')
        
        # 验证配置不是空字符串
        if not self.app_id.strip() or not self.api_key.strip() or not self.api_secret.strip():
            raise Exception('科大讯飞 API 配置不能为空，请检查设置')
        
        try:
            # 读取音频数据
            audio_data = audio_file.read()
            
            if not audio_data or len(audio_data) == 0:
                raise Exception('音频文件为空，请重新录制或检查麦克风权限')
            
            print(f"收到音频数据大小: {len(audio_data)} 字节")
            
            # 尝试转换音频格式（如果可能）
            try:
                # 尝试使用 pydub 转换音频格式
                from pydub import AudioSegment
                import io
                
                print("尝试转换音频格式...")
                # 检测音频格式
                audio_segment = AudioSegment.from_file(io.BytesIO(audio_data))
                print(f"原始音频: 采样率={audio_segment.frame_rate}, 声道={audio_segment.channels}, 位深={audio_segment.sample_width}")
                
                # 转换为16kHz单声道PCM格式
                audio_segment = audio_segment.set_frame_rate(16000).set_channels(1).set_sample_width(2)
                # 导出为原始PCM数据
                audio_data = audio_segment.raw_data
                print(f"转换后音频数据大小: {len(audio_data)} 字节")
            except ImportError:
                # 如果没有安装pydub，尝试直接使用原始数据（可能不兼容）
                print("警告: 未安装 pydub，使用原始音频数据")
            except Exception as e:
                # 如果转换失败，使用原始数据
                print(f"音频格式转换警告: {str(e)}，尝试使用原始格式")
            
            # 使用科大讯飞 REST API 进行语音识别
            url = 'https://iat-api.xfyun.cn/v2/iat'
            
            # 构建请求参数
            body = {
                'common': {
                    'app_id': self.app_id
                },
                'business': {
                    'language': 'zh_cn',
                    'domain': 'iat',
                    'accent': 'mandarin',
                    'vad_eos': 10000
                },
                'data': {
                    'status': 2,
                    'format': 'audio/L16;rate=16000',
                    'encoding': 'raw',
                    'audio': base64.b64encode(audio_data).decode('utf-8')
                }
            }
            
            print(f"正在调用科大讯飞API...")
            
            # 生成鉴权参数
            headers = self._generate_auth_headers(url)
            
            # 发送请求（添加超时设置和重试机制）
            max_retries = 2
            retry_count = 0
            last_error = None
            
            while retry_count < max_retries:
                try:
                    response = requests.post(url, json=body, headers=headers, timeout=30)
                    result = response.json()
                    
                    print(f"API响应状态码: {response.status_code}")
                    print(f"API响应: {result}")
                    
                    # 检查响应状态码
                    if response.status_code == 404:
                        raise Exception('科大讯飞 API 地址错误，请联系技术支持')
                    elif response.status_code != 200:
                        raise Exception(f'API请求失败（状态码: {response.status_code}），请检查网络连接')
                    
                    # 检查API返回的错误码
                    if result.get('code') == 0:
                        # 解析识别结果
                        text = self._parse_result(result)
                        if not text:
                            raise Exception('识别结果为空，请说话清晰些或靠近麦克风后重试')
                        print(f"识别成功: {text}")
                        return text
                    else:
                        error_code = result.get('code', '未知')
                        error_message = result.get('message', '未知错误')
                        
                        # 提供更详细的错误信息
                        if error_code == 10105:
                            raise Exception('科大讯飞 API 密钥无效，请检查 App ID、API Key 和 API Secret 是否正确')
                        elif error_code == 10106:
                            raise Exception('科大讯飞 API 密钥已过期，请更新配置')
                        elif error_code == 10107:
                            raise Exception('科大讯飞 API 调用次数已用完（免费版每日500次），请检查配额')
                        elif error_code == 10110:
                            raise Exception('科大讯飞服务未开通，请登录控制台开通语音听写服务')
                        elif error_code == 10700:
                            raise Exception('音频编码格式错误，请重新录制')
                        else:
                            raise Exception(f'科大讯飞API错误（代码 {error_code}）: {error_message}')
                    
                except requests.exceptions.Timeout:
                    last_error = Exception('请求超时，请检查网络连接')
                    retry_count += 1
                    if retry_count < max_retries:
                        print(f"请求超时，2秒后重试... (尝试 {retry_count}/{max_retries})")
                        time.sleep(2)
                    else:
                        raise last_error
                        
                except requests.exceptions.ConnectionError as e:
                    last_error = Exception(f'网络连接失败: {str(e)}')
                    retry_count += 1
                    if retry_count < max_retries:
                        print(f"网络连接失败，2秒后重试... (尝试 {retry_count}/{max_retries})")
                        time.sleep(2)
                    else:
                        raise last_error
                        
                except requests.exceptions.RequestException as e:
                    error_msg = str(e).lower()
                    if '404' in error_msg or 'not found' in error_msg:
                        raise Exception('科大讯飞 API 地址错误，请联系技术支持')
                    raise Exception(f'网络请求失败: {str(e)}')
                
        except Exception as e:
            # 重新抛出异常，保留原始错误信息
            error_msg = str(e)
            
            # 如果错误信息已经很明确，直接抛出
            if any(keyword in error_msg for keyword in ['请先在设置', '科大讯飞', 'API', '请求', '网络', '音频']):
                raise
            else:
                raise Exception(f'语音识别失败: {error_msg}')
    
    def _generate_auth_headers(self, url):
        """生成鉴权请求头"""
        # 生成 RFC1123 格式的时间戳
        now = datetime.now()
        date = format_date_time(mktime(now.timetuple()))
        
        # 拼接签名原文
        signature_origin = f"host: iat-api.xfyun.cn\ndate: {date}\nPOST /v2/iat HTTP/1.1"
        
        # 使用 hmac-sha256 算法结合 api_secret 对签名原文进行加密
        signature_sha = hmac.new(
            self.api_secret.encode('utf-8'),
            signature_origin.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        signature_sha_base64 = base64.b64encode(signature_sha).decode('utf-8')
        
        # 组装鉴权参数
        authorization_origin = f'api_key="{self.api_key}", algorithm="hmac-sha256", headers="host date request-line", signature="{signature_sha_base64}"'
        authorization = base64.b64encode(authorization_origin.encode('utf-8')).decode('utf-8')
        
        # 构建请求头
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Host': 'iat-api.xfyun.cn',
            'Date': date,
            'Authorization': authorization
        }
        
        return headers
    
    def _parse_result(self, result):
        """解析识别结果"""
        text = ''
        if 'data' in result and 'result' in result['data']:
            ws = result['data']['result'].get('ws', [])
            for w in ws:
                for cw in w.get('cw', []):
                    text += cw.get('w', '')
        return text
    
    def recognize_stream(self, audio_stream):
        """
        流式语音识别（用于实时语音输入）
        
        Args:
            audio_stream: 音频流
        
        Returns:
            str: 识别的文本
        """
        # TODO: 实现流式语音识别
        pass

