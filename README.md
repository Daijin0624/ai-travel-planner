# AI 旅行规划师

基于阿里云通义千问大模型的智能旅行规划助手，支持语音输入和地图展示。

## 项目简介

这是一个使用人工智能技术帮助用户规划旅行的Web应用。用户只需输入目的地、天数、预算等基本信息，系统就能自动生成详细的旅行计划，包括每日行程、景点推荐、住宿建议、预算分配等。

## 主要功能

- AI 智能规划：基于阿里云通义千问大模型生成个性化旅行计划
- 语音输入支持：可选集成科大讯飞语音识别，支持语音输入旅行偏好
- 地图展示：可选集成高德地图，直观显示旅行目的地
- 预算管理：智能分配预算，追踪旅行费用
- 用户系统：支持用户注册、登录，管理个人旅行计划
- 响应式设计：支持电脑、平板、手机多端访问

## 技术栈

后端：
- Python 3.11+
- Flask 3.0+ Web框架
- SQLAlchemy ORM
- Flask-Login 用户认证
- SQLite 数据库

前端：
- HTML5 + CSS3
- 原生 JavaScript
- 响应式布局设计

第三方服务：
- 阿里云通义千问（必需）：AI对话模型
- 科大讯飞语音识别（可选）：语音转文字
- 高德地图（可选）：地图服务

## 快速开始

### 方式一：使用 Docker（推荐）

1. 安装 Docker 和 Docker Compose

2. 克隆项目
```bash
git clone https://github.com/你的用户名/ai-travel-planner.git
cd ai-travel-planner
```

3. 使用 Docker Compose 启动
```bash
docker-compose up -d
```

4. 访问应用
打开浏览器访问 http://localhost:5000

### 方式二：直接使用 Docker 镜像

```bash
# 拉取镜像
docker pull 你的用户名/ai-travel-planner:latest

# 运行容器
docker run -d -p 5000:5000 -v $(pwd)/instance:/app/instance --name ai-travel-planner 你的用户名/ai-travel-planner:latest

# 访问应用
# 打开浏览器访问 http://localhost:5000
```

### 方式三：本地开发环境运行

1. 克隆项目
```bash
git clone https://github.com/你的用户名/ai-travel-planner.git
cd ai-travel-planner
```

