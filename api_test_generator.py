# 接口文档解析和自动化测试生成器

import json
import yaml
import requests
from typing import Dict, List, Any, Union
from dataclasses import dataclass
from urllib.parse import urlparse
import re
import openai
try:
    from openai import OpenAI
except ImportError:
    from openai import OpenAI
from jinja2 import Template
import inflect
from config import Config


@dataclass
class ApiParameter:
    """API参数信息"""
    name: str
    type: str
    required: bool
    description: str
    example: Any = None
    default: Any = None


@dataclass
class ApiResponse:
    """API响应信息"""
    status_code: int
    description: str
    schema: Dict[str, Any]


@dataclass
class ApiEndpoint:
    """API端点信息"""
    path: str
    method: str
    summary: str
    description: str
    parameters: List[ApiParameter]
    request_body: Dict[str, Any]
    responses: List[ApiResponse]
    tags: List[str]


class ApiDocParser:
    """API文档解析器"""

    def __init__(self):
        self.inflector = inflect.engine()

    def parse_documentation(self, doc_content: Union[str, Dict], doc_format: str = 'auto') -> List[ApiEndpoint]:
        """
        解析API文档

        Args:
            doc_content: API文档内容（JSON、YAML字符串或已解析的字典）
            doc_format: 文档格式 ('json', 'yaml', 'openapi', 'swagger', 'auto')

        Returns:
            ApiEndpoint对象列表
        """
        if isinstance(doc_content, str):
            if doc_format == 'auto':
                # 自动检测格式
                doc_format = self._detect_format(doc_content)

            if doc_format.lower() in ['json', 'openapi', 'swagger']:
                parsed_doc = json.loads(doc_content)
            elif doc_format.lower() == 'yaml':
                parsed_doc = yaml.safe_load(doc_content)
            else:
                raise ValueError(f"不支持的文档格式: {doc_format}")
        else:
            parsed_doc = doc_content

        # 根据OpenAPI/Swagger规范解析
        return self._parse_openapi_spec(parsed_doc)

    def _detect_format(self, content: str) -> str:
        """自动检测文档格式"""
        content_lower = content.strip().lower()

        if content_lower.startswith('{'):
            return 'json'
        elif content_lower.startswith(('{', 'openapi:', 'swagger:')):
            if 'openapi' in content_lower:
                return 'openapi'
            elif 'swagger' in content_lower:
                return 'swagger'
            else:
                return 'json'
        elif content_lower.startswith(('-', '#', 'openapi:', 'swagger:')):
            return 'yaml'
        else:
            return 'json'

    def _parse_openapi_spec(self, spec: Dict) -> List[ApiEndpoint]:
        """解析OpenAPI规范"""
        endpoints = []

        # 获取基础路径
        base_path = spec.get('servers', [{}])[0].get('url', '') if spec.get('servers') else ''

        # 解析paths
        paths = spec.get('paths', {})
        for path, methods in paths.items():
            for method, operation in methods.items():
                endpoint = self._parse_endpoint(path, method.upper(), operation, base_path)
                endpoints.append(endpoint)

        return endpoints

    def _parse_endpoint(self, path: str, method: str, operation: Dict, base_path: str) -> ApiEndpoint:
        """解析单个端点"""
        # 获取参数
        parameters = []
        if 'parameters' in operation:
            for param in operation['parameters']:
                param_obj = ApiParameter(
                    name=param.get('name', ''),
                    type=param.get('schema', {}).get('type', 'string'),
                    required=param.get('required', False),
                    description=param.get('description', ''),
                    example=param.get('example'),
                    default=param.get('schema', {}).get('default')
                )
                parameters.append(param_obj)

        # 获取请求体
        request_body = {}
        if 'requestBody' in operation:
            request_body = operation['requestBody']

        # 获取响应
        responses = []
        if 'responses' in operation:
            for status_code, response in operation['responses'].items():
                response_obj = ApiResponse(
                    status_code=int(status_code),
                    description=response.get('description', ''),
                    schema=response.get('content', {}).get('application/json', {}).get('schema', {})
                )
                responses.append(response_obj)

        # 获取标签
        tags = operation.get('tags', [])

        return ApiEndpoint(
            path=path,
            method=method,
            summary=operation.get('summary', ''),
            description=operation.get('description', ''),
            parameters=parameters,
            request_body=request_body,
            responses=responses,
            tags=tags
        )


