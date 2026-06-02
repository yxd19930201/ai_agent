# 配置DeepSeek模型指南

## 概述
本项目现在支持使用DeepSeek模型替代OpenAI模型。您可以轻松地在OpenAI和DeepSeek之间切换。

## 配置步骤

### 1. 获取DeepSeek API密钥
- 访问 [DeepSeek官网](https://www.deepseek.com/)
- 注册账户并获取API密钥

### 2. 配置环境变量
有两种方式配置：

#### 方式一：修改 .env 文件
将以下内容添加到您的 `.env` 文件中：

```bash
# DeepSeek API KEY
DEEPSEEK_API_KEY=your_deepseek_api_key_here

# DeepSeek Optional Settings
DEEPSEEK_MODEL_NAME=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1

# AI Provider Selection: "openai" or "deepseek"
AI_PROVIDER=deepseek
```

#### 方式二：直接设置环境变量
```bash
export DEEPSEEK_API_KEY=your_deepseek_api_key_here
export AI_PROVIDER=deepseek
```

### 3. 在代码中使用DeepSeek

```python
from smart_ui_test_agent import SmartUITestAgent
from config import Config

# 如果没有在环境变量中设置AI_PROVIDER，也可以直接修改配置
import os
os.environ["AI_PROVIDER"] = "deepseek"

# 初始化智能体（会自动使用DeepSeek配置）
agent = SmartUITestAgent()

# 或者直接传入API密钥（会根据环境变量决定使用哪个provider）
agent = SmartUITestAgent(api_key="your_openai_or_deepseek_key")
```

## 支持的功能

所有原有功能都支持DeepSeek模型：

1. **传统代码测试** - 自动生成单元测试
2. **UI自动化测试** - 视觉智能UI自动化
3. **API测试生成** - 基于文档的API测试生成
4. **需求驱动测试** - 基于需求的测试用例生成

## 切换回OpenAI

如果需要切换回OpenAI，只需将环境变量改为：

```bash
export AI_PROVIDER=openai
```

或者修改 `.env` 文件中的 `AI_PROVIDER` 为 `openai`。

## 注意事项

1. 确保API密钥的计费和配额充足
2. 不同模型可能会有略微不同的输出结果
3. DeepSeek模型通常比OpenAI模型更快，但具体效果因场景而异
4. 某些特定的提示词可能需要针对不同模型进行微调

## 示例

请参阅 `deepseek_demo.py` 文件查看完整的使用示例。