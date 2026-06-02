# 智能测试框架 - DeepSeek集成说明

## 概述

智能测试框架现已支持DeepSeek模型，允许用户在OpenAI和DeepSeek之间灵活切换。

## 配置

框架支持两种AI提供商：

### DeepSeek配置
- **环境变量**: `AI_PROVIDER=deepseek`
- **API密钥**: `DEEPSEEK_API_KEY`（默认使用内置密钥）
- **模型名称**: `deepseek-chat`（可通过`DEEPSEEK_MODEL_NAME`修改）
- **API地址**: `https://api.deepseek.com/v1`（可通过`DEEPSEEK_BASE_URL`修改）

### OpenAI配置
- **环境变量**: `AI_PROVIDER=openai`
- **API密钥**: `OPENAI_API_KEY`（需要自行设置）
- **模型名称**: `gpt-3.5-turbo`（可通过`MODEL_NAME`修改）

## 使用方法

### 环境变量配置

```bash
# 使用DeepSeek模型
export AI_PROVIDER=deepseek
export DEEPSEEK_API_KEY=your_deepseek_api_key  # 可选，如果不设置则使用内置密钥

# 使用OpenAI模型
export AI_PROVIDER=openai
export OPENAI_API_KEY=your_openai_api_key
```

### Python代码示例

```python
from smart_ui_test_agent import SmartUITestAgent

# 智能体将根据环境变量自动选择AI提供商
agent = SmartUITestAgent()

# 所有功能都支持双模型
# - 代码分析与单元测试生成
# - 视觉UI自动化测试
# - API文档驱动的测试生成
# - 需求驱动的测试用例生成
```

## 支持的智能体

所有智能体都支持双模型：

- `TestAgent` - 代码分析和测试生成
- `UIVisionAgent` - UI视觉自动化
- `SmartApiTestAgent` - API测试生成
- `RequirementDrivenTestAgent` - 需求驱动测试
- `SmartUITestAgent` - 综合测试框架

## 注意事项

1. 确保在启动程序前设置好环境变量
2. DeepSeek模式使用预设API密钥，如需更换请设置`DEEPSEEK_API_KEY`
3. OpenAI模式需要您提供自己的API密钥
4. 切换AI提供商无需修改代码，只需更改环境变量
5. 两种模型提供商共享相同的接口和功能

## 故障排除

如果遇到配置问题：

1. 检查环境变量设置是否正确
2. 确认API密钥有效
3. 验证框架可以连接到相应的API端点

---
智能测试框架 v1.0 - 支持多AI模型提供商