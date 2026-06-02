# 软件测试智能体框架

这是一个基于AI的自动化软件测试智能体，能够分析代码、生成测试用例并执行测试。最新版本增加了视觉智能UI自动化、API文档驱动的自动化测试、需求驱动的测试用例生成功能以及多AI模型提供商支持（包括OpenAI和DeepSeek）。

## 架构概述

该框架包含以下主要组件：

1. **代码分析器** (`CodeAnalyzer`) - 解析源代码结构
2. **测试生成器** (`TestGenerator`) - 使用AI生成测试用例
3. **UI视觉智能体** (`UIVisionAgent`) - 基于截图和URL生成UI自动化
4. **API测试生成器** (`ApiTestGenerator`) - 基于API文档生成测试代码
5. **需求分析器** (`RequirementAnalyzer`) - 基于需求描述生成测试用例
6. **UI自动化执行器** (`UIAutomationExecutor`) - 执行UI自动化步骤
7. **测试执行引擎** (`TestExecutionEngine`) - 执行测试并收集结果
8. **主智能体** (`TestAgent`/`SmartUITestAgent`) - 协调各组件的工作

## 新增功能

### 多AI模型提供商支持（新增）
- **OpenAI模型支持** - 继续支持GPT系列模型
- **DeepSeek模型支持** - 新增对DeepSeek模型的支持
- **灵活切换** - 通过配置轻松在不同AI提供商之间切换
- **统一接口** - 相同的API适用于不同的AI模型

### 视觉元素检测
- 从截图中识别UI元素（按钮、输入框、文本等）
- OCR文本识别
- 计算机视觉元素检测

### 智能定位器生成
- 自动生成可靠的元素定位器（XPath、CSS选择器等）
- 结合视觉分析和DOM结构
- 智能容错定位策略

### 自动化步骤生成
- 根据用户意图生成UI操作序列
- 支持点击、输入、选择、滚动等多种操作
- 生成可执行的自动化脚本

### API文档解析与测试生成
- 解析OpenAPI/Swagger文档
- 自动识别API端点、参数和响应结构
- 生成完整的API测试套件
- 包含成功和失败场景的测试用例

### 需求驱动测试用例生成
- 基于文本需求描述生成测试用例
- 基于需求截图分析生成测试用例
- 自动提取测试场景和验证点
- 支持测试用例编辑和修改
- 提供执行框架和结果验证

## 设置说明

### 1. 安装依赖

首先安装所需依赖包：

```bash
pip install -r requirements.txt
```

**注意**: 由于增加了UI自动化和API测试功能，需要额外安装：
- ChromeDriver（用于Selenium）
- Tesseract OCR（用于文本识别）
- PyYAML（用于解析YAML格式的API文档）

### 2. 配置环境

复制环境变量文件并填入你的API密钥：

```bash
cp .env.example .env
# 编辑 .env 文件并填入你的API密钥
```

根据你要使用的AI提供商，配置相应的API密钥：

**对于OpenAI:**
- 设置 `OPENAI_API_KEY` 为你从OpenAI获取的API密钥
- 设置 `AI_PROVIDER=openai`

**对于DeepSeek:**
- 设置 `DEEPSEEK_API_KEY` 为你从DeepSeek获取的API密钥
- 设置 `AI_PROVIDER=deepseek`

**注意：** 你可以在任何时候通过修改 `.env` 文件或设置环境变量来切换AI提供商。

### 3. ChromeDriver安装

下载对应版本的ChromeDriver并添加到PATH：
1. 访问 https://chromedriver.chromium.org/
2. 下载与你的Chrome浏览器版本匹配的驱动
3. 将其添加到系统PATH或项目目录

### 4. Tesseract OCR安装

- Windows: `winget install Tesseract-OCR.Tesseract`
- macOS: `brew install tesseract`
- Linux: `sudo apt-get install tesseract-ocr`

## 基本用法

### 传统代码测试
```python
from test_agent import TestAgent

# 初始化智能体（会根据环境变量自动选择AI提供商）
agent = TestAgent()

# 或者传递API密钥（也会根据环境变量选择AI提供商）
# agent = TestAgent(api_key="your-api-key")

# 要测试的函数代码
sample_code = '''
def calculate_discount(price, discount_percent):
    """
    计算折扣后的价格
    :param price: 原价
    :param discount_percent: 折扣百分比 (0-100)
    :return: 折扣后的价格
    """
    if price < 0:
        raise ValueError("价格不能为负数")
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("折扣百分比必须在0-100之间")

    discount_amount = price * (discount_percent / 100)
    return price - discount_amount
'''

# 分析代码并生成测试
result = agent.analyze_and_generate_tests(sample_code)
print(result['summary'])

# 执行测试并获取报告
report = agent.execute_and_report(result['test_cases'])
print(f"成功率: {report['success_rate']*100:.2f}%")
```

### 多AI提供商配置
框架支持OpenAI和DeepSeek两种AI模型提供商：

**使用OpenAI:**
```bash
export AI_PROVIDER=openai
export OPENAI_API_KEY=your_openai_api_key
```

**使用DeepSeek:**
```bash
export AI_PROVIDER=deepseek
export DEEPSEEK_API_KEY=your_deepseek_api_key
```

