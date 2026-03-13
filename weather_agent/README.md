# 阿里云百炼高代码应用 - 天气查询Demo 部署指南

## 项目结构
```
weather_agent/
├── main.py              # 入口文件（支持MCP+API双方案）
├── requirements.txt     # 依赖列表
├── setup.py             # 打包配置
├── .env.example         # 环境变量模板
└── README.md            # 部署指南（本文件）
```

## 方案说明

本项目支持**两种调用方式**，自动切换：

| 方案 | 配置 | 说明 |
|------|------|------|
| **MCP方式（推荐）** | `USE_MCP=true` | 调用高德地图MCP服务，免费且简单 |
| **直接API方式** | `USE_MCP=false` | 直接调用高德天气API，需要AMAP_KEY |

### 优先使用MCP方式
- 高德地图MCP由阿里云托管，免费使用
- 无需自行管理高德API Key
- 自动降级到直接API调用（当MCP不可用时）

---

## 第一步：准备API Key

### 1. 阿里云百炼 API Key（必须）
1. 登录 https://bailian.console.aliyun.com/
2. 进入「密钥管理」->「API-Key」
3. 创建并复制API Key
sk-ce50d0d4a83546eba639e4dda2e43cc5
### 2. 开通高德地图MCP服务（推荐）
1. 登录 https://bailian.console.aliyun.com/
2. 进入「MCP」页面
3. 找到「Amap Maps」-> 点击「立即开通」
4. 确认开通

### 3. 高德地图 API Key（备选方案需要）
1. 登录 https://lbs.amap.com/
2. 完成个人开发者认证（支付宝扫码）
3. 「应用管理」->「我的应用」->「创建新应用」
   - 应用名称：天气查询Demo
   - 应用类型：天气
4. 「添加Key」-> 选择「Web服务」-> 提交
5. 复制生成的Key

### 4. 阿里云 AccessKey（部署用）
1. 登录 https://ram.console.aliyun.com/
2. 「用户」-> 选择用户 -> 「创建AccessKey」
3. 保存 AK 和 SK

---

## 第二步：本地打包

### 安装依赖
```bash
cd weather_agent
pip install -r requirements.txt
```

### 打包成wheel
```bash
python setup.py bdist_wheel
```

打包完成后，在 `dist/` 目录下会生成 `.whl` 文件。

---

## 第三步：部署到阿里云百炼

### 配置环境变量
```bash
# Windows CMD
set ALIBABA_CLOUD_ACCESS_KEY_ID=你的AK
set ALIBABA_CLOUD_ACCESS_KEY_SECRET=你的SK
set DASHSCOPE_API_KEY=你的百炼APIKey
set USE_MCP=true

# PowerShell
$env:ALIBABA_CLOUD_ACCESS_KEY_ID="你的AK"
$env:ALIBABA_CLOUD_ACCESS_KEY_SECRET="你的SK"
$env:DASHSCOPE_API_KEY="你的百炼APIKey"
$env:USE_MCP="true"
```

### 执行部署命令
```bash
runtime-fc-deploy --deploy-name 天气查询Agent --whl-path dist/weather_agent-1.0.0-py3-none-any.whl
```

部署成功后会输出应用信息，包括应用ID和访问地址。

---

## 第四步：配置应用环境变量

部署完成后，需要在阿里云百炼控制台为应用配置环境变量：

1. 打开应用详情页
2. 找到「环境变量」配置
3. 添加以下变量：
   - `DASHSCOPE_API_KEY` = 你的百炼API Key
   - `USE_MCP` = true（使用MCP方式）
   - `AMAP_KEY` = 你的高德API Key（可选，MCP方式不需要）

---

## 第五步：测试

### 方式一：控制台测试
1. 在百炼控制台找到应用
2. 点击「体验」或「对话测试」
3. 输入：「杭州天气怎么样？」

### 方式二：API调用测试
```bash
curl -X POST https://你的应用地址/process ^
  -H "Content-Type: application/json" ^
  -d "{\"input\": [{\"role\": \"user\", \"content\": [{\"type\": \"text\", \"text\": \"北京天气怎么样？\"}]}]}"
```

---

## 配置说明

### 环境变量清单

| 变量名 | 必填 | 说明 |
|--------|------|------|
| `DASHSCOPE_API_KEY` | 是 | 阿里云百炼API Key |
| `USE_MCP` | 否 | 是否使用MCP方式（默认true） |
| `AMAP_KEY` | 否 | 高德API Key（MCP方式可选，直接API方式必填） |
| `ALIBABA_CLOUD_ACCESS_KEY_ID` | 部署时必填 | 阿里云AK |
| `ALIBABA_CLOUD_ACCESS_KEY_SECRET` | 部署时必填 | 阿里云SK |

### 切换调用方式

- **使用MCP**（推荐）：设置 `USE_MCP=true`，需要先开通高德地图MCP服务
- **使用直接API**：设置 `USE_MCP=false`，需要配置 `AMAP_KEY`

---

## 常见问题

### Q: 部署失败怎么办？
A: 检查以下内容：
1. AK/SK是否正确
2. Python版本是否 >= 3.10
3. 依赖是否完整安装

### Q: MCP调用失败会自动降级吗？
A: 是的，当 `USE_MCP=true` 且MCP调用失败时，会自动降级到直接API调用

### Q: 调用返回"未配置API Key"？
A: 需要在应用的环境变量中配置 DASHSCOPE_API_KEY

### Q: 如何查看日志？
A: 在百炼控制台「应用观测」页面查看

---

## 费用说明
- 阿里云百炼模型调用：按量付费（有免费额度）
- 函数计算FC：<0.1元/小时
- 高德地图MCP：限时免费
- 高德天气API：免费版有每日调用限制