2. 创建虚拟环境并安装依赖
```bash
# Windows
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

3. 运行应用
```bash
python app.py
```

4. 访问应用
打开浏览器访问 http://localhost:5000

## API 配置说明

本应用需要配置第三方 API 才能正常使用。

### 必需配置

阿里云通义千问 API（必需）

1. 访问阿里云灵积平台：https://dashscope.console.aliyun.com/apiKey
2. 注册并登录阿里云账户（可用支付宝登录）
3. 点击"开通 DashScope"服务
4. 创建新的 API Key
5. 复制生成的密钥（格式为 sk- 开头，只显示一次，请立即保存）
6. 在应用的"设置"页面中粘贴该密钥
7. 点击"测试通义千问连接"验证配置
8. 保存设置

费用说明：新用户有100万tokens免费额度，约可生成500次旅行计划。充值最低1元起，价格约0.002元/千字。

### 可选配置

科大讯飞语音识别 API（用于语音输入功能）

1. 访问讯飞开放平台：https://console.xfyun.cn/
2. 注册并登录
3. 创建"语音听写"应用
4. 获取 App ID、API Key、API Secret
5. 在应用设置页面填写这三个参数
6. 保存设置

费用说明：免费版每日500次调用。

高德地图 API（用于地图展示功能）

1. 访问高德开放平台：https://console.amap.com/
2. 注册并登录
3. 创建新应用，添加 Key
4. 服务平台选择"Web端(JS API)"
5. 复制生成的 Key
6. 在应用设置页面填写该 Key
7. 保存设置

费用说明：个人开发者免费版每日100万次调用。

注意：语音识别和地图是可选功能，不配置不影响基本的旅行计划生成功能。

## 使用步骤

1. 启动应用后，首次使用需要注册账户
2. 登录后进入"设置"页面
3. 配置阿里云通义千问 API Key（必需）
4. 可选配置科大讯飞和高德地图的 API
5. 点击"测试"按钮验证配置是否成功
6. 保存设置后返回仪表板
7. 点击"创建新计划"
8. 填写旅行信息：目的地、天数、预算、人数、旅行偏好等
9. 点击"生成旅行计划"
10. 等待10-30秒，查看AI生成的详细旅行计划
11. 可以查看、编辑、删除已创建的计划

## 项目结构

```
ai-travel-planner/
├── app.py                 # Flask应用主文件
├── models.py             # 数据库模型定义
├── wsgi.py              # WSGI生产环境配置
├── requirements.txt      # Python依赖列表
├── config.example.ini    # 配置文件示例
├── Dockerfile           # Docker镜像配置
├── docker-compose.yml   # Docker Compose配置
├── services/            # 服务层
│   ├── ai_planner.py   # AI规划服务
│   ├── voice_service.py # 语音识别服务
│   └── budget_service.py # 预算管理服务
├── static/              # 静态资源
│   ├── css/            # 样式文件
│   └── js/             # JavaScript文件
├── templates/           # HTML模板
│   ├── base.html       # 基础模板
│   ├── index.html      # 首页
│   ├── login.html      # 登录页
│   ├── register.html   # 注册页
│   ├── dashboard.html  # 仪表板
│   └── settings.html   # 设置页
└── instance/            # 实例数据（数据库等）
```

## 常见问题

问：生成旅行计划时显示"请先配置API密钥"

答：需要在设置页面配置阿里云通义千问的API Key。请按照"API配置说明"部分的步骤获取并配置。

问：语音识别失败显示"not found"

答：这是因为未配置科大讯飞语音识别API。语音输入是可选功能，如需使用请按照说明配置科大讯飞API。

问：配置后测试API连接失败

答：可能的原因：
- API Key复制不完整或有多余空格
- API Key格式错误（通义千问应为sk-开头）
- 账户余额不足或免费额度已用完
- 网络连接问题
- 服务未开通

问：生成计划请求超时

答：首次生成可能需要10-30秒，请耐心等待。如果超过60秒仍超时，请检查网络连接和API配置。

问：地图不显示

答：地图功能需要配置高德地图API Key，且必须选择"Web端(JS API)"类型。配置后刷新页面即可。如不配置不影响计划生成。

## 开发说明

本地开发模式

```bash
# 启用调试模式
export FLASK_ENV=development  # Windows使用 set FLASK_ENV=development
python app.py
```

构建 Docker 镜像

```bash
docker build -t ai-travel-planner .
```

推送到 Docker Hub

```bash
docker login
docker tag ai-travel-planner 你的用户名/ai-travel-planner:latest
docker push 你的用户名/ai-travel-planner:latest
```

## 注意事项

1. API密钥安全：不要将真实的API密钥提交到Git仓库
2. 数据备份：定期备份 instance 目录下的数据库文件
3. 生产部署：建议使用 Gunicorn + Nginx 部署
4. HTTPS：生产环境建议启用HTTPS
5. 配置文件：config.ini 文件已在 .gitignore 中排除，避免泄露敏感信息

## 更新日志

v1.1
- 添加API配置测试功能
- 优化错误提示信息
- 增加超时和重试机制（60秒超时，失败后重试2次）
- 动态加载高德地图API
- 地图自动定位到旅行目的地
- 增加首次使用配置引导

v1.0
- 初始版本发布
- AI旅行计划生成功能
- 用户认证系统
- 语音输入支持
- 地图展示功能
- 预算管理功能

## 许可证

本项目采用 MIT 许可证。详见 LICENSE 文件。

## 贡献

欢迎提交 Issue 和 Pull Request。

## 联系方式

项目地址：https://github.com/你的用户名/ai-travel-planner
问题反馈：https://github.com/你的用户名/ai-travel-planner/issues
