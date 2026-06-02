# 智能测试框架 - Web前端界面

## 简介

这是一个基于Flask的Web界面，用于与智能测试框架进行交互。通过此界面，您可以方便地使用AI来生成各种类型的测试。

## 功能特点

1. **单元测试生成**: 输入Python函数代码，AI将自动生成相应的单元测试
2. **API测试生成**: 输入API文档（OpenAPI/Swagger格式），AI将生成API测试代码
3. **需求测试生成**: 输入需求描述，AI将生成相应的测试用例

## 系统要求

- Python 3.7+
- 已安装Flask
- 已安装智能测试框架的所有依赖

## 快速开始

### 1. 安装依赖
如果您还没有安装Flask：

```bash
pip install flask
```

### 2. 启动Web服务器
```bash
python web_app.py
```

或者使用启动脚本：
```bash
python start_web_app.py
```

### 3. 访问Web界面
打开浏览器并访问：[http://localhost:5001](http://localhost:5001)

## 使用方法

### 单元测试生成
1. 在"单元测试生成"标签页中，输入您的Python函数代码
2. 点击"生成测试"按钮
3. 查看AI生成的测试用例

### API测试生成
1. 在"API测试生成"标签页中，输入OpenAPI/Swagger格式的API文档
2. （可选）修改API基础URL
3. 点击"生成API测试"按钮
4. 查看生成的API测试代码

### 需求测试生成
1. 在"需求测试生成"标签页中，输入您的需求描述
2. 点击"生成测试用例"按钮
3. 查看AI生成的测试用例

## 配置说明

- 应用默认使用DeepSeek AI模型
- 如果需要使用OpenAI模型，请在启动前设置环境变量：
  ```bash
  export AI_PROVIDER=openai
  export OPENAI_API_KEY=your_openai_api_key
  python web_app.py
  ```

## 故障排除

### 启动问题
- 确保所有依赖都已正确安装
- 检查端口5001是否被占用
- 确保智能测试框架已正确配置

### API调用问题
- 检查AI模型API密钥是否有效
- 确认网络连接正常

## 技术架构

- **后端**: Flask + 智能测试框架
- **前端**: HTML/CSS/JavaScript
- **通信**: AJAX + REST API
- **AI模型**: OpenAI/GPT或DeepSeek

## 安全说明

- 请勿在代码中包含敏感信息
- API密钥通过环境变量管理
- 所有代码在本地处理，不会上传至云端

## 许可证

智能测试框架 - Web前端界面