class ApiTestGenerator:
    """API测试代码生成器"""

    def __init__(self, client, model_name="gpt-3.5-turbo"):
        self.client = client
        self.model_name = model_name
        self.doc_parser = ApiDocParser()

        # Python测试代码模板
        self.test_template = Template('''import requests
import pytest
import json

BASE_URL = "{{ base_url }}"

{% for endpoint in endpoints %}
class Test{{ endpoint.method }}{{ endpoint.class_name }}:
    """测试 {{ endpoint.method }} {{ endpoint.path }} - {{ endpoint.summary }}"""

    def test_{{ endpoint.method.lower() }}_{{ endpoint.function_name }}_success(self):
        """测试成功场景: {{ endpoint.summary }}"""
        url = BASE_URL + "{{ endpoint.path }}"
        headers = {"Content-Type": "application/json"}

        {% if endpoint.parameters %}
        # 构造查询参数
        params = {
            {% for param in endpoint.parameters %}
            {% if param.in == 'query' %}"{{ param.name }}": "{{ param.example if param.example else 'test_value' }}",
            {% endif %}
            {% endfor %}
        }
        {% endif %}

        {% if endpoint.request_body %}
        # 构造请求体
        payload = {
            {% for prop_name, prop_schema in endpoint.request_body.content['application/json'].schema.properties.items() %}
            "{{ prop_name }}": {{ prop_schema.example if prop_schema.example else self._get_default_value(prop_schema.type) }},
            {% endfor %}
        }
        {% else %}
        payload = {}
        {% endif %}

        response = requests.{{ endpoint.method.lower() }}(url, json=payload, headers=headers)

        # 验证状态码
        assert response.status_code in [200, 201, 204], "期望成功状态码，实际得到: " + str(response.status_code)

        # 验证响应结构
        {% if endpoint.responses %}
        {% for resp in endpoint.responses if resp.status_code == 200 %}
        if response.status_code == {{ resp.status_code }}:
            response_data = response.json()
            {% if resp.schema and resp.schema.properties %}
            # 验证必需字段
            {% for prop_name, prop_schema in resp.schema.properties.items() %}
            {% if prop_schema.type == 'object' %}
            assert "{{ prop_name }}" in response_data, "响应应包含 {{ prop_name }} 字段"
            {% else %}
            assert "{{ prop_name }}" in response_data, "响应应包含 {{ prop_name }} 字段"
            {% endif %}
            {% endfor %}
            {% endif %}
        {% endfor %}
        {% endif %}

    def test_{{ endpoint.method.lower() }}_{{ endpoint.function_name }}_validation_errors(self):
        """测试验证错误场景"""
        url = BASE_URL + "{{ endpoint.path }}"
        headers = {"Content-Type": "application/json"}

        # 使用无效数据测试验证
        invalid_payload = {
            {% for param in endpoint.parameters if param.required %}
            "{{ param.name }}": "",
            {% endfor %}
        }

        response = requests.{{ endpoint.method.lower() }}(url, json=invalid_payload, headers=headers)

        # 对于POST/PUT请求，验证错误响应
        if "{{ endpoint.method }}" in ["POST", "PUT"]:
            assert response.status_code in [400, 422], "期望验证错误状态码，实际得到: " + str(response.status_code)

{% endfor %}''')

    def generate_tests_from_documentation(self,
                                        doc_content: Union[str, Dict],
                                        doc_format: str = 'auto',
                                        base_url: str = "http://localhost:8000") -> str:
        """
        从API文档生成测试代码

        Args:
            doc_content: API文档内容
            doc_format: 文档格式
            base_url: API基础URL

        Returns:
            生成的测试代码
        """
        endpoints = self.doc_parser.parse_documentation(doc_content, doc_format)

        # 准备端点数据用于模板渲染
        processed_endpoints = []
        for endpoint in endpoints:
            # 生成类名和函数名
            class_name = self._to_pascal_case(endpoint.path.replace('/', '_').strip('_') or 'root')
            if class_name == '':
                class_name = 'Root'

            function_name = self._to_snake_case(endpoint.summary.replace(' ', '_')) or 'default_operation'

            processed_endpoint = {
                'path': endpoint.path,
                'method': endpoint.method,
                'summary': endpoint.summary,
                'description': endpoint.description,
                'parameters': [{'name': p.name, 'type': p.type, 'required': p.required,
                               'description': p.description, 'example': p.example, 'in': 'query'}
                              for p in endpoint.parameters],
                'request_body': endpoint.request_body,
                'responses': endpoint.responses,
                'tags': endpoint.tags,
                'class_name': class_name,
                'function_name': function_name
            }

            processed_endpoints.append(processed_endpoint)

        # 渲染模板
        test_code = self.test_template.render(
            endpoints=processed_endpoints,
            base_url=base_url
        )

        return test_code

    def _to_pascal_case(self, text: str) -> str:
        """转换为帕斯卡命名法"""
        # 移除特殊字符，只保留字母数字下划线
        cleaned = re.sub(r'[^\w]', '_', text)
        # 分割并首字母大写
        parts = cleaned.split('_')
        return ''.join(part.capitalize() for part in parts if part)

    def _to_snake_case(self, text: str) -> str:
        """转换为蛇形命名法"""
        # 处理驼峰命名
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', text)
        # 处理连续大写字母
        s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()
        # 替换空格和特殊字符
        return re.sub(r'[^\w]', '_', s2)

    def _get_default_value(self, type_name: str) -> str:
        """根据类型返回默认值"""
        defaults = {
            'string': '"test_string"',
            'integer': '1',
            'number': '1.0',
            'boolean': 'True',
            'array': '[]',
            'object': '{}'
        }
        return defaults.get(type_name, '"default_value"')