### UI自动化测试
```python
from smart_ui_test_agent import SmartUITestAgent

# 初始化智能UI测试代理
agent = SmartUITestAgent(api_key="your-openai-api-key")

# 分析截图和URL，生成并执行UI自动化
result = agent.analyze_frontend_and_generate_automation(
    screenshot_path="path/to/login_page.png",  # 登录页截图
    frontend_url="https://example.com/login",   # 登录页面URL
    target_action="用户登录到系统",              # 目标操作
    auto_execute=True                          # 自动执行
)

print(f"执行摘要: {result['summary']}")
```

### API测试生成
```python
from smart_ui_test_agent import SmartUITestAgent
import json

# 初始化智能测试代理
agent = SmartUITestAgent(api_key="your-openai-api-key")

# API文档内容（可以是JSON字符串、YAML字符串或字典）
api_doc = '''
{
  "openapi": "3.0.0",
  "info": {
    "title": "Sample API",
    "version": "1.0.0"
  },
  "paths": {
    "/users": {
      "post": {
        "summary": "创建用户",
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "type": "object",
                "properties": {
                  "name": {"type": "string"},
                  "email": {"type": "string", "format": "email"}
                },
                "required": ["name", "email"]
              }
            }
          }
        },
        "responses": {
          "201": {
            "description": "用户创建成功"
          }
        }
      }
    }
  }
}
'''

# 根据API文档生成测试代码
result = agent.generate_api_tests_from_documentation(
    api_doc=api_doc,
    doc_format='json',
    base_url='https://api.example.com'
)

print("生成的API测试代码:")
print(result['test_code'])
```

### 需求驱动测试用例生成
```python
from smart_ui_test_agent import SmartUITestAgent

# 初始化智能测试代理
agent = SmartUITestAgent(api_key="your-openai-api-key")

# 需求描述文本
requirement_text = '''
用户登录功能需求：
1. 用户可以在登录页面输入用户名和密码
2. 系统验证用户名和密码的正确性
3. 验证通过后跳转到首页
4. 验证失败显示错误信息
5. 密码错误超过3次锁定账号
'''

# 根据需求生成测试用例
test_cases = agent.generate_test_cases_from_requirement(
    requirement=requirement_text,
    req_type="text"
)

print(f"生成了 {len(test_cases)} 个测试用例")

# 修改某个测试用例
if test_cases:
    modified_case = agent.modify_test_case(
        test_cases[0],
        {
            "priority": "high",
            "tags": ["login", "authentication", "security"]
        }
    )

# 执行测试用例
if test_cases:
    result = agent.execute_test_case(test_cases[0])
    print(f"执行结果: {result}")

# 保存测试用例到文件
agent.save_test_cases(test_cases, "test_cases.json")

# 从文件加载测试用例
loaded_cases = agent.load_test_cases("test_cases.json")
```

## 主要特性

### 代码分析
- 解析Python代码结构（函数、类、导入语句）
- 提取函数参数、返回类型和文档字符串
- 计算代码复杂度指标

### 测试生成
- 基于函数签名自动生成测试用例
- 包含正常输入、边界条件和异常处理的测试
- 支持多种测试类型（单元测试、集成测试）

### UI自动化
- 从截图智能识别UI元素
- 基于视觉和DOM分析生成定位器
- 自动化步骤生成和执行
- 支持多种UI操作类型

### API测试
- 解析OpenAPI/Swagger文档
- 自动识别API端点和参数
- 生成包含成功和错误场景的测试
- 验证响应结构和状态码

### 需求驱动测试
- 分析需求文本或截图
- 自动生成测试场景和用例
- 支持测试用例编辑和修改
- 提供步骤执行和结果验证
- 支持测试用例保存和加载

### 测试执行
- 集成Pytest执行框架
- Selenium UI自动化执行
- 需求测试用例执行框架
- 实时测试结果收集
- 生成详细的测试报告

## 高级功能

### 使用增强的测试执行器

`test_runner.py` 提供了更多高级测试执行功能：

```python
from test_runner import AdvancedTestRunner

runner = AdvancedTestRunner()

# 带覆盖率的测试执行
result = runner.run_pytest_with_coverage(test_code, source_code)
```

### 配置管理

`config.py` 提供了统一的配置管理：

```python
from config import Config

# 验证配置
Config.validate()

# 访问配置值
api_key = Config.OPENAI_API_KEY
model_name = Config.MODEL_NAME
```

## 扩展开发

你可以通过以下方式扩展此框架：

1. 添加对新编程语言的支持
2. 集成更多UI自动化工具（如Playwright、Appium）
3. 增强API文档解析能力（支持更多的API规范）
4. 增加性能测试生成功能
5. 集成安全测试功能
6. 增强AI提示工程以提高测试质量
7. 添加计算机视觉算法改进元素检测
8. 集成移动应用测试能力
9. 添加可视化报告功能
10. 集成CI/CD流水线

## 关键知识点总结

此框架涉及以下关键技术：

- **AI集成**: 利用大语言模型生成测试代码
- **代码分析**: AST解析技术
- **计算机视觉**: 图像处理、OCR、元素检测
- **API文档解析**: OpenAPI/Swagger规范解析
- **UI自动化**: Selenium、元素定位、动作执行
- **API测试**: 请求构建、响应验证、错误场景测试
- **测试工程**: 单元测试、集成测试概念
- **自动化执行**: 测试执行与结果收集
- **架构设计**: 模块化、可扩展的设计模式

## 注意事项

- 由于涉及API调用，请注意成本管理
- 生成的测试需要人工审核以确保质量
- UI自动化需要相应的浏览器驱动和依赖
- 在生产环境中使用前应进行充分的安全审查
- 视觉识别准确性受截图质量和页面复杂度影响
- API测试需要有效的API端点进行验证