class SmartApiTestAgent:
    """智能API测试代理"""

    def __init__(self, api_key: str = None):
        # 验证配置
        Config.validate()

        # 根据配置选择AI提供商
        if Config.AI_PROVIDER == "deepseek":
            from openai import OpenAI
            self.client = OpenAI(
                api_key=Config.DEEPSEEK_API_KEY,
                base_url=Config.DEEPSEEK_BASE_URL
            )
            self.model_name = Config.DEEPSEEK_MODEL_NAME
        else:  # 默认使用OpenAI
            from openai import OpenAI
            self.client = OpenAI(api_key=Config.OPENAI_API_KEY or api_key)
            self.model_name = Config.MODEL_NAME

        self.api_generator = ApiTestGenerator(self.client, self.model_name)

    def generate_api_tests(self,
                          api_doc: Union[str, Dict],
                          doc_format: str = 'auto',
                          base_url: str = "http://localhost:8000") -> Dict[str, Any]:
        """
        根据API文档生成自动化测试代码

        Args:
            api_doc: API文档内容
            doc_format: 文档格式
            base_url: API基础URL

        Returns:
            包含生成的测试代码和相关信息的字典
        """
        print(f"正在解析API文档并生成测试代码...")

        try:
            # 生成测试代码
            test_code = self.api_generator.generate_tests_from_documentation(
                api_doc, doc_format, base_url
            )

            # 分析API文档结构
            parser = ApiDocParser()
            endpoints = parser.parse_documentation(api_doc, doc_format)

            print(f"OK Successfully parsed {len(endpoints)} API endpoints")

            return {
                'test_code': test_code,
                'endpoints': [self._endpoint_to_dict(ep) for ep in endpoints],
                'summary': {
                    'total_endpoints': len(endpoints),
                    'methods': self._count_methods(endpoints),
                    'tags': self._get_unique_tags(endpoints)
                }
            }
        except Exception as e:
            print(f"ERROR Generating test code: {str(e)}")
            return {
                'test_code': '',
                'endpoints': [],
                'summary': {},
                'error': str(e)
            }

    def _endpoint_to_dict(self, endpoint: ApiEndpoint) -> Dict[str, Any]:
        """将ApiEndpoint转换为字典"""
        return {
            'path': endpoint.path,
            'method': endpoint.method,
            'summary': endpoint.summary,
            'description': endpoint.description,
            'parameters': [
                {
                    'name': p.name,
                    'type': p.type,
                    'required': p.required,
                    'description': p.description
                } for p in endpoint.parameters
            ],
            'responses': [
                {
                    'status_code': r.status_code,
                    'description': r.description
                } for r in endpoint.responses
            ],
            'tags': endpoint.tags
        }

    def _count_methods(self, endpoints: List[ApiEndpoint]) -> Dict[str, int]:
        """统计各种HTTP方法的数量"""
        counts = {}
        for endpoint in endpoints:
            method = endpoint.method
            counts[method] = counts.get(method, 0) + 1
        return counts

    def _get_unique_tags(self, endpoints: List[ApiEndpoint]) -> List[str]:
        """获取所有唯一标签"""
        tags = set()
        for endpoint in endpoints:
            tags.update(endpoint.tags)
        return list(tags)


# 使用示例和测试
def example_usage():
    """使用示例"""
    # 示例OpenAPI文档
    sample_openapi_doc = {
        "openapi": "3.0.0",
        "info": {
            "title": "Sample API",
            "version": "1.0.0"
        },
        "servers": [{"url": "http://localhost:8000"}],
        "paths": {
            "/users": {
                "post": {
                    "summary": "创建用户",
                    "description": "创建一个新用户",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {
                                            "type": "string",
                                            "example": "John Doe"
                                        },
                                        "email": {
                                            "type": "string",
                                            "format": "email",
                                            "example": "john@example.com"
                                        },
                                        "age": {
                                            "type": "integer",
                                            "example": 30
                                        }
                                    },
                                    "required": ["name", "email"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {
                            "description": "用户创建成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer"},
                                            "name": {"type": "string"},
                                            "email": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "请求参数错误"
                        }
                    }
                }
            },
            "/users/{id}": {
                "get": {
                    "summary": "获取用户",
                    "description": "根据ID获取用户信息",
                    "parameters": [
                        {
                            "name": "id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "用户ID"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "用户信息",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer"},
                                            "name": {"type": "string"},
                                            "email": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "用户不存在"
                        }
                    }
                }
            }
        }
    }

    # 使用API密钥初始化智能代理
    # api_key = "your-openai-api-key"
    # agent = SmartApiTestAgent(api_key)
    #
    # # 生成API测试
    # result = agent.generate_api_tests(
    #     api_doc=sample_openapi_doc,
    #     base_url="http://localhost:8000/api"
    # )
    #
    # print("生成的测试代码:")
    # print(result['test_code'])
    # print("\nAPI摘要:")
    # print(json.dumps(result['summary'], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    example_usage()